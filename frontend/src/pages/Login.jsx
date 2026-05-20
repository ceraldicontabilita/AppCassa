import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, setToken } from '../services/api.js'

export default function Login() {
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState('')
  const [loading, setLoading] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setErr('')
    setLoading(true)
    try {
      const r = await api.login(email, password)
      setToken(r.access_token)
      nav('/')
    } catch (e) {
      setErr(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="c-auth-screen">
      <div className="c-auth-card">
        <h2>Cassa & Prima Nota</h2>
        <p className="subtitle">Accesso amministratore</p>
        {err && <div className="error-msg">{err}</div>}
        <form onSubmit={submit}>
          <label className="label-form">Email</label>
          <input type="email" value={email} onChange={e => setEmail(e.target.value)} required autoComplete="username" />
          <label className="label-form">Password</label>
          <input type="password" value={password} onChange={e => setPassword(e.target.value)} required autoComplete="current-password" />
          <button type="submit" className="btn-primary" style={{ width: '100%', marginTop: 16 }} disabled={loading}>
            {loading ? 'Accesso...' : 'Accedi'}
          </button>
        </form>
      </div>
    </div>
  )
}
