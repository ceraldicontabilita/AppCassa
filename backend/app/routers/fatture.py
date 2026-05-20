"""Import fatture XML + creazione partita aperta + smistamento prima nota."""
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.config import get_settings
from app.database import Database
from app.services.auth import require_admin
from app.services.smista_pagamento import smista
from app.services.xml_parser import XmlParseError, calc_hash, parse_fattura
from app.routers.fornitori import trova_o_crea_fornitore_da_xml

router = APIRouter(prefix="/api/fatture", tags=["fatture"])


@router.post("/import-xml")
async def import_xml(files: list[UploadFile] = File(...), _: dict = Depends(require_admin)):
    """Importa una o più fatture XML.

    Per ciascuna:
    1. Verifica deduplica via hash
    2. Parsa XML
    3. Trova/crea fornitore
    4. Crea record fattura
    5. Crea partita aperta (per ogni scadenza)
    6. Smista in cassa/banca/provvisoria secondo il metodo del fornitore
    """
    s = get_settings()
    upload_dir = Path(s.UPLOAD_DIR) / "fatture"
    upload_dir.mkdir(parents=True, exist_ok=True)
    db = Database.get_db()

    risultati = []

    for file in files:
        nome = file.filename or "?.xml"
        try:
            content = await file.read()
            if len(content) > s.MAX_UPLOAD_MB * 1024 * 1024:
                raise ValueError(f"File troppo grande (max {s.MAX_UPLOAD_MB}MB)")

            xml_hash = calc_hash(content)

            # Deduplica
            existing = await db.appcassa_fatture.find_one({"hash_xml": xml_hash})
            if existing:
                risultati.append({
                    "file": nome,
                    "esito": "duplicato",
                    "fattura_id": existing["_id"],
                    "messaggio": "Fattura già importata in precedenza",
                })
                continue

            # Parse
            parsed = parse_fattura(content)
            piva = parsed["partita_iva_fornitore"]
            if not piva:
                raise ValueError("P.IVA fornitore mancante nell'XML")

            # Trova/crea fornitore
            fornitore = await trova_o_crea_fornitore_da_xml(
                piva=piva,
                cf=parsed["codice_fiscale_fornitore"],
                ragione_sociale=parsed["ragione_sociale"],
                indirizzo_dict=parsed["indirizzo"],
            )
            fornitore_id = fornitore["_id"]
            metodo = fornitore.get("metodo_pagamento")

            # Salva file su disco
            fid = str(uuid4())
            ext = Path(nome).suffix or ".xml"
            dest = upload_dir / f"{fid}{ext}"
            with open(dest, "wb") as f:
                f.write(content)

            # Record fattura
            now = datetime.now(timezone.utc)
            fattura_rec = {
                "_id": fid,
                "hash_xml": xml_hash,
                "nome_file": nome,
                "path_file": str(dest),
                "fornitore_id": fornitore_id,
                "partita_iva_fornitore": piva,
                "ragione_sociale_fornitore": parsed["ragione_sociale"],
                "tipo_documento": parsed["tipo_documento"],
                "numero": parsed["numero"],
                "data": parsed["data"],
                "importo_totale": parsed["importo_totale"],
                "riepilogo_iva": parsed["riepilogo_iva"],
                "scadenze_xml": parsed["scadenze"],
                "data_import": now,
                "stato": "importata",
            }
            try:
                await db.appcassa_fatture.insert_one(fattura_rec)
            except Exception as e:
                # Probabilmente duplicato su indice (numero, piva)
                dest.unlink(missing_ok=True)
                raise ValueError(f"Duplicato numero/fornitore: {e}")

            # Crea partita/e aperta
            partite_ids = []
            for sc in parsed["scadenze"]:
                pid = str(uuid4())
                await db.appcassa_partite_aperte.insert_one({
                    "_id": pid,
                    "fattura_id": fid,
                    "fornitore_id": fornitore_id,
                    "partita_iva_fornitore": piva,
                    "ragione_sociale_fornitore": parsed["ragione_sociale"],
                    "data_emissione": parsed["data"],
                    "data_scadenza": sc["data_scadenza"],
                    "importo": sc["importo"],
                    "stato": "aperta",
                    "data_creazione": now,
                })
                partite_ids.append(pid)

            # Smista in prima nota (UN movimento per fattura, importo totale)
            destinazione = smista(metodo)
            mov_id = str(uuid4())
            mov_rec = {
                "_id": mov_id,
                "fattura_id": fid,
                "fornitore_id": fornitore_id,
                "data": parsed["data"],
                "descrizione": f"{parsed['ragione_sociale']} - Fatt. {parsed['numero']}",
                "importo": parsed["importo_totale"],
                "tipo": "uscita",
                "categoria": "fornitori",
                "metodo_usato": metodo,
                "data_creazione": now,
                "origine": "import_xml",
            }

            if destinazione == "cassa":
                mov_rec["stato"] = "registrato"  # cassa non richiede riconciliazione
                await db.appcassa_cassa.insert_one(mov_rec)
            elif destinazione == "banca":
                mov_rec["stato"] = "da_riconciliare"
                await db.appcassa_banca.insert_one(mov_rec)
            else:  # provvisoria
                mov_rec["motivo"] = "Fornitore senza metodo di pagamento configurato"
                await db.appcassa_provvisoria.insert_one(mov_rec)

            risultati.append({
                "file": nome,
                "esito": "ok",
                "fattura_id": fid,
                "fornitore_id": fornitore_id,
                "fornitore_ragione_sociale": parsed["ragione_sociale"],
                "metodo_pagamento": metodo,
                "destinazione": destinazione,
                "importo": parsed["importo_totale"],
                "numero": parsed["numero"],
                "data": parsed["data"],
                "partite_create": len(partite_ids),
            })

        except XmlParseError as e:
            risultati.append({"file": nome, "esito": "errore", "messaggio": f"Parser XML: {e}"})
        except ValueError as e:
            risultati.append({"file": nome, "esito": "errore", "messaggio": str(e)})
        except Exception as e:
            risultati.append({"file": nome, "esito": "errore", "messaggio": f"{type(e).__name__}: {e}"})

    return {
        "totale": len(files),
        "ok": sum(1 for r in risultati if r["esito"] == "ok"),
        "duplicati": sum(1 for r in risultati if r["esito"] == "duplicato"),
        "errori": sum(1 for r in risultati if r["esito"] == "errore"),
        "dettagli": risultati,
    }


