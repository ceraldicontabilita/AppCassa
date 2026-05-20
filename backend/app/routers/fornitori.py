"""Router anagrafica fornitori AppCassa."""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException

from app.database import Database
from app.models.schemas import FornitoreCreate, FornitoreUpdate
from app.services.auth import require_admin

router = APIRouter(prefix="/api/fornitori", tags=["fornitori"])


def _normalizza_piva(piva: str) -> str:
    return piva.strip().upper().replace(" ", "")


@router.get("")
async def lista_fornitori(
    search: str | None = None,
    senza_metodo: bool = False,
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    query: dict = {}
    if search:
        rx = {"$regex": search, "$options": "i"}
        query["$or"] = [
            {"ragione_sociale": rx},
            {"partita_iva": rx},
            {"codice_fiscale": rx},
        ]
    if senza_metodo:
        query["metodo_pagamento"] = {"$in": [None, ""]}

    cursor = db.appcassa_fornitori.find(query).sort("ragione_sociale", 1).limit(200)
    out = []
    async for f in cursor:
        out.append({"id": f["_id"], **{k: v for k, v in f.items() if k != "_id"}})
    return out


@router.get("/by-piva/{piva}")
async def get_by_piva(piva: str, _: dict = Depends(require_admin)):
    db = Database.get_db()
    f = await db.appcassa_fornitori.find_one({"partita_iva": _normalizza_piva(piva)})
    if not f:
        raise HTTPException(status_code=404, detail="Fornitore non trovato")
    return {"id": f["_id"], **{k: v for k, v in f.items() if k != "_id"}}


@router.post("")
async def crea_fornitore(payload: FornitoreCreate = Body(...), _: dict = Depends(require_admin)):
    db = Database.get_db()
    piva = _normalizza_piva(payload.partita_iva)
    if await db.appcassa_fornitori.find_one({"partita_iva": piva}):
        raise HTTPException(status_code=409, detail="Fornitore con questa P.IVA già esistente")
    fid = str(uuid4())
    rec = payload.model_dump()
    rec["partita_iva"] = piva
    rec["_id"] = fid
    rec["data_creazione"] = datetime.now(timezone.utc)
    rec["data_modifica"] = rec["data_creazione"]
    await db.appcassa_fornitori.insert_one(rec)
    return {"ok": True, "id": fid}


@router.put("/{fid}")
async def aggiorna_fornitore(
    fid: str,
    payload: FornitoreUpdate = Body(...),
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    update = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update:
        raise HTTPException(status_code=400, detail="Niente da aggiornare")
    update["data_modifica"] = datetime.now(timezone.utc)
    res = await db.appcassa_fornitori.update_one({"_id": fid}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Fornitore non trovato")
    return {"ok": True}


@router.delete("/{fid}")
async def elimina_fornitore(fid: str, _: dict = Depends(require_admin)):
    db = Database.get_db()
    # Sicurezza: non elimino se ha fatture collegate
    n = await db.appcassa_fatture.count_documents({"fornitore_id": fid})
    if n > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Fornitore ha {n} fatture collegate. Eliminare prima quelle.",
        )
    res = await db.appcassa_fornitori.delete_one({"_id": fid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Fornitore non trovato")
    return {"ok": True}


async def trova_o_crea_fornitore_da_xml(
    piva: str,
    cf: str | None,
    ragione_sociale: str,
    indirizzo_dict: dict,
) -> dict:
    """Usata dall'import fatture: se non esiste lo crea (senza metodo_pagamento).

    Restituisce sempre il record fornitore (esistente o appena creato).
    """
    db = Database.get_db()
    piva_norm = _normalizza_piva(piva)
    existing = await db.appcassa_fornitori.find_one({"partita_iva": piva_norm})
    if existing:
        return existing

    fid = str(uuid4())
    now = datetime.now(timezone.utc)
    rec = {
        "_id": fid,
        "partita_iva": piva_norm,
        "codice_fiscale": cf,
        "ragione_sociale": ragione_sociale,
        "metodo_pagamento": None,  # da impostare manualmente
        "indirizzo": indirizzo_dict.get("indirizzo"),
        "cap": indirizzo_dict.get("cap"),
        "comune": indirizzo_dict.get("comune"),
        "provincia": indirizzo_dict.get("provincia"),
        "creato_da_import": True,
        "data_creazione": now,
        "data_modifica": now,
    }
    await db.appcassa_fornitori.insert_one(rec)
    return rec
