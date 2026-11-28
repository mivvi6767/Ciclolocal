# CicloLocal — Costa Rican Menstrual Product Catalogue

Version 1.1 | 2026-11-28 | Implementation addendum to root `spec.md`

## 1. Instructions to Codex

Implement this specification inside the existing CicloLocal repository. Read the current root `spec.md`, `AGENTS.md`, `docs/WORK_LOG.md`, `docs/SPEC_DEVIATIONS.md`, README, existing migrations, API contracts and tests first. Save this document as `docs/CATALOGUE_SPEC.md`. Preserve existing work and API compatibility. If no Git repository exists, initialize one at the project root (`git init -b main`); never create a nested repo or push without authorization. Log WHAT, HOW and WHY before coding and at each milestone. Log all deviations from either specification separately in `docs/SPEC_DEVIATIONS.md`. Update the work log, data dictionary, API documentation, tests and handoff at completion. Do not claim data collection, deployment or successful tests that did not happen.

This addendum extends the existing product/listing models and `/api/v1/products` endpoint; do not build another backend or replace the root spec. Where a new field or category extends the baseline, document the versioned contract change. Follow existing repo conventions; suggested paths below are not a reason to restructure working code.

> The [live catalogue revision](LIVE_CATALOGUE_SPEC.md) extends this addendum with Central American currencies, reviewed publication, bounded ingestion and community access. The historical CRC-only CSV contract remains valid for demo and research.

## 2. Goal and scope

Build a source-attributed, normalized catalogue of menstrual products and price observations relevant to Costa Rica. It must support affordable, preference-led product discovery, deterministic recommendations and eventually demand/supply analysis. The consumer experience remains free and independent of AI availability. Sustainability is optional. Menstrual hygiene access under SDG 6 Target 6.2 is primary. Suitable reuse and responsible sourcing support SDG 12 Target 12.5. The catalogue provides project-level discovery and workflow data. Official sanitation and handwashing measures and actual waste reductions require separate evidence. See DEV-004 and DEV-005.

**P0:** source registry; canonical products and pack variants; retailer/access-channel listings; append-only price observations; CSV import with validation and dry-run; fictional demo seed; search, comparison and recommendation integration; source/date/unknown indicators; tests and deployment documentation.

**P1:** permissioned retailer/API adapters, reviewed research observations, price history, community distribution records, admin review and export, stale-source monitoring.

**Out of scope:** nationwide real-time stock guarantee, automatic checkout, live scraping without approval, protected-page bypass, customer tracking, training a model on prices, supplier-material catalogue (separate module), population-level demand forecasts.

## 3. Source discovery and permissions

The following are candidate sources from our research discussion, not verified integrations or grants of reuse rights. Inspect current pages, actual schemas, licenses, terms, access limits and data coverage before implementing an adapter. Store findings in `docs/CATALOGUE_SOURCES.md`. If a source is unavailable or permission unclear, record the blocker and use authorized manual input or fictional data; do not invent a feed.

| Source | Intended use | Starting URL |
|---|---|---|
| Walmart Costa Rica | Local retail pack/price observations | https://www.walmart.co.cr/ |
| Precios Costa Rica | Potential multi-retailer comparisons; seek permission/API | https://precioscostarica.com/ |
| AhorraYa | Potential comparison partner; confirm access | https://www.ahorraya.app/ |
| Foemi | Local reusable product research | https://foemicr.com/ |
| Cíclica | Local reusable product research | https://ciclicaoficial.com/ |
| Open Prices | Candidate open dataset; verify Costa Rican coverage, license and schema | https://huggingface.co/datasets/openfoodfacts/open-prices |
| UNFPA Global Supply Catalogue | Institutional procurement benchmarks only | https://globalsupply.unfpa.org/ |
| UNICEF | Product specifications and reviewed guidance, not retail stock | https://www.unicef.org/supply/menstrual-hygiene-products |
| INEC | Affordability context, not SKU-level price feed | https://inec.cr/ |

Foreign datasets may be used for isolated importer tests or research benchmarks if licensed; never relabel foreign prices as Costa Rican. Do not rely on previously mentioned third-party dataset counts or links without checking them. Institutional quotations are not retail offers. No automatic currency conversion for MVP.

Source registry fields: `source_id`, name, homepage, acquisition_method (manual_csv, authorized_api, licensed_file, fictional), license/terms URL, permission_status (approved, pending, rejected), reviewed_at, reviewer, allowed_uses, attribution, refresh_policy, notes. Pending/rejected sources cannot be published. Robots directives and rate limits must be respected where applicable; they do not constitute licensing permission. No bypassing logins, CAPTCHA or anti-bot controls. Do not bulk copy product images or descriptions without rights.

