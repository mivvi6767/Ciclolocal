# Prototype Firecrawl ingestion

The operator collector defaults to `INGESTION_MODE=prototype`. It starts with an empty retailer database, discovers public leads through Firecrawl Search, and stages the evidence in the existing catalogue database under an internal `preview` scope. `INGESTION_MODE=production` uses the reviewed source workflow and its source-specific rights, URLs, currency and validation requirements. Production cannot publish the preview dataset or open preview consumer plans.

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

The collector generates public English and Spanish search phrases using country, city and product words. Deterministic queries and factual classification run without an AI dependency. The current environment has no verified Spur AI integration. Some optional site hints accelerate focused discovery. NGO leads come from separate assistance and distribution searches. Search titles are leads. Retailer identity, products, availability, assistance and geography require evidence in the source page or its public metadata. Discovery stores source and retailer candidates even when collection is held.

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
| Update prices | `/deploy/railway/firecrawl-prices.toml` | Wednesday at 12:00 |
| Refresh online availability | `/deploy/railway/firecrawl-availability.toml` | Friday at 12:00 |
| Discover and check assistance programmes | `/deploy/railway/firecrawl-community.toml` | Saturday at 12:00 |
| Update retailer map geography | `/railway.osm.toml` | Second day of each month at 07:00 |

Use one private Railway service per job with the repository root as build context and the matching config path. Supply the live DSN and the intended caps in service secrets. Run once manually and verify the exit and audit before activating cron. The geography job uses OpenStreetMap extracts and needs no Firecrawl key. [Railway scheduling](https://docs.railway.com/cron-jobs)
