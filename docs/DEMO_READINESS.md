# CicloLocal demo readiness

**Verdict · APP DEMO READY — LIVE AI BLOCKED**

Both local workflows completed with the reviewed fallback. A genuine Spur completion was observed for a short stock-and-delivery choice tested directly. The two strict frontend runs did not receive an accepted completion.

## Environment verified on November 29, 2026

Audit started from `72341a5` on `main`. The baseline consumer and business APIs ran on ports 8303 and 8306 respectively. The rebuilt [consumer app](http://localhost:8085/?lang=en) and [business workspace](http://localhost:3000/en/business/) both use FastAPI 1.11.0 on [port 8316](http://127.0.0.1:8316/ready). They use the configured Supabase database, verified at revision `0010`. The [fictional workspace](http://localhost:3202/en/business/) uses its separate sample database via port 8421. No migration or catalogue import was required.

The provider tested was Spur Compute at `https://ai.spuric.com/v1`, model `spur-glm-5-3`, with the configured key present only on the server. Both web exports built locally. No hosting CLI or linked Railway, Vercel or EAS project was available in the workspace. The owner must select the authorized hosting projects, set the existing HTTPS origin and secret configuration, and run the phone verification in the deployment runbook. [Deployment steps](../README.md#independent-deployment)

## Acceptance matrix

| Feature | Status | Actual evidence | Root cause | Minimal fix | Retest |
| --- | --- | --- | --- | --- | --- |
| Live consumer search and recovery | pass | Phone-width Chromium selected Liberia, Costa Rica, CRC 10,000 and reusable pads. The Foemi kit appeared once with source action. The saved plan reopened after refresh. | Existing scoped search and save worked. | Preserved deterministic retrieval and persistence. | Browser asserted a useful catalogue response even when the AI path fell back. Spanish Belize returned no products. |
| Honduras overview and Belize indicators | pass | Honduras returned 42 external records and 1,292 independently mapped places. Belize returned 38 external records and displayed district population and World Bank sources. | The live empty dataset defaulted to one month. A date change also hid the independent map count. | Default to January through the current Costa Rica reporting month. Apply the period to dated supply and released demand. Keep research reference years and map snapshots independent. | Browser checked 77 country-tab combinations. Honduras opened as January–November 2026. Future months return 422 with a localized explanation. |
| Research, retail and demand modes | pass | Seven research countries. Live business supply excluded all 395 staged rows. Zero released demand cohorts. Separate fictional prices and demand appeared on port 3202. | Consumer preview source permissions and real demand release rules govern different datasets. | Label the configured noncommercial workspace as Research preview. Explain date exclusion and approval gaps separately. | Country counts from SQL, paginated consumer and business API results, English and Spanish views. No scope grants added. |
| Business report recovery | pass | Saved and reopened a Costa Rica overview after refresh. Scope, filter dates and allowed research references persisted. | Existing scoped snapshots worked. | Retain the source eligibility rules and existing report access. | Browser verified restricted research was absent from the saved snapshot. |
| Provider authentication and inference | pass | `GET /models` returned 200 in 0.15 s and listed `spur-glm-5-3`. Minimal chat returned 200 in 1.04 s with model `spur-glm-5-3`, finish `stop` and text `CICLOLOCAL_OK`. | Transport access in the sandbox required approval. The authenticated service accepted the test. | Keep provider configuration on the backend. | Direct Spanish consumer, English consumer and Belize evidence prompts each hit their 20 s read deadline with the initial token cap. |
| Live consumer guide enrichment | blocked | In the strict browser run, request `b26ba3c9-b968-488f-ab08-c3675ee907ca` returned `provider_unavailable` in 18.95 s. The grouped results and reviewed guidance were usable. | The original guide ran education selection before retrieving offers and stopped at five seconds. The direct evidence probe also confirmed a completion-length issue. The final bounded request still had no accepted selection. | Retrieve first, send only verified unresolved checks, and validate a short response with 512 tokens and no retries. | API smoke and browser fallback passed. Strict live acceptance failed. |
| Live business analyst enrichment | blocked | In the strict browser run, request `aec2845f-ddc2-4b32-bc02-c659fbb7021d` returned `unavailable` in 17.43 s. The immediate reviewed answer cited Belize evidence. | The earlier prompt and 120-token cap could exhaust the model's output budget. The compact final call still had no accepted selection. | Send the chosen scope and compact eligible source facts, with the same bounded token budget. Keep the immediate reviewed reply. | API smoke and browser fallback passed. Strict live acceptance failed. |
| Fictional demand privacy | pass | An isolated fixture exercises 9 suppressed sessions, 10 eligible consenting sessions, closed-month sealing and complementary suppression. | Small cohorts and incomplete partitions require suppression. | Keep release rules and opt-in separate. | Tests exercise opt-out, duplicate retry, withdrawal, partial partition, absence of IDs in export and sealed counts. |
| Frontend key isolation | pass | Exact configured Spur key absent from 23 built JavaScript and HTML files. | Credentials configured server-side. | Preserve separate public build variables and backend secrets. | Bundle scan returned zero matches. |
| Public deployment and physical phone | blocked | Fresh builds and CORS verified on loopback. HTTPS public URLs and a physical-device session were unavailable. | Hosting projects and an off-network phone were unavailable in this session. | Use the authorized Railway and static or Expo projects. | Verify `/ready`, HTTPS, exact origins and both save/reopen flows on a real phone. |

## Supabase and rendered coverage

| Country | Stored staged offers | Consumer-eligible offers | API groups | Held or ineligible offers | Research-preview business offers | Live business offers | External records | Trade | Procurement | Supplier leads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Belize | 0 | 0 | 0 | 0 | 0 | 0 | 38 | 0 | 0 | 2 |
| Guatemala | 86 | 23 | 23 | 63 | 0 | 0 | 37 | 5 | 0 | 2 |
| Honduras | 74 | 1 | 1 | 73 | 0 | 0 | 42 | 7 | 1 | 2 |
| El Salvador | 104 | 13 | 12 | 91 | 0 | 0 | 37 | 3 | 0 | 2 |
| Nicaragua | 25 | 25 | 20 | 0 | 0 | 0 | 31 | 2 | 0 | 2 |
| Costa Rica | 87 | 48 | 14 | 39 | 0 | 0 | 48 | 12 | 2 | 2 |
| Panama | 19 | 5 | 5 | 14 | 0 | 0 | 44 | 10 | 0 | 2 |
| **Total** | **395** | **115** | **75** | **280** | **0** | **0** | **277** | **39** | **3** | **14** |

Consumer group totals count canonical products, with multiple packs and offers nested under each product. For example the API returned the Foemi mixed kit as one group with 13 variants and the Cíclica Premium Cup as one group with six. Research preview uses the existing noncommercial flag, so trade and Belize district evidence appear only there. Live business authorization remains separate, and the fictional site stays on its own API and database. A Costa Rica purchase order provides historical institutional pack prices. Current wholesale prices, verified branch inventory and released real demand remain unavailable. [Sources and terms](CATALOGUE_SOURCES.md) · [Regional records](REGIONAL_MARKET_RESEARCH.md)

## Spur probe details and remaining gate

The account also advertised `spur-glm-air`. One bounded evidence request returned HTTP 200 in 10.0 s, reported `spur-glm-5-3` as the returned model, hit `finish_reason=length` at the 120-token budget and yielded no usable choice. A later 384-token request to the configured model returned HTTP 200 in 10.51 s, used 380 completion tokens, finished with `stop` and returned `stock`. The application now caps evidence choices at 512 generated tokens and 18 seconds with no retries. The browser checks keep provider outcomes distinct from fallback. A recording that meets the live acceptance criteria is still pending. [Spur documentation](https://ai.spuric.com/docs)

After the provider is consistently responsive for the two evidence prompts, rerun `tests/demo-readiness.spec.ts` with `PLAYWRIGHT_READINESS_REQUIRE_AI=true`. That test requires the two real browser requests to return accepted selections and writes the two recorded captures on success. See [demo script](DEMO_SCRIPT.md) for the prompts. Public hosting, off-network device verification, new supplier data, broader coverage and model changes remain outside this completed local rehearsal.

## Local startup and verification

Start the configured release API from `backend` using the existing server-side project secrets.

```powershell
$env:DATASET_SCOPE = 'live'
$env:DEMO_MODE = 'false'
$env:PROTOTYPE_CATALOGUE_ENABLED = 'true'
$env:INGESTION_MODE = 'prototype'
$env:INGESTION_ENABLED = 'false'
$env:MARKET_NONCOMMERCIAL_RESEARCH = 'true'
$env:ALLOWED_ORIGINS = 'http://localhost:3000,http://localhost:8085'
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8316 --no-access-log
```

From the root, build with `NEXT_PUBLIC_API_URL=http://127.0.0.1:8316`, `NEXT_PUBLIC_MARKET_MODE=live`, `NEXT_PUBLIC_MOBILE_URL=http://localhost:8085`, `EXPO_PUBLIC_API_URL=http://127.0.0.1:8316` and `EXPO_PUBLIC_DATASET_SCOPE=live`. Run `npm run build`. Serve `apps/web/out` at 3000 and `apps/mobile/dist` at 8085. Keep the fictional API and its exports separate from the live build. Production builds require the actual HTTPS origins in place of local values. [Test commands and observed results](TEST_RESULTS.md)
