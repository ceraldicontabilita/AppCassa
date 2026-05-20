import { useEffect, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }
function fdate(s) { if (!s) return ''; return new Date(s).toLocaleDateString('it-IT') }

export default function Cassa() {
  const [data, setData] = useState(null)
  const [anno, setAnno] = useState(new Date().getFullYear())
  const [mese, setMese] = useState('')
  const [err, setErr] = useState('')

  const ricarica = () => {
    api.cassa(anno, mese || null).then(setData).catch(e => setErr(e.message))
  }
  useEffect(ricarica, [anno, mese])

  if (err) return <div className="error-msg">{err}</div>
  if (!data) return <div>Caricamento...</div>

  return (
    <div>
      <h1>💵 Prima Nota Cassa</h1>
      <p className="page-sub">Movimenti di cassa: corrispettivi in entrata + pagamenti fornitori "contanti"</p>

      <div style={{ display: 'flex', gap: 10, marginBottom: 18 }}>
        <select value={anno} onChange={e => setAnno(+e.target.value)} style={{ width: 'auto' }}>
          {[2024, 2025, 2026].map(y => <option key={y}>{y}</option>)}
        </select>
        <select value={mese} onChange={e => setMese(e.target.value)} style={{ width: 'auto' }}>
          <option value="">Tutto l'anno</option>
          {['Gen','Feb','Mar','Apr','Mag','Giu','Lug','Ago','Set','Ott','Nov','Dic'].map((n, i) => (
            <option key={i+1} value={i+1}>{n}</option>
          ))}
        </select>
      </div>

      <div className="stat-row">
        <div className="stat-card"><div className="label">Entrate</div><div className="value entrate">{eur(data.totale_entrate)}</div></div>
        <div className="stat-card"><div className="label">Uscite</div><div className="value uscite">{eur(data.totale_uscite)}</div></div>
        <div className="stat-card"><div className="label">Saldo</div><div className="value" style={{ color: data.saldo >= 0 ? 'var(--c-success)' : 'var(--c-danger)' }}>{eur(data.saldo)}</div></div>
      </div>

      <table className="data-table">
        <thead>
          <tr>
            <th>Data</th>
            <th>Descrizione</th>
            <th>Categoria</th>
            <th>Origine</th>
            <th className="num">Importo</th>
          </tr>
        </thead>
        <tbody>
          {data.movimenti.map(m => (
            <tr key={m.id}>
              <td>{fdate(m.data)}</td>
              <td>{m.descrizione}</td>
              <td><span style={{ fontSize: 11, color: 'var(--c-text-muted)' }}>{m.categoria || '-'}</span></td>
              <td><span style={{ fontSize: 11, color: 'var(--c-text-subtle)' }}>{m.origine || '-'}</span></td>
              <td className={`num num-${m.tipo}`}>{m.tipo === 'uscita' ? '-' : '+'}{eur(m.importo)}</td>
            </tr>
          ))}
          {data.movimenti.length === 0 && (
            <tr><td colSpan="5" style={{ textAlign: 'center', padding: 40, color: 'var(--c-text-muted)' }}>Nessun movimento nel periodo</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
