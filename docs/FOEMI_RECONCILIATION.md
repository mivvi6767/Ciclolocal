# Foemi dry-run reconciliation

Recorded before changing catalogue records on November 28, 2026. Supabase was at revision 0007.

| Evidence | Observed count |
| --- | ---: |
| All real preview canonical product records | 2 |
| All preview variants, listings and latest selected observations | 16 each |
| Foemi mixed three-pad kit canonical product records | 1 |
| Foemi kit variants and distinct publisher pack labels | 13 each |
| Foemi kit retailer listings, price observations and orderability observations | 13 each |

The Foemi raw source is one Shopify product page. Its embedded product JSON supplies a stable publisher ID for each pack composition and an explicit price and orderability for each variant. The importer created a distinct scoped variant and listing for each composition. The HTTP catalogue selected one latest price observation for each listing. A read-only request returned 16 distinct listing, variant and observation IDs, grouped 13 and 3 by their existing canonical product IDs. The catalogue and recommendation views each created a card per listing.

Proposed repair is a canonical product projection with each named pack and its retailer offer. The Foemi kit requires zero product merges, zero variant merges, zero offer merges and zero historical observation changes. Its pack composition is a significant attribute. A shared title and retailer are insufficient grounds to merge the 13 packs. The other Foemi product retains its three variants. Applying grouping does not rewrite the observed prices or availability. [Publisher kit page](https://foemicr.com/products/copia-de-toalla-de-tela-flujo-muy-abundante-1)

## Observed after migration

Revision 0008 added the decision and membership tables. The Foemi audit required no memberships. FastAPI returned two grouped products, 16 distinct offers and all 16 genuine variants. The kit displayed once with 13 choices in the browser. A separate one-page Firecrawl price refresh rechecked each kit variant and added a dated observation to each one. It created zero listings and consumed one reported credit. The API exposed 29 observations across the 16 offers after refresh, including two per kit variant. The kit remains a reusable-pad multipack following the source evidence.

On November 29, 2026, revision 0009 still contained one visible Foemi mixed kit product, 13 variants, 13 retailer offers and 26 kit price observations. The Playwright regression passed at phone and desktop widths and exposed all 13 variant choices and price history under one card. No Foemi merges or database migrations were needed for the follow-up.
