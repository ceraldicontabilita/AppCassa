import { useEffect, useState } from 'react'
import { api } from '../services/api.js'

const METODI = ['contanti', 'bonifico', 'assegno', 'riba', 'rid', 'sepa', 'paypal', 'welfare', 'altro']

export default function Fornitori() {
  const [list, setList] = useState([])
  const [search, setSearch] = useState('')
  const [filtroNoMetodo, setFiltroNoMetodo] = useState(false)
  const [editing, setEditing] = useState(null)
  const [creating, setCreating] = useState(false)
  const [err, setErr] = useState('')

  const ricarica = () => {
    const promise = filtroNoMetodo ? api.fornitoriSenzaMetodo() : api.fornitori(search)
    promise.then(setList).catch(e => setErr(e.message))
  }
  useEffect(ricarica, [search, filtroNoMetodo])

  const salva = async (e) => {
    e.preventDefault()
    setErr('')
    const fd = new FormData(e.target)
    const data = Object.fromEntries(fd.entries())
    // Pulisci campi vuoti
    Object.keys(data).forEach(k => { if (data[k] === '') data[k] = null })
    try {
      if (editing) await api.aggiornaFornitore(editing.id, data)
      else await api.creaFornitore(data)
      setEditing(null)
      setCreating(false)
      ricarica()
    } catch (e) { setErr(e.message) }
  }

  const elimina = async (id) => {
    if (!confirm('Eliminare questo fornitore?')) return
    try {
      await api.eliminaFornitore(id)
      ricarica()
    } catch (e) { alert(e.message) }
  }

  const editObj = editing || (creating ? {} : null)

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
        <div>
          <h1>👥 Fornitori</h1>
          <p className="page-sub">Anagrafica con metodo di pagamento associato</p>
        </div>
        <button onClick={() => setCreating(true)} className="btn-primary">+ Nuovo fornitore</button>
      </div>

      {err && <div className="error-msg">{err}</div>}

      <div style={{ display: 'flex', gap: 10, marginBottom: 18 }}>
        <input
          placeholder="Cerca per ragione sociale, P.IVA, CF..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          style={{ maxWidth: 360 }}
        />
        <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, fontWeight: 600 }}>
          <input type="checkbox" checked={filtroNoMetodo} onChange={e => setFiltroNoMetodo(e.target.checked)} style={{ width: 16 }} />
          Solo senza metodo
        </label>
      </div>

      <table className="data-table">
        <thead>
          <tr>
            <th>Ragione sociale</th>
            <th>P.IVA</th>
            <th>Metodo pagamento</th>
            <th>IBAN</th>
            <th>Azioni</th>
          </tr>
        </thead>
        <tbody>
          {list.map(f => (
            <tr key={f.id}>
              <td><b>{f.ragione_sociale}</b></td>
              <td style={{ fontFamily: 'monospace', fontSize: 12 }}>{f.partita_iva}</td>
              <td>
                {f.metodo_pagamento ? (
                  <span style={{ fontWeight: 600, color: 'var(--ceraldi-violet)' }}>{f.metodo_pagamento}</span>
                ) : (
                  <span style={{ color: 'var(--c-warning)', fontWeight: 600 }}>⚠ non impostato</span>
                )}
              </td>
              <td style={{ fontFamily: 'monospace', fontSize: 11 }}>{f.codice_iban || '-'}</td>
              <td>
                <div style={{ display: 'flex', gap: 6 }}>
                  <button onClick={() => setEditing(f)} className="btn-secondary" style={{ padding: '5px 10px', fontSize: 11 }}>Modifica</button>
                  <button onClick={() => elimina(f.id)} className="btn-danger" style={{ padding: '5px 10px', fontSize: 11 }}>Elimina</button>
                </div>
              </td>
            </tr>
          ))}
          {list.length === 0 && (
            <tr><td colSpan="5" style={{ textAlign: 'center', padding: 40, color: 'var(--c-text-muted)' }}>Nessun fornitore</td></tr>
          )}
        </tbody>
      </table>

      {editObj !== null && (
        <div className="c-modal-overlay" onClick={(e) => { if (e.target === e.currentTarget) { setEditing(null); setCreating(false) } }}>
          <div className="c-modal c-modal-lg">
            <h3>{editing ? 'Modifica fornitore' : 'Nuovo fornitore'}</h3>
            {err && <div className="error-msg">{err}</div>}
            <form onSubmit={salva}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <div>
                  <label className="label-form">Ragione sociale *</label>
                  <input name="ragione_sociale" defaultValue={editObj.ragione_sociale || ''} required />
                </div>
                <div>
                  <label className="label-form">P.IVA *</label>
                  <input name="partita_iva" defaultValue={editObj.partita_iva || ''} required disabled={!!editing} />
                </div>
                <div>
                  <label className="label-form">Codice fiscale</label>
                  <input name="codice_fiscale" defaultValue={editObj.codice_fiscale || ''} />
                </div>
                <div>
                  <label className="label-form">Metodo pagamento</label>
                  <select name="metodo_pagamento" defaultValue={editObj.metodo_pagamento || ''}>
                    <option value="">— non impostato —</option>
                    {METODI.map(m => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>
                <div style={{ gridColumn: '1 / -1' }}>
                  <label className="label-form">IBAN</label>
                  <input name="codice_iban" defaultValue={editObj.codice_iban || ''} style={{ fontFamily: 'monospace' }} />
                </div>
                <div style={{ gridColumn: '1 / -1' }}>
                  <label className="label-form">Indirizzo</label>
                  <input name="indirizzo" defaultValue={editObj.indirizzo || ''} />
                </div>
                <div>
                  <label className="label-form">CAP</label>
                  <input name="cap" defaultValue={editObj.cap || ''} />
                </div>
                <div>
                  <label className="label-form">Comune</label>
                  <input name="comune" defaultValue={editObj.comune || ''} />
                </div>
                <div>
                  <label className="label-form">Email</label>
                  <input name="email" type="email" defaultValue={editObj.email || ''} />
                </div>
                <div>
                  <label className="label-form">PEC</label>
                  <input name="pec" type="email" defaultValue={editObj.pec || ''} />
                </div>
                <div style={{ gridColumn: '1 / -1' }}>
                  <label className="label-form">Note</label>
                  <textarea name="note" defaultValue={editObj.note || ''} rows={2} />
                </div>
              </div>
              <div style={{ display: 'flex', gap: 10, marginTop: 16 }}>
                <button type="button" onClick={() => { setEditing(null); setCreating(false) }} className="btn-secondary" style={{ flex: 1 }}>Annulla</button>
                <button type="submit" className="btn-primary" style={{ flex: 1 }}>Salva</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
