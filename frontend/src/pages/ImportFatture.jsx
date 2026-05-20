import { useRef, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }

export default function ImportFatture() {
  const fileInput = useRef(null)
  const [result, setResult] = useState(null)
  const [err, setErr] = useState('')
  const [loading, setLoading] = useState(false)

  const handleFiles = async (files) => {
    if (!files || files.length === 0) return
    setErr(''); setResult(null); setLoading(true)
    try {
      const r = await api.importFatture(files)
      setResult(r)
    } catch (e) {
      setErr(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1>Importa Fatture XML</h1>
      <p className="page-sub">Carica una o più fatture FatturaPA (XML). Il sistema le smista automaticamente in cassa, banca o provvisoria secondo il metodo di pagamento del fornitore.</p>

      {err && <div className="error-msg">{err}</div>}

      <div className="upload-zone" onClick={() => fileInput.current?.click()}>
        <div className="icon">📥</div>
        <div className="title">Clicca per selezionare i file XML</div>
        <div className="sub">Puoi caricarne più di uno alla volta · max 10MB ciascuno</div>
        <input
          ref={fileInput}
          type="file"
          accept=".xml"
          multiple
          onChange={e => handleFiles(e.target.files)}
        />
      </div>

      {loading && <div className="warning-msg" style={{ marginTop: 14 }}>⏳ Importazione in corso...</div>}

      {result && (
        <div className="import-result">
          <div style={{ marginBottom: 12, fontWeight: 700 }}>
            Risultato: {result.ok} ok · {result.duplicati} duplicati · {result.errori} errori (su {result.totale} file)
          </div>
          {result.dettagli.map((d, i) => (
            <div key={i} className="row">
              <div style={{ flex: 1, paddingRight: 12 }}>
                <div style={{ fontWeight: 600 }}>{d.file}</div>
                {d.esito === 'ok' && (
                  <div style={{ fontSize: 12, color: 'var(--c-text-muted)', marginTop: 2 }}>
                    {d.fornitore_ragione_sociale} · Fatt. {d.numero} · {eur(d.importo)} → <b>{d.destinazione}</b>
                    {!d.metodo_pagamento && <span style={{ color: 'var(--c-warning)' }}> (no metodo)</span>}
                  </div>
                )}
                {d.esito !== 'ok' && (
                  <div style={{ fontSize: 12, color: 'var(--c-text-muted)', marginTop: 2 }}>{d.messaggio}</div>
                )}
              </div>
              <div className={`esito-${d.esito}`}>{d.esito.toUpperCase()}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
