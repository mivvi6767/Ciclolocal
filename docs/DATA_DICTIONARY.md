# Data dictionary

The market overview's `current_month`, `research_preview` and `supply_outside_period` are computed response values. The optional guide `offer_note` is an ephemeral review step linked to an eligible offer. Neither the model choice nor the question becomes a saved record. The API assigns a correlation ID per response.

Regional demo research carries `is_sample: true` and a null `source_url`. This evidence is computed for the presentation and can appear in scoped fictional report snapshots. Live research requires source attribution and rejects sample rows.

The analyst's `demand_sources` contains threshold-qualified aggregate request counts by category for the answer's selected period and market. It carries no individual requests. `related_text` is a nullable compatibility field. `ai_usage` carries optional provider-reported completion metadata, including model, completion ID and input, output and total tokens. FastAPI returns these fields with the answer without storing them in market reports or catalogue tables.

`MarketOverview.map_frame` uses public gazetteer geometry for map framing. Supply point fields `latitude`, `longitude`, `address` and `location_source_url` describe an eligible retailer branch. `position_approximate` distinguishes illustrative demo placements. Analyst `filters` echo the normalized market selection used to produce the answer.

## Published market research

`market_research` stores reviewed evidence separate from the catalogue and consumer demand. The stable key combines country, kind, source code, reference period and source URL. Country and kind are indexed and constrained. The application-validated record contains the geographic label, provider, source link, publication or lead status, source reference period, verification date, optional source update date, units, currency, exact decimal amount, bilingual note and limitation, optional reuse terms and a noncommercial restriction. Product and textile supplier leads have separate focus values and omit unverified prices. Supabase row-level security and restricted table grants require access through the business API.

## Canonical catalogue and AI processing

| Entity | Fields | Semantics |
| --- | --- | --- |
| `catalogue_ai_decisions` | dataset_scope, id, stage, target_id, candidate_id, evidence, decision, model, attempts, status, created_at, updated_at | Private work queue and evidence audit. Evidence derives from observed catalogue fields or public source metadata. Stages are product, source and semantic match. Evidence references, relationship and confidence are validated before applying a link. |
| `catalogue_product_membership` | dataset_scope, id, canonical_id, decision_id | Reversible product alias. Original products retain their identity and source associations. |
| `catalogue_variant_membership` | dataset_scope, id, canonical_id, decision_id | Reversible pack alias for equivalent variants. Distinct packs retain separate variant IDs even when they share a product. |
| Public product group | id, representative, variants[].offers | Canonical product, selectable packs and matching retailer offers. The group projection selects one valid current price per offer, with dated observations available from its history route. |


See the [physical schema](DATABASE_SCHEMA.md) for revision 0005 and the scope boundary. Live source review, country, coverage and freshness are independently verified. Prices and charges use Decimal in the original currency. Availability and price history are separate. Programs need manual publication review and a current verification date. Partnership contact information is a private operations record with consent notice version.

Branch and distribution address records, their source evidence and nullable coordinates are described in the [geography data dictionary](GEOGRAPHY.md). The retailer organization and community program remain the parent records.

The [legacy fixture](../data/seed/demo.json) and [catalogue fixture](../data/seed/catalogue-demo.csv) use fictional records. Country is CR, currency is CRC and timestamps use ISO 8601 UTC, displayed in America/Costa_Rica. `null` means unknown. Zero stock and fees can be known values. Zero prices require documented free access. The [seed manifest](../data/seed/catalogue-manifest.json) records fixed catalogue dates and the legacy fixture date policy.

