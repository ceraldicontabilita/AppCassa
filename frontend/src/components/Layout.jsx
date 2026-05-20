import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { setToken } from '../services/api.js'

export default function Layout() {
  const nav = useNavigate()
  const logout = () => { setToken(null); nav('/login') }

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">Ceraldi</div>
        <div className="brand-sub">Cassa & Prima Nota</div>

        <nav>
          <NavLink to="/" end><span className="icon">📊</span> Dashboard</NavLink>

          <div className="section-label">Importazione</div>
          <NavLink to="/import/fatture"><span className="icon">📥</span> Fatture XML</NavLink>
          <NavLink to="/import/corrispettivi"><span className="icon">🧾</span> Corrispettivi</NavLink>

          <div className="section-label">Prima Nota</div>
          <NavLink to="/cassa"><span className="icon">💵</span> Cassa</NavLink>
          <NavLink to="/banca"><span className="icon">🏦</span> Banca</NavLink>
          <NavLink to="/provvisoria"><span className="icon">⏳</span> Provvisoria</NavLink>

          <div className="section-label">Contabilità</div>
          <NavLink to="/fatture"><span className="icon">📄</span> Fatture</NavLink>
          <NavLink to="/partite"><span className="icon">📌</span> Partite Aperte</NavLink>
          <NavLink to="/riconciliazione"><span className="icon">🔗</span> Riconciliazione</NavLink>

          <div className="section-label">Anagrafica</div>
          <NavLink to="/fornitori"><span className="icon">👥</span> Fornitori</NavLink>
        </nav>

        <button onClick={logout} className="logout">⎋ Esci</button>
      </aside>

      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