## 4. Strict demo/research separation

The uploaded hackathon guide requires fictional demonstration records. All deployed judge-facing product, inventory, demand and access records must be clearly labelled Sample. Use invented brands/retailers and fictional prices inspired by broad ranges, not exact retailer records presented as fictional. Seed no real private data. Keep actual price research in a separate restricted dataset/environment, excluded from public demo API, seed files and analytics. Do not publish licensed files unless redistribution is permitted. Source citations can appear in public research/evidence pages without presenting them as live stock.

`DEMO_MODE=true` is server-controlled. Clients cannot override dataset scope through query parameters. Prefer separate database/schema and credentials for research ingestion versus deployed demo; if shared in local development, enforce dataset scope on every query, join, cache and export. Tests must demonstrate isolation. Any future live catalogue release requires approval and separate validation. No research ingestion required to run the demo.

## 5. Logical data model (PostgreSQL / SQLAlchemy / Alembic)

Extend existing Region, Product and Listing entities. All IDs strings, dates ISO 8601 UTC, display America/Costa_Rica; country ISO `CR`; currency ISO `CRC`. Monetary values use decimal/integer colones, never binary floats. Maintain original source IDs as strings (including leading zeros). Nullable values mean unknown, not zero or false.

| Entity | Required or conditional fields | Optional fields / semantics |
|---|---|---|
| Source | id, name, acquisition_method, permission_status | terms, attribution, review date, allowed use |
| Product | id, dataset_scope, name_es, category | name_en, brand, manufacturer, reusable, absorbency label, wings, size, source description reference |
| PackVariant | id, product_id | barcode/GTIN, pack_quantity (>0), unit_kind, size, variant label; unknown quantity permitted |
| Retailer | id, dataset_scope, display_name | website, channel (retail, NGO, institution, online), source ID |
| Listing | id, variant_id, retailer_id, dataset_scope, access_type | region_id, store reference, source URL, external ID, pickup/delivery notes, availability, stock_units, availability_observed_at |
| PriceObservation | id, listing_id, source_id, dataset_scope, currency, ingestion_at, import_key | price_crc, observed_at, price_type (regular, promo, subsidized, donated, unknown), promotion conditions/expiry, tax/shipping inclusion, original price text |
| ImportBatch | id, source_id, scope, started_at, status | checksum, counts, rejected-row report, finished_at |
| DuplicateCandidate | id, record IDs, reason, status | reviewer, resolution, canonical link |

Category: disposable_pad, reusable_pad, tampon, menstrual_cup, period_underwear, other. Extend baseline enum compatibly; retain old `other` records. Product type and reusability must agree when known. Absorbency is a manufacturer-stated descriptor, not clinically comparable across brands. Unit kinds: pad, tampon, cup, garment, kit, other. Never divide a kit into presumed components. Availability: in_stock, out_of_stock, unknown; separate from listing publication status. Online listing does not establish branch stock. A null region means unknown or online coverage not specified, not nationwide availability. Zero price is allowed only for explicitly documented free/donated access; eligibility and quantity restrictions must be displayed.

Keep root API `Listing.price_crc`, `pack_quantity`, `verified_at` as backwards-compatible projected fields from the selected observation/variant, not a second conflicting source of truth. Track price verification separately from stock verification. Store append-only observations; do not overwrite historical prices on refresh. Corrections link to superseded observations. Index scope, category, region, variant, source and observed_at. Add unique constraints for deterministic import keys and foreign keys; enforce scope consistency.

## 6. Import format and pipeline

Provide `data/templates/catalogue_import.csv` with UTF-8 header and fictional examples only:

```csv
source_id,external_id,product_name_es,brand,category,variant_label,pack_quantity,unit_kind,retailer,region_id,price_crc,currency,price_type,availability,observed_at,availability_observed_at,source_url,access_type,dataset_scope
sample-seed,001,Toallas día muestra,Marca Demo,disposable_pad,Normal,20,pad,Tienda Demo,sample-santa-cruz,1560,CRC,regular,unknown,2026-11-27T12:00:00Z,,,retail,demo
```

Implement a CLI using existing backend conventions, e.g. `python -m app.catalogue.import_csv --file ... --source sample-seed --scope demo --dry-run` and explicit `--apply` for writes. No public unauthenticated import endpoint. Source and scope must match authorized operator configuration; CSV rows cannot override them. Dry-run outputs accepted/rejected/duplicate counts and row-level errors without database writes. Apply uses transactions, reports partial failures explicitly if supported, and is safe to rerun. Default to rejecting invalid batches before writes; document behavior. Restrict file size, row count and field length. Never execute CSV formulas or embedded content; escape formula-leading cells in exported CSV. Keep raw import files out of Git unless licensed and safe.

