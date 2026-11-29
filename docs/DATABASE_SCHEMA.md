# Database schema and migration

The application uses the existing PostgreSQL database through SQLAlchemy. Alembic owns the schema. An HTTPS Supabase project URL and Data API key cannot authenticate a PostgreSQL migration. The configured project is recorded as `https://[redacted].supabase.co`. On November 28, 2026, the configured Supabase PostgreSQL 17 database was confirmed through its session pooler. Its public schema had no existing tables. Alembic applied revisions 0001 through 0004 and verified the head, schema and access controls. Revision 0005 subsequently added retailer branches, distribution locations and PostGIS. All existing records and counts were retained. The hosted listing, retailer, program, plan and demand tables were empty at verification.

## Revision 0010

Adds `market_research` with country and evidence-kind constraints, a stable observation key and a country-kind index. Row-level security is enabled and direct `anon` and `authenticated` table reads are denied. The migration leaves existing retail, geography, programme and demand records intact. Downgrade requires exporting and moving the populated research first. The configured Supabase database was verified at 0010 with no new upgrade operations. [Regional data and importer](REGIONAL_MARKET_RESEARCH.md)

## Revision 0008

Adds the private semantic decision queue and scope-bound product and variant membership. Composite foreign keys point at existing records and the audit decision. Indexes support pending work and canonical membership lookups. RLS is enabled and standard Data API roles lack access. The migration adds tables without rewriting catalogue rows. The configured project is at 0008 and Alembic reported no schema drift. [Foemi reconciliation](FOEMI_RECONCILIATION.md)

## Revision 0007

Adds the internal `preview` scope to catalogue checks and currency and country constraints. The source namespace and staged listing check prevent production publication. Adds source collection evidence, commercial reuse status and audit operation. `catalogue_prototype_pages` is a private, RLS-protected queue joined to the scoped source. Holds, dates and independently parsed facts keep discovery separate from verified observations. The existing product, retailer, price, stock, location and community tables retain their relationships. [Prototype operations](PROTOTYPE_INGESTION.md)

## Revision 0006

Adds the OSM source namespace, license and snapshot timestamp to `catalogue_sources`. Adds `osm_type`, `osm_id`, `osm_kind`, `osm_position`, `osm_snapshot_at` and `osm_active` to `catalogue_retailer_locations`. A scoped OSM identity unique constraint and geographic export index support repeatable imports. Existing PostGIS indexes cover OSM positions. A listing check excludes `osm-*` sources. `osm_geocoding_cache` is private, RLS-protected and accessible through the SQL service only. It retains a hashed public locality lookup, canonical match and TTL. The existing lease table coordinates Nominatim across replicas. A forward repair preserves stored evidence. [Operations and tests](OPENSTREETMAP.md)

## Revision 0004

The chain is `0001 → 0002 → 0003 → 0004`. The upgrade preserves the demo and research rows, product identities, earlier price observations, routes and stored recovery tokens. Legacy session and plan rows default to `demo`. The 0002 backfill binds tables from the revision it is running against, so later ORM defaults cannot alter older migrations.