@router.get("")
async def lista_fatture(
    anno: int | None = None,
    fornitore_id: str | None = None,
    limit: int = 100,
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    query: dict = {}
    if anno:
        query["data"] = {"$gte": f"{anno}-01-01", "$lte": f"{anno}-12-31"}
    if fornitore_id:
        query["fornitore_id"] = fornitore_id

    cursor = db.appcassa_fatture.find(query).sort("data", -1).limit(limit)
    out = []
    async for f in cursor:
        out.append({
            "id": f["_id"],
            "numero": f.get("numero"),
            "data": f.get("data"),
            "fornitore_id": f.get("fornitore_id"),
            "ragione_sociale_fornitore": f.get("ragione_sociale_fornitore"),
            "partita_iva_fornitore": f.get("partita_iva_fornitore"),
            "importo_totale": f.get("importo_totale"),
            "tipo_documento": f.get("tipo_documento"),
            "data_import": f.get("data_import"),
        })
    return out


@router.get("/{fid}")
async def dettaglio_fattura(fid: str, _: dict = Depends(require_admin)):
    db = Database.get_db()
    f = await db.appcassa_fatture.find_one({"_id": fid})
    if not f:
        raise HTTPException(status_code=404, detail="Fattura non trovata")

    partite = []
    async for p in db.appcassa_partite_aperte.find({"fattura_id": fid}):
        partite.append({"id": p["_id"], **{k: v for k, v in p.items() if k != "_id"}})

    movimenti = []
    for coll, dove in [("appcassa_cassa", "cassa"), ("appcassa_banca", "banca"), ("appcassa_provvisoria", "provvisoria")]:
        async for m in db[coll].find({"fattura_id": fid}):
            movimenti.append({"dove": dove, "id": m["_id"], **{k: v for k, v in m.items() if k != "_id"}})

    return {
        "id": f["_id"],
        **{k: v for k, v in f.items() if k != "_id"},
        "partite": partite,
        "movimenti": movimenti,
    }