Pipeline: acquire authorized input → record source/date/checksum → parse → normalize → validate → deduplicate → stage/review → apply → expose dated observations. Preserve original source values and IDs. Missing observation date remains null; ingestion date is not observation date. Parse CRC strings explicitly for known locale formats (`₡1.560` versus `₡1,560`); ambiguous values go to review, not guessed. Reject negative prices, nonpositive pack counts, invalid timestamps/currencies and inconsistent product type. Do not convert USD into CRC automatically. Validate barcode checksums when supplied; never infer a GTIN.

Identity: prioritize trusted GTIN + variant/pack agreement; otherwise exact normalized brand/name/category/variant/pack candidate matching. Source external ID is scoped to source/retailer. Accent-insensitive search is allowed, not destructive normalization of displayed names. Fuzzy matches create review candidates only; do not silently merge different pack sizes, absorbencies or variants. Stable observation key uses source/listing/external observation ID or normalized content + observation timestamp; identical reimport must not create duplicates. Distinct dated observations retained. Unknown-date observations use stable input row identity; no artificial time series.

## 7. Demo seed and data quality

Target 100 fictional product variants (40 disposable pads, 20 reusable pads, 15 tampons, 15 cups, 10 underwear) across fictional retailers and Guanacaste demo regions (Santa Cruz, Nicoya, Liberia, Tamarindo). This is a target, not a blocker: a diverse 25–40 variant vertical slice is preferable to delaying deployment. Include multiple pack sizes, comparable offers, affordable/unaffordable examples, out-of-stock, stale, unknown-price, unknown-quantity, online-only, donation restrictions, and no-match cases. Provide a deterministic, idempotent seed command and a manifest with counts, seed version, fixed reference dates, fictional status and generation method. Seed dates should exercise fresh/stale tests; make clock injectable for tests. Do not auto-reset shared database on startup. Material listings and synthetic demand signals are separate existing fixtures.

## 8. Price and accessibility rules

- Pack price is the amount paid for the pack; normalized unit price = pack price / known positive pack quantity, using Decimal. Display rounded CRC to at most 2 decimals; compare using unrounded values. E.g. fictional ₡1,560 / 20 = ₡78 per pad.
- Compare like units and product types; no pad-versus-cup per-unit ranking as equivalent value. For a request of 25 pads sold in packs of 20, two packs are required; total budget cost = ceil(25/20) × pack price. Unknown quantity prevents this calculation.
- A cheaper unit price may have a higher upfront cost. Show both; budget match uses total payable cost, not unit price. Unknown shipping/taxes/mandatory charges mark total cost incomplete. Free pickup may be an explicit alternative; do not invent it.
- Promotional prices include conditions and expiry; expired offers are historical, not current. Unknown promo eligibility means not a confirmed price. Current comparison uses latest valid observation, not minimum historical price.
- Configurable 30-day freshness default inherited from root spec; distinguish missing timestamp (unverified), dated stale observation, and fresh observation. Fresh price is not proof of stock; fresh stock is not guaranteed availability. Use separate thresholds if needed and document. Historical research can be retained without appearing as current.
- Confirmed match requires applicable product preference, sufficient known quantity/stock where required, compatible location/access channel, valid price within budget and applicable conditions; unknowns go into a separate 'check availability/price' section. Never equate an unsuccessful search with a regional shortage.
- Reusable product care needs and personal preferences remain primary. No unsupported lifespan, absorbency, environmental benefit or cost-per-cycle assumptions. Show reusable long-term cost only with explicit assumptions and separate from verified pack prices.

## 9. API and UI contracts

Reuse `GET /api/v1/products` with optional `q`, `category`, `region_id`, `max_price_crc`, `reusable`, `access_type`, `availability`, `sort`, `limit`, `cursor`; validate enum/limits, cap page size (100), deterministic tie-break ID. Default to demo scope in deployed demo; support Spanish accent-insensitive search. Return compatible listing fields and additive `pack_quantity`, `unit_kind`, `unit_price_crc`, `price_observed_at`, `availability_observed_at`, `price_status`, `source_label`, `is_sample`, `conditions`, nullable costs and region. Do not silently drop unknowns in unfiltered searches; budget filter may exclude unknown prices from confirmed results and expose them separately in recommendation flow.

Optional P1: `GET /api/v1/products/{id}/listings` and `GET /api/v1/listings/{id}/price-history` with bounded time window, scope enforcement and allowed attribution. Keep `/api/v1/recommendations` deterministic; saved plans reference selected observation IDs and snapshot price/date/conditions so later price changes do not rewrite past plans. Warn when reopening stale results. API errors follow existing structured error format. Update OpenAPI client/types, docs and migration compatibility tests.

