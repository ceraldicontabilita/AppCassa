"""Router prima nota: cassa, banca, provvisoria.

GET per consultare. POST per aggiunta manuale. Spostamento provvisoria→cassa/banca.
"""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException

from app.database import Database
from app.models.schemas import MovimentoBancaCreate, MovimentoCassaCreate
from app.services.auth import require_admin

router = APIRouter(prefix="/api/prima-nota", tags=["prima-nota"])


def _serialize(m: dict) -> dict:
    return {"id": m["_id"], **{k: v for k, v in m.items() if k != "_id"}}


# ====== CASSA ======
@router.get("/cassa")
async def lista_cassa(
    anno: int | None = None,
    mese: int | None = None,
    limit: int = 200,
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    query: dict = {}
    if anno and mese:
        m = f"{mese:02d}"
        query["data"] = {"$gte": f"{anno}-{m}-01", "$lte": f"{anno}-{m}-31"}
    elif anno:
        query["data"] = {"$gte": f"{anno}-01-01", "$lte": f"{anno}-12-31"}

    cursor = db.appcassa_cassa.find(query).sort("data", -1).limit(limit)
    entrate = 0.0
    uscite = 0.0
    out = []
    async for m in cursor:
        item = _serialize(m)
        out.append(item)
        if item.get("tipo") == "entrata":
            entrate += item.get("importo", 0)
        else:
            uscite += item.get("importo", 0)
    return {"movimenti": out, "totale_entrate": entrate, "totale_uscite": uscite, "saldo": entrate - uscite}


@router.post("/cassa")
async def crea_movimento_cassa(payload: MovimentoCassaCreate = Body(...), _: dict = Depends(require_admin)):
    db = Database.get_db()
    mid = str(uuid4())
    await db.appcassa_cassa.insert_one({
        "_id": mid,
        "data": payload.data.isoformat(),
        "descrizione": payload.descrizione,
        "importo": payload.importo,
        "tipo": payload.tipo,
        "categoria": payload.categoria,
        "stato": "registrato",
        "data_creazione": datetime.now(timezone.utc),
        "origine": "manuale",
    })
    return {"ok": True, "id": mid}


@router.delete("/cassa/{mid}")
async def elimina_movimento_cassa(mid: str, _: dict = Depends(require_admin)):
    db = Database.get_db()
    res = await db.appcassa_cassa.delete_one({"_id": mid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Movimento non trovato")
    return {"ok": True}


# ====== BANCA ======
@router.get("/banca")
async def lista_banca(
    anno: int | None = None,
    stato: str | None = None,
    limit: int = 200,
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    query: dict = {}
    if anno:
        query["data"] = {"$gte": f"{anno}-01-01", "$lte": f"{anno}-12-31"}
    if stato:
        query["stato"] = stato

    cursor = db.appcassa_banca.find(query).sort("data", -1).limit(limit)
    entrate = 0.0
    uscite = 0.0
    out = []
    async for m in cursor:
        item = _serialize(m)
        out.append(item)
        if item.get("tipo") == "entrata":
            entrate += item.get("importo", 0)
        else:
            uscite += item.get("importo", 0)
    return {"movimenti": out, "totale_entrate": entrate, "totale_uscite": uscite, "saldo": entrate - uscite}


@router.post("/banca")
async def crea_movimento_banca(payload: MovimentoBancaCreate = Body(...), _: dict = Depends(require_admin)):
    db = Database.get_db()
    mid = str(uuid4())
    await db.appcassa_banca.insert_one({
        "_id": mid,
        "data": payload.data.isoformat(),
        "descrizione": payload.descrizione,
        "importo": payload.importo,
        "tipo": payload.tipo,
        "categoria": payload.categoria,
        "stato": "da_riconciliare",
        "data_creazione": datetime.now(timezone.utc),
        "origine": "manuale",
    })
    return {"ok": True, "id": mid}


@router.delete("/banca/{mid}")
async def elimina_movimento_banca(mid: str, _: dict = Depends(require_admin)):
    db = Database.get_db()
    res = await db.appcassa_banca.delete_one({"_id": mid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Movimento non trovato")
    return {"ok": True}


# ====== PROVVISORIA ======
@router.get("/provvisoria")
async def lista_provvisoria(_: dict = Depends(require_admin)):
    db = Database.get_db()
    cursor = db.appcassa_provvisoria.find({}).sort("data", -1)
    out = []
    async for m in cursor:
        out.append(_serialize(m))
    return out


@router.post("/provvisoria/{mid}/sposta")
async def sposta_provvisoria(
    mid: str,
    destinazione: str = Body(..., embed=True),  # "cassa" o "banca"
    _: dict = Depends(require_admin),
):
    if destinazione not in ("cassa", "banca"):
        raise HTTPException(status_code=400, detail="Destinazione deve essere 'cassa' o 'banca'")
    db = Database.get_db()
    m = await db.appcassa_provvisoria.find_one({"_id": mid})
    if not m:
        raise HTTPException(status_code=404, detail="Movimento provvisorio non trovato")

    # Sposta atomicamente: insert in destinazione, delete da provvisoria
    target_coll = "appcassa_cassa" if destinazione == "cassa" else "appcassa_banca"
    m["stato"] = "registrato" if destinazione == "cassa" else "da_riconciliare"
    m.pop("motivo", None)
    m["spostato_da_provvisoria_il"] = datetime.now(timezone.utc)

    await db[target_coll].insert_one(m)
    await db.appcassa_provvisoria.delete_one({"_id": mid})
    return {"ok": True, "destinazione": destinazione}


@router.post("/banca/{mid}/sposta-in-provvisoria")
async def sposta_banca_in_provvisoria(
    mid: str,
    motivo: str = Body(..., embed=True),
    _: dict = Depends(require_admin),
):
    """Quando la riconciliazione bancaria non trova match, sposti la riga in provvisoria."""
    db = Database.get_db()
    m = await db.appcassa_banca.find_one({"_id": mid})
    if not m:
        raise HTTPException(status_code=404, detail="Movimento banca non trovato")
    m["motivo"] = motivo
    m["spostato_da_banca_il"] = datetime.now(timezone.utc)
    m["stato"] = "dubbio"
    await db.appcassa_provvisoria.insert_one(m)
    await db.appcassa_banca.delete_one({"_id": mid})
    return {"ok": True}
