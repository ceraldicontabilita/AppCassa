"""Parser XML FatturaPA e corrispettivi TD24.

NB: Il metodo di pagamento dell'XML viene IGNORATO.
La destinazione (cassa/banca/provvisoria) si decide dall'anagrafica fornitore
in `smista_pagamento.py`.
"""
import hashlib
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from lxml import etree


def calc_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _local(tag: str) -> str:
    """Estrae il nome locale del tag ignorando namespace."""
    return tag.split("}")[-1] if "}" in tag else tag


def _find_first(node, name: str):
    """Trova il primo elemento figlio (a qualsiasi livello) con il nome locale dato."""
    if node is None:
        return None
    for el in node.iter():
        if _local(el.tag) == name:
            return el
    return None


def _text(node, name: str) -> str | None:
    el = _find_first(node, name)
    return el.text.strip() if (el is not None and el.text) else None


def _decimal(node, name: str) -> Decimal | None:
    t = _text(node, name)
    if t is None:
        return None
    try:
        return Decimal(t.replace(",", "."))
    except Exception:
        return None


def _date(node, name: str) -> date | None:
    t = _text(node, name)
    if t is None:
        return None
    try:
        return datetime.strptime(t[:10], "%Y-%m-%d").date()
    except Exception:
        return None


class XmlParseError(Exception):
    pass


def parse_fattura(content: bytes) -> dict[str, Any]:
    """Estrae i campi essenziali da una FatturaPA (fattura ricevuta da fornitore).

    Restituisce un dict con: partita_iva_fornitore, codice_fiscale_fornitore,
    ragione_sociale, indirizzo, numero, data, importo_totale, scadenze.

    Tipo documento atteso: TD01, TD04, TD24 (l'autofattura tipo TD16/TD17/TD18/TD19
    si registra ma è marcata come tale).
    """
    try:
        root = etree.fromstring(content)
    except etree.XMLSyntaxError as e:
        raise XmlParseError(f"XML non valido: {e}")

    # CEDENTE PRESTATORE (il fornitore)
    cedente = _find_first(root, "CedentePrestatore")
    if cedente is None:
        raise XmlParseError("CedentePrestatore non trovato")

    dati_anag = _find_first(cedente, "DatiAnagrafici")
    id_fiscale = _find_first(dati_anag, "IdFiscaleIVA")
    piva = _text(id_fiscale, "IdCodice")
    paese = _text(id_fiscale, "IdPaese") or "IT"
    cf_fornitore = _text(dati_anag, "CodiceFiscale")

    anagrafica = _find_first(dati_anag, "Anagrafica")
    ragione_sociale = (
        _text(anagrafica, "Denominazione")
        or f"{_text(anagrafica, 'Nome') or ''} {_text(anagrafica, 'Cognome') or ''}".strip()
        or "—"
    )

    sede = _find_first(cedente, "Sede")
    indirizzo = {
        "indirizzo": _text(sede, "Indirizzo"),
        "cap": _text(sede, "CAP"),
        "comune": _text(sede, "Comune"),
        "provincia": _text(sede, "Provincia"),
        "nazione": _text(sede, "Nazione"),
    }

    # DATI GENERALI DOCUMENTO
    dati_gen = _find_first(root, "DatiGeneraliDocumento")
    tipo_doc = _text(dati_gen, "TipoDocumento") or "TD01"
    numero = _text(dati_gen, "Numero")
    data_doc = _date(dati_gen, "Data")
    importo_totale = _decimal(dati_gen, "ImportoTotaleDocumento")

    # DATI PAGAMENTO → solo per leggere SCADENZE, non il metodo
    scadenze = []
    dati_pag = _find_first(root, "DatiPagamento")
    if dati_pag is not None:
        for det in dati_pag.iter():
            if _local(det.tag) == "DettaglioPagamento":
                scad_date = _date(det, "DataScadenzaPagamento")
                importo = _decimal(det, "ImportoPagamento")
                if importo is not None:
                    scadenze.append({
                        "data_scadenza": scad_date.isoformat() if scad_date else None,
                        "importo": float(importo),
                    })

    # Se non ci sono scadenze esplicite e c'è un importo totale, scadenza = data fattura
    if not scadenze and importo_totale is not None:
        scadenze = [{
            "data_scadenza": data_doc.isoformat() if data_doc else None,
            "importo": float(importo_totale),
        }]

    # ALIQUOTE IVA → riepilogo per pivot contabile
    riepilogo = []
    for dr in root.iter():
        if _local(dr.tag) == "DatiRiepilogo":
            riepilogo.append({
                "aliquota_iva": _text(dr, "AliquotaIVA"),
                "imponibile": float(_decimal(dr, "ImponibileImporto") or 0),
                "imposta": float(_decimal(dr, "Imposta") or 0),
                "natura": _text(dr, "Natura"),
            })

    return {
        "partita_iva_fornitore": piva,
        "paese_fornitore": paese,
        "codice_fiscale_fornitore": cf_fornitore,
        "ragione_sociale": ragione_sociale,
        "indirizzo": indirizzo,
        "tipo_documento": tipo_doc,
        "numero": numero,
        "data": data_doc.isoformat() if data_doc else None,
        "importo_totale": float(importo_totale) if importo_totale is not None else 0.0,
        "scadenze": scadenze,
        "riepilogo_iva": riepilogo,
    }


def parse_corrispettivo(content: bytes) -> dict[str, Any]:
    """Parser corrispettivi giornalieri TD24.

    In Italia i corrispettivi telematici (registratore di cassa) producono
    XML simili alla FatturaPA con TipoDocumento=TD24. Il "cedente" coincide
    con il cessionario (sei tu). Estraiamo data, importo totale, riepilogo IVA.
    """
    try:
        root = etree.fromstring(content)
    except etree.XMLSyntaxError as e:
        raise XmlParseError(f"XML non valido: {e}")

    dati_gen = _find_first(root, "DatiGeneraliDocumento")
    if dati_gen is None:
        raise XmlParseError("DatiGeneraliDocumento non trovato")

    tipo_doc = _text(dati_gen, "TipoDocumento")
    numero = _text(dati_gen, "Numero")
    data_doc = _date(dati_gen, "Data")
    importo_totale = _decimal(dati_gen, "ImportoTotaleDocumento")

    # Per i corrispettivi a volte ImportoTotaleDocumento manca: sommiamo riepilogo
    riepilogo = []
    totale_calcolato = Decimal("0")
    for dr in root.iter():
        if _local(dr.tag) == "DatiRiepilogo":
            imp = _decimal(dr, "ImponibileImporto") or Decimal("0")
            iva = _decimal(dr, "Imposta") or Decimal("0")
            totale_calcolato += imp + iva
            riepilogo.append({
                "aliquota_iva": _text(dr, "AliquotaIVA"),
                "imponibile": float(imp),
                "imposta": float(iva),
                "natura": _text(dr, "Natura"),
            })

    if importo_totale is None and totale_calcolato > 0:
        importo_totale = totale_calcolato

    return {
        "tipo_documento": tipo_doc,
        "numero": numero,
        "data": data_doc.isoformat() if data_doc else None,
        "importo_totale": float(importo_totale) if importo_totale is not None else 0.0,
        "riepilogo_iva": riepilogo,
    }
