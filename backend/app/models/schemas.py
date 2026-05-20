"""Schemi Pydantic AppCassa."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

MetodoPagamento = Literal["contanti", "bonifico", "assegno", "riba", "rid", "sepa", "paypal", "welfare", "altro"]
StatoPagamento = Literal["da_riconciliare", "riconciliato", "dubbio"]
StatoPartita = Literal["aperta", "pagata", "annullata"]


# === LOGIN ===
class LoginInput(BaseModel):
    email: str
    password: str


# === FORNITORI ===
class FornitoreCreate(BaseModel):
    partita_iva: str
    codice_fiscale: str | None = None
    ragione_sociale: str
    metodo_pagamento: MetodoPagamento | None = None
    codice_iban: str | None = None
    indirizzo: str | None = None
    cap: str | None = None
    comune: str | None = None
    provincia: str | None = None
    email: str | None = None
    pec: str | None = None
    note: str | None = None


class FornitoreUpdate(BaseModel):
    ragione_sociale: str | None = None
    metodo_pagamento: MetodoPagamento | None = None
    codice_iban: str | None = None
    indirizzo: str | None = None
    cap: str | None = None
    comune: str | None = None
    provincia: str | None = None
    email: str | None = None
    pec: str | None = None
    note: str | None = None


# === MOVIMENTI MANUALI (per modifiche/aggiunte a mano) ===
class MovimentoCassaCreate(BaseModel):
    data: date
    descrizione: str
    importo: float = Field(gt=0)
    tipo: Literal["entrata", "uscita"]
    categoria: str | None = None


class MovimentoBancaCreate(BaseModel):
    data: date
    descrizione: str
    importo: float = Field(gt=0)
    tipo: Literal["entrata", "uscita"]
    categoria: str | None = None


# === ESTRATTO CONTO ===
class RigaEstrattoConto(BaseModel):
    data: date
    descrizione: str
    importo: float  # positivo entrata, negativo uscita
    causale: str | None = None
