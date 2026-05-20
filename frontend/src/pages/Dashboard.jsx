import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api.js'

function eur(n) { return new Intl.NumberFormat('it-IT', { style: 'currency', currency: 'EUR' }).format(n || 0) }

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [err, setErr] = useState('')
  const anno = new Date().getFullYear()

  useEffect(() => {
    Promise.all([
      api.cassa(anno),
      api.banca(anno),
      api.provvisoria(),
      api.partiteScadute(),
      api.fornitoriSenzaMetodo(),
    ]).then(([cassa, banca, prov, scadute, senzaM]) => {
      setStats({
        cassa_saldo: cassa.saldo,
        cassa_movimenti: cassa.movimenti.length,
        banca_saldo: banca.saldo,
        banca_da_riconciliare: banca.movimenti.filter(m => m.stato === 'da_riconciliare').length,
        provvisoria_count: prov.length,
        partite_scadute: scadute.conteggio,
        partite_scadute_importo: scadute.totale,
        fornitori_senza_metodo: senzaM.length,
      })
    }).catch(e => setErr(e.message))
  }, [anno])

  if (err) return <div className="error-msg">{err}</div>
  if (!stats) return <div className="c-empty"><div className="msg">Caricamento...</div></div>

  return (
    <div>
      <h1>Dashboard {anno}</h1>
      <p className="page-sub">Riepilogo della cassa, banca e situazione contabile</p>

      <div className="stat-row">
        <Link to="/cassa" style={{ textDecoration: 'none' }}>
          <div className="stat-card">
            <div className="label">Saldo Cassa</div>
            <div className="value" style={{ color: stats.cassa_saldo >= 0 ? 'var(--c-success)' : 'var(--c-danger)' }}>
              {eur(stats.cassa_saldo)}
            </div>
            <div className="sub">{stats.cassa_movimenti} movimenti</div>
          </div>
        </Link>
        <Link to="/banca" style={{ textDecoration: 'none' }}>
          <div className="stat-card">
            <div className="label">Saldo Banca</div>
            <div className="value" style={{ color: stats.banca_saldo >= 0 ? 'var(--c-success)' : 'var(--c-danger)' }}>
              {eur(stats.banca_saldo)}
            </div>
            <div className="sub">{stats.banca_da_riconciliare} da riconciliare</div>
          </div>
        </Link>
      </div>

      <h2 style={{ fontSize: 18, fontWeight: 700, marginTop: 28, marginBottom: 12 }}>Da gestire</h2>
      <div className="stat-row">
        {stats.provvisoria_count > 0 && (
          <Link to="/provvisoria" style={{ textDecoration: 'none' }}>
            <div className="stat-card" style={{ borderLeft: '4px solid var(--c-warning)' }}>
              <div className="label">⏳ Prima nota provvisoria</div>
              <div className="value" style={{ color: 'var(--c-warning)' }}>{stats.provvisoria_count}</div>
              <div className="sub">Da spostare in cassa o banca</div>
            </div>
          </Link>
        )}
        {stats.partite_scadute > 0 && (
          <Link to="/partite" style={{ textDecoration: 'none' }}>
            <div className="stat-card" style={{ borderLeft: '4px solid var(--c-danger)' }}>
              <div className="label">📌 Partite scadute</div>
              <div className="value" style={{ color: 'var(--c-danger)' }}>{stats.partite_scadute}</div>
              <div className="sub">{eur(stats.partite_scadute_importo)}</div>
            </div>
          </Link>
        )}
        {stats.fornitori_senza_metodo > 0 && (
          <Link to="/fornitori" style={{ textDecoration: 'none' }}>
            <div className="stat-card" style={{ borderLeft: '4px solid var(--c-info)' }}>
              <div className="label">👥 Fornitori senza metodo</div>
              <div className="value" style={{ color: 'var(--c-info)' }}>{stats.fornitori_senza_metodo}</div>
              <div className="sub">Imposta il metodo di pagamento</div>
            </div>
          </Link>
        )}
        {stats.provvisoria_count === 0 && stats.partite_scadute === 0 && stats.fornitori_senza_metodo === 0 && (
          <div className="stat-card" style={{ background: 'var(--c-success-bg)' }}>
            <div className="value" style={{ color: 'var(--c-success)', fontSize: 18 }}>✓ Tutto in ordine</div>
            <div className="sub">Nessuna azione necessaria</div>
          </div>
        )}
      </div>

      <h2 style={{ fontSize: 18, fontWeight: 700, marginTop: 28, marginBottom: 12 }}>Azioni rapide</h2>
      <div className="stat-row">
        <Link to="/import/fatture"><button className="btn-primary" style={{ width: '100%' }}>📥 Importa fatture XML</button></Link>
        <Link to="/import/corrispettivi"><button className="btn-primary" style={{ width: '100%' }}>🧾 Importa corrispettivi</button></Link>
        <Link to="/riconciliazione"><button className="btn-secondary" style={{ width: '100%' }}>🔗 Riconciliazione banca</button></Link>
      </div>
    </div>
  )
}
