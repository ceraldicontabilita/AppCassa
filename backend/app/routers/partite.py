"""Router partite aperte (fatture da pagare)."""
from fastapi import APIRouter, Depends

from app.database import Database
from app.services.auth import require_admin

router = APIRouter(prefix="/api/partite-aperte", tags=["partite"])


@router.get("")
async def lista_partite(
    stato: str = "aperta",
    fornitore_id: str | None = None,
    _: dict = Depends(require_admin),
):
    db = Database.get_db()
    query: dict = {"stato": stato}
    if fornitore_id:
        query["fornitore_id"] = fornitore_id

    cursor = db.appcassa_partite_aperte.find(query).sort("data_scadenza", 1)
    out = []
    totale = 0.0
    async for p in cursor:
        item = {"id": p["_id"], **{k: v for k, v in p.items() if k != "_id"}}
        out.append(item)
        if stato == "aperta":
            totale += float(p.get("importo", 0))
    return {"partite": out, "totale": totale, "conteggio": len(out)}


@router.get("/scadute")
async def partite_scadute(_: dict = Depends(require_admin)):
    """Partite aperte con data_scadenza < oggi."""
    from datetime import date
    db = Database.get_db()
    oggi = date.today().isoformat()
    cursor = db.appcassa_partite_aperte.find({
        "stato": "aperta",
        "data_scadenza": {"$lt": oggi},
    }).sort("data_scadenza", 1)
    out = []
    totale = 0.0
    async for p in cursor:
        out.append({"id": p["_id"], **{k: v for k, v in p.items() if k != "_id"}})
        totale += float(p.get("importo", 0))
    return {"partite": out, "totale": totale, "conteggio": len(out)}
