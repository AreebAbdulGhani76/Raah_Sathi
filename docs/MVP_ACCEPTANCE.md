# MVP acceptance (T13)

Checked on 2026-12-25 against Section 13 of [PRD.md](PRD.md). Test files are in `tests/` unless they start with `web/`.

**33 of 33 criteria pass.** Two of them pass with a limit that is written beside them. This is a check of the software. It does not show that any bus route is correct today.

## Dataset

| Criterion | Result | Evidence |
|---|---|---|
| Only `karachi_local_buses.csv` is used | Pass | The loader is the only source of routes; checksum unchanged since T0 |
| Import validates all seven columns | Pass | `test_data_loader.py` |
| Baseline of 1,279 rows, 52 routes, 563 stops | Pass | `test_data_loader.py`, `test_dataset_info` in `test_api.py` |
| Missing and estimated coordinates are kept and disclosed | Pass | `test_data_loader.py`, `test_verification.py` |
| Source values stay traceable | Pass | Every stop keeps its CSV line; `test_catalogue.py`, `test_api.py` |

## Language and matching

| Criterion | Result | Evidence |
|---|---|---|
| Roman Urdu and English patterns | Pass | `test_query_understanding.py` |
| Origin and destination extracted separately | Pass | `test_query_understanding.py` |
| Case, spacing and punctuation | Pass | `test_normalization.py`, `test_matcher.py` |
| Reviewed aliases work | Pass, with a limit | `test_aliases.py`, `test_matcher.py`. Tested with made-up aliases, because no real one is approved yet |
| Fuzzy matches are ranked | Pass | `test_matcher.py` |
| Ambiguous matches need confirmation | Pass | `test_matcher.py`, `web/e2e/passenger.spec.ts` |
| LLM output cannot create a route | Pass | There is no LLM. The parser returns phrases only |

## Routing

| Criterion | Result | Evidence |
|---|---|---|
| Direct routes found and shown first | Pass | `test_direct_search.py` checks every stop pair against the raw rows |
| One transfer | Pass | `test_transfer_search.py`, compared with an independent search |
| Two transfers | Pass | `test_transfer_search.py`, `web/e2e/passenger.spec.ts` |
| Transfers need the exact same stop | Pass | `test_transfer_search.py` |
| Direction policy enforced | Pass | `test_network.py`, `test_direct_search.py` |
| Every leg is an ordered segment of the dataset | Pass | `test_real_journeys_are_valid` in `test_transfer_search.py` |
| Never more than two transfers | Pass | `test_transfer_search.py`, `test_api.py` |
| No time, fare or operating claims | Pass | `test_api.py`, `test_verification.py` |

## Verification

| Criterion | Result | Evidence |
|---|---|---|
| Every result has a label | Pass | `test_verification.py`, `test_api.py` |
| Every label has readable reasons | Pass | `test_verification.py` |
| Coordinate and operating status are distinct | Pass | Separate reasons; `test_verification.py` |
| Direction assumption disclosed | Pass | `test_verification.py`, `web/tests/results.test.tsx` |
| No confidence percentage | Pass | `test_verification.py` |

## Feedback

| Criterion | Result | Evidence |
|---|---|---|
| Riders can send the supported issue types | Pass | `test_api.py`, `web/e2e/passenger.spec.ts` |
| Reports start as pending | Pass | `test_feedback_database.py` |
| Reports never change route data | Pass | `test_feedback_database.py`; after the browser tests, the stored routes still equalled the CSV |
| Reviewer decisions are protected and auditable | Pass, with a limit | `test_api.py`, `test_feedback_database.py`, `web/e2e/reviewer.spec.ts`. A login with a real Supabase account is **not tested**: no reviewer has been added yet |
| Accepted corrections are stored separately | Pass | `test_feedback_database.py` |

## Quality

| Criterion | Result | Evidence |
|---|---|---|
| Automated tests cover the listed areas | Pass | All the files above |
| Backend tests and frontend checks pass | Pass | 394 backend tests (23 of them on the Supabase test project, last run before the redesign), 23 component tests and 24 browser tests; also Ruff, ESLint, Prettier, TypeScript and the production build |
| Setup and import are documented | Pass | [README.md](../README.md) |

## Whole flow

The browser tests search, choose a stop, read the result and its reasons, send a report, and decide on it as a reviewer. They ran at phone and desktop size, with reports in memory and again with reports in the Supabase test project. The reviewer account in them is made up.

## Security and privacy

| Check | Result |
|---|---|
| Known vulnerabilities in packages (`pip-audit`, `npm audit`) | None found |
| Secrets in project files or the website bundle | None found |
| Reviewer pages and API without a login, or with an ordinary account | Refused |
| Code hidden in a rider's text | Shown as plain text |
| Error messages and logs | No stack traces, rider text or passwords |
| Limits on reports and logins | Per address and in total. The total was added in T13, because a made-up address could get around the first |

This was the project's own check, not an outside security audit.

## Speed

Measured on the development computer with one user, without the database:

| Request | Target (95 of 100 requests) | Measured |
|---|---|---|
| Journey search, 300 random stop pairs | 100 ms | 8 ms |
| Stop suggestions, 200 requests | 100 ms | 4 ms |
| Misspelled stop, 200 requests | 100 ms | 16 ms |

With Supabase, a search that finds a journey took 0.7 to 0.9 seconds in T11, because it also reads rider reports. Many users at once were not tested.
