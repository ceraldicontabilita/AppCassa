"""Smistamento automatico in prima nota.

REGOLA UNICA:
    Il metodo di pagamento è SEMPRE quello dell'anagrafica fornitore.
    L'XML della fattura non viene mai consultato per questa decisione.

Se il fornitore non esiste in anagrafica, o non ha metodo impostato,
la fattura va in PROVVISORIA (Enzo decide a mano).
"""
from typing import Literal

MetodoPagamento = Literal["contanti", "bonifico", "assegno", "riba", "rid", "sepa", "paypal", "welfare", "altro"]
Destinazione = Literal["cassa", "banca", "provvisoria"]


def smista(metodo_fornitore: str | None) -> Destinazione:
    """Data il metodo del fornitore, restituisce la destinazione in prima nota."""
    if not metodo_fornitore:
        return "provvisoria"

    m = metodo_fornitore.lower().strip()

    if m in ("contanti", "cassa"):
        return "cassa"

    if m in ("bonifico", "assegno", "riba", "rid", "sepa", "paypal", "welfare"):
        return "banca"

    # Metodo sconosciuto → provvisoria, decide Enzo
    return "provvisoria"
