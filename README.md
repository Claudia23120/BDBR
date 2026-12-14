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

## Arxius (Cloudflare R2)

Els arxius dels bolos i reunions es pugen directament del navegador a R2 amb URLs prefirmades; les claus mai surten del backend.

1. A Cloudflare → R2, crea un **bucket** privat (no activis l'accés públic).
2. A *R2 → Manage API tokens* crea un token amb permís **Object Read & Write** limitat a aquest bucket. Et dóna l'*Access Key ID* i el *Secret Access Key*.
3. Omple al `.env`: `R2_ENDPOINT` (`https://<account_id>.r2.cloudflarestorage.com`, l'ID de compte és a la pàgina d'R2), `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` i `R2_BUCKET`.
4. Al bucket → *Settings → CORS policy* afegeix (canvia l'origen pel domini real en producció):

```json
[
  {
    "AllowedOrigins": ["http://localhost:3000"],
    "AllowedMethods": ["PUT"],
    "AllowedHeaders": ["Content-Type"],
    "MaxAgeSeconds": 3600
  }
]
```

Tipus permesos i mida màxima: `UPLOAD_ALLOWED_EXTENSIONS` i `UPLOAD_MAX_SIZE_MB`. El backend valida extensió, tipus MIME, mida i la capçalera real de l'arxiu.

## Tests sense Docker

```bash
cd backend && uv venv .venv && uv pip install -r requirements-dev.txt --python .venv/bin/python && .venv/bin/pytest
cd frontend && npm install && npm run test
```

## Convencions

- Codi, rutes i comentaris en anglès; textos d'interfície només a `ca.json`.
- Secrets només a variables d'entorn.
- Una branca per fase, commits petits.
