"""Auth router single-admin."""
from fastapi import APIRouter, Body, HTTPException

from app.config import get_settings
from app.models.schemas import LoginInput
from app.services.auth import create_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
async def login(payload: LoginInput = Body(...)):
    s = get_settings()
    if not s.ADMIN_EMAIL or not s.ADMIN_PASSWORD_HASH:
        raise HTTPException(status_code=500, detail="Admin non configurato")
    if payload.email.lower() != s.ADMIN_EMAIL.lower():
        raise HTTPException(status_code=401, detail="Credenziali errate")
    if not verify_password(payload.password, s.ADMIN_PASSWORD_HASH):
        raise HTTPException(status_code=401, detail="Credenziali errate")
    token = create_token(s.ADMIN_EMAIL)
    return {"access_token": token, "token_type": "bearer"}
