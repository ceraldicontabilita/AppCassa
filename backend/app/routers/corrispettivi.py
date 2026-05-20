"""Import corrispettivi XML TD24 → registra direttamente in prima nota cassa."""
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, UploadFile

from app.config import get_settings
from app.database import Database
from app.services.auth import require_admin
from app.services.xml_parser import XmlParseError, calc_hash, parse_corrispettivo

router = APIRouter(prefix="/api/corrispettivi", tags=["corrispettivi"])


@router.post("/import-xml")
async def import_corrispettivi(
    files: list[UploadFile] = File(...),
    _: dict = Depends(require_admin),
):
    """Importa XML corrispettivi TD24. Ogni file crea un movimento entrata in prima nota cassa."""
    s = get_settings()
    upload_dir = Path(s.UPLOAD_DIR) / "corrispettivi"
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

            existing = await db.appcassa_corrispettivi.find_one({"hash_xml": xml_hash})
            if existing:
                risultati.append({
                    "file": nome,
                    "esito": "duplicato",
                    "messaggio": "Corrispettivo già importato",
                })
                continue

            parsed = parse_corrispettivo(content)
            if parsed["importo_totale"] <= 0:
                raise ValueError("Importo totale corrispettivo nullo o non trovato")

            # Salva file
            cid = str(uuid4())
            dest = upload_dir / f"{cid}.xml"
            with open(dest, "wb") as f:
                f.write(content)

            now = datetime.now(timezone.utc)

            corr_rec = {
                "_id": cid,
                "hash_xml": xml_hash,
                "nome_file": nome,
                "path_file": str(dest),
                "tipo_documento": parsed["tipo_documento"],
                "numero": parsed["numero"],
                "data": parsed["data"],
                "importo_totale": parsed["importo_totale"],
                "riepilogo_iva": parsed["riepilogo_iva"],
                "data_import": now,
            }
            await db.appcassa_corrispettivi.insert_one(corr_rec)

            # Movimento entrata in prima nota cassa
            mov_id = str(uuid4())
            await db.appcassa_cassa.insert_one({
                "_id": mov_id,
                "corrispettivo_id": cid,
                "data": parsed["data"],
                "descrizione": f"Corrispettivi giornalieri {parsed['data']}",
                "importo": parsed["importo_totale"],
                "tipo": "entrata",
                "categoria": "corrispettivi",
                "stato": "registrato",
                "data_creazione": now,
                "origine": "import_corrispettivo",
            })

            risultati.append({
                "file": nome,
                "esito": "ok",
                "corrispettivo_id": cid,
                "data": parsed["data"],
                "importo": parsed["importo_totale"],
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
async def lista_corrispettivi(
    anno: int | None = None,
    limit: int = 100,
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    query: dict = {}
    if anno:
        query["data"] = {"$gte": f"{anno}-01-01", "$lte": f"{anno}-12-31"}

    cursor = db.appcassa_corrispettivi.find(query).sort("data", -1).limit(limit)
    out = []
    async for c in cursor:
        out.append({
            "id": c["_id"],
            "data": c.get("data"),
            "numero": c.get("numero"),
            "importo_totale": c.get("importo_totale"),
            "data_import": c.get("data_import"),
        })
    return out
