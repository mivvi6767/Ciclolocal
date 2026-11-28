# CicloLocal

CicloLocal is a fictional demonstration of menstrual product access and circular material sourcing. The Next.js homepage and the independently served Expo phone app support Spanish and English. The homepage carries its language into the app when you open it. The website also hosts the Spanish business dashboard. Both apps use a versioned FastAPI API and PostgreSQL.

[Product specification](spec.md) · [Product context](PRODUCT.md) · [API](docs/API.md) · [Data dictionary](docs/DATA_DICTIONARY.md) · [UI guide](docs/UI_GUIDE.md) · [Evidence](docs/EVIDENCE.md) · [Test results](docs/TEST_RESULTS.md)

## Local setup

Use Node.js 22, Python 3.13 and PostgreSQL 17. Supabase PostgreSQL also works with a compatible direct or session-pooler connection. Create or choose a dedicated empty database. For a local Docker database, choose your own development password and replace `LOCAL_PASSWORD` before running these commands.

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
| Business demo | [http://localhost:3000/negocios/](http://localhost:3000/negocios/) |
| Consumer app | [http://localhost:8081/](http://localhost:8081/) |
| API readiness | [http://localhost:8000/ready](http://localhost:8000/ready) |
| OpenAPI documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |

The API opens the database at runtime and checks schema and seed availability at `/ready`. Migrations and seeding are explicit steps. Fixture dates are set relative to the first seed run. Re-seeding preserves existing records and verification dates. Use a fresh demo database for a new dated set of fictional records.

## Demo walkthrough

1. In the phone app, choose Santa Cruz, disposable products, eight units and a budget of ₡300. Review the unavailable match and the fictional community contact option. Try ₡2,000 for the in-budget sample pack.
2. Save the plan, refresh, then use its ID and access key in a second browser session. Opt-in remains independent of saving. Contribute a sample request and withdraw it from either session using the saved plan.
3. In the business panel, select the Santa Cruz disposable-products row. Inspect the requests and unmatched counts and compare 5 kg of absorbent core. Review the missing freight and excluded lots. Select cotton offcuts and save a proposal. Refresh or use the proposal ID and key in a different browser session.
4. The current report shows a fixed fictional baseline. To prevent inference from live count changes, newly contributed sample signals can only appear in a sealed, closed calendar month with at least 10 signals in an exact locality and category. An operator runs `python -m app.publish_demand YYYY-MM` from `backend` once the month is closed. Withdrawal deletes the underlying contribution. Previously published aggregates remain fixed.

## Validation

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

Set `AI_ENABLED=true`, `AI_BASE_URL`, `AI_MODEL` and `AI_API_KEY` in the backend environment. The base URL is the API root, such as a compatible provider's `/v1`. The common Chat Completions request sends `model`, `messages` and `max_tokens`. `AI_STRUCTURED_OUTPUT=prompt_json` works without native structured output. If explicitly selected, `json_object` or `json_schema` is attempted first and retried in prompt mode when the provider rejects the format. One repair attempt is allowed within the overall timeout. Disabled, unconfigured or unavailable providers return the manual form option. Native tool calls are disabled in this baseline.

The assistant accepts only the supplied fictional prompts. Use a nonempty placeholder key only for a trusted unauthenticated loopback test endpoint. Hosted endpoints use HTTPS. Provider credentials stay on the backend.

## Independent deployment

Public deployment requires authorized hosting accounts, a Supabase project or equivalent PostgreSQL instance, and three separate HTTPS origins.

1. Create a dedicated database and set `DATABASE_URL` as a backend secret. Use a direct or session-pooler connection and encrypted transport for a managed database.
2. Deploy the repository root as a Docker build using [backend/Dockerfile](backend/Dockerfile). For Railway, set `RAILWAY_DOCKERFILE_PATH=backend/Dockerfile`. Set `APP_ENV=production`, `DEMO_MODE=true`, and the exact Expo and Next.js HTTPS origins in `ALLOWED_ORIGINS`. Configure a pre-deploy step from the image working directory with `python -m alembic upgrade head && python -m app.seed`. Configure `/ready` as the health-check path. The image binds to `0.0.0.0` and the hosting `PORT`.

~~~sh
docker build -f backend/Dockerfile -t ciclolocal-api .
docker run --rm --env-file /secure/path/backend.env ciclolocal-api python -m alembic upgrade head
docker run --rm --env-file /secure/path/backend.env ciclolocal-api python -m app.seed
~~~

3. Import the monorepo in Vercel with `apps/web` as the project root. Set `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_MOBILE_URL` to the published HTTPS origins before building. Install from the monorepo lockfile and use the web workspace build. The static export is `apps/web/out` and can also be deployed to a static host.
4. Build the independently hosted app with `EXPO_PUBLIC_API_URL` and `EXPO_PUBLIC_SITE_URL` set to the HTTPS origins. From the repository root run `npm run build -w @ciclolocal/mobile`. Publish `apps/mobile/dist` independently. On Vercel, use a second project rooted at `apps/mobile`, the Other framework preset, `npm run build` as the build command and `dist` as the output directory. Include shared source files from the monorepo root. If using an Expo Hosting project, link the app to its Expo project before running `eas deploy --prod` from `apps/mobile`. The optional APK uses `eas build --platform android --profile preview`. Verify organizer acceptance of the phone delivery method.
5. From a phone on cellular data or another network, open both public frontend URLs in a fresh browser. Check both plan flows and keys after reload. Record tested URLs and observed results in [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md).

This repository currently records local verification. Public account access and an off-network phone test are pending. The team should confirm hosting limits and APK feasibility using its accounts.

[Expo web publishing](https://docs.expo.dev/guides/publishing-websites/) · [Vercel monorepo deployment](https://vercel.com/docs/monorepos) · [Railway pre-deploy command](https://docs.railway.com/deployments/pre-deploy-command) · [Next.js static export](https://nextjs.org/docs/app/guides/static-exports) · [Alembic migrations](https://alembic.sqlalchemy.org/en/latest/tutorial.html)

## Demo data and deletion

Use fictional inputs only. Clear the local session and saved key with the reset control in either frontend. The consumer can withdraw a contribution from the saved plan. A plan key works after local reset or on a different device. An operator can remove all demo data by replacing the dedicated demo database. Before any real pilot, define retention, key expiration, access controls and procedures for participant data requests.
