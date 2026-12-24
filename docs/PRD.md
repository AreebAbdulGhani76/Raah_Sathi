# Raah_Sathi PRD: Karachi Local Bus Route Finder

Prepared by Arsalan Ahmed · 25 December 2026 · Version 1.0 (draft)

## 1. Summary

Raah_Sathi helps a rider find which Karachi local bus to take. The rider types stop names in Roman Urdu, even with wrong spelling. The system returns direct routes or routes with up to two transfers, shows how far each result has been verified, and lets riders report wrong stops.

**Core promise:** never present unverified data as confirmed.

## 2. Problem and users

Local bus knowledge is mostly passed on by word of mouth, and stop names are spelled many ways.

- **New rider or student:** needs to know which bus to board and where to change.
- **Regular rider:** knows the real route and can correct our data.
- **Moderator (project team):** reviews reports before anything changes.

## 3. Scope

**In scope:** stop matching, route finding (0 to 2 transfers), verification labels, rider feedback, moderator review, a simple web UI.

**Out of scope for v1:** Red Bus, fares, timings, live tracking, maps, walking directions, GPS-based nearest stop, rider accounts.

## 4. Data audit

Source file: `karachi_local_buses.csv`, with columns route\_id, category, stop\_sequence, stop\_name, latitude, longitude, coord\_status.

| Check | Finding | Effect on design |
| --- | --- | --- |
| Size | 52 routes (28 Mini Bus, 16 Coach, 8 Other), 563 stop names, 1,279 rows | Small enough to hold in memory |
| Stop order | Sequences are complete with no duplicates | Usable for routing |
| Route length | Median 24 stops, range 2 to 48 | Very short routes need a manual check |
| Coordinates | 989 rows geocoded but unverified, 289 estimated, 1 missing | No coordinate is verified |
| Coordinate quality | 190 consecutive stop pairs are more than 5 km apart, across 51 routes | Do not use coordinates for routing, distance or maps |
| Shared points | 30 coordinate points are shared by different stop names | Coordinates cannot decide whether two names are one stop |
| Spelling variants | Examples: Saddar / Sadar, Sher Shah / Shershah, Malir Halt / Maleer Halt | Needs a reviewed alias table |
| Look-alike names | Nazimabad 1 / 2 / 7 and Korangi 5 / 5½ are similar strings | Numbers must never be fuzzy-merged |
| Route verification | The file has no field saying whether a route or its stop order was checked | Every route starts as Unverified |

**Connectivity:** using exact stop names and assuming buses run both ways, 8.8% of stop pairs are direct, 75.4% need one transfer and 15.8% need two. All pairs are reachable within two transfers. These figures will change after aliases are merged, and they describe the dataset, not confirmed real-world service.

## 5. Functional requirements

### 5.1 Stop matching

- **M1.** Accept a stop name, or a sentence such as “Sadar se Nipa jana hai” (also “from X to Y”).
- **M2.** Normalise case, spaces, hyphens, slashes and dots. Keep all numbers and ½.
- **M3.** Apply Roman Urdu spelling rules (aa/a, ee/i, oo/u, doubled letters) and number words (das = 10).
- **M4.** Check the reviewed alias table first, then fuzzy matching.
- **M5.** Numbers in the input must equal numbers in the matched stop.
- **M6.** Starting thresholds, to be tuned on the test set: accept at score 90 or more with a lead of at least 5; between 70 and 90, or on a close tie, show up to 3 choices; below 70, say the stop was not found.
- **M7.** Always show which stop name was understood, so the rider can change it.

### 5.2 Route finder

- **R1.** Return direct routes first, then one transfer, then two.
- **R2.** Rank by fewer transfers, then better verification, then fewer stops.
- **R3.** Show at most 3 options, each with route ID, boarding stop, getting-off stop, stop count and stops in order.
- **R4.** Transfer only at the same canonical stop. Do not transfer between nearby stops.
- **R5.** Never use the same route twice in one journey.
- **R6.** Treat routes as two-way for v1, and mark reverse travel “direction not verified”.
- **R7.** If nothing is found, say so. Never invent a route.

### 5.3 Verification labels

Labels apply to each segment (one route, two neighbouring stops).

| Label | Rule |
| --- | --- |
| Unverified | From the source file only |
| Rider-reported | At least 1 approved confirmation |
| Community-confirmed | At least 3 separate approved confirmations and no open dispute |
| Field-verified | A team member rode it and recorded the date |
| Disputed | An open report says it is wrong |

- **V1.** A journey takes the label of its weakest segment. Disputed overrides all others.
- **V2.** Every result shows the label, the confirmation count and the last checked date (or “never checked”).
- **V3.** Coordinate status is stored separately and never raises a route label.

### 5.4 Rider feedback and correction