Consumer UI: Spanish-first, English toggle; product type/price/location filters, pack and unit prices, availability/last observed, sample badge, source/conditions, accessible unknown and empty states, save/retrieve access plan. No network/price calculation inside visual primitives; presentation is replaceable per root spec. Show retailer/NGO access information without promising inventory or fulfillment. Business dashboard consumes only aggregate opted-in requests and catalogue coverage; do not expose individual profiles. Catalogue gaps are not population demand.

## 10. AI integration

Use existing FastAPI provider-independent OpenAI-compatible adapter (`AI_BASE_URL`, `AI_API_KEY`, `AI_MODEL`, disabled/mock mode). Do not introduce vendor-specific SDK calls into catalogue logic. AI may extract preferences or explain retrieved records, never supply missing prices, stock, product IDs, absorbency or source links. Validate all returned IDs against scoped query results. Deterministic fallback performs the complete search and recommendation without credentials. Treat imported descriptions as untrusted text; never execute embedded instructions. AI cannot approve publication, change prices or ingest records without authorized operator action. No personal menstrual data sent to external providers in demo.

## 11. Deployment and operations

Use current FastAPI/PostgreSQL/Supabase deployment, existing Railway/Vercel/Expo plan; no extra service required. Run Alembic upgrade and explicit seed as release tasks, not destructive startup hooks. Disable research imports in public demo runtime; operator CLI runs in authorized environment. Configuration examples contain placeholders only. Add health/readiness checks as appropriate. Optional scheduled refresh requires source permission, documented rate limit, timeout, bounded retry and backoff; failure leaves old observations dated/stale, never marks them current. Log import IDs/counts/errors, not secrets or personal data. Verify public mobile and website use catalogue via deployed API; no laptop dependency. Record actual URLs and tested commands only when verified.

## 12. Acceptance tests

| Case | Expected outcome |
|---|---|
| Valid fictional import, twice | Same stable IDs and observation counts; no duplicates |
| Dry run | No writes; meaningful report |
| Missing price/pack/date | Null retained, no false affordability/unit price/freshness |
| Invalid/ambiguous CRC or currency | Rejected or review; no silent conversion |
| 20-pack at CRC 1560 | Unit CRC 78; 25 requested costs CRC 3120 before applicable extras |
| Different pack sizes | Separate variants; correct comparison |
| New dated price | Historical record retained; current projection updated |
| Expired promo / stale price | Not confirmed current; visible explanation |
| Unknown branch inventory | Not confirmed available |
| Unknown delivery fee | Total incomplete, not confirmed affordable if delivery required |
| Free NGO listing | Zero only if documented; access restrictions displayed |
| Source permission pending | Publication blocked |
| Research record queried via demo API | Not returned, including by direct ID/history/export or cache |
| AI disabled / hallucinated ID | Deterministic results or validation rejection; no invented listing |
| No match | Honest alternatives or assistance, no fabricated inventory |
| Save failure | Draft retained, retry offered, no false success |
| Fresh phone reload | Persisted plan retrievable with authorized token |

Run pytest, migration upgrade tests, API contract tests, frontend typechecks and accessible mobile smoke tests. Record expected vs observed, commands and limitations in `docs/TEST_RESULTS.md`. Normal, missing-data and failure tests are mandatory. No paid API calls required.

## 13. Implementation sequence and deliverables

1. Inspect current code/Git, log plan and reconcile models/contracts. Add this spec and source registry documentation.
2. Implement migrations, schemas and deterministic comparison helpers with tests.
3. Add CSV template/import CLI, source permission checks and idempotent fictional seed.
4. Integrate search/recommendations and saved snapshots with existing API and typed clients.
5. Wire provisional replaceable consumer catalogue UI, demo data labels and error/unknown states.
6. Verify isolation, tests, deployment and fresh-phone save/retrieve. Document remaining blockers and commit focused changes if possible.

Suggested files: `backend/app/catalogue/` (normalization, importer, query/price helpers), existing models/schemas/routers/services, `backend/tests/test_catalogue_*.py`, `data/templates/catalogue_import.csv`, `data/seed/`, `docs/CATALOGUE_SPEC.md`, `docs/CATALOGUE_SOURCES.md`, existing API/data dictionary/test/work/deviation logs. Use current project layout rather than duplicate existing modules.

Definition of done: working demo catalogue with repeatable import and seed, validated price comparisons, source/date/unknown transparency, isolated research data, working persistent access plan, AI-independent operation, documented tests and reproducible handoff. Real Costa Rican retail integration is a later deliverable unless permission and source validation are actually completed. No claim of national coverage, current stock, impact or verified commercial demand from this catalogue alone.
