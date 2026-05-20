const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

function getToken() { return localStorage.getItem('token') }
export function setToken(t) { if (t) localStorage.setItem('token', t); else localStorage.removeItem('token') }
export function isLogged() { return !!getToken() }

async function request(path, opts = {}) {
  const headers = { ...(opts.headers || {}) }
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`
  if (opts.body && !(opts.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }
  const res = await fetch(`${API_BASE}${path}`, { ...opts, headers })
  if (res.status === 401) {
    setToken(null)
    window.location.hash = '#/login'
    throw new Error('Sessione scaduta')
  }
  if (!res.ok) {
    let msg = `Errore ${res.status}`
    try { const j = await res.json(); msg = j.detail || msg } catch {}
    throw new Error(msg)
  }
  const ct = res.headers.get('content-type') || ''
  if (ct.includes('application/json')) return res.json()
  return res
}

export const api = {
  login: (email, password) => request('/api/auth/login', {
    method: 'POST', body: JSON.stringify({ email, password }),
  }),

  // FORNITORI
  fornitori: (search) => request(`/api/fornitori${search ? `?search=${encodeURIComponent(search)}` : ''}`),
  fornitoriSenzaMetodo: () => request('/api/fornitori?senza_metodo=true'),
  creaFornitore: (data) => request('/api/fornitori', { method: 'POST', body: JSON.stringify(data) }),
  aggiornaFornitore: (id, data) => request(`/api/fornitori/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  eliminaFornitore: (id) => request(`/api/fornitori/${id}`, { method: 'DELETE' }),

  // FATTURE
  importFatture: (files) => {
    const fd = new FormData()
    for (const f of files) fd.append('files', f)
    return request('/api/fatture/import-xml', { method: 'POST', body: fd })
  },
  fatture: (anno) => request(`/api/fatture${anno ? `?anno=${anno}` : ''}`),
  fattura: (id) => request(`/api/fatture/${id}`),

  // CORRISPETTIVI
  importCorrispettivi: (files) => {
    const fd = new FormData()
    for (const f of files) fd.append('files', f)
    return request('/api/corrispettivi/import-xml', { method: 'POST', body: fd })
  },
  corrispettivi: (anno) => request(`/api/corrispettivi${anno ? `?anno=${anno}` : ''}`),

  // PRIMA NOTA
  cassa: (anno, mese) => {
    const q = new URLSearchParams()
    if (anno) q.set('anno', anno)
    if (mese) q.set('mese', mese)
    return request(`/api/prima-nota/cassa?${q}`)
  },
  banca: (anno, stato) => {
    const q = new URLSearchParams()
    if (anno) q.set('anno', anno)
    if (stato) q.set('stato', stato)
    return request(`/api/prima-nota/banca?${q}`)
  },
  provvisoria: () => request('/api/prima-nota/provvisoria'),
  spostaProvvisoria: (id, destinazione) => request(`/api/prima-nota/provvisoria/${id}/sposta`, {
    method: 'POST', body: JSON.stringify({ destinazione }),
  }),
  spostaBancaInProvvisoria: (id, motivo) => request(`/api/prima-nota/banca/${id}/sposta-in-provvisoria`, {
    method: 'POST', body: JSON.stringify({ motivo }),
  }),

  // PARTITE APERTE
  partite: (stato) => request(`/api/partite-aperte?stato=${stato || 'aperta'}`),
  partiteScadute: () => request('/api/partite-aperte/scadute'),

  // RICONCILIAZIONE
  importEstratto: (file, delimiter = ';') => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/api/riconciliazione/estratto-conto/import-csv?delimiter=${encodeURIComponent(delimiter)}`, {
      method: 'POST', body: fd,
    })
  },
  eseguiRiconciliazione: (giorni_tolleranza = 5) => request('/api/riconciliazione/esegui', {
    method: 'POST', body: JSON.stringify({ giorni_tolleranza }),
  }),
  estrattoConto: (solo_non_matchati) => request(`/api/riconciliazione/estratto-conto${solo_non_matchati ? '?solo_non_matchati=true' : ''}`),
}
