"""Riconciliazione bancaria.

REGOLA: tolleranza ZERO sull'importo. Una riga banca da 1127.42€ matcha
solo con un movimento di estratto conto da esattamente 1127.42€.

Sulla data ammettiamo qualche giorno di scarto (valuta bancaria ≠ data registrazione).
Default: ±5 giorni configurabile per chiamata.

Workflow:
1. Carico CSV estratto conto → righe in `appcassa_estratto_conto` (matchato=False)
2. Eseguo riconciliazione → cerca match esatto importo + data ravvicinata
3. Match trovato → marca banca come `riconciliato`, estratto come `matchato`
4. Match NON trovato → Enzo decide: spostare in provvisoria o lasciare da_riconciliare
"""
import csv
import io
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile

from app.database import Database
from app.services.auth import require_admin

router = APIRouter(prefix="/api/riconciliazione", tags=["riconciliazione"])


@router.post("/estratto-conto/import-csv")
async def import_estratto_csv(
    file: UploadFile = File(...),
    delimiter: str = ";",
    _: dict = Depends(require_admin),
):
    """Importa CSV estratto conto.

    Formato atteso (header riga 1): data;descrizione;importo;causale
    - data: YYYY-MM-DD o DD/MM/YYYY
    - importo: positivo entrata, negativo uscita (con , o . come decimale)
    """
    db = Database.get_db()
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    inseriti = 0
    errori = []
    now = datetime.now(timezone.utc)

    for i, row in enumerate(reader, start=2):
        try:
            data_raw = (row.get("data") or row.get("Data") or "").strip()
            descr = (row.get("descrizione") or row.get("Descrizione") or "").strip()
            importo_raw = (row.get("importo") or row.get("Importo") or "0").strip()
            causale = (row.get("causale") or row.get("Causale") or "").strip()

            # Parse data
            data_iso = None
            for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
                try:
                    data_iso = datetime.strptime(data_raw, fmt).date().isoformat()
                    break
                except Exception:
                    continue
            if data_iso is None:
                raise ValueError(f"data non parsabile: {data_raw}")

            # Parse importo
            importo = float(importo_raw.replace(".", "").replace(",", ".")) if "," in importo_raw else float(importo_raw)

            await db.appcassa_estratto_conto.insert_one({
                "_id": str(uuid4()),
                "data": data_iso,
                "descrizione": descr,
                "importo": importo,
                "causale": causale or None,
                "matchato": False,
                "data_import": now,
            })
            inseriti += 1

        except Exception as e:
            errori.append({"riga": i, "errore": str(e), "contenuto": row})

    return {"inseriti": inseriti, "errori": errori}


@router.post("/esegui")
async def esegui_riconciliazione(
    giorni_tolleranza: int = Body(5, embed=True),
    _: dict = Depends(require_admin),
):
    """Esegue il match.

    Per ogni riga estratto NON matchata, cerca una riga banca `da_riconciliare`
    con stesso importo (assoluto) e data entro ±giorni_tolleranza.
    Match: aggiorna entrambi gli stati.

    Restituisce report: matchati, non matchati (lato estratto), banca rimasta da_riconciliare.
    """
    db = Database.get_db()
    report = {"matchati": 0, "estratto_non_matchato": 0, "banca_residua": 0, "dettagli_match": []}

    # Itera sull'estratto conto non matchato
    async for ec in db.appcassa_estratto_conto.find({"matchato": False}):
        importo_ec = float(ec["importo"])
        # Per matchare con uscita banca, la riga banca tipo=uscita ha importo positivo,
        # l'estratto invece riporta uscita con segno negativo. Cerchiamo importo == abs(importo_ec).
        importo_abs = abs(importo_ec)
        tipo_atteso = "uscita" if importo_ec < 0 else "entrata"

        # Range date
        data_ec = datetime.fromisoformat(ec["data"]).date()
        from_d = (data_ec - timedelta(days=giorni_tolleranza)).isoformat()
        to_d = (data_ec + timedelta(days=giorni_tolleranza)).isoformat()

        # Match: stesso importo esatto, stessa direzione, stato da_riconciliare, data nel range
        banca_match = await db.appcassa_banca.find_one({
            "importo": importo_abs,
            "tipo": tipo_atteso,
            "stato": "da_riconciliare",
            "data": {"$gte": from_d, "$lte": to_d},
        })

        if banca_match:
            now = datetime.now(timezone.utc)
            await db.appcassa_banca.update_one(
                {"_id": banca_match["_id"]},
                {"$set": {
                    "stato": "riconciliato",
                    "riconciliato_il": now,
                    "estratto_id": ec["_id"],
                    "estratto_data": ec["data"],
                }},
            )
            await db.appcassa_estratto_conto.update_one(
                {"_id": ec["_id"]},
                {"$set": {
                    "matchato": True,
                    "matchato_il": now,
                    "banca_id": banca_match["_id"],
                }},
            )
            # Chiudi anche la partita aperta collegata, se c'è
            fattura_id = banca_match.get("fattura_id")
            if fattura_id:
                await db.appcassa_partite_aperte.update_many(
                    {"fattura_id": fattura_id, "stato": "aperta"},
                    {"$set": {"stato": "pagata", "data_pagamento": now}},
                )

            report["matchati"] += 1
            report["dettagli_match"].append({
                "estratto_id": ec["_id"],
                "banca_id": banca_match["_id"],
                "importo": importo_abs,
                "data_estratto": ec["data"],
                "data_banca": banca_match["data"],
            })
        else:
            report["estratto_non_matchato"] += 1

    # Conta righe banca rimaste da_riconciliare
    report["banca_residua"] = await db.appcassa_banca.count_documents({"stato": "da_riconciliare"})
    return report


@router.get("/estratto-conto")
async def lista_estratto(
    solo_non_matchati: bool = False,
    limit: int = 200,
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    query = {"matchato": False} if solo_non_matchati else {}
    cursor = db.appcassa_estratto_conto.find(query).sort("data", -1).limit(limit)
    out = []
    async for e in cursor:
        out.append({"id": e["_id"], **{k: v for k, v in e.items() if k != "_id"}})
    return out
