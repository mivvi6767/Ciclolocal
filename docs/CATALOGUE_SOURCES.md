# Catalogue source review

Reviewed public provider pages on 2026-11-27 and 2026-11-28. The review covered published documentation and terms. The only approved demo source is the fictional CicloLocal registry entry. The review collected no retail observations and approved no adapter.

| Candidate | Observed public material | Scope, access and reuse decision |
| --- | --- | --- |
| OpenStreetMap | Public map objects via Geofabrik extracts and bounded Overpass. Submitted locality resolution is available through configurable Nominatim. [OpenStreetMap copyright](https://www.openstreetmap.org/copyright) · [Geofabrik coverage](https://download.geofabrik.de/central-america.html) | Approved for the separate ODbL geographic layer in all seven countries. Map objects are unconfirmed locations and have no product or price evidence. [Source rules and attribution](OPENSTREETMAP.md) |
| Walmart Costa Rica | Costa Rican online storefront and consumer purchase terms. [Storefront](https://www.walmart.co.cr/) · [Purchase terms](https://www.walmart.co.cr/terminos-y-condiciones-de-compra) | Potential retail pack and price source. Branch-level coverage, authorized feed schema, attribution, reuse rights and request limits are unconfirmed. Pending. |
| Precios Costa Rica | The public comparison interface describes dated prices by store. [Provider site](https://precioscostarica.com/) | Potential comparison partner. No outbound data-sharing API, reuse license or request limits confirmed. Menstrual SKU coverage is unverified. Pending. |
| AhorraYa | Public Costa Rican comparisons and a retailer-facing offer to receive catalogues by CSV, Excel or API. [Provider site](https://www.ahorraya.app/) · [Terms](https://www.ahorraya.app/terminos) | The documented submission offer concerns data supplied to AhorraYa. An outbound API, downstream reuse agreement, coverage and request limits need confirmation. Pending. |
| Foemi | Costa Rican storefront features reusable products. Its published terms identify site content as protected. [Storefront](https://foemicr.com/) · [Terms](https://foemicr.com/pages/terminos-y-condiciones) | Suitable for background research. No licensed export, pack and branch schema, data redistribution terms or request limits confirmed. Pending for ingestion. |
| Cíclica | Local product pages cover menstrual cups, reusable products and points of sale. [Storefront](https://ciclicaoficial.com/) · [Terms](https://ciclicaoficial.com/pages/terminos-y-condiciones) | Suitable for background research. A product page does not establish branch inventory. Feed access, reuse rights and request limits are unconfirmed. Pending for ingestion. |
| Open Prices | The publisher documents Parquet fields for barcode, price, price unit, currency, observation date, location and country code. It reports an ODbL licence for the database and CC BY-SA 4.0 for proof images. [Dataset card and schema](https://huggingface.co/datasets/openfoodfacts/open-prices) · [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/) | Potential research input after checking Costa Rican menstrual SKU coverage and applicable attribution and share-alike obligations. Coverage and provider API limits are unverified. Proof images and contributor metadata are outside this catalogue. Pending for integration. |
| UNFPA Global Supply Catalogue | The institutional catalogue has a dedicated menstrual health and hygiene category. [UNFPA category](https://globalsupply.unfpa.org/categories/menstrual-health-and-hygiene-products.html) | Institutional procurement context only. Retail prices, branch inventory, API limits and rights for republication are unconfirmed. |
| UNICEF | Supply Division explains product categories procured for menstrual hygiene. [UNICEF guidance](https://www.unicef.org/supply/menstrual-hygiene-products) | Cite as product-type and care context. Leave institutional product specifications outside the retail price feed. No SKU import or redistribution reviewed. |
| INEC | The homepage returned 403 during this review. The official ENIGH 2024 report was available and covers household incomes and spending. [INEC](https://inec.cr/) · [Official ENIGH report](https://admin.inec.cr/sites/default/files/2025-12/reIngreGastInformeEnigh2024.pdf) | National affordability context only. No retailer pack observations or feed verified. The blocked homepage was left alone. |

## Registry and permission workflow

- The seeded `sample-seed` source is approved for `demo`, uses acquisition method `fictional`, and attributes its data to CicloLocal. Fixture authors wrote the values and fictional retailer names for this project. See the [seed manifest](../data/seed/catalogue-manifest.json).
- The registry records source identity, acquisition method, review status and date, reviewer, permitted scopes, terms, attribution and refresh policy. Before authorizing a real source, record its access agreement, schema version, permission for the planned collection and reuse, and any timeouts, limits and refresh guidance. Keep approved research sources and their credentials in the restricted operator database.
- Documented product prices and stock observations stay separate. Institutional quotations, foreign prices, missing branch information and raw third-party assets stay outside the demo. A public page or robots directive does not grant permission to ingest or republish.
- A bounded Firecrawl v2 adapter and approved file intake are implemented. Collection is disabled by default. The previously reviewed sources above still have pending acquisition permission. The collector never enables a candidate automatically.

## Seven-country candidate inventory, 2026-11-28

These are leads from the specification. No active permission, source schema, production records, source-specific request limits or live integration were verified for the additional candidates. No retailer pages were collected during implementation. Prices and product counts from the test suite are synthetic.

| Country | Candidate leads | Currency defaults |
| --- | --- | --- |
| Costa Rica | Walmart Costa Rica, Foemi, Cíclica Oficial, Precios Costa Rica | CRC or USD |
| Guatemala | Walmart Guatemala, Precios Guate | GTQ or USD |
| Honduras | Walmart Honduras, Find Your Prices, permissioned pharmacies | HNL or USD |
| El Salvador | Walmart El Salvador, Masmoni, permissioned pharmacies | USD |
| Nicaragua | La Colonia, permissioned local sources | NIO or USD |
| Panama | Farmacias Arrocha, Super 99, Rey | PAB or USD |
| Belize | Spiez Pharma and other verified retail or pharmacy sources | BZD or USD |

CEPIA and Days for Girls are unverified community leads. A direct review must establish an active program, source, documented eligibility, distribution and verification date before any directory publication. Neither lead was imported. See the [approval and job runbook](LIVE_OPERATIONS.md).

## Prototype alignment observations, 2026-11-28

The Foemi publisher supplied one mixed cloth-pad page with 13 pack compositions and a disc page with three variants. Permission checks supported the isolated factual preview. A targeted recheck added dated price evidence. Commercial reuse remains a separate review decision. [Foemi audit](FOEMI_RECONCILIATION.md)

Two indexed Honduras retailer pages advanced to source checks. One policy homepage was unavailable and the other selected page lacked a structured menstrual product. The Honduras programme page lacked the evidence for active verified distribution. One Costa Rican material-supplier lead entered the private semantic source queue. These leads retain their URLs and outcomes in the operator audit. [Test results](TEST_RESULTS.md)
