# AppCassa — Ceraldi Group

Gestione cassa, banca, prima nota, fornitori, fatture XML, corrispettivi, partite aperte, riconciliazione bancaria.

**App standalone**: tutto il backend è autosufficiente, nessuna chiamata HTTP verso altri sistemi. Condivide il DB MongoDB `Gestionale` con le altre mini-app Ceraldi (collezioni dedicate `appcassa_*`).

## Architettura

- **Backend**: FastAPI + Motor + MongoDB
- **Frontend**: React + Vite + HashRouter
- **Deploy**: Render (backend + frontend statico)
- **Auth**: single-admin (solo Enzo accede)

## Regola d'oro del sistema

> Il metodo di pagamento viene **SEMPRE e SOLO** dall'anagrafica fornitore.
> L'XML della fattura non viene mai consultato per decidere se la fattura va in cassa o in banca.

Quando importi una fattura XML, il sistema:
1. Legge la P.IVA del fornitore dall'XML
2. Cerca quel fornitore nella tabella `appcassa_fornitori`
3. Se esiste → applica il suo `metodo_pagamento` → smista
4. Se non esiste → crea l'anagrafica (senza metodo) → fattura va in **provvisoria**

Smistamento:
- `contanti` → prima nota cassa, stato `registrato`
- `bonifico` / `assegno` / `riba` / `rid` / `sepa` / `paypal` / `welfare` → prima nota banca, stato `da_riconciliare`
- altri / non impostato → prima nota provvisoria

## Collezioni MongoDB

Tutte sul DB `Gestionale`, prefisso `appcassa_`:

| Collection | Scopo |
|---|---|
| `appcassa_fornitori` | Anagrafica fornitori con metodo di pagamento |
| `appcassa_fatture` | Fatture ricevute (metadati + path XML) |
| `appcassa_corrispettivi` | Corrispettivi giornalieri TD24 |
| `appcassa_partite_aperte` | Fatture da pagare |
| `appcassa_cassa` | Movimenti prima nota cassa |
| `appcassa_banca` | Movimenti prima nota banca |
| `appcassa_provvisoria` | Movimenti in attesa di decisione |
| `appcassa_estratto_conto` | Righe estratto conto importate (CSV) |

## Riconciliazione bancaria

**Tolleranza ZERO sull'importo.** Se la fattura è €1.127,42 il sistema cerca un movimento di esattamente €1.127,42.

**Tolleranza giorni**: configurabile (default ±5), perché la data valuta banca può differire dalla data registrazione.

Workflow:
1. Carica CSV estratto conto bancario
2. Esegui riconciliazione
3. Match trovato → banca passa a `riconciliato`, partita aperta si chiude
4. Match non trovato → la riga banca resta `da_riconciliare` → puoi spostarla in provvisoria

## Deploy su Render

### 1. Genera hash password admin (locale, una volta)
```bash
python3 -c "from passlib.context import CryptContext; print(CryptContext(schemes=['bcrypt']).hash('TuaPasswordSegreta'))"
```

### 2. Su Render
- **New → Blueprint**
- Connetti repo `ceraldicontabilita/AppCassa`
- Render legge `render.yaml` e crea backend + frontend
- Imposta env vars: `MONGO_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD_HASH`

### 3. URL finali
- App: `https://appcassa.onrender.com`
- API: `https://appcassa-backend.onrender.com`
- Docs: `https://appcassa-backend.onrender.com/docs`

## Setup locale

### Backend
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export MONGO_URL="mongodb+srv://..."
export DB_NAME="Gestionale"
export JWT_SECRET="$(openssl rand -hex 32)"
export ADMIN_EMAIL="enzo@ceraldigroup.it"
export ADMIN_PASSWORD_HASH="<hash>"
export UPLOAD_DIR="./uploads"
export CORS_ORIGINS="http://localhost:5174"

uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
echo 'VITE_API_BASE=http://localhost:8000' > .env.local
npm run dev  # porta 5174
```

## Roadmap

- [x] Import fatture XML con smistamento automatico
- [x] Import corrispettivi TD24
- [x] CRUD fornitori con metodo di pagamento
- [x] Prima nota cassa / banca / provvisoria
- [x] Partite aperte create da import + chiusura su riconciliazione
- [x] Riconciliazione bancaria CSV con tolleranza zero importi
- [x] Spostamento provvisoria → cassa/banca
- [x] Spostamento banca → provvisoria (quando match fallisce)
- [ ] Export contabile per commercialista (CSV/Excel)
- [ ] Bilancio mensile sintetico
- [ ] Assegni emessi/ricevuti
- [ ] F24 e scadenzario fiscale
