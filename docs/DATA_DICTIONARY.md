# Sample data dictionary

The [legacy fixture](../data/seed/demo.json) and [catalogue fixture](../data/seed/catalogue-demo.csv) use fictional records. Country is CR, currency is CRC and timestamps use ISO 8601 UTC, displayed in America/Costa_Rica. `null` means unknown. Zero stock and fees can be known values. Zero prices require documented free access. The [seed manifest](../data/seed/catalogue-manifest.json) records fixed catalogue dates and the legacy fixture date policy.

| Entity | Key fields | Units and interpretation |
| --- | --- | --- |
| Region | id, name | Coarse locality, currently Santa Cruz, Nicoya, Liberia and Tamarindo |
| Catalogue source | id, dataset_scope, name, homepage, acquisition_method, permission_status, terms_url, reviewed_at, reviewer, allowed_uses, attribution, refresh_policy, notes | Reviewed source registry. Published demo listings require an approved fictional source with demo use |
| Canonical product | id, dataset_scope, identity, name_es, name_en, category, brand, manufacturer, reusable, absorbency, wings, size, description_ref | Six categories including tampons, menstrual cups, period underwear and legacy other. Absorbency is a manufacturer descriptor |
| Pack variant | id, product_id, identity, gtin, pack_quantity, unit_kind, label, size | GTIN validated and stored as a string. Kits count as whole units. Unknown quantity blocks normalization |
| Retailer | id, dataset_scope, source_id, display_name, website, channel | Retail, NGO, institution or online channel |
| Listing | id, legacy_product_id, variant_id, retailer_id, source_id, external_id, country_code, location, region_id, store_reference, source_url, access_type, pickup_notes, pickup, delivery, access_conditions, availability, stock_units, availability_observed_at, publication_status | Nullable region is unknown coverage; branch availability and publication status are independent. Original external IDs retain leading zeros |
| Price observation | id, listing_id, source_id, import_key, external_observation_id, supersedes_id, currency, price_crc, observed_at, ingestion_at, price_type, promotion_expires_at, conditions, tax_included, shipping_included, mandatory_fee_crc, delivery_fee_crc, original_price_text, original_values | Append-only whole CRC observations. Tax/fees included in payable total only when known. Undated observations stay undated. Raw values are operator-only |
| Import batch | id, source_id, checksum, started_at, finished_at, status, counts, rejected_rows | SHA-256 audit ID and counts for applied batches. Invalid runs return bounded row diagnostics and write nothing |
| Duplicate candidate | id, product_id, candidate_id, reason, status, reviewer, resolution, canonical_id | Pending reviews for similar names. The importer does not merge suggested matches |
| Demo session | id, token_hash, role, created_at | One anonymous role. The client-held bearer key is hashed in storage |
| Consumer plan | id, owner_id, client_request_id, token_hash, data, created_at | Data holds structured preferences and matching snapshot. Keys and private plan data require scoped access |
| Demand signal | id, plan_id, region_id, category, quantity, matched, period, consent_at | One per plan; matched can be true, false or null. Quantity is requested units. Period is a Costa Rica calendar month |
| Demand release | period, groups, created_at | Immutable eligible group counts after closure. Reports use requests, matched, unmatched and outcomes known |
| Material lot | id, supplier_id, composition, role, origin, review_status, source | Traceable fixture identity, composition, intended role, material origin and review result |
| Material quote | quantity, unit, unit_price_crc, transport_crc, handling_crc, screening_crc, verified_at | g, kg, cm² or m². The quote contains unit cost and fixed per-lot costs. Missing components yield an incomplete total |
| Production plan | id, lot_ids, estimated_cost_crc, created_at, request | Proposed lots and cost snapshot linked to a reported region, category, month and production quantity |

PostgreSQL uses `catalogue_*` tables for the normalized product catalogue. Composite foreign keys include scope. The original `catalog_records` table continues to provide region, supplier, material and synthetic demand fixtures. Pre-migration listing JSON remains archived. Plans distinguish consumer and business records by kind. Consumer plan data keeps its original snapshot, including selected observation and source metadata when available. The demand table links each receipt to its consumer plan.
