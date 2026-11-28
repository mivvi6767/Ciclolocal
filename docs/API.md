# Demo API v1

FastAPI exposes [the versioned OpenAPI document](../packages/api-client/openapi.json). [The shared API client](../packages/api-client/src/index.ts) reads generated TypeScript types. Use `Accept-Language: es` or `en` for localized API errors. Marketplace writes and real accounts are outside this demo.

## Endpoints

| Method and path | Body / query | Authorization | Result |
| --- | --- | --- | --- |
| GET /health | — | public | Liveness |
| GET /ready | — | public | Database, schema and fixture readiness |
| POST /api/v1/demo/session | role | public in demo mode | Scoped demo session key |
| GET /api/v1/products | region_id, category | public in demo mode | Fictional regions and listings |
| POST /api/v1/chat | message | public in demo mode | Extraction or manual fallback |
| POST /api/v1/recommendations | preferences | public in demo mode | Confirmed, over-budget, verify-first and community groups |
| POST /api/v1/plans | client_request_id, preferences | consumer session | Saved snapshot and plan key |
| GET /api/v1/plans/{plan_id} | — | consumer plan key | Saved snapshot and optional consent receipt ID |
| POST /api/v1/demand | plan_id, consent=true | consumer plan key | Idempotent contribution receipt |
| DELETE /api/v1/demand/{signal_id} | — | associated consumer plan key | 204 |
| GET /api/v1/analytics/demand | period in YYYY-MM | business session | Region/category groups for one fixed month |
| GET /api/v1/materials | optional material role | business session | Dated fictional lot records |
| GET /api/v1/suppliers | optional region_id | business session | Fictional suppliers |
| POST /api/v1/sourcing | opportunity, material_role, quantity, unit, budget_crc | business session | Eligible, verify-first and excluded lots |
| POST /api/v1/production-plans | sourcing inputs, client_request_id, lot_ids | business session | Saved proposal and proposal key |
| GET /api/v1/production-plans/{plan_id} | — | proposal key | Saved proposal |

A header uses `Authorization: Bearer <key>`. Only the creation response contains a plan key. Authorization scopes consumer plans, proposals, demo roles and demand receipts. Keep successful responses containing keys private. The server records key hashes and uses the submitted owner session key to derive the same scoped plan key on an idempotent creation retry. Reuse the same `client_request_id` for the same body after an uncertain save. Changed inputs require a new ID.

Error shape is `{"error":{"code":"invalid_input","message":"Revisa los datos ingresados."}}`. Common codes include `unauthorized` (401), `forbidden` (403), `not_found` (404), `conflict` (409), `too_large` (413), `invalid_input` (422) and `unavailable` (503). Invalid plan keys and missing plans share a 404. Writes are limited to 16 KiB request bodies. AI has an in-process limit of 30 allowed sample prompts per minute and falls back to the manual form when the limit is reached. Configure edge rate limiting before broadly exposing write routes.

The API only serves sample routes when `DEMO_MODE=true`. Browser origins use an exact allowlist. Cross-origin requests never use cookies. Plan responses use `Cache-Control: no-store`.

## Decision boundaries

Pack affordability uses the whole number of packs required. A current listing, known relevant constraints and a budget are necessary for a confirmed match. Reusable results require an explicit answer about care access. Missing or stale availability, unknown price, and unknown delivery or preference fit remain visible with reasons.

Material comparison uses compatible weight or area units. Estimates include the requested amount and recorded freight, handling and screening charges. Proposals with multiple selected lots split the requested quantity across the lots, with fixed charges per lot. An incomplete estimate remains `null`. A sourcing opportunity must reference a reported cohort.

Demand periods use Costa Rica calendar months. The API returns exact disjoint region/category buckets and supports a single period parameter. The browser filters returned rows without computing totals. Sample baselines and sealed releases are fixed snapshots. Groups below 10 requests are represented by suppressed placeholders with null counts. Reports carry no receipt IDs, plan IDs, raw requests or transcripts.
