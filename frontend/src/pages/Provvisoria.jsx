import { useEffect, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }
function fdate(s) { if (!s) return ''; return new Date(s).toLocaleDateString('it-IT') }

export default function Provvisoria() {
  const [list, setList] = useState([])
  const [err, setErr] = useState('')

  const ricarica = () => api.provvisoria().then(setList).catch(e => setErr(e.message))
  useEffect(ricarica, [])

  const sposta = async (id, dest) => {
    if (!confirm(`Spostare in ${dest}?`)) return
    try {
      await api.spostaProvvisoria(id, dest)
      ricarica()
    } catch (e) { alert(e.message) }
  }

  return (
    <div>
      <h1>⏳ Prima Nota Provvisoria</h1>
      <p className="page-sub">Movimenti in attesa di una decisione. Tipicamente: fornitore senza metodo di pagamento, o pagamento bancario senza match in estratto conto.</p>

      {err && <div className="error-msg">{err}</div>}

      <table className="data-table">
        <thead>
          <tr>
            <th>Data</th>
            <th>Descrizione</th>
            <th>Motivo</th>
            <th className="num">Importo</th>
            <th>Azione</th>
          </tr>
        </thead>
        <tbody>
          {list.map(m => (
            <tr key={m.id}>
              <td>{fdate(m.data)}</td>
              <td>{m.descrizione}</td>
              <td><span style={{ fontSize: 12, color: 'var(--c-warning-text)' }}>{m.motivo || '-'}</span></td>
              <td className={`num num-${m.tipo}`}>{m.tipo === 'uscita' ? '-' : '+'}{eur(m.importo)}</td>
              <td>
                <div style={{ display: 'flex', gap: 6 }}>
                  <button onClick={() => sposta(m.id, 'cassa')} style={{ padding: '6px 10px', fontSize: 11, background: 'var(--ceraldi-violet)', color: 'white' }}>→ Cassa</button>
                  <button onClick={() => sposta(m.id, 'banca')} style={{ padding: '6px 10px', fontSize: 11, background: 'var(--ceraldi-violet)', color: 'white' }}>→ Banca</button>
                </div>
              </td>
            </tr>
          ))}
          {list.length === 0 && (
            <tr><td colSpan="5" style={{ textAlign: 'center', padding: 40, color: 'var(--c-text-muted)' }}>✓ Nessun movimento in provvisoria</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
