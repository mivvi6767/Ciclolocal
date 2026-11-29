# CicloLocal

CicloLocal combines a free menstrual access app with a market intelligence workspace. The bilingual Next.js site and Expo app use FastAPI and PostgreSQL. The demo includes fictional inventory and market scenarios, consented sample requests, sourcing proposals and saved market reports.

Menstrual hygiene access under SDG 6 Target 6.2 is the primary goal. Responsible sourcing and suitable reuse support SDG 12. The demo reports workflow and fictional request information. Official indicator 6.2.1 concerns safely managed sanitation and handwashing facilities with soap and water. [UN Goal 6](https://sdgs.un.org/goals/goal6) · [UN Goal 12](https://sdgs.un.org/goals/goal12)

[Product specification](spec.md) · [Live catalogue operations](docs/LIVE_OPERATIONS.md) · [Database migration](docs/DATABASE_SCHEMA.md) · [Branch geography](docs/GEOGRAPHY.md) · [Market intelligence](docs/MARKET_INTELLIGENCE.md) · [Product context](PRODUCT.md) · [API](docs/API.md) · [Data dictionary](docs/DATA_DICTIONARY.md) · [UI guide](docs/UI_GUIDE.md) · [Evidence](docs/EVIDENCE.md) · [Test results](docs/TEST_RESULTS.md)

## Local setup

Use Node.js 22, Python 3.13 and PostgreSQL 17. For the existing hosted project, use its PostgreSQL DSN and the [migration runbook](docs/DATABASE_SCHEMA.md). For an isolated local demo, choose your own development password and replace `LOCAL_PASSWORD` before running these commands.

~~~sh
docker volume create ciclolocal-pg
docker run --name ciclolocal-postgres -p 127.0.0.1:55432:5432 -e POSTGRES_DB=ciclolocal -e POSTGRES_PASSWORD=LOCAL_PASSWORD -v ciclolocal-pg:/var/lib/postgresql/data -d postgres:17
~~~

Copy [.env.example](.env.example) to `.env` at the repository root and set `DATABASE_URL`, for example `postgresql+psycopg://postgres:LOCAL_PASSWORD@127.0.0.1:55432/ciclolocal`. Percent-encode special characters in the password. Leave AI disabled to exercise the whole demo without credentials. The backend loads the root `.env` when run from `backend`. For custom frontend URLs, set public variables in each frontend's environment or use its own ignored `.env` file. The default origins work for the commands below.

~~~sh
npm ci
python -m venv .venv
~~~

Activate the environment with `source .venv/bin/activate` on Unix-like shells or `.venv\Scripts\Activate.ps1` in PowerShell. Then run:

~~~sh
python -m pip install -r backend/requirements-dev.txt
cd backend
python -m alembic upgrade head
python -m app.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Open separate terminals at the repository root for the two frontends.

~~~sh
npm run dev:web
npm run dev:mobile
~~~

| Surface | Local URL |
| --- | --- |
| Public website | [http://localhost:3000/](http://localhost:3000/) |
| English homepage | [http://localhost:3000/en/](http://localhost:3000/en/) |
| Business demo, Spanish | [http://localhost:3000/negocios/](http://localhost:3000/negocios/) |
| Business demo, English | [http://localhost:3000/en/business/](http://localhost:3000/en/business/) |
| Consumer app | [http://localhost:8081/](http://localhost:8081/) |
| API readiness | [http://localhost:8000/ready](http://localhost:8000/ready) |
| OpenAPI documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |

The API opens the database at runtime and checks schema and seed availability at `/ready`. Migrations and seeding are explicit steps. Migration 0002 backfills the original JSON listings without changing saved plans. Run a live `alembic upgrade head` so Alembic can read the existing rows. The seed preserves existing observations. New catalogue fixtures have fixed dates documented in the [seed manifest](data/seed/catalogue-manifest.json), and the original fixture dates reflect their first seed run.

## Demo walkthrough

For the current local rehearsal, use the [tested demo script](docs/DEMO_SCRIPT.md) and [readiness report](docs/DEMO_READINESS.md). They distinguish catalogue, published research, fictional demand and provider verification.

The business AI analyst loads a [reusable skill](backend/app/market/skills/ciclolocal-market-analyst/SKILL.md) and displays token usage reported by the configured provider. [Market intelligence architecture](docs/MARKET_INTELLIGENCE.md)

### Optional same-origin fictional preview

Use a seeded, isolated SQLite demo file. From the repository root, build separate preview exports with these PowerShell commands. Supply the absolute path to your demo database in place of `C:/path/to/demo.sqlite`.

```powershell
$env:CICLOLOCAL_PUBLIC_DEMO_DATABASE_URL = 'sqlite:///C:/path/to/demo.sqlite'
$env:CICLOLOCAL_BUILD_PUBLIC_DEMO = 'true'
$env:NEXT_PUBLIC_BASE_PATH = '/site'
$env:NEXT_PUBLIC_API_URL = '/'
$env:NEXT_PUBLIC_MOBILE_URL = '/'
$env:NEXT_PUBLIC_MARKET_MODE = 'demo'
$env:EXPO_PUBLIC_API_URL = '/'
$env:EXPO_PUBLIC_SITE_URL = '/site'
$env:EXPO_PUBLIC_DATASET_SCOPE = 'demo'
npm run build -w @ciclolocal/web
npm run build -w @ciclolocal/mobile -- --output-dir build/public-demo-mobile
.venv\Scripts\python.exe scripts/public_demo_host.py
```

The local preview serves the consumer app at `http://127.0.0.1:8080/`, the website at `/site/`, and FastAPI at `/api/v1`. Run `bash scripts/start-ngrok-demo.sh` instead of starting the host directly when you intend to open a public tunnel and have configured ngrok. `CICLOLOCAL_PUBLIC_DEMO_AI=true` opts the tunnel into using the backend's configured provider. Keep both build variables scoped to this preview shell.

The [regional fictional presentation](http://localhost:3202/en/business/) adds comparable retail prices and history, demand, economic indicators, trade, community pickup, procurement and sourcing examples for all seven countries. Follow the [isolated build and API settings](docs/HANDOFF.md#market-intelligence-previews) to reproduce it.

1. In the phone app, type Santa Cruz and choose the Guanacaste suggestion. Pick Disposable pads, with any other types you want to compare. Enter ₡300 and review the fictional community option, then try ₡2,000 for an in-budget pack. The budget applies to one retail pack, including known required charges.
2. Save the plan, refresh, then use its ID and access key in a second browser session. Opt-in remains independent of saving. Contribute a sample request and withdraw it from either session using the saved plan.
3. In the business overview, filter Costa Rica by product category or locality. Inspect demand and supply in separate views. In **Market opportunities**, open the evidence for Santa Cruz disposable pads, ask the assistant about affordability and save the analysis. Open the report from **Reports and saved plans** after a refresh.
4. Open **Material sourcing** to select a Santa Cruz scenario and compare 5 kg of absorbent core. Save a proposal and reopen it from the reports tab. Existing proposal keys still work in a fresh browser session.
5. The overview labels fictional scenarios and sealed demo cohorts. Contributions only appear after an operator seals a closed calendar month with at least ten consenting sessions in a cell. Use `python -m app.publish_demand YYYY-MM` from `backend`. Withdrawal removes individual events. The published aggregates stay fixed.

Use `python -m alembic upgrade head` and reseed after upgrading an existing installation to market intelligence. Revision 0003 preserves existing plans, observations and receipts. The **Live observations** view stays empty until an authorized operator configures a publication-approved snapshot. [Live snapshot and retention instructions](docs/MARKET_INTELLIGENCE.md)

Home and Browse accept all seven Central American countries. Type a city or town and choose from matching suggestions. **Use my location** requests one-time foreground access and offers a nearby locality for you to confirm. Manual entry works without granting access. Search distance defaults to 25 km between settlement centers and can be changed under **Personalize my recommendations** on Home or **More catalogue filters** on Browse. Set `EXPO_PUBLIC_DEFAULT_SEARCH_RADIUS_KM` at build time to choose another default. A value of zero selects No preference. The bundled gazetteer powers autocomplete and reverse locality search. Live deployments can use configurable Nominatim for submitted place names. The live app can also show attributed OpenStreetMap places with unconfirmed stock. Google Places is opt-in. [OpenStreetMap setup and refresh jobs](docs/OPENSTREETMAP.md) Location permission on the web requires HTTPS or loopback. Demo offers remain fictional and limited to the Guanacaste pilot. [Reference data and attribution](data/reference/README.md)

Budget and display currencies start with the selected country's default. Change the budget currency before entering an amount or choose **Show me free options** or **I don’t have a budget in mind**. Display currency is independent and shows an estimate alongside the original CRC price when a dated reference quote is available.

In the consumer **Browse** tab, search for `toallas de dia` in Tamarindo and sort by unit price under **More catalogue filters**. Compare the fictional ₡1,560 20-pack at ₡78 per pad with the 10-pack. Use **Find options of this type** to carry the category and locality into recommendations.

## Catalogue operator import

Run the latest migrations and seed from `backend`. Then use the fictional [CSV template](data/templates/catalogue_import.csv) for a dry run, followed by an explicit apply when intended. Keep raw input in ignored `data/imports/` or outside the repository.

~~~sh
python -m app.catalogue.import_csv --file ../data/templates/catalogue_import.csv --source sample-seed --scope demo --dry-run
python -m app.catalogue.import_csv --file ../data/templates/catalogue_import.csv --source sample-seed --scope demo --apply
~~~

The operator's source and scope must match the file and a registry entry approved for that use. Dry-run reports counts and row errors without writes. Invalid batches produce the same diagnostics and fail before writes. A valid apply commits as one transaction. Repeating an unchanged file preserves listing and observation IDs and reports duplicates. CSV limits are 2 MB, 2,000 rows and field-specific lengths. Blank fields remain unknown. Price inputs use whole CRC. Specify `--price-locale es-CR` for grouped values like `₡1.560` or `--price-locale en-US` for `₡1,560`. There is no currency conversion. All nonblank timestamps include a timezone.

The template includes common optional columns. Additional fields support GTIN, original observation IDs, conditions, known charges, online coverage and corrections. An operator corrects an observation by adding a row with a new `external_observation_id` and the old `supersedes_id` on the same listing. For multiple undated observations, provide a stable `row_identity` or unique `external_observation_id` for each original input row. See the [addendum](docs/CATALOGUE_SPEC.md), [data dictionary](docs/DATA_DICTIONARY.md) and [source review](docs/CATALOGUE_SOURCES.md).

Research imports require a separate PostgreSQL database with different credentials and an authorized operator environment with `DEMO_MODE=false`, `APP_ENV=local` and `CATALOGUE_RESEARCH_DATABASE_URL`. Run Alembic against that restricted database separately. An authorized database operator records approved sources in `catalogue_sources` with `dataset_scope=research`, `allowed_uses=["research"]`, the reviewed acquisition method and terms, and reviewer attribution. Research listings remain staged. Keep research inputs, credentials and outputs out of the public demo service.

## Validation

### Local soft pink frontend review

The redesign is on `redesign/soft-pink`. The local review uses [the isolated same-origin build](#optional-same-origin-fictional-preview) with `PUBLIC_PORT=3213`. The website starts at `http://127.0.0.1:3213/site/en/`, the consumer app at `http://127.0.0.1:3213/?lang=en`, and business intelligence at `http://127.0.0.1:3213/site/en/business/`.

To reproduce a fresh local demo database before following those build steps, run this from the project root:

```powershell
$fixture = (Join-Path (Get-Location) 'build/soft-pink/demo.sqlite').Replace('\', '/')
New-Item -ItemType Directory -Force 'build/soft-pink' | Out-Null
$env:DATASET_SCOPE = 'demo'
$env:DEMO_MODE = 'true'
$env:APP_ENV = 'local'
$env:INGESTION_ENABLED = 'false'
$env:AI_ENABLED = 'false'
$env:DATABASE_URL = "sqlite:///$fixture"
$env:MIGRATION_DATABASE_URL = $env:DATABASE_URL
$env:CICLOLOCAL_PUBLIC_DEMO_DATABASE_URL = $env:DATABASE_URL
Push-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m app.seed
Pop-Location
$env:PUBLIC_PORT = '3213'
```

The restore point, independent copies and rollback instructions are in [Frontend restore point](docs/FRONTEND_RESTORE_POINT.md). Use `git show --stat 337de3e` for the implementation file list. After visual approval, follow [the Railway deployment procedure](#fictional-demo-on-railway) from the approved commit and upload the `consumer` and `website` services from the repository root. Reuse their existing public build URLs and the same published API service. Check both `/health` routes, the English and Spanish site links, and a save/reopen workflow from the framed app before announcing the release.

### Repository checks

~~~sh
cd backend
python -m pytest -q
python -m ruff check app alembic tests
python -m ruff format --check app alembic tests
python -m app.export_schema ../packages/api-client/openapi.json
cd ..
npm run api:types
npm run typecheck
npm run build
npx playwright install chromium
npm run test:e2e
~~~

Playwright expects the three local services to be running. The same tests can exercise production exports. Serve `apps/web/out` on port 3000 and `apps/mobile/dist` on port 8081 with `python -m http.server PORT --bind 127.0.0.1 --directory DIRECTORY`. Set `PLAYWRIGHT_WEB_URL` and `PLAYWRIGHT_MOBILE_URL` for different base URLs.

## Optional AI

The consumer Product guide answers typed questions on choosing, using and caring for menstrual products. It works without a key and links to sources for each answer. Try “How do I clean a menstrual cup?” followed by “How do I use it?” in the same conversation. The app keeps the conversation in memory until it is cleared, the language changes or the app reloads.

The guide also retrieves matching catalogue offers and verified community programmes for supported discovery questions. Set `AI_ENABLED=true`, `AI_BASE_URL=https://ai.spuric.com/v1`, `AI_MODEL` and `AI_API_KEY` in the backend environment to enable Spur. See the [semantic worker and provider verification](docs/PROTOTYPE_INGESTION.md). The provider receives fixed topic and product labels and candidate guide IDs and titles. The server renders the selected, reviewed text. The older `/api/v1/chat` endpoint still accepts the supplied fictional prompts for legacy clients. Provider credentials stay on the backend. [API behavior](docs/API.md)

## Import reviewed catalogue data

The live business workspace includes separately reviewed [regional market research](docs/REGIONAL_MARKET_RESEARCH.md). Its JSON snapshots and dry-run importer use the configured Supabase database. Start the workspace in live mode to see country indicators, supplier leads and documented distribution. Enable `MARKET_NONCOMMERCIAL_RESEARCH=true` only for noncommercial prototype use to include restricted sources such as bilateral trade.

The [reviewed November 28 manifest](data/catalogue/2026-11-28-preview.json) contains attributed retailer and programme evidence. From `backend` run `python -m app.catalogue.import_preview ../data/catalogue/2026-11-28-preview.json` to validate and roll back. Add `--apply` to persist the reviewed prototype records. [Import runbook](docs/PROTOTYPE_INGESTION.md)

## Populate the real prototype catalogue

From `backend`, activate the project virtual environment and run `python -m app.ingestion.populate`. The command uses the existing Supabase and Firecrawl configuration, checks the account balance and respects the configured limits. It discovers candidates across Central America, collects permitted factual product and assistance records and queues semantic review. Add `--dry-run` for the local plan. [Population runbook](docs/PROTOTYPE_INGESTION.md)

## Independent deployment

### Fictional demo on Railway

The public demo is available through the [website](https://ciclolocal.xyz/en/), [business dashboard](https://ciclolocal.xyz/en/business/), and [framed app preview](https://ciclolocal.xyz/en/app/). The framed preview uses the [independently hosted consumer app](https://consumer-production-e0e5f20b.up.railway.app/?lang=en). The [Railway website address](https://website-production-ab196316.up.railway.app/en/) also remains available. [Hosted walkthrough](docs/DEMO_SCRIPT.md#hosted-fictional-demo) · [Verification results](docs/TEST_RESULTS.md)

Use a separate Railway project with PostgreSQL and three services named `api`, `website`, and `consumer`. Set each service's source root to the repository root. Apply the values in [api-demo.toml](deploy/railway/api-demo.toml) and [frontend.toml](deploy/railway/frontend.toml) through the Railway service settings or the `serviceInstanceUpdate` API. Use the Dockerfile path, health endpoint, and, for the API, the pre-deploy command and its timeout. Reserve the three HTTPS service domains before building either frontend. [Railway monorepo setup](https://docs.railway.com/deployments/monorepo) · [Railway service settings API](https://docs.railway.com/integrations/api/manage-services)

| Service | Variables |
| --- | --- |
| `api` | `APP_ENV=production`, `DATASET_SCOPE=demo`, `DEMO_MODE=true`, `MARKET_REGIONAL_DEMO=true`, `INGESTION_ENABLED=false`, `DATABASE_URL=${{Postgres.DATABASE_URL}}`, `ALLOWED_ORIGINS=https://WEBSITE_DOMAIN,https://CONSUMER_DOMAIN` |
| `website` | `CICLOLOCAL_SURFACE=website`, `NEXT_PUBLIC_API_URL=https://API_DOMAIN`, `NEXT_PUBLIC_MOBILE_URL=https://CONSUMER_DOMAIN` |
| `consumer` | `CICLOLOCAL_SURFACE=consumer`, `EXPO_PUBLIC_API_URL=https://API_DOMAIN`, `EXPO_PUBLIC_SITE_URL=https://WEBSITE_DOMAIN` |

Use the actual domains in the URLs and the actual database service name in the Railway reference. Keep any optional `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`, and `AI_ENABLED` on the API service. The API pre-deploy step applies Alembic and seeds fictional fixtures against private PostgreSQL. After deployment, verify `/ready`, the business demo, and save and reopen a fictional access plan through the consumer URL. [Railway pre-deploy commands](https://docs.railway.com/deployments/pre-deploy-command)

#### Custom website domain

Railway has `ciclolocal.xyz` on the `website` service at port `8080`. In Porkbun, open Domain Management, select the domain, then open Details and DNS Records. Replace the root parking record with an ALIAS to `fz35ttvb.up.railway.app` and leave the Host field blank. Add the ownership TXT at `_railway-verify` using the exact value under the custom domain in Railway. The API accepts `https://ciclolocal.xyz` as a website origin. Once Railway verifies DNS and issues the certificate, check `/en/app/` and `/en/business/` over HTTPS. [Porkbun DNS editing](https://kb.porkbun.com/article/68-how-to-edit-dns-records) · [Railway domain setup](https://docs.railway.com/networking/domains)

### Live deployment

Public deployment uses the configured Supabase project, authorized hosting accounts and separate web, app and API origins. The collector runs as a separate private job. The [prototype collector](docs/PROTOTYPE_INGESTION.md) can start with an empty retailer registry. Set `INGESTION_MODE=production` for the commercial reviewed-source workflow.

1. Confirm the configured Supabase project's direct or session PostgreSQL connection. Set `DATABASE_URL` as a backend secret and review the [migration preflight](docs/DATABASE_SCHEMA.md).
2. Deploy the repository root as a Docker build using [backend/Dockerfile](backend/Dockerfile). For Railway, set `RAILWAY_DOCKERFILE_PATH=backend/Dockerfile`. Set `APP_ENV=production`, `DATASET_SCOPE=live`, and the exact Expo and Next.js HTTPS origins in `ALLOWED_ORIGINS`. Apply and verify Alembic before serving traffic. Seed only the separate `DATASET_SCOPE=demo` endpoint. Configure `/ready` as the health-check path. The image binds to `0.0.0.0` and the hosting `PORT`.

~~~sh
docker build -f backend/Dockerfile -t ciclolocal-api .
docker run --rm --env-file /secure/path/backend.env ciclolocal-api python -m alembic upgrade head
docker run --rm --env-file /secure/path/judging-backend.env ciclolocal-api python -m app.seed
~~~

3. Import the monorepo in Vercel with `apps/web` as the project root. Set `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_MOBILE_URL` to the published live HTTPS origins, `NEXT_PUBLIC_MARKET_MODE=live`, and `NEXT_PUBLIC_DEMO_MOBILE_URL` to the separate fictional app before building. Install from the monorepo lockfile and use the web workspace build. The static export is `apps/web/out` and can also be deployed to a static host.
4. Build the independently hosted app with `EXPO_PUBLIC_API_URL` and `EXPO_PUBLIC_SITE_URL` set to the HTTPS origins. From the repository root run `npm run build -w @ciclolocal/mobile`. Publish `apps/mobile/dist` independently. On Vercel, use a second project rooted at `apps/mobile`, the Other framework preset, `npm run build` as the build command and `dist` as the output directory. Include shared source files from the monorepo root. If using an Expo Hosting project, link the app to its Expo project before running `eas deploy --prod` from `apps/mobile`. The optional APK uses `eas build --platform android --profile preview`. Verify organizer acceptance of the phone delivery method.
5. From a phone on cellular data or another network, open both public frontend URLs in a fresh browser. Check both plan flows and keys after reload. Record tested URLs and observed results in [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md).

The configured Supabase database is at revision 0010 with PostGIS, prototype catalogue observations and published market research. Local browser and Spur results are recorded in the [readiness report](docs/DEMO_READINESS.md). Public deployment and off-network phone verification require the team's authorized hosting projects and a physical device.

[Expo web publishing](https://docs.expo.dev/guides/publishing-websites/) · [Vercel monorepo deployment](https://vercel.com/docs/monorepos) · [Railway pre-deploy command](https://docs.railway.com/deployments/pre-deploy-command) · [Next.js static export](https://nextjs.org/docs/app/guides/static-exports) · [Alembic migrations](https://alembic.sqlalchemy.org/en/latest/tutorial.html)

## Demo data and deletion

Use fictional inputs only. Clear the local session and saved key with the reset control in either frontend. The consumer can withdraw a contribution from the saved plan. A plan key works after local reset or on a different device. An operator can remove all demo data by replacing the dedicated demo database. Before any real pilot, define retention, key expiration, access controls and procedures for participant data requests.
