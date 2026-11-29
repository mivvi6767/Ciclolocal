# UI guide

The Expo and Next.js apps are independent, replaceable presentation layers. Route or entry files mount feature controllers, which hand typed values and callbacks to presentation. Server schemas, deterministic services and authorization live in `backend/app`.

The redesign uses a shared rose, blush and plum palette. The public site uses self-hosted Playfair Display and DM Sans. The dashboard uses DM Sans and the Expo app uses platform sans. Keep the web and Expo color values aligned when changing the palette. [Design system](../DESIGN.md) · [Web theme](../apps/web/src/theme/globals.css) · [Expo tokens](../apps/mobile/src/theme/tokens.ts)

The homepages at `/` and `/en/` share `Landing` and the corresponding document language. The wide layout places the mission and primary actions beside the same working `PhonePreview` used by `/app/` and `/en/app/`. The hero stacks at narrow widths. The dedicated preview adds a walkthrough and App Store and Google Play placeholders that link to a descriptive status. Its fictional walkthrough uses Santa Cruz, while the live copy uses generic location and budget steps. The site menu retains all destinations and keeps the locale switch available. [Landing](../apps/web/src/ui/Landing.tsx) · [Preview layout](../apps/web/src/theme/app-preview.css) · [Site header](../apps/web/src/ui/SiteHeader.tsx)

The titled iframe and new-tab link both use `mobileLink(language)`, which reads `NEXT_PUBLIC_MOBILE_URL` at build time. The app stores the selected locale locally and clears the launch parameter so the in-app switch works across refreshes. Browser storage can be partitioned for embedded pages. Keep access-key recovery available when opening the app separately. [Preview component](../apps/web/src/ui/AppPreview.tsx) · [App URL helper](../apps/web/src/api/demo.ts)

`ConsumerView` keeps Home, Browse, AI Guide and Saved available in the four-action dock below the scrolling content. Home offers recommendations. Browse opens the product catalogue with price and product filters for comparing offers. Icons accompany localized labels and the selection state is exposed to assistive technology. The guide discloses sources and keeps reviewed guidance available without AI. [Consumer view](../apps/mobile/src/ui/ConsumerView.tsx) · [Consumer primitives](../apps/mobile/src/ui/primitives.tsx) · [Guide](../apps/mobile/src/ui/GuideView.tsx)

The business dashboard uses shared components at `/negocios/` and `/en/business/`. Its language link opens the corresponding dashboard route. Both routes use the same browser session and saved proposal keys. Filters and unsaved sourcing selections reset when the page changes. The route supplies the locale to the UI, date and CRC formatting, and the API client.

`BusinessDemo` composes the market workspace and sourcing controller. `useMarket` owns filtering, assistant requests and report recovery. `MarketView` and `MarketEvidence` render released API data. Grouped navigation moves above the workspace on narrow screens and labels wrap in full. KPI cards disclose missing metrics, charts retain visible values and expandable tables, and trend lines break across sparse months. The analyst example sits beneath its question field. Fictional values and illustrative retailer positions carry visible labels. [Dashboard theme](../apps/web/src/theme/market.css) · [Market view](../apps/web/src/ui/MarketView.tsx) · [Market evidence](../apps/web/src/ui/MarketEvidence.tsx)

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

Run `npm run typecheck`, `npm run build` and the browser acceptance suite after replacing a token or view. In the local redesign, all 19 browser tests passed, including the tagged WCAG checks. The finish review cleared the captured routes after confirming sparse-month chart spacing, complete navigation wrapping and the example below the analyst field. All 52 layout checks passed. The configured analyst returned a successful benchmark response with 723 provider-reported tokens. These checks cover browser exports. Native testing and redeployment were outside this run. [Observed test results](TEST_RESULTS.md)

### Live-mode additions

The consumer budget uses a browser range input, a separate exact value and currency-specific presets. Native uses adjustable step controls alongside the exact entry. Existing country controls and the public gazetteer work independently of the Places key. Google suggestions and nearby stores are optional and ephemeral. The catalogue and saved plan render scope, source, freshness and original currency returned by the API. Verified branch and distribution locations show straight-line distance in kilometres when available. The business dashboard can group published coverage by country, administrative area and locality. Staff review controls remain in the trusted operator CLI.

Submitted locality searches can use Nominatim, with visible attribution and an independent GeoNames locality ID. Live results present OpenStreetMap places with a category, straight-line distance, map date and object source. Mapped locations have unconfirmed stock and services. Independently documented stores and verified distribution programmes retain their own supporting evidence.

The business branch map in `MarketMap.tsx` groups the scoped API offers by retailer location. It renders a basemap and source-linked popups. `useMarket.ts` applies the area scope returned by the analyst and `MarketView.tsx` opens the supply map. The independent geographic intelligence canvas continues to show coarse data. Both use the market theme and localized labels.

The prototype catalogue marks source-attributed observations and distinguishes publisher-reported online orderability from branch stock. The catalogue and recommendations show a single card per canonical product. Expand the card to choose a genuine variant, compare retailer offers, and inspect source and price history. The product guide can display those same grouped results from a typed search and retains reviewed education during a provider outage. Pending or historical community suggestions remain visually distinct from verified programs. [Prototype operations](PROTOTYPE_INGESTION.md)

The public partnership page uses the shared `SiteFrame`, English and Spanish routes, and a labeled inquiry form with required consent. The mobile layout places the form above the opportunity cards. The fictional workspace illustrates the form and the live workspace stores consented inquiries. The live and demo builds point at separate API origins. The live catalogue and provider controls show missing evidence without using demo data. [Partnership page](../apps/web/src/ui/Partners.tsx) · [Inquiry form](../apps/web/src/features/PartnerInquiry.tsx)
