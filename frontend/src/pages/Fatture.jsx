import { useEffect, useState } from 'react'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }
function fdate(s) { if (!s) return ''; return new Date(s).toLocaleDateString('it-IT') }

export default function Fatture() {
  const [list, setList] = useState([])
  const [anno, setAnno] = useState(new Date().getFullYear())
  const [err, setErr] = useState('')

  useEffect(() => {
    api.fatture(anno).then(setList).catch(e => setErr(e.message))
  }, [anno])

  return (
    <div>
      <h1>📄 Fatture Ricevute</h1>
      <p className="page-sub">Tutte le fatture importate via XML</p>

      <div style={{ marginBottom: 18 }}>
        <select value={anno} onChange={e => setAnno(+e.target.value)} style={{ width: 'auto' }}>
          {[2024, 2025, 2026].map(y => <option key={y}>{y}</option>)}
        </select>
      </div>

      {err && <div className="error-msg">{err}</div>}

      <table className="data-table">
        <thead>
          <tr>
            <th>Data</th>
            <th>Numero</th>
            <th>Fornitore</th>
            <th>P.IVA</th>
            <th>Tipo</th>
            <th className="num">Importo</th>
          </tr>
        </thead>
        <tbody>
          {list.map(f => (
            <tr key={f.id}>
              <td>{fdate(f.data)}</td>
              <td><b>{f.numero}</b></td>
              <td>{f.ragione_sociale_fornitore}</td>
              <td style={{ fontFamily: 'monospace', fontSize: 12 }}>{f.partita_iva_fornitore}</td>
              <td><span style={{ fontSize: 11, color: 'var(--c-text-muted)' }}>{f.tipo_documento}</span></td>
              <td className="num">{eur(f.importo_totale)}</td>
            </tr>
          ))}
          {list.length === 0 && (
            <tr><td colSpan="6" style={{ textAlign: 'center', padding: 40, color: 'var(--c-text-muted)' }}>Nessuna fattura nell'anno selezionato</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
