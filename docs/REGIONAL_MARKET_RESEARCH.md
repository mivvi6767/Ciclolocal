# Regional market research

Review date November 29, 2026. The live workspace reads 277 imported research records separately from product observations and released app demand. Economic indicators use up to three available annual observations. Trade records are bilateral values reported by the EU. Supplier leads indicate where to ask about terms or specifications. Programme records document reported activity or plans and need a current check before referrals or distribution.

| Country | National indicator series | Indicator observations | Access findings | Trade | Supplier leads | Wholesale prices | Material prices | Approved live retail offers | Consumer preview offers | Documented programmes | Pending consumer programmes | Procurement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Belize | 10 | 34 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 1 | 2 | 0 |
| Costa Rica | 10 | 30 | 1 | 12 | 2 | 0 | 0 | 0 | 48 | 1 | 2 | 2 |
| Guatemala | 10 | 28 | 1 | 5 | 2 | 0 | 0 | 0 | 23 | 1 | 4 | 0 |
| Honduras | 10 | 30 | 1 | 7 | 2 | 0 | 0 | 0 | 1 | 1 | 2 | 1 |
| Nicaragua | 8 | 24 | 1 | 2 | 2 | 0 | 0 | 0 | 25 | 2 | 3 | 0 |
| Panama | 10 | 30 | 1 | 10 | 2 | 0 | 0 | 0 | 5 | 1 | 2 | 0 |
| El Salvador | 10 | 30 | 1 | 3 | 2 | 0 | 0 | 0 | 13 | 1 | 3 | 0 |
| **Total** | **68** | **206** | **7** | **39** | **14** | **0** | **0** | **0** | **115** | **8** | **18** | **3** |

## Why live coverage looked empty

All seven country filters worked. Each country had zero released aggregate demand rows, zero approved retailer offers for business use and zero current published assistance programmes. Costa Rica had the largest consumer-preview catalogue. Guatemala, Nicaragua and El Salvador had meaningful preview catalogues, Honduras and Panama had sparse preview coverage, and Belize had zero eligible preview offers. The ten preview retailers had no recorded live business publication grant. Existing preview eligibility and source holds still control access. OpenStreetMap supplied 18,934 mapped shops and pharmacies across the seven markets as a separate geography layer. Each location is a lead to check for product availability.

The previous data path had no external country research and no hosted verified materials or wholesale quotes. The dashboard could show independent supply data when eligible records existed. It now shows reviewed country research even with both other streams empty. There are three textile manufacturers among the 14 leads. Procurement includes a Honduras tender and two lines from a Costa Rican university purchase order. There are no comparable current wholesale or material offers. Historical programme references in the research view are distinct from the consumer programme review queue.

## Source notes

- World Bank World Development Indicators contributes 200 annual national values. Series include population, female share, urban share, GDP per capita, inflation, basic sanitation, national poverty, household consumption per capita, and total goods and services imports and exports. Nicaragua has no values for basic sanitation or national poverty in the queried window. GDP per capita and household consumption give economic context. The starting snapshot selects the latest three available observations per series within 2018–2026. [Data and license](https://datacatalog.worldbank.org/public-licenses) · [World Bank indicator API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581)
- The six Belize district counts come from the preliminary 2022 census release of the Statistical Institute of Belize. They are retained in the noncommercial prototype as historical census facts. Comparable reviewed subnational series for the other countries are still pending. [Statistical Institute of Belize](https://sib.org.bz/wp-content/uploads/Census2022_Population.pdf)
- European Commission, Eurostat, Comext DS-045409, accessed November 29, 2026. This subset keeps the EU27 reporter, seven Central American partner codes, both flow directions, EUR and 2022–2025 source periods. HS 961900 and CN 96190030 include diapers or similar goods. CN 96190040 covers textile sanitary pads, tampons and similar articles excluding wadding. Keep aggregate and subcategory separate to avoid double counting. No eligible Belize observation was available in the queried subset. The application localizes labels and keeps source values. Eurostat is not responsible for the adaptation. Central American partner rows are limited to the noncommercial prototype. UN Comtrade was reviewed and excluded because the published license restricts redistribution. [Eurostat Comext](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-getting-started/comext-database) · [Eurostat reuse terms](https://ec.europa.eu/eurostat/help/copyright-notice) · [UN Comtrade license](https://comtrade.un.org/en/license-agreement)
- Original source links and scope are stored on each text record. The dataset keeps short, original factual summaries and omits publisher photographs and bulk catalogue content. Examples include school WASH findings in Guatemala, rural pilot findings in Honduras, local findings in Nicaragua and an institutional tender in Honduras. [Guatemala UNICEF](https://www.unicef.org/guatemala/en/stories/menstrual-hygiene-key-keeping-more-girls-school) · [Honduras pilot](https://doi.org/10.3390/ijerph22030374) · [Nicaragua ONGAWA](https://ongawa.org/wp-content/uploads/2023/05/GHM_Informe.pdf) · [UN Global Marketplace](https://www.ungm.org/Public/Notice/212412)
- Universidad de Costa Rica order 2023-4203, dated August 21, 2023, lists CRC 1,060 per daytime-pad pack with package count unspecified and CRC 2,600 per ten overnight pads, before VAT. The import records each purchase line independently, without publisher contact details. The public Guatecompras record and contract for lead 30137837 returned 403, so its proposed value and scope were left out of the snapshot. [Universidad de Costa Rica order, page 5](https://geco.ucr.ac.cr/geco/ServletArchivosTramite?dt=315300252342291327315348303183147150168162159135147183315300249303297351303330297315291183147165153162153147183348315336333204333297183336300306183336303342315333300333183150144150153#page=5) · [Guatecompras lead](https://www.guatecompras.gt/concursos/consultaConcurso.aspx?nog=30137837)

## Import and isolate the prototype

Use the repository venv in the backend folder with the configured Supabase connection. The import takes a JSON snapshot, validates every record and performs one transaction. Replaying an identical snapshot is a no-op. Earlier verification dates cannot overwrite newer records. The migration adds a protected research table and leaves catalogue and demand evidence intact.

```powershell
cd backend
$env:DATASET_SCOPE = "live"
$env:DEMO_MODE = "false"
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic current
..\.venv\Scripts\python.exe -m alembic check
foreach ($snapshot in Get-ChildItem ../data/market -Filter "*.json") {
    ..\.venv\Scripts\python.exe -m app.market.import_research $snapshot.FullName --dry-run
    if ($LASTEXITCODE -ne 0) { break }
    ..\.venv\Scripts\python.exe -m app.market.import_research $snapshot.FullName --apply
    if ($LASTEXITCODE -ne 0) { break }
}
```

Check countries on the authenticated live overview. Keep `MARKET_NONCOMMERCIAL_RESEARCH=false` for ordinary deployment. When a workspace is explicitly noncommercial, you can enable it to view Comext observations and preliminary Belize district counts. Those rows are outside provider prompts, snapshots and CSV. Programme links lead to the original activity, not to a verified consumer pickup point. No Firecrawl credits were used for this collection.
