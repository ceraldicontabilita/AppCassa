"""AppCassa FastAPI entry point."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Database, ensure_indexes
from app.routers import auth, corrispettivi, fatture, fornitori, partite, prima_nota, riconciliazione

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Database.connect()
    await ensure_indexes()
    logger.info("AppCassa backend avviato")
    yield
    Database.close()


app = FastAPI(title="AppCassa - Ceraldi Group", version="0.1.0", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(fornitori.router)
app.include_router(fatture.router)
app.include_router(corrispettivi.router)
app.include_router(prima_nota.router)
app.include_router(partite.router)
app.include_router(riconciliazione.router)


@app.get("/")
async def root():
    return {"app": "AppCassa", "status": "ok", "version": "0.1.0"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}
