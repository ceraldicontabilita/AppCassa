import { useRef, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }
function fdate(s) { if (!s) return ''; return new Date(s).toLocaleDateString('it-IT') }

export default function Riconciliazione() {
  const fileInput = useRef(null)
  const [importResult, setImportResult] = useState(null)
  const [reconResult, setReconResult] = useState(null)
  const [nonMatchati, setNonMatchati] = useState([])
  const [err, setErr] = useState('')
  const [loading, setLoading] = useState(false)
  const [tolleranza, setTolleranza] = useState(5)

  const importa = async (file) => {
    if (!file) return
    setErr(''); setLoading(true); setImportResult(null)
    try {
      const r = await api.importEstratto(file)
      setImportResult(r)
    } catch (e) { setErr(e.message) } finally { setLoading(false) }
  }

  const esegui = async () => {
    setErr(''); setLoading(true); setReconResult(null)
    try {
      const r = await api.eseguiRiconciliazione(tolleranza)
      setReconResult(r)
      const nm = await api.estrattoConto(true)
      setNonMatchati(nm)
    } catch (e) { setErr(e.message) } finally { setLoading(false) }
  }

  return (
    <div>
      <h1>🔗 Riconciliazione Bancaria</h1>
      <p className="page-sub">
        Importa l'estratto conto della banca (CSV) e fai partire il match con i movimenti banca "da riconciliare".
        <strong> Tolleranza zero sull'importo</strong> — match solo se identico al centesimo.
      </p>

      {err && <div className="error-msg">{err}</div>}

      <h2 style={{ fontSize: 16, fontWeight: 700, marginTop: 18, marginBottom: 10 }}>Step 1 · Importa estratto conto CSV</h2>
      <div className="card" style={{ marginBottom: 18 }}>
        <p style={{ fontSize: 13, color: 'var(--c-text-muted)', marginBottom: 12 }}>
          CSV con separatore <code>;</code> e header riga 1: <code>data;descrizione;importo;causale</code>. Importo positivo = entrata, negativo = uscita.
        </p>
        <input
          ref={fileInput}
          type="file"
          accept=".csv"
          onChange={e => importa(e.target.files[0])}
        />
        {importResult && (
          <div style={{ marginTop: 12, fontSize: 13 }}>
            ✓ Importate <b>{importResult.inseriti}</b> righe
            {importResult.errori.length > 0 && (
              <span style={{ color: 'var(--c-danger)', marginLeft: 8 }}>
                · {importResult.errori.length} errori
              </span>
            )}
          </div>
        )}
      </div>

      <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 10 }}>Step 2 · Esegui riconciliazione</h2>
      <div className="card" style={{ marginBottom: 18 }}>
        <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end' }}>
          <div style={{ flex: 1 }}>
            <label className="label-form">Tolleranza giorni sulla data (importo sempre esatto al centesimo)</label>
            <input type="number" min="0" max="30" value={tolleranza} onChange={e => setTolleranza(+e.target.value)} style={{ maxWidth: 100 }} />
          </div>
          <button onClick={esegui} className="btn-primary" disabled={loading}>
            {loading ? 'In corso...' : '🔗 Esegui riconciliazione'}
          </button>
        </div>
      </div>

      {reconResult && (
        <div className="success-msg">
          <div style={{ fontWeight: 700, marginBottom: 6 }}>Riconciliazione completata</div>
          <div>✓ <b>{reconResult.matchati}</b> match trovati (banca → riconciliato, partite chiuse)</div>
          <div>⚠ <b>{reconResult.estratto_non_matchato}</b> righe estratto senza corrispondenza</div>
          <div>📌 <b>{reconResult.banca_residua}</b> movimenti banca ancora "da riconciliare"</div>
        </div>
      )}

      {nonMatchati.length > 0 && (
        <>
          <h2 style={{ fontSize: 16, fontWeight: 700, marginTop: 18, marginBottom: 10 }}>
            Righe estratto conto NON matchate ({nonMatchati.length})
          </h2>
          <p style={{ fontSize: 13, color: 'var(--c-text-muted)', marginBottom: 12 }}>
            Queste righe sono nel tuo estratto conto bancario ma non corrispondono a nessun movimento banca registrato.
            Verifica se hai dimenticato di registrare una fattura/pagamento.
          </p>
          <table className="data-table">
            <thead>
              <tr>
                <th>Data</th>
                <th>Descrizione</th>
                <th>Causale</th>
                <th className="num">Importo</th>
              </tr>
            </thead>
            <tbody>
              {nonMatchati.map(e => (
                <tr key={e.id}>
                  <td>{fdate(e.data)}</td>
                  <td>{e.descrizione}</td>
                  <td style={{ fontSize: 11, color: 'var(--c-text-muted)' }}>{e.causale || '-'}</td>
                  <td className={`num ${e.importo >= 0 ? 'num-entrata' : 'num-uscita'}`}>{eur(e.importo)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  )
}
