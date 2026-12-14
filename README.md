# Intranet BDBR

Intranet privada del Ball de Diables de Barcelona · Revenedors: bolos, reunions i assajos.

- **Frontend:** Nuxt 3 (`frontend/`), interfície en català (`frontend/i18n/locales/ca.json`).
- **Backend:** FastAPI (`backend/`), única porta d'accés a les dades.
- **Supabase:** Auth i PostgreSQL (al núvol). **R2:** arxius. **Resend:** correus.
- **Plantilles de correu:** `emails/` (veure `emails/LLEGEIX-ME.md`).

## Arrencar en desenvolupament

```bash
cp .env.example .env   # omple els valors (mai no pugis .env al repositori)
make dev               # frontend http://localhost:3000 · backend http://localhost:8000/docs
```

| Comanda      | Què fa                                              |
|--------------|-----------------------------------------------------|
| `make dev`   | Mode desenvolupament amb recàrrega en calent        |
| `make build` | Construeix les imatges de producció                 |
| `make start` | Arrenca en mode producció (en segon pla)            |
| `make stop`  | Atura-ho tot                                        |
| `make test`  | Tests de backend i frontend dins dels contenidors   |

## Tests sense Docker

```bash
cd backend && uv venv .venv && uv pip install -r requirements-dev.txt --python .venv/bin/python && .venv/bin/pytest
cd frontend && npm install && npm run test
```

## Convencions

- Codi, rutes i comentaris en anglès; textos d'interfície només a `ca.json`.
- Secrets només a variables d'entorn.
- Una branca per fase, commits petits.
