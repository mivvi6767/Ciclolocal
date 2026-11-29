# Prototype Firecrawl ingestion

The operator collector defaults to `INGESTION_MODE=prototype`. It starts with an empty retailer database, discovers public leads through Firecrawl Search, and stages the evidence in the existing catalogue database under an internal `preview` scope. `INGESTION_MODE=production` uses the reviewed source workflow and its source-specific rights, URLs, currency and validation requirements. Production cannot publish the preview dataset or open preview consumer plans.

## Import reviewed publisher evidence

Use the reviewed-manifest path when the operator has checked the publisher's robots directives and terms and has factual product or programme evidence. The importer validates the source, date, currency, product, pack and availability fields and projects the data through the existing preview catalogue. Leave location or availability null when the evidence supplies neither. The same manifest can be replayed without creating duplicate price observations.

From `backend`, activate the project virtual environment and run the first command to validate and roll back. The second command commits the validated manifest.

~~~sh
python -m app.catalogue.import_preview ../data/catalogue/2026-11-28-preview.json
python -m app.catalogue.import_preview ../data/catalogue/2026-11-28-preview.json --apply
~~~

Alembic 0009 permits reviewed sources in the existing preview namespace. The manifest preserves product URLs, checked catalogue and terms URLs, price observations, quantities and documented programme references. Publish current assistance only after independent verification. Use the existing fictional and commercial scopes for their respective audiences.

## Populate the regional catalogue locally

Activate the project virtual environment and run this from `backend`.

~~~sh
python -m app.ingestion.populate
~~~

The command uses the configured Supabase database and Firecrawl key. It uses prototype mode and requires `INGESTION_ENABLED=true` for collection. It checks the Firecrawl account balance and shares one budget between regional product search, assistance search and page collection. The effective cap is the smallest of `--max-credits` (default 30), available account credits and the unused local daily and monthly caps. The local daily cap resets at midnight UTC. `--dry-run` reads the database and plans work without Firecrawl calls.

The command saves search outcome fingerprints and pending pages between invocations. It rotates through English and Spanish discovery queries for all seven countries, prioritizes under-searched countries and holds functional query URLs for review. It can import multiple same-origin structured offers from an eligible catalogue page, retain publisher variant prices and availability, and queue additional observed product links for their own access checks. The worker stores the evidence page alongside catalogue-derived products and sends bounded normalized facts to the configured semantic worker. AI outages leave pending work and permit deterministic collection. Verified commercial and fictional demo data remain in separate scopes.

