# Implementation handoff

Revision 0004 and API contract 1.5 add the reviewed live catalogue and operate alongside the fictional judging workflow. The latest directive is [the November 28 specification](LIVE_CATALOGUE_SPEC.md). See the final [work log](WORK_LOG.md) and [test evidence](TEST_RESULTS.md) for results.

## Local previews

| Surface | Isolated local URL |
| --- | --- |
| Public live-mode site | [English site](http://localhost:3101/en/) · [Partnerships](http://localhost:3101/en/partners/) |
| Consumer live-mode app | [English app](http://localhost:8182/?lang=en) |
| Live-mode API | [Readiness](http://localhost:8101/ready) · [Products](http://localhost:8101/api/v1/products) |
| Fictional judging site | [English site](http://localhost:3100/en/) · [Dashboard](http://localhost:3100/en/business/) |
| Fictional judging app | [English app](http://localhost:8181/?lang=en) |
| Fictional judging API | [Readiness](http://localhost:8100/ready) · [Products](http://localhost:8100/api/v1/products) |

These are local processes backed by isolated test schemas. Use fictional form inputs in these previews. The live-mode preview contains zero retailer listings and zero approved NGO programs. The demo contains 40 fictional listings. For a fresh local checkout, see [README](../README.md) and the configured scopes in [operations](LIVE_OPERATIONS.md).

## Hosted work in order

1. The configured Supabase database is at revision 0004. Use the project DSN from ignored environment or hosting secrets and verify it with the PowerShell command in the [database runbook](DATABASE_SCHEMA.md). That runbook also covers a first upgrade of a separately authorized target.
2. Obtain one documented Costa Rican retailer permission and a capped Firecrawl key. Review and enable the source, run the offline plan and capped network dry-run, apply, then verify the actual scope, source dates, counts and consumer view. Use the [collector commands](LIVE_OPERATIONS.md).
3. Connect the API, Expo and site origins, verify separate judging entry, and schedule the Railway collector once after observed authorized acquisition. Verify the stack from a fresh phone outside the team network.
4. Enable Google Places only after key restrictions, billing, attribution and privacy notices are approved. Review an active NGO program for the public directory. Agree on inquiry access and retention and publish governing notices before broad launch. Real consumer demand collection remains disabled.
