# Specification deviations

The original baseline was `spec.md` v0.2. Approved revisions and deviations are recorded below. Add uniquely numbered entries before implementation where possible, link them from `WORK_LOG.md`, and retain their history.

## Entry template

### DEV-001 — Short descriptive title

- Date/time and agent:
- Status: PROPOSED / TEMPORARY / APPROVED / REJECTED / RESOLVED
- Spec version and section / requirement ID:
- Spec requirement (expected behavior):
- Actual or proposed behavior:
- Why deviation is needed:
- Alternatives considered:
- Impact (functionality, architecture, privacy, accessibility, cost, deployment, schedule):
- Approval status and reference (do not invent approval):
- Mitigation / verification / rollback plan:
- Affected files and tests:
- Associated commit if available:
- Follow-up owner/action and resolution:

### DEV-001 — Public deployment pending authorized accounts

- Date/time and agent: 2026-11-27T23:19:00-05:00, Codex.
- Status: TEMPORARY.
- Spec: v0.2 sections 5, 10.4, 16 and 17. Separate public HTTPS origins, early deployment and off-network physical phone verification.
- Actual: FastAPI backed by local PostgreSQL, with the independent Next.js and Expo web production builds served on loopback. No hosting or deployment credentials were supplied. Android APK remains optional and unbuilt.
- Alternatives considered: Deploy using established hosting accounts if authorized. Substituting a different stack or unauthenticated external hosting would change the delivery and ownership model.
- Impact and mitigation: Local runs verify the product workflows. Public and off-network checks are pending. Deployment steps and environment boundaries are in README.
- Approval: The spec authorizes a local fallback when credentials are unavailable. No public release was authorized or attempted.
- Verification / rollback: Build and test locally, then apply migrations, seed and verify three authorized HTTPS origins on a fresh physical phone. The local backing DB remains isolated.
- Files / tests: README.md, backend/Dockerfile, Expo and Next.js export configuration, docs/TEST_RESULTS.md. Commit reference in work log or handoff.
- Follow-up: Team supplies authorized hosting and confirms acceptance of the phone delivery method before publication.
- Catalogue addendum follow-up (2026-11-28): Revision 0002 and API v1.1.0 were verified locally. The catalogue release still awaits hosted PostgreSQL and API/Expo/website access, public URL checks, and the physical-phone reload test. See [catalogue verification](TEST_RESULTS.md#catalogue-10-verification).

### DEV-002 — Close reporting months before releasing contributed requests

- Date/time and agent: 2026-11-27T23:06:00-05:00, Codex.
- Status: TEMPORARY demo policy pending pilot governance.
- Spec: v0.2 sections 6.2, 8 and 17. Show sample demand and illustrate an opt-in signal as part of a sufficiently large cohort without revealing individuals.
- Actual: The demo immediately shows fictional baseline counts. New opt-ins are eligible for a one-time fixed monthly release after closure and only in a group of at least 10 contributions. They do not immediately change baseline counts.
- Reason / alternatives: A real-time count update could expose one newly contributed result by comparison with the previous count. Fixed disjoint cohorts and a closed release avoid that change. The privacy boundary takes priority over live demonstration timing.
- Impact and mitigation: The live demo shows the separated consent and reporting workflows. The automated suite verifies the closed-month path with 10 fictional requests. Withdrawals remove the underlying signal, and a prior aggregate remains fixed.
- Approval: No separate policy approval recorded. Conservative, reversible demo reporting policy.
- Verification / rollback: Workflow tests cover opt-in, idempotent retry, thresholding, publication and revocation. Change publication only with a replacement that preserves privacy.
- Files / tests: backend/app/services/demand.py, backend/app/publish_demand.py, backend/tests/test_workflows.py, README.md. Commit reference in work log or handoff.
- Follow-up: Team validates reporting and retention rules before a real pilot.

### DEV-003 — Regional discovery, budget selection and educational chat

- Date/time and agent: 2026-11-28T00:14:54-05:00, Codex.
- Status: APPROVED by the user’s current request for consumer app changes.
- Spec: root v0.2 sections 5, 6.1, 9.2 and 12, and catalogue addendum 1.0 sections 4, 8–10. The original form centered on coarse sample regions, CRC, a requested quantity and reuse preference. The original demo chat used prewritten fictional examples.
- Change: Add a Central American locality and optional straight-line travel radius, choice of budget currency, specific product categories, one-pack comparison and a free-typed educational guide. Inventory remains fictional and concentrated in Guanacaste. Catalogue ingestion remains CRC-only.
- Reason and alternative: The user asked for broader discovery and guidance. A wider search area uses a local public gazetteer and existing sample offers instead of expanding inventory or adding an account-dependent geocoder. The guide uses sourced answers and optional provider selection of reviewed content.
- Privacy and verification: Keep chat messages transient and exclude them from the provider input. Store only public locality IDs and radius in access preferences. Send only existing sample region IDs into opted-in demand records. Preserve legacy quantity-based API matching and idempotency. Verify both paths in backend and browser tests.
- Affected files: discovery schemas and service, consumer preferences and catalogue view, guide service and view, public reference snapshots, tests, API and data dictionary. Commit reference in handoff.

### DEV-004 — Make SDG 6 Target 6.2 primary

- Date/time and agent: 2026-11-28T01:00:03-05:00, Codex. Status: APPROVED by the user's Consumer UX Improvements and SDG Correction request.
- Spec: v0.2 title, sections 3 and 17 and references, and catalogue addendum section 2. Previously the primary target was SDG 12 Target 12.5.
- Change and reason: Menstrual hygiene access is the product's main objective, so SDG 6 Target 6.2 is primary. SDG 12 Target 12.5 remains a secondary environmental benefit.
- Alternative: Keeping SDG 12 primary would emphasize material recovery over access. Public copy and research documents will distinguish demo and project-level measures from official indicator 6.2.1, which covers sanitation services and handwashing facilities.
- Verification and affected files: Root and catalogue specs, product and evidence documentation, README, website, Expo app and tests. Confirm the primary and secondary language in English and Spanish. Historical records retain their original context.

### DEV-005 — Three-question consumer discovery

- Date/time and agent: 2026-11-28T01:00:03-05:00, Codex. Status: APPROVED by the same user request.
- Spec: v0.2 sections 5, 6.1 and 12 and catalogue addendum sections 8–10. Extends the earlier regional discovery change in DEV-003.
- Change and reason: Make pilot country choice, local autocomplete, budget and product interests easier to use. Add opt-in location matching, country-based currency defaults, free-only and open budgets, multiple product categories and a configurable default distance.
- Alternative and impact: Keep the existing gazetteer and optional permission path instead of requiring an external geocoder. Manual locality text and device coordinates stay out of saved plans and reports. Multi-category requests use the existing broad aggregate cohort. Prices and offers remain fictional.
- Verification and affected files: Expo product discovery and catalogue UI, shared client, FastAPI contracts/services and related documentation and tests. Check legacy fields and persisted records as well as the newer workflow.

### DEV-006 — Market intelligence and privacy-protected releases

- Date/time and agent: 2026-11-28T03:46:28-05:00, Codex. Status: APPROVED by the user's market intelligence redesign brief.
- Spec: v0.3 sections 5, 6, 8, 10 and 12. Replace the sourcing-first dashboard with filtered, evidence-based market intelligence. Preserve the prior voluntary consent and sourcing paths.
- Implementation: Use identical consent rules for both discovery paths, a closed-month cohort release, and suppressed outcome and budget partitions. Publish only totals derived from the same eligible cells. Keep fictional baseline and released events identifiable, and preserve anonymous proposal recovery. The analytics assistant uses permitted aggregates and reviewed guidance.
- Verification: Exercise thresholding, retry and withdrawal, filter differences, mode isolation, saved report ownership and the local end-to-end flow. Affected implementation is under backend analytics, Expo discovery, and Next.js business features.

### DEV-007 — Live data source access and geographic visualization

- Date/time and agent: 2026-11-28T03:46:28-05:00, Codex. Status: TEMPORARY.
- Spec: Market intelligence brief sections 5, 9, 15 and 19. Live observations and retailer discovery require approved inputs. The prior catalogue source review records no retailer with approved reusable data. No configured Google Places source or authorized live demand deployment is available.
- Implementation: Provide isolated live reporting for appropriately reviewed supply evidence and released aggregate inputs, with explicit missing-data states when absent. The demo keeps fictional sources. Use accessible coarse geography breakdowns with no external map dependency.
- Verification and follow-up: Test using isolated controlled fixtures. Confirm permissions and credentials, source scope and freshness before publishing live data. A real-data consumer pilot, public deployment and any map integration require their own verification.
