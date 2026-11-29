# Implementation handoff

The soft pink frontend is ready for local visual review on `redesign/soft-pink`. Use the [landing page](http://127.0.0.1:3213/site/en/), [consumer app](http://127.0.0.1:3213/?lang=en) or [market dashboard](http://127.0.0.1:3213/site/en/business/). The working copy has an ignored screenshot gallery at `build/soft-pink/visual-review.html`. The public Railway project serves the previous frontend until the user approves the redesign. [Restore and verification](FRONTEND_RESTORE_POINT.md) · [Local setup](../README.md#local-soft-pink-frontend-review)

The fictional demo is deployed in the new [Ciclolocal Railway project](https://railway.com/project/6ba7ee3e-dc47-4a1c-9d3c-62821db960fd). Use the [English business dashboard](https://website-production-ab196316.up.railway.app/en/business/) and [consumer app](https://consumer-production-e0e5f20b.up.railway.app/?lang=en). The [API readiness endpoint](https://api-production-4a7457ae.up.railway.app/ready) checks the dedicated demo database. The GitHub repository is now [mivvi6767/Ciclolocal](https://github.com/mivvi6767/Ciclolocal). See the [hosted demo script](DEMO_SCRIPT.md#hosted-fictional-demo) and [deployment checks](TEST_RESULTS.md).

The website phone preview was deployed from `d6f68c9` and tested on the public Railway URL. Use the [English preview](https://website-production-ab196316.up.railway.app/en/app/) or [Spanish preview](https://website-production-ab196316.up.railway.app/app/). Railway has `ciclolocal.xyz` attached to the website service, and the API accepts its HTTPS origin. Porkbun publishes the matching ownership TXT. The apex routing record and Railway certificate validation remain pending. After those are complete, repeat the hosted browser checks on the custom domain. [Registrar and verification steps](../README.md#custom-website-domain) · [Preview implementation](UI_GUIDE.md)

The local rehearsal runs API 1.16.0 on port 8316 for the Supabase-backed research preview and port 8421 for the isolated fictional demo. Use [consumer web on 8085](http://localhost:8085/?lang=en), [business research on 3000](http://localhost:3000/en/business/) and [fictional business on 3202](http://localhost:3202/en/business/). Hard-refresh an existing business tab after rebuilding its export. The [optional same-origin preview](../README.md#optional-same-origin-fictional-preview) uses separate build directories and a seeded demo SQLite file. See the [demo script](DEMO_SCRIPT.md) before recording.

Supabase revision 0008 and API contract 1.9 add canonical product groupings, offer price history and scoped semantic decisions. Revision 0007 added bounded Firecrawl discovery and an isolated prototype catalogue. Revision 0006 remains the attributed OpenStreetMap layer. See [prototype operation and source review](PROTOTYPE_INGESTION.md). Submitted Nominatim searches, Geofabrik imports and the separate geography worker are described in [OpenStreetMap operations](OPENSTREETMAP.md). The latest directive is [the November 28 specification](LIVE_CATALOGUE_SPEC.md). See the final [work log](WORK_LOG.md) and [test evidence](TEST_RESULTS.md) for results.

## Local previews

| Surface | Isolated local URL |
| --- | --- |
| Public live-mode site | [English site](http://localhost:3201/en/) · [Partnerships](http://localhost:3201/en/partners/) |
| Consumer live-mode app | [English app](http://localhost:8282/?lang=en) |
| Live-mode API | [Readiness](http://localhost:8201/ready) · [Products](http://localhost:8201/api/v1/products) |
| Fictional judging site | [English site](http://localhost:3200/en/) · [Dashboard](http://localhost:3200/en/business/) |
| Fictional judging app | [English app](http://localhost:8281/?lang=en) |
| Fictional judging API | [Readiness](http://localhost:8420/ready) · [Products](http://localhost:8420/api/v1/products) |

These are local processes backed by isolated test schemas. Use fictional form inputs in these previews. The isolated live-mode preview includes a fictional branch and offer for the geography test. The configured hosted database contains zero published listings and programs. The demo contains 40 fictional listings. For a fresh local checkout, see [README](../README.md) and the configured scopes in [operations](LIVE_OPERATIONS.md).

### Current prototype app

The [prototype browser app](http://localhost:8081/?lang=en) points to the prototype API on port 8303. Open **Catalogue** with Costa Rica selected to see the two Foemi products. **Details and offers** opens pack options and the price history for the selected offer. Ask the guide “Where can I find reusable pads with 10,000 colones?” to see real catalogue results and their availability limitations. The previous API on port 8302 still serves reviewed live catalogue endpoints and the independently licensed OpenStreetMap layer.

### OpenStreetMap local preview

The [browser app on port 8081](http://localhost:8081/?lang=en) also reads OpenStreetMap geography through its selected preview API. Enter **Liberia** in Costa Rica, submit the search, then open **Look up nearby stores**. The map results display source attribution, map date and unconfirmed availability. Keep the live geography preview for real map lookups. The table above identifies the separate fixture previews.

### Fix a local browser connection error

Check the API URL used by the Expo build. The live fixture preview points to port 8201 and the prototype browser app points to port 8303. Include `http://localhost:8081` alongside the other origins in `ALLOWED_ORIGINS` for the API selected by the build. Restart the API and refresh the web app. The origin includes the scheme, hostname and port.

The [business dashboard on port 3000](http://localhost:3000/en/business/) has a separate local live API on port 8306. Its ignored `apps/web/.env.local` sets `NEXT_PUBLIC_API_URL=http://127.0.0.1:8306`, `NEXT_PUBLIC_MARKET_MODE=live` and `NEXT_PUBLIC_MOBILE_URL=http://localhost:8081`. Run `npm run build -w @ciclolocal/web` from the root after changing a public URL. The port 8201 fixture API is configured for the isolated site on port 3201.

Restart the dashboard API from the repository root in PowerShell when needed. Use the existing root `.env` database settings.

```powershell
cd backend
$env:DATASET_SCOPE='live'
$env:DEMO_MODE='false'
$env:ALLOWED_ORIGINS='http://localhost:3000,http://127.0.0.1:3000'
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8306 --no-access-log
```

## Hosted work in order

1. The configured Supabase database is at revision 0010 with PostGIS, OpenStreetMap geography, a separate prototype catalogue and populated market research. Use the configured project DSN to verify the revision. The [database runbook](DATABASE_SCHEMA.md) covers migrations on a separately authorized target.
2. For the commercial collector, obtain one documented Costa Rican retailer permission and use the configured capped Firecrawl key. Prototype collection is available through the separate worker commands. Review and enable the source, run the offline plan and capped network dry-run, apply, then verify the actual scope, source dates, counts and consumer view. Use the [collector commands](LIVE_OPERATIONS.md).
3. Spur's authenticated registry and short GLM completion passed locally. Verify structured output for the approved real evidence in the Railway environment before enabling semantic cron. Run the stage-specific smoke commands and inspect their outcome before increasing the call budget. Connect the API, Expo and site origins, configure the separate Railway jobs and verify from a fresh phone outside the team network. [Semantic operation](PROTOTYPE_INGESTION.md#spur-semantic-processing)
4. Configure the separate monthly OpenStreetMap worker and a permitted Nominatim endpoint if needed. Google remains optional and disabled by default. Enable it only after key restrictions, billing, attribution and privacy notices are approved. Review an active NGO program for the public directory. Agree on inquiry access and retention and publish governing notices before broad launch. Real consumer demand collection remains disabled.

## External research handoff

The configured Supabase preview contains 75 unique products and 115 offers. In the [local consumer app](http://localhost:8081/?lang=en), open **Catalogue**, choose **Guatemala**, and select **Search catalogue** to see **Merula**. Its details display the original price in GTQ, the unverified price date and the retailer source action. The import audit retains the 109 held offers and the 16 community leads. Twelve of the leads are new private pending programme records. Review source or location evidence before moving any held offer or programme into the consumer experience. [Import and replay instructions](RESEARCH_IMPORT.md)

## Market intelligence previews

The live business preview has reviewed national indicators for all seven Central American countries. The Economic indicators, Wholesale and procurement, Material sourcing and Market opportunities views display the relevant research even when demand and product supply are unavailable. The local API uses `MARKET_NONCOMMERCIAL_RESEARCH=true` for the hackathon preview. See the [regional coverage and replay commands](REGIONAL_MARKET_RESEARCH.md) before enabling this flag elsewhere.

Open the [fictional market demo](http://localhost:3202/en/business/) to compare two offers for the same Nube 20-pad pack, view its dated history, switch map measures, ask the analyst and export a saved pricing report. Its fictional consumer app on port 8283 and the dashboard use port 8421 and a separate SQLite fixture. Set both frontend API URLs to port 8421, allow both origins, and seed using DATASET_SCOPE=demo. The [live business dashboard](http://localhost:3000/en/business/) uses the updated Supabase-backed API on port 8306. The consumer prototype continues to use port 8303.

For the populated seven-country presentation, set `DATASET_SCOPE=demo`, `MARKET_REGIONAL_DEMO=true` and the dedicated SQLite `DATABASE_URL` on port 8421. Set `AI_ENABLED=true` and use the configured server-side provider for model-written analyst answers. Unknown topics return clarification without a completion. Build with `CICLOLOCAL_BUILD_REGIONAL_DEMO=true`, `NEXT_PUBLIC_MARKET_MODE=demo`, `NEXT_PUBLIC_API_URL=http://127.0.0.1:8421` and `NEXT_PUBLIC_MOBILE_URL=http://localhost:8283`. Run `npm run build -w @ciclolocal/web` and serve `apps/web/build/fictional-web` on port 3202. The synthetic additions are generated within the demo overview and require no new stored rows. The existing fictional SQLite database preserves saved reports and plans.