| Physical tables | Scope, keys and evidence |
| --- | --- |
| `catalogue_sources` | Composite `(dataset_scope,id)`. Adds `country_code`, `enabled`, `collector_config`, `next_due_at`, `last_success_at`. Due-source index. Existing review, acquisition, permission, attribution and terms fields govern publication. |
| `catalogue_products`, `catalogue_variants`, `catalogue_retailers` | Same scoped keys and product, variant, GTIN and retailer relationships. Live joins use the complete composite key. |
| `catalogue_listings` | Adds `locality_id` from the public gazetteer and `coverage_scope`. Adds public scope/country/status index and permits the seven Central American countries in live scope. Existing `region_id` remains a sample-region reference in demo. |
| `catalogue_price_observations` | Append-only normalized rows. Adds `price_amount`, `mandatory_fee_amount` and `delivery_fee_amount` as numeric(16,4), with original currency and existing observation, ingestion and correction fields. Legacy integer CRC fields remain null when a compatible projection cannot be made. |
| `catalogue_availability_observations` | Append-only observed stock, with scoped listing/source reference and unique listing/timestamp. The listing's stock fields are a projection of the latest known dated observation from the importer. A failed fetch or unknown observation cannot overwrite a good observation. |
| `catalogue_import_batches`, `catalogue_duplicate_candidates` | Existing validated file audit and canonicalization review, scoped by dataset. |
| `catalogue_ingestion_runs`, `catalogue_collector_leases` | Standalone collection run status, timestamps, approved page references, outcome counts and separate estimated/reported credits. The singleton lease coordinates collectors across manual and scheduled runs and expires after a crash. |
| `demo_sessions`, `saved_plans` | Legacy table names. Adds server-selected scope to both. Existing token digests and idempotency identities remain. Recovery checks plan scope plus token. |
| `community_programs` | Scoped reviewed record with a composite source FK. Country, optional public locality, costs, source/contact URLs, products, eligibility, distribution method, verification and effective dates. |
| `partnership_inquiries` | Live operations inbox. UTC receipt date, supplied name, organization, work email, country, partner type, message, and notice version. No public list or retrieval API. |
| `catalog_records`, `demand_signals`, `demand_releases` | Existing fictional fixtures, revocable sample events and sealed aggregates. Live market reads reviewed aggregate inputs and never consumes these synthetic request rows. |

PostgreSQL enables RLS on application tables and revokes public and standard Data API role privileges. No policies grant those roles access. The existing SQL service should use a direct/session role that owns the application tables or a reviewed dedicated server role. Verify the runtime identity before upgrade. Keep operator DSNs server-side. Keep backups, monitor scoped table counts, and use a forward repair or reviewed backup restore if needed. Revision 0004 deliberately rejects a destructive downgrade.

## Revision 0005

- Adds `catalogue_retailer_locations` and `community_distribution_locations`. Adds the nullable `catalogue_listings.retailer_location_id` composite foreign key and its index. Distribution sites reference the program in the same dataset and country. Retailer branches reference the existing scoped retailer organization.
- Adds country and coordinate/provenance checks, unique external and Google identifiers per owner, and B-tree indexes for country and area lookups. The GiST indexes use the derived SRID 4326 geography point in the installed PostGIS namespace. Both new tables use RLS and deny Data API role access.
- Preserves the existing region and locality evidence. Only explicitly recorded historical branch references become linked branch records. The migration does not infer addresses, verification dates or coordinates.
- The migration runs online so it can inspect extension availability and backfill recorded location references. Review the [revision](../backend/alembic/versions/0005_retailer_geography.py) before running. The existing hosted Supabase PostgreSQL 17 project enabled PostGIS 3.3.7 in `extensions`. Installations without PostGIS use portable distance calculation.
- The Alembic comparison excludes the two custom expression indexes and the PostGIS-owned spatial reference table. Verify the indexes independently after upgrades. See the [geography contracts](GEOGRAPHY.md).

## Hosted preflight and upgrade

In Supabase, verify that backups are available and that the DSN is for the configured project. Put the direct connection or session pooler (port 5432) into local ignored environment configuration or the hosting secret manager. Set `DATABASE_URL` for runtime, `MIGRATION_DATABASE_URL` only if a separate DDL-compatible connection is needed, and retain `SUPABASE_URL` for project matching. For hosted execution, never substitute a different project or blindly stamp the revision. Passwords containing special characters must be percent-encoded.

```sh
cd backend
python -m alembic current
python -m alembic heads
python -m alembic history
python -m alembic upgrade 0003:0004 --sql
python -m alembic upgrade head
python -m alembic current
python -m alembic check
```

In PowerShell, run the command with the repository interpreter directly from `backend`.

```powershell
& '..\.venv\Scripts\python.exe' -m alembic current
```

If the Supabase pooler reports `password authentication failed`, check the project's PostgreSQL database password in the DSN, and URL-encode special characters before saving it. A Supabase HTTP API key is a separate credential.

Before upgrade, record application table counts privately for any tables that already exist. After upgrade, compare counts, verify legacy scope, protected tables and price constraints, and require `/ready` to return 200. If the configured database contains tables without matching Alembic history, inspect and reconcile that schema first. Review SQL against the actual recorded revision. The specific offline range above is useful if the current revision is 0003.
