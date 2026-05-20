import { Routes, Route, Navigate } from 'react-router-dom'
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Fornitori from './pages/Fornitori.jsx'
import ImportFatture from './pages/ImportFatture.jsx'
import ImportCorrispettivi from './pages/ImportCorrispettivi.jsx'
import Fatture from './pages/Fatture.jsx'
import Cassa from './pages/Cassa.jsx'
import Banca from './pages/Banca.jsx'
import Provvisoria from './pages/Provvisoria.jsx'
import Partite from './pages/Partite.jsx'
import Riconciliazione from './pages/Riconciliazione.jsx'
import Layout from './components/Layout.jsx'
import { isLogged } from './services/api.js'

function PrivateRoute({ children }) {
  return isLogged() ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<PrivateRoute><Layout /></PrivateRoute>}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/fornitori" element={<Fornitori />} />
        <Route path="/fatture" element={<Fatture />} />
        <Route path="/import/fatture" element={<ImportFatture />} />
        <Route path="/import/corrispettivi" element={<ImportCorrispettivi />} />
        <Route path="/cassa" element={<Cassa />} />
        <Route path="/banca" element={<Banca />} />
        <Route path="/provvisoria" element={<Provvisoria />} />
        <Route path="/partite" element={<Partite />} />
        <Route path="/riconciliazione" element={<Riconciliazione />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
