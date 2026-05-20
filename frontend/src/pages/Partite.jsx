import { useEffect, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }
function fdate(s) { if (!s) return '-'; return new Date(s).toLocaleDateString('it-IT') }
function isScaduta(d) { return d && d < new Date().toISOString().slice(0, 10) }

export default function Partite() {
  const [data, setData] = useState(null)
  const [stato, setStato] = useState('aperta')
  const [err, setErr] = useState('')

  useEffect(() => {
    api.partite(stato).then(setData).catch(e => setErr(e.message))
  }, [stato])

  if (err) return <div className="error-msg">{err}</div>
  if (!data) return <div>Caricamento...</div>

  return (
    <div>
      <h1>📌 Partite Aperte</h1>
      <p className="page-sub">Fatture da pagare. Si chiudono automaticamente quando il pagamento bancario viene riconciliato con l'estratto conto.</p>

      <div className="tabs">
        <button className={stato === 'aperta' ? 'active' : ''} onClick={() => setStato('aperta')}>Aperte</button>
        <button className={stato === 'pagata' ? 'active' : ''} onClick={() => setStato('pagata')}>Pagate</button>
        <button className={stato === 'annullata' ? 'active' : ''} onClick={() => setStato('annullata')}>Annullate</button>
      </div>

      <div className="stat-row">
        <div className="stat-card">
          <div className="label">Totale</div>
          <div className="value">{eur(data.totale)}</div>
          <div className="sub">{data.conteggio} partite</div>
        </div>
      </div>

      <table className="data-table">
        <thead>
          <tr>
            <th>Scadenza</th>
            <th>Emissione</th>
            <th>Fornitore</th>
            <th>Stato</th>
            <th className="num">Importo</th>
          </tr>
        </thead>
        <tbody>
          {data.partite.map(p => (
            <tr key={p.id} style={isScaduta(p.data_scadenza) && p.stato === 'aperta' ? { background: 'var(--c-danger-bg)' } : {}}>
              <td>
                {fdate(p.data_scadenza)}
                {isScaduta(p.data_scadenza) && p.stato === 'aperta' && (
                  <div style={{ fontSize: 10, color: 'var(--c-danger)', fontWeight: 700 }}>SCADUTA</div>
                )}
              </td>
              <td>{fdate(p.data_emissione)}</td>
              <td>{p.ragione_sociale_fornitore}</td>
              <td><span className={`stato stato-${p.stato}`}>{p.stato}</span></td>
              <td className="num">{eur(p.importo)}</td>
            </tr>
          ))}
          {data.partite.length === 0 && (
            <tr><td colSpan="5" style={{ textAlign: 'center', padding: 40, color: 'var(--c-text-muted)' }}>Nessuna partita {stato}</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
