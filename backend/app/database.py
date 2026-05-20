"""MongoDB connection per AppCassa.

Tutte le collezioni hanno prefix `appcassa_` per coabitare con gestionale2 sullo stesso DB.
"""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import get_settings


class Database:
    _client: AsyncIOMotorClient | None = None
    _db: AsyncIOMotorDatabase | None = None

    @classmethod
    def connect(cls) -> None:
        s = get_settings()
        if not s.MONGO_URL:
            raise RuntimeError("MONGO_URL non configurato")
        cls._client = AsyncIOMotorClient(s.MONGO_URL)
        cls._db = cls._client[s.DB_NAME]

    @classmethod
    def close(cls) -> None:
        if cls._client:
            cls._client.close()
            cls._client = None
            cls._db = None

    @classmethod
    def get_db(cls) -> AsyncIOMotorDatabase:
        if cls._db is None:
            cls.connect()
        return cls._db  # type: ignore


async def ensure_indexes() -> None:
    db = Database.get_db()

    # FORNITORI (anagrafica AppCassa, completa)
    await db.appcassa_fornitori.create_index("partita_iva", unique=True)
    await db.appcassa_fornitori.create_index("ragione_sociale")
    await db.appcassa_fornitori.create_index("codice_fiscale")

    # FATTURE RICEVUTE
    await db.appcassa_fatture.create_index("hash_xml", unique=True)
    await db.appcassa_fatture.create_index("partita_iva_fornitore")
    await db.appcassa_fatture.create_index([("data", -1)])
    await db.appcassa_fatture.create_index([("numero", 1), ("partita_iva_fornitore", 1)], unique=True)

    # CORRISPETTIVI
    await db.appcassa_corrispettivi.create_index("hash_xml", unique=True)
    await db.appcassa_corrispettivi.create_index([("data", -1)])

    # PARTITE APERTE
    await db.appcassa_partite_aperte.create_index("fattura_id", unique=True)
    await db.appcassa_partite_aperte.create_index([("partita_iva_fornitore", 1), ("stato", 1)])
    await db.appcassa_partite_aperte.create_index("data_scadenza")

    # PRIMA NOTA CASSA
    await db.appcassa_cassa.create_index([("data", -1)])
    await db.appcassa_cassa.create_index("fattura_id")

    # PRIMA NOTA BANCA
    await db.appcassa_banca.create_index([("data", -1)])
    await db.appcassa_banca.create_index("stato")
    await db.appcassa_banca.create_index("fattura_id")
    await db.appcassa_banca.create_index([("importo", 1), ("stato", 1)])

    # PRIMA NOTA PROVVISORIA
    await db.appcassa_provvisoria.create_index([("data", -1)])

    # ESTRATTO CONTO (per riconciliazione)
    await db.appcassa_estratto_conto.create_index([("data", -1)])
    await db.appcassa_estratto_conto.create_index([("importo", 1), ("matchato", 1)])
