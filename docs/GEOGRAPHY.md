# Branch and distribution geography

The catalogue covers Belize, Guatemala, Honduras, El Salvador, Nicaragua, Costa Rica and Panama through the existing ISO 3166-1 alpha-2 country codes. Retailer organizations remain in `catalogue_retailers`. Independently evidenced branches belong in `catalogue_retailer_locations`. Community organizations and programs continue to use `community_programs`; their publicly confirmed pickup or distribution sites use `community_distribution_locations`.

| Field group | Meaning |
| --- | --- |
| Identity | Scoped row ID, retailer or program ID, source-scoped external location ID and optional Google Place ID. Location IDs are unique within their owner. |
| Areas | ISO country, generic administrative areas 1–3, locality, optional gazetteer locality ID and neighborhood. Names are entered only as published or verified. |
| Address | Street, postal code and formatted address can each be unknown. Postal codes are strings. |
| Position | Latitude and longitude are an atomic pair. Coordinates require an independent HTTPS source and a dated verification. |
| Provenance | Location source URL, location verification date, creation and update timestamps. Legacy branch references can have unknown provenance and position. |

One offer belongs to at most one branch. The composite foreign key enforces its dataset, retailer and country. Online and chain-wide offers keep a null branch key. Their price and stock evidence stays independent of branches. Revision 0005 retains every existing region and locality ID. It makes legacy branch rows only from explicit stored branch references and never copies a locality center into branch coordinates.

## Search and public projections

- `POST /api/v1/retailer-locations/search` searches independently documented branches. It accepts `country`, optional `locality_id`, `administrative_area_1` through `administrative_area_3`, `locality`, `neighborhood`, `center_latitude`, `center_longitude`, `radius_km` and `limit`. Area names match case-insensitively. GeoNames IDs provide an independently sourced locality center.
- `GET /api/v1/products` adds the area and center filters, `sort=distance` and nullable `retailer_location_id`, `retailer_location` and `distance_km` results. Explicit point searches return branches inside the radius. Locality-based catalogue searches also retain online offers and applicable coarse records with unknown distances.
- `GET /api/v1/community-resources` accepts the same geographic filters and `access_type=donated` or `subsidized`. Radius results contain only active approved programs with a current, publicly confirmed distribution site inside the circle. Legacy country/locality browsing can still show a program with no verified site.
- `GEO_DEFAULT_RADIUS_KM` and `GEO_MAX_RADIUS_KM` configure distance defaults and caps. The maximum allowed setting is 500 km. Google Nearby Search is limited to 50 km. Product and branch distance is straight-line km. Website and app controls use the selected public locality as the center.

PostGIS uses an SRID 4326 geography expression and two GiST indexes. The database filters with `ST_DWithin` in meters and displays `ST_Distance / 1000`. Local installations without PostGIS use a great-circle calculation, which may differ slightly from the spheroidal production result. Unknown coordinates produce an unknown distance and are excluded from measured circles. Consumer search coordinates remain request inputs and are not written to location tables or demand releases.

## Review and ingestion

Use approved publisher evidence for each factual address field and coordinate. Never infer precise branch geography from a retailer's product page or an administrative area name. Keep private distribution locations out of import files and public results.

The existing retailer CSV accepts a JSON `branch_location` column containing a `BranchEvidence` object, or `branch_external_id` to link existing independently documented geography for the same retailer and source. Use `coverage_scope=branch` only when the offer itself is explicitly branch-specific. Examples of JSON keys are `external_location_id`, `branch_name`, `country_code`, `locality_id`, `administrative_area_1`, `latitude`, `longitude`, `location_source_url`, `location_verified_at` and `google_place_id`. A conflicting identity or Place ID requires review. Coordinates that disappear from a source do not get a new location verification date. Replaying reviewed evidence leaves one branch per verified identifier.

An approved Firecrawl configuration can contain a branch page in its existing `pages` list. Give it an exact publisher HTTPS URL, `branch_external_id` and `expected_name`. The collector accepts one matching structured Store, Pharmacy, Supermarket or LocalBusiness entity. It uses the publisher's explicit address fields. Set `independent_coordinates_verified: true` only after the reviewer confirms the source and permission for the coordinates. Otherwise the collector leaves both coordinates unknown. Product page entries retain their existing shape and produce online offers. Branch pages produce location records without inventory. The existing permission gate, host allowlist, page and credit budgets, and redirect protections apply. Dry-run and audit commands are in the [live operations runbook](LIVE_OPERATIONS.md).

The community review file can include a `locations` array. Each entry uses the same location evidence fields with `site_name` and `public_location_confirmed: true`. The reviewed country must match the program. Repeated entries and conflicting identity or coordinates are rejected. For a confidential or uncertain site publish only the program's public contact or its independently verified coarse area.

Google Places suggestions and their directions are transient, with Google Maps attribution. The optional Google Place ID can be retained and used to link a discovered suggestion to an already reviewed branch. Never copy Google addresses, coordinates, names or other restricted content into first-party branch records. [Google Places policies and attribution](https://developers.google.com/maps/documentation/places/web-service/policies)

From `backend`, `python -m app.catalogue.import_exact_locations --limit 5` lists candidate IDs for independently documented preview branches if Google Places is enabled. An operator can confirm one candidate with `--apply --branch-id BRANCH_ID --place-id PLACE_ID`. Use the existing CSV or preview-manifest workflow for independently verified addresses and coordinates. The Eco Shop contact record has a published address and an unknown branch point. [Retailer contact page](https://www.theecoshopsv.com/pages/contact)

`python -m app.catalogue.discover_area_sellers --country SV --area "Antiguo Cuscatlán" --offline` prints the bounded locality search plan. The optional `--execute` uses the configured prototype runner, source validation and credit caps.

## OpenStreetMap discovery

The map layer uses the same PostGIS geography and radius queries, and a separate public result group, `mapped_places`. Coverage uses OSM IDs, licence and snapshot provenance. These locations do not enter verified retail supply or community distribution metrics. The local index remains responsible for autocomplete. Optional submitted Nominatim search resolves to the same locality IDs. [OpenStreetMap operations](OPENSTREETMAP.md)

## Analytics

The business dashboard groups approved coverage by country, first-level administrative area or locality. It compares published retailer branches and observed offers with previously released demand. Additional filters only slice released cohorts. Demand buckets keep their existing minimum threshold and carry no person or address records. These counts describe the participating evidence, and areas with missing evidence stay explicitly unknown.
