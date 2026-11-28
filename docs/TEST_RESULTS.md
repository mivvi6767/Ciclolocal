# Observed test results

Date: 2026-11-27, Toronto. Environment: Windows, Node.js 22.23.5, Python 3.13.18, PostgreSQL 17.12, Chromium via Playwright. Local test AI was disabled except for mock cases.

## Checks run

| Check | Command or method | Observed result |
| --- | --- | --- |
| PostgreSQL migration | From backend, `python -m alembic upgrade head`, then `python -m alembic check` | Applied revision 0001 and reported no new upgrade operations. |
| Fictional fixture seed | From backend, `python -m app.seed` twice | Both runs succeeded. Unit test confirmed record counts stay constant on repeated seeding. |
| API liveness and readiness | GET http://localhost:8000/health and GET http://localhost:8000/ready | HTTP 200 and the expected status bodies. |
| Backend | From backend, `python -m pytest -q` | 10 passed. FastAPI emitted Starlette's HTTPX TestClient deprecation warning. |
| Backend lint and format | From backend, `python -m ruff check app alembic tests` and `python -m ruff format --check app alembic tests` | Checks passed. 30 files already formatted. |
| TypeScript | `npm run typecheck` | Both frontend workspaces passed. |
| Production exports | `npm run build` | Expo web in `apps/mobile/dist`, Next.js home and business site in `apps/web/out`. |
| Browser acceptance | Serve both output directories separately and run `npm run test:e2e` with the PostgreSQL API running | 5 passed. |
| Impeccable detector | `impeccable detect --json apps/web/src/theme/globals.css apps/web/src/ui apps/mobile/src/ui` | No findings. |
| UI replacement | Adjusted the mobile pale-surface token and replaced the inline listing facts with a responsive facts layout | Frontend typechecks, builds and workflow tests passed with API schemas and feature controllers unchanged for this UI change. |

## Coverage

- Matching covers pack totals, disposable preference, reusable care, delivery constraints, stale inventory, unknown prices and stock, and an honest no-match. The browser test simulated a failed save, confirmed the draft was retained, and completed the retry.
- An iPhone-sized browser context saved and reopened a consumer plan after reload, then recovered it with ID and access key in a fresh context. It deferred consent, opted in, and withdrew using the recovered plan. The tests also checked the English toggle and the no-key manual fallback.
- API tests cover plan key scoping, role enforcement, idempotent saves and demand retries, synthetic subgroup suppression, sealed releases and contribution deletion. The configured AI test used a custom loopback Chat Completions endpoint and model. Unsupported response mode, malformed output, disabled mode and timeout were exercised without an external AI account.
- The business browser flow filtered a sample report, compared lots, rejected unreviewed examples, showed unknown landed cost, and saved and reopened a proposal after reload and in a fresh context. API tests checked unit conversions, incomplete costs and multi-lot totals.
- Chromium checked accessible names, keyboard focus, overflow and axe WCAG A/AA rules at 390 and 1440 CSS pixels for the supplied routes. Browser screenshots were generated locally in ignored test output. A dedicated screen reader session was outside this verification.

## Deployment verification pending

The checks used independent loopback URLs for the website, consumer app and API. Public HTTPS URLs, an off-network physical phone check, an Android distribution build and a live hosted AI provider are pending. The setup and verification sequence is in [README](../README.md).

## Release rehearsal

- On 2026-11-27, reran `npm run test:e2e` against the live local PostgreSQL API and both production exports. All 5 tests passed again, including the ₡300 no-match flow, sourcing comparison and saved-plan recovery.
- A FastAPI TestClient run used `Settings(app_env="production", allowed_origins="https://mobile.ciclolocal.test,https://web.ciclolocal.test", ai_enabled=False)` against local PostgreSQL. Liveness and readiness passed, both HTTPS origins passed POST preflights, a loopback HTTP origin was rejected and the API returned `Cache-Control: no-store`. The `.test` names were test inputs to the origin allowlist.

## Homepage language switch

- `npm run build` and `npm run typecheck` passed for both frontends. The Next.js export includes `/`, `/en/` and `/negocios/`.
- `npm run test:e2e` passed all 6 tests. The new case covers both homepage languages, document language, app launch, and language retention after refresh. Both homepage languages passed Chromium keyboard, overflow, and axe checks at 390 and 1440 CSS pixels.
- A separate Chromium check confirmed that the English consumer app links back to the English homepage. Impeccable reported zero findings on changed UI files.
