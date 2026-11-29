# External research archive import

The November 28, 2026 archive supplied 134 priced offers, 13 retailer-country references, 17 catalogue sources, 16 community leads and eight additional leads. The [row review](../data/catalogue/2026-11-28-research-review.json) pins the archive checksum and records the exact source, product and programme matches. The original archive stays outside Git.

## Run the import

From the repository root in PowerShell, use the backend environment with the configured live catalogue database connection. The command writes reviewed prototype data in the `preview` scope.

```powershell
cd backend
$archive = Join-Path $env:USERPROFILE 'Downloads/ciclolocal_research_import (1).zip'
$review = '../data/catalogue/2026-11-28-research-review.json'
..\.venv\Scripts\python.exe -m app.catalogue.import_research $archive $review
..\.venv\Scripts\python.exe -m app.catalogue.import_research $archive $review --apply
..\.venv\Scripts\python.exe -m app.catalogue.import_research $archive $review --apply
```

The first command runs the same writes in a transaction and rolls back. The applied runs use existing catalogue IDs, a stable key for each supplied observation, and the existing import-batch and programme tables. The second applied run should report each previously imported offer and programme as already imported. Inspect `catalogue_import_batches` in the backend database with the operator role for the original row, decision and any matched record ID. The research importer uses `rejected_rows` as its internal row audit for both accepted and held rows. Consumer endpoints do not read the audit table.

## Source decisions

- The 16 eligible additions are factual, single-amount online catalogue entries from previously reviewed prototype sources. Costa Rica added four Cíclica pads, Guatemala added 11 Aletse's Market products, and El Salvador added one Eco Shop reusable liner. Price observation dates were blank for all 134 offers. The importer leaves those dates and branch stock blank and records retrieval dates separately. It saves the 16 amounts as undated observations. [Cíclica](https://ciclicaoficial.com/collections/menstruacion) · [Aletse's Market](https://copasmenstrualesgt.com/tienda-2/?v=7799813922eb) · [The Eco Shop](https://www.theecoshopsv.com/collections/menstruacion-sostenible)
- Nine offers matched an existing offer and price. Two more matched existing listings and went to review for a price difference and an Eco Shop pad classification discrepancy. The existing dated observations, packs and product classifications were preserved. [Musa Íntimos](https://www.musaintimoshn.com/products/copa-menstrual) · [Eco Shop pad](https://www.theecoshopsv.com/products/toalla-sanitaria-regular)
- The private audit retained 109 offers for review, including the two linked conflicts. The main reasons were 59 Walmart rows under the existing regional source hold, 20 La Colonia rows whose catalogue location was unspecified, six Cíclica Guatemala rows without a completed storefront reuse review, and six Panama delivery marketplace rows lacking independently verified branch and price scope. The remaining 18 have ambiguous prices, undated promotions, unresolved product/variant evidence or existing-record conflicts. [Walmart regional terms](https://www.paiz.com.gt/terminos-y-condiciones-de-compra) · [La Colonia terms](https://lacolonia.com.ni/legal/terminos) · [Cíclica Guatemala](https://gt.ciclicaoficial.com/collections/menstruacion)
- All 16 supplied community leads were accounted for. Four matched existing programme references and 12 were inserted with `status=pending`, unknown access and no verification date. The new leads are private while source eligibility and current distribution are reviewed. Their original dates, service areas and evidence remain in the research records.
- All 13 retailer-country references and the eight additional leads are retained in the private audit. The import used existing retailer organizations and added zero branches. Belize still has no eligible offers, Honduras has one, and coverage in El Salvador and Panama still relies on a small number of retailers.

The import used existing schema revision `0009`. It made zero Firecrawl and Spur calls.

## Verified consumer coverage

| Country | Offers before | Offers after | Retailers |
| --- | ---: | ---: | ---: |
| Belize | 0 | 0 | 0 |
| Costa Rica | 44 | 48 | 2 |
| Guatemala | 12 | 23 | 3 |
| Honduras | 1 | 1 | 1 |
| Nicaragua | 25 | 25 | 1 |
| Panama | 5 | 5 | 2 |
| El Salvador | 12 | 13 | 1 |
| Total | 99 | 115 | 10 |

Unique products increased from 59 to 75. Supabase retained one audit batch containing 188 original rows and exactly 16 new price observations after two applies. There are now 18 pending prototype community records, including the 12 new private leads. No existing product, offer, observation, retailer or programme fields were replaced.
