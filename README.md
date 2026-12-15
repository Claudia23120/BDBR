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

## Notificacions push

Els mateixos avisos dels correus (bolo o reunió nous, canvis i cancel·lacions de bolo, recordatori d'assaig) i la cancel·lació d'un assaig arriben també com a notificació al mòbil o a l'ordinador, sense serveis de tercers (Web Push estàndard). Cada persona tria al perfil, per separat dels correus, quins vol rebre com a notificació, i les activa a cada dispositiu.

1. Genera les claus una sola vegada: `docker compose exec backend python -m app.scripts.generate_vapid_keys`.
2. Posa `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` i `VAPID_SUBJECT` (un `mailto:` de contacte) al `.env` i a Vercel. No les canviïs mai més: invalidarien tots els dispositius ja apuntats.
3. Aplica les migracions (`alembic upgrade head`).

Sense claus, l'interruptor del perfil no apareix i no s'envia res. A l'iPhone i l'iPad només funcionen (iOS 16.4 o més nou) si la web s'ha afegit abans a la pantalla d'inici. Necessita HTTPS (o `localhost`).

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

## Desplegament a Vercel

El `vercel.json` de l'arrel desplega el projecte com un sol projecte amb dos serveis i un únic domini:

| Servei     | Carpeta     | Camí públic | Notes |
|------------|-------------|-------------|-------|
| `frontend` | `frontend/` | `/`         | Nuxt (SPA) |
| `backend`  | `backend/`  | `/api/…`    | FastAPI. Vercel li lliura el camí **sencer** (`/api/events`); per això, a Vercel, el backend serveix totes les rutes sota `/api` automàticament (`API_PREFIX` ho canvia) |

No hi ha *bindings*: el navegador crida el backend pel camí públic `/api`, i el backend no crida el frontend.

**Variables d'entorn** (a *Project Settings → Environment Variables*; les comparteixen els dos serveis): `APP_ENV=prod`, `FRONTEND_URL` (l'adreça pública, amb `https://`), `NUXT_PUBLIC_SUPABASE_URL`, `NUXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, `R2_*`, `RESEND_API_KEY`, `EMAIL_FROM`, `CRON_SECRET`. No cal `NUXT_PUBLIC_API_BASE` (a Vercel val `/api`).

- **Base de dades:** a `DATABASE_URL` posa la cadena del **Transaction pooler** de Supabase (port 6543), pensada per a funcions sense servidor. El backend ja desactiva el *pool* i les *prepared statements* quan detecta Vercel.
- **Migracions:** no s'executen a Vercel. Aplica-les des del teu ordinador (`alembic upgrade head`) abans de desplegar un canvi que n'inclogui.
- **Recordatoris d'assaig:** el programador intern no funciona en funcions sense servidor; un *Cron Job* de Vercel crida cada dia `/api/internal/reminders` (17:00 UTC, és a dir 18:00 a l'hivern i 19:00 a l'estiu). Està protegit amb `CRON_SECRET`. Al pla Hobby Vercel pot executar-lo en qualsevol moment de l'hora, i només s'executa a producció.
- **Correus:** a Vercel s'envien dins la mateixa petició (no després), perquè la funció pot congelar-se en respondre.
- **Supabase:** a *Authentication → URL Configuration* afegeix l'adreça de producció com a *Site URL* i a les *Redirect URLs* (`https://el-teu-domini/**`).
- **Arxius:** afegeix l'adreça de producció a la regla de CORS del bucket (`infra/b2-cors.json`).

## Convencions

- Codi, rutes i comentaris en anglès; textos d'interfície només a `ca.json`.
- Secrets només a variables d'entorn.
- Una branca per fase, commits petits.