| Entity | Key fields | Units and interpretation |
| --- | --- | --- |
| Region | id, name | Coarse locality, currently Santa Cruz, Nicoya, Liberia and Tamarindo |
| Catalogue source | id, dataset_scope, name, homepage, acquisition_method, permission_status, terms_url, reviewed_at, reviewer, allowed_uses, attribution, refresh_policy, notes | Reviewed source registry. Published demo listings require an approved fictional source with demo use |
| Canonical product | id, dataset_scope, identity, name_es, name_en, category, brand, manufacturer, reusable, absorbency, wings, size, description_ref | Disposable pad, reusable pad, tampon, menstrual cup, menstrual disc, period underwear, pantyliner, menstrual kit and other. Absorbency is a manufacturer descriptor |
| Pack variant | id, product_id, identity, gtin, pack_quantity, unit_kind, label, size | GTIN validated and stored as a string. Kits count as whole units. Unknown quantity remains null and blocks unit-price calculation or quantity-based confirmation |
| Retailer | id, dataset_scope, source_id, display_name, website, channel | Retail, NGO, institution or online channel |
| OpenStreetMap geographic source | id, acquisition_method, terms_url, license_url, geography_snapshot_at, attribution | Live `osm-*` namespace. Full refresh time and ODbL attribution. Separate from catalogue acquisition. |
| OpenStreetMap mapped place | retailer_id, osm_type, osm_id, osm_kind, osm_position, osm_snapshot_at, osm_active, location_source_url, location_verified_at | Existing retailer location record. Scoped OSM identity, `node` or approximate `mapped_center`, source and snapshot date. Active records enter geographic search and export. Product stock and aid services remain unknown. |
| Submitted locality cache | id, result, expires_at | Private SHA-256 key based on public country, name and language. Canonical locality or miss and expiry. No consumer coordinates or raw query retained. |
| Prototype source review | collection_status, commercial_reuse_status, collection_checked_at, collection_evidence | Access evidence and reuse review are distinct. Preview rows retain unreviewed commercial rights and stay staged. |
| Prototype page | source_id, url, kind, status, discovered_at, checked_at, collected_at, price_checked_at, stock_checked_at, facts | Private queue with public page pointer, outcome and normalized factual metadata. Product variant facts may include publisher SKU or online orderability. |
| Listing | id, legacy_product_id, variant_id, retailer_id, source_id, external_id, country_code, location, region_id, store_reference, source_url, access_type, pickup_notes, pickup, delivery, access_conditions, availability, stock_units, availability_observed_at, publication_status | Nullable region is unknown coverage; branch availability and publication status are independent. Original external IDs retain leading zeros |
| Price observation | id, listing_id, source_id, import_key, external_observation_id, supersedes_id, currency, price_crc, observed_at, ingestion_at, price_type, promotion_expires_at, conditions, tax_included, shipping_included, mandatory_fee_crc, delivery_fee_crc, original_price_text, original_values | Append-only whole CRC observations. Tax/fees included in payable total only when known. Undated observations stay undated. Raw values are operator-only |
| Import batch | id, source_id, checksum, started_at, finished_at, status, counts, rejected_rows | SHA-256 audit ID and counts for applied batches. Invalid runs return bounded row diagnostics and write nothing |
| Duplicate candidate | id, product_id, candidate_id, reason, status, reviewer, resolution, canonical_id | Pending reviews for similar names. The importer does not merge suggested matches |
| Demo session | id, token_hash, role, created_at | One anonymous role. The client-held bearer key is hashed in storage |
| Consumer plan | id, owner_id, client_request_id, token_hash, data, created_at | Data holds structured preferences and matching snapshot. Keys and private plan data require scoped access |
| Access area | country, locality_id, radius_km | Optional access preferences are stored as public GeoNames IDs and a straight-line radius in km. Typed name queries are transient. The result snapshot records coverage and the exact sample region anchor when available |
| Budget estimate | amount, currency, amount_crc, reference_date, source_url | Chosen budget and matching CRC estimate. Reference date and source apply to non-CRC budgets. Retailer price observations use whole CRC |
| Price display | currency, rate_from_crc, reference_date, source_url | Optional presentation quote. A null rate leaves the original CRC visible. Display currency is independent of the saved budget. |
| Discovery preferences | categories, reusability, free_only | The category list matches any selected type. An empty user selection means all options. A free-only choice requires a known zero payable amount. Multi-category consent produces a single broad cohort entry. |
| Device locality suggestion | country, rounded latitude, rounded longitude | Transient foreground lookup. Returns a public locality or no suggestion. Coordinates are excluded from saved plans and consent records. |
| Demand signal | id, plan_id, region_id, category, quantity, matched, period, consent_at | A consent receipt tied to a saved discovery and coarse area. Legacy quantity remains visible only in private records. Equivalent requests share a receipt, and a released month counts at most one request per session in each cell. |
| Market consent metadata | event_key, market | Deduplication key and private structured data. Includes country, coarse area, category codes, budget bucket and original currency, evidence outcome, count of eligible matches, channel and mode. A separate receipt protects withdrawal. |
| Market release cell | month, country, area, category, requests, outcomes, budgets, basis | Fixed disjoint cohort of at least ten consenting sessions. Classifications and budget bands are released only when all populated cells satisfy threshold protection. |
| Supply evidence | kind, scope, region, observed_at, source_url, price, pack data, stock, stock_observed_at | Potential retailer, observed listing or community resource. A verified stock quantity requires a dated branch observation. Demo and approved live inputs are isolated. |
| Market report | id, owner_id, token_hash, filters, purpose, opportunity_id, snapshot | Owned market workspace report using separate report recovery keys. Contains released evidence, independent of the consumer consent records. |
| Product guide | topic, product context, reviewed cards, source, mode | The question and response are transient. The browser holds the current conversation in memory. Providers receive fixed classifications and allowed guide IDs and titles |
| Demand release | period, groups, created_at | Immutable eligible group counts after closure. Reports use requests, matched, unmatched and outcomes known |
| Material lot | id, supplier_id, composition, role, origin, review_status, source | Traceable fixture identity, composition, intended role, material origin and review result |
| Material quote | quantity, unit, unit_price_crc, transport_crc, handling_crc, screening_crc, verified_at | g, kg, cm² or m². The quote contains unit cost and fixed per-lot costs. Missing components yield an incomplete total |
| Production plan | id, lot_ids, estimated_cost_crc, created_at, request | Proposed lots and cost snapshot linked to a reported region, category, month and production quantity |

PostgreSQL uses `catalogue_*` tables for the normalized product catalogue. Composite foreign keys include scope. The original `catalog_records` table continues to provide region, supplier, material and synthetic demand fixtures. Pre-migration listing JSON remains archived. Plans distinguish consumer and business records by kind. Consumer plan data keeps its original snapshot, including selected observation and source metadata when available. The demand table links each receipt to its consumer plan.

External research imports use the existing `preview` scope. `catalogue_import_batches.rejected_rows` holds the operator-only row audit for this import, including each row's disposition, original input and linked database ID when available. `catalogue_price_observations.original_values.external_research` preserves the supplied evidence, including its catalogue URL and retrieval date. `observed_at` stays null when the original price observation date is unknown. Research programme rows use `community_programs.details.external_research` for original provenance, `status=pending` and a null `verified_at`. [Import evidence](RESEARCH_IMPORT.md)

Market reports store a typed snapshot in the existing saved plans table. Comparable prices use canonical product and variant IDs, pack quantity, unit and original currency. Reported median budgets use released bands. Map positions are public locality reference points. Export rows reuse the same released aggregates and exclude individual events.
