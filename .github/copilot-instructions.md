# Istruzioni GitHub Copilot

Leggi prima `README.md` e il codice coinvolto.

- Usa un branch dedicato e una pull request. Non modificare direttamente `main`.
- Il backend FastAPI è in `backend/`; il frontend è in `frontend/`.
- Conserva le regole di cassa e le collezioni `appcassa_*`. Il database è condiviso: non modificare dati o collezioni di altre applicazioni.
- Usa valori monetari esatti e operazioni idempotenti. Non introdurre saldi, movimenti o riconciliazioni dimostrative.
- Mantieni tracciabile la provenienza di ogni movimento e non trasformare una proposta in registrazione definitiva.
- Non inserire credenziali, `.env`, scontrini, documenti o dati aziendali reali nel repository.
- Non eseguire deploy né modificare Render o variabili ambiente senza richiesta esplicita.
- Esegui compilazione/test backend e build/test frontend. Verifica smartphone e desktop per cambi UI.

Ogni PR deve spiegare impatto sui saldi, collezioni condivise, test, rischio e rollback.
