# UI guide

The Expo and Next.js apps are independent, replaceable presentation layers. Route or entry files mount feature controllers, which hand typed values and callbacks to presentation. Server schemas, deterministic services and authorization live in `backend/app`.

The homepages at `/` and `/en/` share the same landing view and render the corresponding document language. The site's app links open the corresponding preview. The preview passes `lang=es` or `lang=en` to the consumer web app, which stores the chosen language locally and removes the parameter so its language switch works across refreshes.

The app previews at `/app/` and `/en/app/` mount `AppPreview` inside `SiteFrame`. The site language switch opens the equivalent preview route. Both the titled iframe and the new-tab link use `mobileLink(language)`, which reads `NEXT_PUBLIC_MOBILE_URL` at build time. The embedded Expo app owns search, plan recovery, consent and optional location. Browsers can partition storage for embedded pages, so recovery with a saved access key remains available when opening the app separately. [Preview component](../apps/web/src/ui/AppPreview.tsx) · [App URL helper](../apps/web/src/api/demo.ts)

The preview carries the existing Georgia headings, system-ui body, green accent and pale surfaces into a desktop layout with the walkthrough and download section beside the phone. At 860 px and below, the phone and its new-tab link follow the introduction, with the walkthrough and downloads underneath. The App Store and Google Play placeholders both target the descriptive status on the page. The fictional build marks the sample data and uses Santa Cruz in its walkthrough. The live build uses generic location and budget steps. [Shared theme](../apps/web/src/theme/globals.css) · [Preview layout](../apps/web/src/theme/app-preview.css) · [Bilingual copy](../apps/web/src/i18n/app-preview.ts)

The local finish review cleared the English desktop and Spanish 390 px layouts. The website build passed. Chromium checks on the local site and on Railway verified both preview languages, the link targets, and an in-frame search and plan save that persisted after reloading. Public Railway verification also reopened a fictional plan using its access key in a fresh mobile-size context. [Browser acceptance tests](../tests/browser.spec.ts) · [Test results](TEST_RESULTS.md)

The business dashboard uses shared components at `/negocios/` and `/en/business/`. Its language link opens the corresponding dashboard route. Both routes use the same browser session and saved proposal keys. Filters and unsaved sourcing selections reset when the page changes. The route supplies the locale to the UI, date and CRC formatting, and the API client.

`BusinessDemo` composes the market workspace and the retained sourcing controller. `useMarket` owns filtering, assistant requests and report recovery. `MarketView` and `MarketEvidence` render released API data, including bar charts with expandable tables. Dashboard typography, cards and responsive layout are in `apps/web/src/theme/market.css` and reuse shared tokens.

The consumer catalogue feature owns filters, results and pagination. `CatalogueView` renders that state and reuses `ListingCard` for source, date, price, stock and conditions. The controller transfers a listing's category and locality into the recommendation workflow. The API provides price comparisons and affordability calculations.

Search and Catalogue share `DiscoveryFields` for country, autocomplete, optional straight-line distance, budget and price display currency, plus `ProductChoices` for multiple selections. `SelectField` and `LocationInput` provide native and browser controls. `useLocalitySearch` owns debounced requests and discards superseded responses. The domain layer centralizes country, currency and preset defaults. `CoverageNote` and `PriceNotes` render server-provided geography and conversion context. The chat controller holds the temporary conversation, and `GuideView` handles the composer, reviewed answers and source links.

| Concern | Mobile | Web |
| --- | --- | --- |
| Thin entry | apps/mobile/index.ts and app/App.tsx | apps/web/app |
| Controllers | apps/mobile/src/features/useConsumer.ts | apps/web/src/features/useBusiness.ts |
| Pure form helpers | apps/mobile/src/domain/form.ts | apps/web/src/domain/sourcing.ts |
| Transport and storage | apps/mobile/src/api/demo.ts | apps/web/src/api/demo.ts |
| Voice and labels | apps/mobile/src/i18n/copy.ts | apps/web/src/i18n/copy.ts |
| Tokens | apps/mobile/src/theme/tokens.ts | apps/web/src/theme/globals.css |
| Primitives and composition | apps/mobile/src/ui | apps/web/src/ui |

Change the accent, paper, text, focus, spacing and typography tokens in the respective theme. Web aliases map the CSS variables into Tailwind's semantic theme. Update layout and component variants in the UI directories. `SiteHeader` and the app header own the provisional wordmark. The retailer map bundles Leaflet and fetches attributed base tiles when displayed.

Keep programmatic names, accessible heading levels, live statuses, control focus and the meaning of unknown values when replacing a view. Phone layouts use wrapping controls and stacked results. Business tables have a keyboard-focusable scroll container. All actions preserve an explicit retry path. Keep recovery keys out of URLs.

Run `npm run typecheck`, `npm run build` and the browser acceptance suite after replacing a token or view. See [observed test results](TEST_RESULTS.md) for the shipped check.

### Live-mode additions

The consumer budget uses a browser range input, a separate exact value and currency-specific presets. Native uses adjustable step controls alongside the exact entry. Existing country controls and the public gazetteer work independently of the Places key. Google suggestions and nearby stores are optional and ephemeral. The catalogue and saved plan render scope, source, freshness and original currency returned by the API. Verified branch and distribution locations show straight-line distance in kilometres when available. The business dashboard can group published coverage by country, administrative area and locality. Staff review controls remain in the trusted operator CLI.

Submitted locality searches can use Nominatim, with visible attribution and an independent GeoNames locality ID. Live results present OpenStreetMap places with a category, straight-line distance, map date and object source. Mapped locations have unconfirmed stock and services. Independently documented stores and verified distribution programmes retain their own supporting evidence.

The business branch map in `MarketMap.tsx` groups the scoped API offers by retailer location. It renders a basemap and source-linked popups. `useMarket.ts` applies the area scope returned by the analyst and `MarketView.tsx` opens the supply map. The independent geographic intelligence canvas continues to show coarse data. Both use the market theme and localized labels.

The prototype catalogue marks source-attributed observations and distinguishes publisher-reported online orderability from branch stock. The catalogue and recommendations show a single card per canonical product. Expand the card to choose a genuine variant, compare retailer offers, and inspect source and price history. The product guide can display those same grouped results from a typed search and retains reviewed education during a provider outage. Pending or historical community suggestions remain visually distinct from verified programs. [Prototype operations](PROTOTYPE_INGESTION.md)

The public partnership page uses the shared SiteFrame, English/Spanish routes and an accessible consent form. The live and demo builds point at separate API origins. The live catalogue and provider controls show missing evidence without using demo data.
