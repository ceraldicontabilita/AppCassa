import { useRef, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }

export default function ImportCorrispettivi() {
  const fileInput = useRef(null)
  const [result, setResult] = useState(null)
  const [err, setErr] = useState('')
  const [loading, setLoading] = useState(false)

  const handleFiles = async (files) => {
    if (!files || files.length === 0) return
    setErr(''); setResult(null); setLoading(true)
    try {
      const r = await api.importCorrispettivi(files)
      setResult(r)
    } catch (e) {
      setErr(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1>Importa Corrispettivi</h1>
      <p className="page-sub">Carica gli XML dei corrispettivi giornalieri (TD24) dal registratore di cassa. Ogni file genera un movimento di entrata in prima nota cassa.</p>

      {err && <div className="error-msg">{err}</div>}

      <div className="upload-zone" onClick={() => fileInput.current?.click()}>
        <div className="icon">🧾</div>
        <div className="title">Clicca per selezionare gli XML dei corrispettivi</div>
        <div className="sub">Formato TD24 · puoi caricarne più di uno · max 10MB ciascuno</div>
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
            {result.ok} ok · {result.duplicati} duplicati · {result.errori} errori (su {result.totale} file)
          </div>
          {result.dettagli.map((d, i) => (
            <div key={i} className="row">
              <div style={{ flex: 1, paddingRight: 12 }}>
                <div style={{ fontWeight: 600 }}>{d.file}</div>
                {d.esito === 'ok' && (
                  <div style={{ fontSize: 12, color: 'var(--c-text-muted)', marginTop: 2 }}>
                    {d.data} · {eur(d.importo)} registrato in prima nota cassa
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