Use `--max-credits 8 --max-queries 2 --max-pages 2 --ai-calls 1` for a small live run. The JSON summary reports the effective budget, input and output counts, country coverage and review outcomes. See [Firecrawl credit usage](https://docs.firecrawl.dev/api-reference/endpoint/credit-usage) and [observed collection results](TEST_RESULTS.md).

## Run a bounded collection

From `backend`, configure the existing live database connection and Firecrawl key. Use `DATASET_SCOPE=live` for the operator process and `INGESTION_ENABLED=true` for paid work. Migrate before running the worker.

```sh
python -m alembic upgrade head
python -m app.ingestion.run --dry-run
python -m app.ingestion.run --job all --max-queries 9 --max-pages 6 --max-credits 30
python -m app.ingestion.run --job collect --max-pages 6 --max-credits 12
python -m app.ingestion.run --sources
python -m app.ingestion.run --history
```

The dry run reports the plan without network calls. A paid `all` run discovers pages and checks the queue. Use `collect` to resume with previously discovered pages. Use `--source <preview-source-id> --revoke` to hold a prototype source and its projections. The global daily/monthly caps and per-run cap apply together. The existing `INGESTION_MAX_PAGES` and prototype cap are both enforced. The same database lease serializes paid production and prototype runs. Request reservations and provider-reported credits are recorded separately. The bounded initial run uses at most 20 search requests and 30 scraped pages. Personnel can select a country to follow up on a gap.

The collector generates public English and Spanish search phrases using country, city and product words. Deterministic queries and factual classification run without an AI dependency. Some optional site hints accelerate focused discovery. NGO leads come from separate assistance and distribution searches. Search titles are leads. Retailer identity, products, availability, assistance and geography require evidence in the source page or its public metadata. Discovery stores source and retailer candidates even when collection is held.

## Spur semantic processing

Use the same live database connection as the collector with `DATASET_SCOPE=live`. Configure `AI_ENABLED`, `AI_BASE_URL`, `AI_API_KEY`, `AI_MODEL` and `AI_TIMEOUT_SECONDS` as backend settings. Spur's OpenAI-compatible API root is `https://ai.spuric.com/v1`. The configured `spur-glm-5-3` appeared in the authenticated model registry and returned a short completion with the 50-second timeout. Structured worker acceptance is tracked separately. [Spur inference documentation](https://ai.spuric.com/docs)

~~~sh
python -m app.ingestion.semantic --scope preview --stage product --max-calls 1 --dry-run
python -m app.ingestion.semantic --scope preview --stage match --max-calls 1 --dry-run
python -m app.ingestion.semantic --scope preview --max-calls 5
~~~

The scheduled worker checks newly collected products, public source metadata and close product pairs. Run `python -m app.ingestion.run --job materials --country CR --max-queries 1 --max-credits 2` for a separate, private batch of material-supplier leads. Index titles and URLs enter the same source review queue. Verified supplier profiles, lots and attributes still require independent source evidence and a material review. It validates structured decisions and persists the source evidence, model, outcome and uncertainty. Exact source identities and scoped database constraints keep ingestion idempotent. High-confidence equivalence still requires matching published facts. Uncertain cases remain in the review queue, and link conflicts preserve both product records. Production identity reconciliation requires reviewed evidence. The capped worker retries pending provider work on later runs. The targeted country discovery job can also ask Spur for one bounded additional query. Firecrawl credit caps and all source checks still apply.

Semantic dry-run can call Spur but rolls back catalogue and decision changes. Each run rechecks queued product and variant evidence against the current catalogue projection. When source restrictions or facts change, the worker keeps the old decision for audit and skips sending its evidence. Provider failures exhausted under a previous model can receive a fresh bounded attempt under a newly configured model. Review decisions caused by conflicts or invalid evidence retain their prior status.

For a worker with a provider that supports JSON-object responses, set `AI_STRUCTURED_OUTPUT=json_object`. The worker validates that output against its own stage-specific schema and checks every evidence reference. During the local GLM checks, the 800-token prompt-JSON configuration produced no accepted worker output. A bounded comparison with JSON-object mode and `AI_MAX_OUTPUT_TOKENS=1800` returned a validated result for a synthetic same-variant example. Use `AI_MAX_RETRIES=0` when measuring one provider request per decision.

For a one-page price recheck, use `--job prices --country <code> --refresh-preview-page <id> --max-pages 1 --max-credits 2`. First run the same command with `--dry-run`. The page must have a previously successful permitted preview collection. It passes the same site and path checks on the recheck. Stable source identities preserve offers, and new successful snapshots append price observations.

## Access checks and evidence

For each selected page, the worker checks the public robots directives for its crawler, Firecrawl and the wildcard group. It checks accessible terms linked by the publisher, blocks detected restrictions, and keeps ambiguous or inaccessible sources on hold. A public HTTPS preflight rejects redirects for product pages, authentication, rate limits and denied access. It pins public DNS and validates the hostname on direct requests. Firecrawl uses the basic proxy and receives only the checked exact URL. Large responses and unexpected provider URLs are rejected. Search and single-page Scrape suit this path-specific check. Broad Map, Crawl and Batch Scrape would require verifying the policy for every requested URL. A blocked source does not prevent checks on other candidates. [Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309.html) · [Firecrawl Search](https://docs.firecrawl.dev/api-reference/endpoint/search) · [Firecrawl Scrape](https://docs.firecrawl.dev/api-reference/endpoint/scrape)

Prototype evidence uses factual public structured markup, including explicit variant prices and orderability in Shopify storefront metadata. The worker stores product names, brand, category, explicit pack counts, variant and SKU or barcode where present, explicit original currency and price, retailer, source URL and dates. Unavailable values stay null. Page evidence includes the collection policy and commercial reuse status. Publisher descriptions, product images and raw HTML are excluded. The original observation is preserved when a refresh fails. Independently sourced addresses are stored when a physical seller supplies an explicit address. A match to an existing OpenStreetMap object requires a publisher reference and matching country, street and locality. It is provenance only. OpenStreetMap remains the primary map source, and its ODbL layer stays separate. Online availability remains an online-only dated observation. [OpenStreetMap runbook](OPENSTREETMAP.md)

A community programme with explicit structured programme evidence stays pending. Historical dates, public organization and location references, available eligibility wording and product category are recorded where present. Other results remain discovery leads. The preview distinguishes pending suggestions and historical programmes from the verified distribution directory. Personal contact details are excluded.

Commercial reuse stays unreviewed unless established through the production review workflow. Before a commercial release, verify the publisher's collection and republication terms, the source identity, regional coverage, price and availability semantics, required attribution and sensitive programme information. Use reviewed API feeds, licensed files or documented retailer partnerships where appropriate. Prototype facts require independent production review and intake.

## Enable the preview and schedule jobs

Set `PROTOTYPE_CATALOGUE_ENABLED=true` on a dedicated prototype API with `DATASET_SCOPE=live` and prototype mode. The demo retains fictional inventory. A production API stays on the reviewed catalogue even if the preview flag is present. The client reads stored evidence through FastAPI. It labels prototype observations, links to dated retailer sources and shows online-only availability. The guide uses same-country stored catalogue examples alongside reviewed education, with no raw scraped text passed to the AI provider. Preview sessions and plans are isolated. Use different app origins for preview and production storage.

| Job | Railway config | UTC default |
| --- | --- | --- |
| Find retailers and product pages | `/deploy/railway/firecrawl-discover.toml` | Monday at 12:00 |
| Collect new product records | `/deploy/railway/firecrawl-products.toml` | Tuesday and Thursday at 12:00 |
| Assess source and catalogue identity | `/deploy/railway/firecrawl-semantic.toml` | Daily at 13:00 |
| Update prices | `/deploy/railway/firecrawl-prices.toml` | Wednesday at 12:00 |
| Refresh online availability | `/deploy/railway/firecrawl-availability.toml` | Friday at 12:00 |
| Discover and check assistance programmes | `/deploy/railway/firecrawl-community.toml` | Saturday at 12:00 |
| Update retailer map geography | `/railway.osm.toml` | Second day of each month at 07:00 |

Use one private Railway service per job with the repository root as build context and the matching config path. Supply the live DSN and the intended caps in service secrets. Run once manually and verify the exit and audit before activating cron. The geography job uses OpenStreetMap extracts and needs no Firecrawl key. [Railway scheduling](https://docs.railway.com/cron-jobs)
