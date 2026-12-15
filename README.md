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

## Correus (Resend)

El backend envia correus amb Resend quan es crea un bolo o una reunió (si l'interruptor «Avisar la colla per correu» està activat) i quan canvia o es cancel·la un bolo (només als apuntats). Cada persona rep el seu correu: ningú veu l'adreça dels altres. Cadascú pot desactivar-los des del perfil. L'enviament és en segon pla: si Resend no està configurat o falla, crear el bolo funciona igualment.

1. Crea un compte a resend.com i una **API key** (*API Keys*).
2. Verifica el domini des del qual enviaràs (*Domains*; afegeix els registres DNS que et demana). Per fer proves sense domini, Resend permet l'remitent `onboarding@resend.dev`, però només envia a l'adreça del teu compte.
3. Al `.env`: `RESEND_API_KEY` i `EMAIL_FROM` (p. ex. `Ball de Diables Revenedors <avisos@el-teu-domini.cat>`). El logo dels correus és `<FRONTEND_URL>/img/logo-ocre.png`: només es veurà als clients de correu quan `FRONTEND_URL` sigui una adreça pública (amb `localhost` els correus arriben, però sense imatge).
4. Per a la invitació i la recuperació de contrasenya, mira `emails/LLEGEIX-ME.md`.

### Recordatori d'assaig

Cada dia a les 18:00 (hora de Barcelona) el backend envia, a qui estigui apuntat a l'assaig del dia següent, el recordatori (plantilla 4). Cadascú el pot desactivar des del perfil, i un registre (`rehearsal_reminders`) evita enviar-lo dues vegades encara que hi hagi més d'un servidor. Es pot desactivar el programador amb `SCHEDULER_ENABLED=false`.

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

### Alternativa sense targeta: Backblaze B2

El codi funciona amb qualsevol servei compatible amb S3. Amb Backblaze B2 (10 GB gratuïts):

1. Crea un compte a backblaze.com i un **bucket privat** (*Buckets → Create a Bucket*). A la pàgina del bucket hi veus l'**Endpoint** (p. ex. `s3.eu-central-003.backblazeb2.com`); la part `eu-central-003` és la regió.
2. A *Application Keys* crea una clau amb accés **Read and Write** limitat a aquest bucket. Et dóna el *keyID* i l'*applicationKey* (només es mostra un cop).
3. Al `.env`: `R2_ENDPOINT=https://<endpoint>`, `R2_REGION=<regió>`, `R2_ACCESS_KEY_ID=<keyID>`, `R2_SECRET_ACCESS_KEY=<applicationKey>`, `R2_BUCKET=<nom del bucket>`.
4. **CORS:** l'opció ràpida de l'assistent web de B2 no inclou les pujades per l'API S3. Cal una regla personalitzada amb la CLI de B2 (`brew install b2-tools`):

```bash
b2 account authorize            # demana el keyID i la clau; per canviar el CORS cal la Master Application Key
b2 bucket update --cors-rules "$(cat infra/b2-cors.json)" <nom-del-bucket> allPrivate
```

   `infra/b2-cors.json` té els orígens permesos: en producció hi has d'afegir el domini real. Comprovació sense claus: `curl -i -X OPTIONS https://<endpoint>/<bucket>/x -H "Origin: http://localhost:3000" -H "Access-Control-Request-Method: PUT"` ha de respondre `200` amb `access-control-allow-origin`.

## Tests sense Docker

```bash
cd backend && uv venv .venv && uv pip install -r requirements-dev.txt --python .venv/bin/python && .venv/bin/pytest
cd frontend && npm install && npm run test
```

## Convencions

- Codi, rutes i comentaris en anglès; textos d'interfície només a `ca.json`.
- Secrets només a variables d'entorn.
- Una branca per fase, commits petits.
