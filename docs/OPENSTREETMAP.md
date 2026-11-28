# OpenStreetMap geography

CicloLocal uses the bundled GeoNames index for autocomplete and device-locality suggestions in Belize, Guatemala, Honduras, El Salvador, Nicaragua, Costa Rica and Panama. Locality IDs, saved plans and recommendation logic stay provider-independent. The live API can resolve a submitted public locality through configurable Nominatim. A result must match a public locality in the bundled index before it can drive distance searches. Local search remains available during upstream downtime and on deployments that use no external geocoder.

## Submitted search

Set `LOCATION_PROVIDER=osm`, a permitted `OSM_NOMINATIM_URL` ending in `/search`, and an identifying `OSM_USER_AGENT` with a project contact URL or email. The default endpoint is blank. Self-hosted or permissioned hosted Nominatim supports sustained use. A deliberate `OSM_ALLOW_PUBLIC_NOMINATIM=true` opt-in is required for the shared public instance. Review traffic and the public service's rules before enabling it. The endpoint is switchable without a client release. [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/)

Only an explicit submission can call Nominatim. Requests use a known public locality name, selected ISO country and response language. Unrecognized names and address-like inputs remain local. The API forwards no device coordinates, product preferences, budget, or consumer identifiers. A database lease coordinates the interval across API replicas and prevents overlapping calls. Hits and misses are cached by a hash of country, language and normalized public query for 30 days and 24 hours respectively. The cache retains only the matched canonical locality and expiry. Successful replies and the consumer UI display OpenStreetMap attribution. Configure upstream and perimeter rate limits for the expected traffic.

Google is disabled by default even when a key is present. If approved, enable the existing Google suggestion and nearby endpoints using `GOOGLE_PLACES_ENABLED=true` and backend-only `GOOGLE_PLACES_API_KEY`. Use `LOCATION_PROVIDER=google` to select the Google-only remote mode for existing clients. Their existing attribution and storage rules still apply. [Google Places policies](https://developers.google.com/maps/documentation/places/web-service/policies)

## Intake and provenance

The map layer uses public OSM points, ways and multipolygons tagged as pharmacies, supermarkets, convenience stores, public community centres, charity or NGO offices, or food banks. It excludes explicit private/restricted access, shelters and specified sensitive residential uses. Missing address tags stay null. Ways use a bounding-box centre with `position_precision=mapped_center` and may differ from the actual entrance. Locations or services omitted from OSM remain unknown. The GeoJSON export and search return the original OSM object link and snapshot date.

Each feature carries OSM type and ID, category, record retrieval/check date and upstream snapshot time. The check date records inspection of the source data, and implies no field visit or product verification. Deduplication uses the stable OSM object identity. Branches share a retailer organization only with an explicit brand Wikidata identifier in the same country. OSM objects representing an establishment in multiple ways may remain separate. Separately verified branches and community distribution programmes keep their own evidence and IDs.

Geofabrik extracts cover a buffer around each country. For bulk intake, the importer clips them to the seven Natural Earth admin-0 polygons and rejects conflicting explicit two-letter country codes. The included clip is a geographic filter with generalized coastline and de facto borders. OSM coverage close to those borders may be incomplete. Inspect disputed, ambiguous or border locations before independent branch review. See the pinned snapshot and SHA-256 in [reference data](../data/reference/README.md). [Geofabrik extracts](https://download.geofabrik.de/central-america.html) · [Geofabrik clipping details](https://download.geofabrik.de/technical.html) · [Natural Earth public-domain terms](https://www.naturalearthdata.com/about/terms-of-use/)

OSM locations use the existing retailer location and organization tables through dedicated `osm-*` sources. They are explicitly excluded from documented branch counts, Firecrawl, offer, stock, price and verified assistance pipelines. A map feature provides a place to contact. It confirms no menstrual product, availability, affordability, or programme eligibility. Public results display attribution and link to the individual feature. [OSM copyright](https://www.openstreetmap.org/copyright) · [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)

The separate map database is available under ODbL 1.0 as a GeoJSON download at `GET /api/v1/retailer-locations/osm-export?country=CR` for each supported country. The export contains the active published OSM-derived layer, attribution and license links. Prices, independent branch evidence, private records and verified aid programmes have their own data paths and terms. Preserve OpenStreetMap attribution and satisfy ODbL share-alike obligations for public distribution or use of a derivative database. [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [OSMF collective database guidance](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Collective_Database_Guideline_Guideline)

## Run a check or refresh

Run from `backend` with the existing API dependencies and `pip install -r requirements-osm.txt`. Apply revision `0006` to the authorized target first. Set `DATASET_SCOPE=live` for writes. The callable database role must have access to the existing catalogue tables.

```sh
python -m app.osm --overpass --country CR --lat 9.9325 --lon -84.0800 --radius-km 0.6
python -m app.osm --download --country CR
python -m app.osm --download --country CR --apply
python -m app.osm --extract /secure/download/costa-rica-latest.osm.pbf --country CR --full-extract --apply
python -m app.osm --scheduled
```

Overpass is an operator-only spot check. Configure `OSM_OVERPASS_URL` and `OSM_USER_AGENT`. Each query is constrained to one country, 0.1–3 km, 100 results and a 15-second query deadline. Use it sparingly and without parallel jobs or automated retries. The default command is read-only. An explicit `--apply` can update present rows from partial evidence, with no retirement. The public consumer API reads Supabase. [Overpass service guidance](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html)

The extractor downloads countries sequentially, validates Geofabrik's checksum and reads the embedded OSM replication date. For a local file, independently verify the published checksum before passing `--full-extract`. A complete newer snapshot retires previously mapped objects missing from that country's extract. A partial response or older snapshot cannot do that. The importer commits or rolls back each country together, and repeated imports use the same IDs. Archive operational reports without private inputs or secrets. The project does not mirror the entire OSM database.

Configure a separate Railway service from the repository root with config path `/railway.osm.toml`. It runs on the second day of each month at 07:00 UTC. Provide the live session/direct database connection as a server secret, use no public domain, and verify one manual run before enabling its recurring schedule. The worker needs disk for one country extract and enough RAM for its largest extract. Deploy the ODbL export route when serving the map layer publicly. The Firecrawl product service retains its own credentials, schedule, controls and evidence. [Railway cron jobs](https://docs.railway.com/cron-jobs)
