# Regional discovery reference data

The API reads these checked-in files locally. Demo retail and community offers come from the fictional Guanacaste seed. Public locality names, exchange-rate references and educational sources are separate from those offers.

## Localities

`central-america-localities.json.gz` derives from the November 28, 2026 GeoNames country dumps for Belize (BZ), Guatemala (GT), Honduras (HN), El Salvador (SV), Nicaragua (NI), Costa Rica (CR) and Panama (PA), with first-order administrative names from `admin1CodesASCII.txt`. The snapshot includes named populated places and omits historical, abandoned and destroyed places. Records are grouped by country and ordered by numeric GeoNames ID. Each row contains string ID, name, administrative division, rounded latitude and longitude, population for search ordering, and a bounded list of alternate names. The location lookup API returns public names and IDs. Business geography uses these public locality positions as map markers for reviewed supply or released aggregate demand.

This work uses and transforms GeoNames data under CC BY 4.0. © GeoNames contributors. To refresh, retrieve the seven country ZIPs and administrative lookup, keep populated places (feature class `P` excluding `PPLH`, `PPLQ`, `PPLW`), retain the name, ASCII/alternate names, division and population, round coordinates to four decimal places and validate the four pilot IDs before publishing. [GeoNames export](https://www.geonames.org/export/) · [GeoNames format and terms](https://download.geonames.org/export/dump/readme.txt) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Import clip for OpenStreetMap

`osm-country-clip.json.gz` contains the geometry for the seven supported ISO A2 countries from Natural Earth Vector v5.1.2, `geojson/ne_10m_admin_0_countries.geojson`. Input SHA-256 was `239eec57ac17f100a11e2536cffc56752c318b50ae765b0918ff7aab4ce8f255`. To reproduce, select features by `properties.ISO_A2`, serialize an object keyed by ISO A2 with its GeoJSON geometry as each value, then gzip it with a zero timestamp. This is a generalized country clip for import, with no invented branch coordinates. [Pinned Natural Earth source](https://github.com/nvkelso/natural-earth-vector/blob/v5.1.2/geojson/ne_10m_admin_0_countries.geojson) · [Public domain terms](https://www.naturalearthdata.com/about/terms-of-use/)

The business map asset derives exterior outlines from the import clip, simplified at 0.018 degrees and rounded to four decimals. It does not change the import boundaries.

## Budget reference

`budget-rates.json` stores decimal quotes per USD dated November 27, 2026. The backend divides the entered amount by the chosen currency’s USD quote and multiplies by the CRC quote. Direct CRC entry needs no conversion. The API returns the rate date and source. Refresh from a single common date and record the date in the file. These rates support comparison and may differ from rates or charges at payment. [Frankfurter documentation](https://frankfurter.dev/) · [Dated reference rate query](https://api.frankfurter.dev/v2/rates?date=2026-11-27&base=USD&quotes=CRC,BZD,GTQ,HNL,NIO,PAB,MXN,CAD,EUR)

## Educational cards

`period-guides.json` contains original English and Spanish summaries of public general guidance reviewed for the demo on November 28, 2026. Each card identifies its source. For product-specific wear or cleaning, the cards refer to the manufacturer’s instructions. The guide points people to professional care for symptoms and cannot assess anyone’s medical circumstances. Guides use the source-backed text directly with or without a configured provider. [CDC menstrual hygiene](https://www.cdc.gov/hygiene/about/menstrual-hygiene.html) · [UNICEF menstrual hygiene products](https://www.unicef.org/supply/menstrual-hygiene-products) · [FDA period products and safe use](https://www.fda.gov/medical-devices/products-and-medical-procedures/menstrual-product-options-facts-and-safe-use) · [FDA tampon safety](https://www.fda.gov/consumers/consumer-updates/facts-tampons-and-tampon-safety) · [NHS inform product choices](https://www.nhsinform.scot/healthy-living/womens-health/girls-and-young-women-puberty-to-around-25/periods-and-menstrual-health/choosing-period-products/)
