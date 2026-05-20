import { useEffect, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }
function fdate(s) { if (!s) return ''; return new Date(s).toLocaleDateString('it-IT') }

export default function Banca() {
  const [data, setData] = useState(null)
  const [anno, setAnno] = useState(new Date().getFullYear())
  const [stato, setStato] = useState('')
  const [err, setErr] = useState('')
  const [spostando, setSpostando] = useState(null)

  const ricarica = () => {
    api.banca(anno, stato || null).then(setData).catch(e => setErr(e.message))
  }
  useEffect(ricarica, [anno, stato])

  const sposta = async () => {
    const motivo = prompt('Perché sposti questo movimento in provvisoria?')
    if (!motivo) return
    try {
      await api.spostaBancaInProvvisoria(spostando, motivo)
      setSpostando(null)
      ricarica()
    } catch (e) { alert(e.message) }
  }

  if (err) return <div className="error-msg">{err}</div>
  if (!data) return <div>Caricamento...</div>

  return (
    <div>
      <h1>🏦 Prima Nota Banca</h1>
      <p className="page-sub">Movimenti bancari. Le righe "da riconciliare" attendono la conferma dall'estratto conto.</p>

      <div style={{ display: 'flex', gap: 10, marginBottom: 18 }}>
        <select value={anno} onChange={e => setAnno(+e.target.value)} style={{ width: 'auto' }}>
          {[2024, 2025, 2026].map(y => <option key={y}>{y}</option>)}
        </select>
        <select value={stato} onChange={e => setStato(e.target.value)} style={{ width: 'auto' }}>
          <option value="">Tutti gli stati</option>
          <option value="da_riconciliare">Da riconciliare</option>
          <option value="riconciliato">Riconciliati</option>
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
            <th>Stato</th>
            <th>Origine</th>
            <th className="num">Importo</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {data.movimenti.map(m => (
            <tr key={m.id}>
              <td>{fdate(m.data)}</td>
              <td>{m.descrizione}</td>
              <td><span className={`stato stato-${m.stato}`}>{m.stato.replace('_', ' ')}</span></td>
              <td><span style={{ fontSize: 11, color: 'var(--c-text-subtle)' }}>{m.origine || '-'}</span></td>
              <td className={`num num-${m.tipo}`}>{m.tipo === 'uscita' ? '-' : '+'}{eur(m.importo)}</td>
              <td>
                {m.stato === 'da_riconciliare' && (
                  <button
                    onClick={() => { setSpostando(m.id); setTimeout(sposta, 50) }}
                    style={{ padding: '4px 10px', fontSize: 11, background: 'var(--c-warning)', color: 'white' }}
                  >
                    → Provvisoria
                  </button>
                )}
              </td>
            </tr>
          ))}
          {data.movimenti.length === 0 && (
            <tr><td colSpan="6" style={{ textAlign: 'center', padding: 40, color: 'var(--c-text-muted)' }}>Nessun movimento</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
