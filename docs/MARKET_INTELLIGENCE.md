# Market intelligence and consent

## Dashboard evidence

| Area | Implementation |
| --- | --- |
| Overview and demand | Requests, suitable options and recorded barriers use released cells. The median budget is a band among released, reported budgets in each currency. Exact budgets are unavailable to business users. |
| Supply | Counts distinguish observed listings, known canonical products, distinct retailer names, documented branches, current prices and dated prices. Verified free and subsidized programmes use the consumer directory's publication and freshness checks. |
| Competitive pricing | Comparisons use the same canonical product and variant, exact pack size, comparable unit and original currency. Current offers provide the pack minimum, median and maximum. Dated regular observations for eligible database offers preserve history and ignore superseded observations. |
| Geography | A map and a coverage table show released demand, unmatched requests, out-of-budget outcomes, approved supply, retailer coverage and verified assistance. Markers use public GeoNames localities. Natural Earth supplies country outlines. Attributed OpenStreetMap coverage is reported separately from approved retailer supply. |
| Affordability and opportunities | Compare the top of a released budget band against the lowest current observed pack price in the same locality, category and currency. Opportunity actions suggest further investigation into affordability, distribution, coverage or appropriate materials. |
| Reports and exports | Save overview, category, affordability, pricing, opportunity and distribution snapshots. Existing material sourcing proposals use their own save and recovery service. CSV export shares report authorization and release rules. |
| AI analyst | Resolves country, category and topic from the question and active filters. Code composes reviewed answers from released aggregates and comparable prices. Spur can select supporting context from those answers. Failed or invalid selections return the reviewed answer and sources. |

The fictional scenario includes Costa Rica, Guatemala and Nicaragua. Costa Rica includes two offers for the same 20-pad pack and a prior dated price for one offer. Demo releases use closed months and require ten consenting sessions per disjoint cell. Live consent collection remains disabled. Live supply requires publication approval.

