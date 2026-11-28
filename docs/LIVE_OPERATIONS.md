# Live catalogue operations

The public API defaults to live in production. A separate judge environment sets `DATASET_SCOPE=demo` and uses only fictional data. Local setups preserve the existing demo default unless scope is explicit. Never seed a live deployment. A public website build should set `NEXT_PUBLIC_MARKET_MODE=live`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_MOBILE_URL` and `NEXT_PUBLIC_DEMO_MOBILE_URL` as appropriate. Point the live and demo Expo builds at their respective API origins and set `EXPO_PUBLIC_DATASET_SCOPE=live` on the live build to isolate browser storage. Authorize exact origins.

Prototype discovery defaults to the bounded [prototype collector](PROTOTYPE_INGESTION.md). Set `INGESTION_MODE=production` for the reviewed retailer commands below.

## Source approval and first collection

Record public terms, access, authorized redistribution, operator contact, country/currency, attribution, rate limits, and the allowed pages and methods. Each Firecrawl source is configured with up to ten exact reviewed HTTPS product URLs on one host. No generic crawling, map calls, dynamic host discovery, browser automation or automatic reuse of images. The initial smoke should be one permissioned Costa Rican retailer and up to ten pages. A reviewed page file is supplied privately. The following is a structural example with placeholder fields. Use source-specific verified URLs and product evidence.

```json
{
  "id": "operator-source-id",
  "name": "Approved retailer display name",
  "country_code": "CR",
  "homepage": "https://example.org/",
  "terms_url": "https://example.org/terms",
  "reviewer": "Authorized reviewer",
  "reviewed_at": "2026-11-28T00:00:00Z",
  "attribution": "Agreed attribution",
  "notes": "Describe verified collection and publication permission and scope.",
  "acquisition_method": "firecrawl",
  "config": {
    "interval_days": 7,
    "stale_days": 30,
    "max_pages": 1,
    "pages": [
      {
        "url": "https://example.org/products/pads",
        "category": "disposable_pad",
        "expected_name": "Exact reviewed JSON-LD product name",
        "pack_quantity": null,
        "currencies": ["CRC"]
      }
    ]
  }
}
```

```sh
cd backend
python -m app.ingestion.run --register-candidates
python -m app.ingestion.run --sources
python -m app.ingestion.run --review-source /secure/path/retailer-review.json
python -m app.ingestion.run --source operator-source-id --enable
python -m app.ingestion.run --source operator-source-id --max-pages 10 --dry-run
python -m app.ingestion.run --source operator-source-id --max-pages 1 --network-dry-run
python -m app.ingestion.run --source operator-source-id --max-pages 10
python -m app.ingestion.run --history
python -m app.ingestion.run --stale
```

Set `INGESTION_ENABLED=true` and supply `FIRECRAWL_API_KEY` only for the network and apply commands after approval. Offline dry-run plans eligible, enabled URLs without credits or a catalogue/audit write. Network dry-run attempts bounded live requests and writes an audit record. It validates without publishing catalogue changes. Apply appends accepted observations transactionally. Manual runs with `--source` bypass the due-date gate. For routine runs omit it. A failed page remains due. A source with every configured page validated advances to its next interval.

A preflight checks public DNS and makes a restricted HEAD request using a pinned public IP, original host and TLS name. Redirecting or unavailable origins stop before the paid call. Revalidate returned provider URLs and status. A change between HEAD and scraping can still affect what Firecrawl itself fetches. An out-of-scope or ambiguous response is never accepted. Extraction requires an unambiguous JSON-LD product and offer, approved name/category, explicit currency and decimal price. Unknown pack quantities and charges remain unknown. Use authorized CSV if provider metadata is absent or permission does not allow webpage collection. Each rejected item records the reason and approved URL in a private audit, without retaining raw pages.

One sequential job, at most two attempts per page, four-second connect and eighteen-second client timeout, a bounded response and an eight-minute job deadline protect the batch. Per-attempt estimates are reserved in the audit before the paid request. Estimates and provider-reported usage are separate. The larger of each run's estimated and reported total counts against the UTC daily and monthly limits. Defaults reserve two estimated credits per attempt with caps of 30 per day and 150 per month. These are configuration values, not a billing quote or guarantee. Review the account plan and observed metering before enabling. Retain operational audit for at least the current billing month so credit limits remain enforceable. Disable with `--disable`; revoke permission and public eligibility with `--revoke`.

### Authorized file fallback

Use `manual_csv`, `licensed_file` or `authorized_api` instead of `firecrawl` in the source review and omit `config`. Follow the existing catalogue template and add `country_code`, optional `locality_id`, `coverage_scope`, `price_amount`, `mandatory_fee_amount`, `delivery_fee_amount`. Keep required legacy columns present, and use empty CRC fields for non-CRC currencies. Operator input must have documented redistribution permission.

```sh
python -m app.catalogue.import_csv --scope live --source operator-source-id --file /secure/path/reviewed.csv --dry-run
python -m app.catalogue.import_csv --scope live --source operator-source-id --file /secure/path/reviewed.csv --apply
```

Approved Firecrawl configurations can also include branch-directory pages. Follow the independent evidence, country and explicit branch identity rules in [branch geography](GEOGRAPHY.md) before using any branch authorization.

## Scheduled collector

Reuse the root build context and `backend/Dockerfile` for a separate Railway collector service. The API runs continuously. The collector start command is `python -m app.ingestion.run` and must exit when complete. Set the cron to `0 12 * * *` (12:00 UTC, 06:00 Costa Rica) only after the approved source and capped smoke have been verified. Set the collector secrets separately, point to the already migrated live project and give the job no public domain. Keep only one scheduler enabled. Verify actual job exit, audit status, ingest counts and estimated/reported credit usage with `--history`. No scheduler was configured or observed in the current session. [Railway cron jobs](https://docs.railway.com/guides/cron-jobs) · [Firecrawl v2 Scrape](https://docs.firecrawl.dev/api-reference/endpoint/scrape) · [Firecrawl pricing](https://www.firecrawl.dev/pricing)

## Places, community and inquiries

OpenStreetMap data and its monthly geography service are configured independently of Firecrawl. See [OpenStreetMap operations](OPENSTREETMAP.md). Set backend-only `GOOGLE_PLACES_ENABLED=true` and `GOOGLE_PLACES_API_KEY` after Places API (New) is enabled and a restricted key and account quotas are approved. Personal budgets, raw chat and product selections are excluded from Places requests. The local gazetteer supplies search and approximate device location. Google supplements locality suggestions when the local search is empty. Only independently matched locality IDs can be saved. Nearby lookups use the selected locality center rather than device GPS, transmit only geographic inputs, and display transient potential retailers with Google Maps attribution and unknown availability. Verify Google terms and required public notices before enabling. [Places Autocomplete](https://developers.google.com/maps/documentation/places/web-service/place-autocomplete) · [Nearby Search](https://developers.google.com/maps/documentation/places/web-service/nearby-search) · [Places policies](https://developers.google.com/maps/documentation/places/web-service/policies)

For a genuinely active community program, first review an authorized source and then review a JSON file matching the OpenAPI `Resource` schema. Supply the source and verification date, country, optional public locality, organization, program name, verified public URLs, cost type, products, eligibility, distribution method and documented dates/schedule. Historical, stale, future and pending records stay out of the directory. Use the partnership form to submit corrections. Do not disclose sensitive addresses or personal contacts.

```sh
python -m app.ingestion.community_admin --source operator-source-id --review-program /secure/path/program.json
python -m app.ingestion.community_admin --withdraw-program public-program-id
python -m app.ingestion.community_admin --inquiries
```

The last command requires the private database connection and prints optional personal contact details. Run it only from an authorized staff terminal, never in shared deployment logs or CI. Public submission has size validation, consent, a form trap and a per-process rate cap. Before opening the hosted pilot, assign authorized inquiry operators, confirm a retention and deletion policy and incident response, and configure host-level rate limits for multiple instances. A suggested operational review point is 90 days for resolved inquiries, subject to the team's approved policy. The form records the consent notice version. Live consumer demand collection remains disabled until privacy governance is approved. Reviewed and released aggregate files remain an optional live market input.
