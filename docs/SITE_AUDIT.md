# CicloLocal site audit

November 29, 2026. Scope covers the bilingual local landing pages, partnerships page, business dashboard, its data modes, and the market assistant. Browser checks used Chromium at 390 and 1360 px. Findings describe the local builds and configured Supabase project.

## Findings

| Priority | Finding | Outcome |
| --- | --- | --- |
| P1 | The live market answer took 51.02 seconds. The route awaited optional Spur context before returning the reviewed result, even without market evidence. | The website now displays the reviewed answer first. If evidence and a provider are available, optional context loads separately. Empty scopes skip Spur. Status text keeps the reviewed answer visible when enrichment is unavailable. |
| P1 | Live appeared broken because the KPI values were unavailable with little explanation. API requests succeeded. Supabase has no published live product listings or released demand and no approved aggregate snapshot is configured. There are 4,452 mapped Costa Rica retailer locations in the separate geographic layer. | The dashboard now explains the missing demand and approved listings, and clarifies what mapped places represent. The demo-mode build offers a direct way back to its fictional scenario. Publishing real market evidence still requires the existing review and privacy release processes. |
| P1 | The assistant routed “highest price” and “lowest price” to the same lowest-price response. | Requested direction now selects the correct end of a comparable offer group and keeps the original evidence references. |
| P2 | The live site's footer and page descriptions described it as fictional. | The footer and metadata now describe the site. The dashboard's data badge still identifies the selected mode. |
| P2 | Closely spaced map markers and smaller navigation links can be harder to hit on a phone. | The existing keyboard controls and coverage table provide alternate access. The audited pages had no page-wide overflow at 390 px. |

## Technical assessment

| Dimension | Score | Evidence |
| --- | ---: | --- |
| Accessibility | 3/4 | Automated axe checks found no violations on the audited pages. Chromium verified keyboard activation. Status announcement semantics were checked in the markup. A complete assistive-technology review remains outside these checks. |
| Performance | 3/4 | The largest observed delay was the assistant's optional provider wait. The reviewed result now bypasses that wait. Local timing does not represent a slow-network benchmark. |
| Responsive design | 3/4 | The audited pages fit both viewports. Dense table content and close map markers still affect phone ergonomics. |
| Theming | 3/4 | The public site and dashboard use the same palette and semantic tokens. The audit covers the existing light theme. |
| Implementation integrity | 3/4 | The assistant preserves evidence validation and the site distinguishes demo, approved business evidence and map records. The live data supply gap remains. |

Total **15/20**. The dashboard rendering and evidence boundaries passed the audit. The main unresolved user-facing limitation is the lack of live market evidence.

## Recheck

- The Supabase-backed assistant returned the empty-evidence result in 1.21 seconds through FastAPI. The updated live phone-width browser showed it in 889 ms. The fictional assistant returned a grounded Santa Cruz answer.
- The port 3202 demo uses an isolated database. Its Live filter can display an approved market snapshot if one is supplied. The port 3000 dashboard uses Supabase on port 8306.
- All five browser routes returned HTTP 200 with no page errors, horizontal overflow or automated axe violations. Three targeted Playwright cases passed in a serial run after an overview wait timed out in the concurrent run. The assistant regression held the enhancement request open and verified that the reviewed answer remained visible.