Overview, Demand intelligence, Supply and retailers, Market opportunities, Material sourcing and Reports are shared across the bilingual business routes. The commercial product helps organizations investigate affordability, access and distribution. The free consumer app serves people first. SDG 6 Target 6.2 stays primary, with responsible sourcing a supporting SDG 12 benefit. Demo metrics describe the workflow and its records. [UN Goal 6](https://sdgs.un.org/goals/goal6)

## Consumer discovery and consent

The standard search and the guide's **Find this type of product** action open the same recommendation form and use the same catalogue API. The guide carries only the selected product category and the saved structured search identifies the route as guide-assisted. The app shows existing documented retailer names and the availability information the catalogue actually has. Advice and chat messages stay out of the event.

A saved discovery is eligible only after explicit consent. Unresolved locations, client request failures and draft or chat messages create no analytics events. A known public locality outside the pilot can contribute its coarse administrative area and a limited-coverage result. The event holds mode, country, coarse area, category codes, budget currency and band if provided, evidence outcome, match count and consent time. It never receives address, device coordinates or raw chat. Rows link to private plans for receipt authority. The fingerprint uses the session, discovery month and coarse preferences to make equivalent retries across manual and guide entry share one receipt. At release only one latest event per session in a month, region and category is used. One session is a privacy threshold unit, not a claim to identify one person. Sales and requested pack quantities are separate concepts.

The search evidence distinguishes suitable, verified availability barriers, otherwise suitable options outside budget, uncertain availability, unknown outcomes, missing coverage and unresolved localities. There is a separate classification for unavailable providers in approved aggregates. A transport failure in this app returns an error and creates no demand event. Missing coverage alone is never used as an access gap.

## Releases and interpretation

Operators seal a closed Costa Rica calendar month using `python -m app.publish_demand YYYY-MM`. A country, coarse area, month and category cell is published at ten or more consenting sessions. Requests with multiple product interests count once under a broad category. Outcome and budget partitions are published only if every nonzero subgroup, including the unpublished-budget remainder, reaches the threshold. Otherwise the whole partition is withheld. Every filter, trend and KPI groups the same released cells. Analysts can use a recorded zero when a known-outcome denominator exists. Unsupported scopes display unavailable. The match rate is suitable outcomes divided by suitable outcomes plus recorded barriers. Requests dropped from either outcome partition are excluded from that denominator.

Fictional board scenarios live in `data/seed/market-demo.json`. Sealed demo cells replace any fictional baseline cell for the same country, area, category and month. Their origin remains visible. Older sourcing scenarios retain legacy identifiers and authorization paths. The sourcing interface shows scenario titles and actions for those records.

Withdrawal removes the private signal and any equivalent receipt link. Already sealed aggregates remain fixed. Run `python -m app.publish_demand --prune` as a recurring operator job to remove consent events older than 180 days. Saved plans and business reports remain separate from that retention job. Browse sessions and publishing access should receive a reviewed retention policy before any live consumer pilot.

## Supply and mode isolation

The demo comes from the approved fictional catalogue. Listing observations keep pack size, currency, source and date. A retailer location is a distinct location observation. Verified inventory requires a dated branch observation. Unknown and outdated stock never counts as verified. Price ranges group compatible product types, currencies and pack sizes. Opportunities order recorded barriers with relevant observations first, then coverage checks, using barrier and request count as tie breakers. These rules rank follow-up work, not market size or probability of sales.

Live reads approved catalogue observations and can also read an operator-supplied market snapshot. An authorized operator can mount a publication-approved JSON snapshot outside the repository and set `MARKET_LIVE_SNAPSHOT` to its absolute path. The file contains `publication_approved: true`, `reviewed_on`, `cohorts` with `basis: "sealed_live"`, and a `supply` array with `is_sample: false`, source URL and observation date. The typed shape is in `backend/app/market/contracts.py`. Supply and demand can be sparse. Published market research comes independently from Supabase. [Regional research](REGIONAL_MARKET_RESEARCH.md)

No approved real source or live consumer pilot is configured in this environment. The existing restricted research vocabulary and approvals still apply. A future Places provider can supply potential retailer locations only. Review authorized usage, attribution, display and storage requirements before connecting that provider. Check stock and price with an independently approved source. [Catalogue source review](CATALOGUE_SOURCES.md) · [Google Places policies](https://developers.google.com/maps/documentation/places/web-service/policies)

## Reports and assistant

The business session automatically lists its own saved snapshots. A per-report recovery key also allows anonymous cross-device access. Only creation returns that key. The legacy sourcing module keeps its separate proposal recovery flow. Report contents are server-computed from the active filters and validated opportunity, with no user-supplied metrics.

The assistant classifies the question by country, category and topic and uses server-validated views. With a configured provider, FastAPI loads the [market analyst skill](../backend/app/market/skills/ciclolocal-market-analyst/SKILL.md) and requests an answer and a next action. The model receives the classified intent and eligible facts. Raw questions, access keys, private events and noncommercial-only research stay outside the request. FastAPI expands valid fact keys and keeps the reviewed answer when output is invalid, the provider times out or AI is disabled. The dashboard displays usage if the provider returns it. Suggested next steps are investigative and sourcing approvals remain outside the demo.

Questions without a recognized market topic get a localized prompt to rephrase and example questions. The request ends before retrieving evidence or calling the provider. Editing the question clears the prior answer and cancels any pending browser request.

The overview and supply views include an area map. Named-place questions can refine the dashboard selection and open its map. A retailer marker groups dated offers explicitly linked to the branch. The GeoNames center sets the view when eligible coordinates are missing. Fictional branches are labeled, and the separately released OpenStreetMap discovery layer does not establish stock. Configure a permitted tile URL and matching attribution with the public build variables when needed. [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/)

Live market metrics include the reportable known-outcome denominator and unmatched rate. The same release and complementary suppression rules govern both rates. Live supply can also be read from the scoped catalogue database. Online or chain observations never imply branch stock. See [API contract 1.6](API.md) and [operations](LIVE_OPERATIONS.md).
