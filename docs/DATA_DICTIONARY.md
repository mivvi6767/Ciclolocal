# Sample data dictionary

The [versioned fixture](../data/seed/demo.json) uses fictional records. Currency is CRC, region identifiers refer to localities, and timestamps use ISO 8601. `null` means unknown. Zero is valid for a known price, stock count or cost. Fixture dates are mapped to the first seeding date and preserved on repeated seeding.

| Entity | Key fields | Units and interpretation |
| --- | --- | --- |
| Region | id, name | Coarse locality, currently Santa Cruz, Nicoya and Liberia |
| Product/listing | id, product_id, category, region_id, name, location | Bilingual labels, sample pickup site, category disposable_pad, reusable_pad or other |
| Listing price and supply | price_crc, pack_quantity, stock_units, delivery, verified_at, source | CRC per pack, units per pack, available units, delivery known/unknown, dated fixture source |
| Listing preferences | absorbency, size, access_type | Preference descriptors; store purchase, subsidized support or donation |
| Demo session | id, token_hash, role, created_at | One anonymous role. The client-held bearer key is hashed in storage |
| Consumer plan | id, owner_id, client_request_id, token_hash, data, created_at | Data holds structured preferences and matching snapshot. Keys and private plan data require scoped access |
| Demand signal | id, plan_id, region_id, category, quantity, matched, period, consent_at | One per plan; matched can be true, false or null. Quantity is requested units. Period is a Costa Rica calendar month |
| Demand release | period, groups, created_at | Immutable eligible group counts after closure. Reports use requests, matched, unmatched and outcomes known |
| Material lot | id, supplier_id, composition, role, origin, review_status, source | Traceable fixture identity, composition, intended role, material origin and review result |
| Material quote | quantity, unit, unit_price_crc, transport_crc, handling_crc, screening_crc, verified_at | g, kg, cm² or m². The quote contains unit cost and fixed per-lot costs. Missing components yield an incomplete total |
| Production plan | id, lot_ids, estimated_cost_crc, created_at, request | Proposed lots and cost snapshot linked to a reported region, category, month and production quantity |

PostgreSQL uses `catalog_records` for versioned read-only fixture records. `demo_sessions`, `saved_plans`, `demand_signals` and `demand_releases` use separate tables with unique keys. Plans distinguish consumer and business records by kind. The demand table links each receipt to its consumer plan. The fixture seed validates reference IDs and schema. It creates no real providers, inventory or partners.