- **F1.** Report types: stop not on this route, stop missing, wrong order, wrong spelling or other name, and “this is correct”.
- **F2.** A report records route, stop, type, optional note, time and an anonymous session ID. No name, phone number or location.
- **F3.** New reports are Pending. A pending “wrong” report does not change the route.
- **F4.** A moderator approves or rejects. An approved error report marks the segment Disputed or applies a correction.
- **F5.** Corrections are saved as a separate overlay with who approved, when and why. The source CSV is never edited.
- **F6.** Any correction can be undone.
- **F7.** Repeat reports from one session count once. This does not stop determined abuse, so moderator review stays mandatory.

## 6. Architecture

The core logic is independent of the UI.

### Tech stack

| Layer | Choice | Used for |
| --- | --- | --- |
| Core language | Python 3.11+ | Data, matching, routing, labels, feedback |
| Data loading | pandas | Reading and validating the CSV |
| Fuzzy matching | RapidFuzz | Misspelled stop names |
| Route search | Own breadth-first search in Python | 0 to 2 transfers |
| API | FastAPI | Connects the web app to the Python core |
| Web UI | Next.js with TypeScript | Rider and moderator screens |
| Storage | Supabase (Postgres) | Reports and corrections |
| Moderator login | Supabase Auth | Moderator screen only |
| Testing | pytest | Python modules and API |
| Secrets | Environment variables | Supabase keys |
| Version control | Git | One commit per completed step |

Exact package versions are pinned in `requirements.txt` in week 1. v1 uses no LLM, paid API or map service.

### Modules

| Module | Job |
| --- | --- |
| data | Load and validate the CSV, assign stop IDs, apply the overlay |
| matcher | Text to stop ID candidates |
| router | Stop IDs to journeys |
| trust | Segment and journey labels |
| feedback | Store and moderate reports in Supabase |
| api | FastAPI endpoints, no business logic |
| web | Next.js screens, no business logic |

**Stored data**

- `stops`: stop\_id (permanent), canonical\_name
- `aliases`: alias, stop\_id, reviewed\_by
- `route_stops`: route\_id, sequence, stop\_id (built from CSV plus overlay)
- `reports`: report\_id, route\_id, stop\_id, type, note, session\_id, status, created\_at
- `corrections`: correction\_id, report\_id, action, approved\_by, approved\_at, active

`reports` and `corrections` are Supabase tables. Stops and aliases stay as reviewed CSV files in the repo.

**Access rules:** the browser never reads or writes these tables directly; everything goes through the API. Row Level Security is on, and the Supabase service key stays on the API server.

No LLM is used to decide routes or labels, so the same input always gives the same answer.

## 7. User flow and screens

1. **Search:** two boxes (from, to) or one sentence.
2. **Confirm stop:** shown only when the match is unclear.
3. **Results:** up to 3 journeys with labels and a “Galat hai?” button on each leg.
4. **Report:** pick the type, add a note, submit.
5. **Moderator:** queue behind a Supabase Auth login with approve, reject and undo.

Interface text is in simple Roman Urdu.

## 8. Non-functional requirements

- A search answers in under 1 second on a laptop.
- Needs an internet connection to reach Supabase.
- A bad CSV stops startup with a clear error instead of loading partial data.
- Usable on a narrow phone screen.

## 9. Success measures (proposed targets)

| Measure | Target |
| --- | --- |
| Correct stop as first match, on at least 150 hand-written misspellings | 90% or more |
| Correct stop in top 3 | 97% or more |
| Wrong merges between different numbered stops | 0 |
| Returned journeys that are valid in the dataset | 100% |
| Results shown with a verification label | 100% |
| Field-verified routes before the demo | At least 5 |

## 10. Plan

A suggested six-week schedule. Each milestone must pass its check before the next starts.

| Week | Work | Done when |
| --- | --- | --- |
| 1 | Loader, validation, stop IDs, alias review | Counts match 52 / 1,279 and alias list is reviewed |
| 2 | Matcher and test set | Section 9 matching targets met |
| 3 | Router | Direct, 1 and 2 transfer tests pass |
| 4 | Verification labels and feedback store | Approve and undo tests pass |
| 5 | API, Next.js UI and moderator screen | All five screens work end to end |
| 6 | Field checks, rider trial, fixes, demo | At least 5 routes field-verified |

## 11. Risks

| Risk | Response |
| --- | --- |
| Route data is outdated or wrong | Honest labels, feedback loop, field checks |
| Two different places share a name | Manual review, split into separate stop IDs |
| Fuzzy match picks the wrong stop | Number rule, confirmation step, test set |
| False or spam reports | Moderator approval, undo |
| Coding agents change data or each other’s modules | Rules in AGENTS.md |
| Permission to use the source data is unclear | Confirm source and licence before publishing |

## 12. Open questions

- Which routes run differently on the return trip?
- Where did the dataset come from, how old is it, and may we publish it?
- What are the real deadline and team size?
- Is a web app enough, or is a chat interface required later?
