# AGENTS.md: Raah_Sathi

Rules for every coding agent working in this repo. Read this and `docs/PRD.md` before changing anything. If they conflict, or something is not covered, stop and ask.

## Rule zero: never assume
If anything is missing, unclear or contradictory, STOP and ask. Do not guess and continue.

This includes requirements, thresholds, file formats, column meanings, stop names or aliases, route direction, UI text, new dependencies and anything outside your paths.

- Check the repo and `docs/PRD.md` first. Ask only if the answer is not there.
- Before writing code, list all open questions together, with options where possible.
- Wait for a human answer. Silence is not approval.
- If a new doubt appears midway, pause that part and ask.
- A value written in the PRD or this file (for example matcher thresholds, two-way routes in v1) is a decision, not your assumption. Use it as written.

## Project
Route finder for Karachi local buses. Roman Urdu input, 0 to 2 transfers, verification labels, moderated rider corrections.
Stack: Python 3.11+ (pandas, RapidFuzz, FastAPI, pytest) for logic and API; Next.js with TypeScript for the web UI; Supabase (Postgres, Auth) for storage and moderator login. No Streamlit or SQLite.

Out of scope: Red Bus, fares, timings, maps, GPS, walking directions, live tracking, rider accounts. Do not add them or load their files.

## Layout and ownership
| Path | Owner role | Contains |
|---|---|---|
| `raah_sathi/models.py` | lead | Shared types |
| `raah_sathi/data/` | data | Loader, validator, stop IDs, overlay |
| `raah_sathi/matcher/` | matcher | Normalisation, aliases, fuzzy match |
| `raah_sathi/router/` | router | Journey search |
| `raah_sathi/trust/` | trust | Verification labels |
| `raah_sathi/feedback/` | feedback | Reports, moderation, corrections |
| `api/` | api | FastAPI endpoints, no business logic |
| `web/` | ui | Next.js screens, no business logic |
| `supabase/migrations/` | feedback | Schema and Row Level Security |
| `data/raw/karachi_local_buses.csv` | nobody | READ ONLY |
| `data/aliases.csv`, `data/stops.csv` | data (human reviewed) | Alias table, permanent stop IDs |
| `tests/` | each role for its module | |

Work on one role per task. If a change is needed outside your paths, describe it and hand it over. Only one agent edits a file at a time.

## Contracts
Change these only in a separate task approved by a human.

    match_stop(text: str) -> MatchResult      # status: accepted | ambiguous | not_found; candidates
    find_journeys(from_id, to_id, max_transfers=2, limit=3) -> list[Journey]
    label_journey(journey) -> TrustInfo       # label, confirmations, last_checked
    submit_report(route_id, stop_id, type, note, session_id) -> report_id
    moderate(report_id, decision, moderator) -> None

Allowed imports: every module may import `models`. `router` and `trust` read through `data`. `api` calls the functions above. `web` talks only to `api` (plus Supabase Auth for moderator login). Core modules never import `api`. Matching, routing and labels are never re-implemented in TypeScript. API request and response shapes are agreed with a human before coding.

## Hard rules
1. Never edit, sort, "clean" or regenerate the raw CSV. Read it with `encoding="utf-8-sig"`.
2. Never invent routes, stops, coordinates, fares or confirmations. Test fixtures use obviously fake names and live in `tests/fixtures/`.
3. Never use latitude/longitude for routing, distance, merging stops or maps.
4. Never fuzzy-merge stops whose numbers differ (Korangi 5 is not Korangi 5½).
5. Do not add an alias or merge stops without human approval. Propose it in a list.
6. A stop ID, once assigned, is never changed or reused.
7. Data is Unverified unless approved reports say otherwise. `geocoded_unverified` is not route verification.
8. A pending report never changes routes. Corrections go to the overlay and must be reversible.
9. No LLM or network call for matching, routing or labels. Supabase is for reports, corrections and moderator login only.
10. Do not store names, phone numbers or locations. Do not commit `.env` files or secrets.
13. `web` never reads or writes Supabase tables. Row Level Security stays on. The service role key is used only by `api`, never in browser code or a `NEXT_PUBLIC_` variable.
14. Never run or change migrations against the live Supabase project without human approval.
15. Every moderator endpoint verifies the Supabase login token and that the user is a moderator.
11. Do not delete, skip or weaken a test to make it pass.
12. Do not add a dependency, rename a module or refactor unrelated code without asking.

## Commands
To be created in milestone 1. Keep this section accurate.

    pip install -r requirements.txt
    pytest
    uvicorn api.main:app --reload
    cd web && npm install && npm run dev

## Workflow
1. State your role, the PRD requirement IDs (for example M5 or R4) and the files you will touch.
2. Show a short plan and your questions. Wait for approval.
3. Write or update the test first.
4. Make the smallest change that satisfies the requirement.
5. Run `pytest`.
6. Report what changed, what was tested, what failed and what is still open.

## Required tests
- Loader: 52 routes, 1,279 rows, 563 raw stop names, contiguous sequences. Bad input stops with an error.
- Matcher: misspellings set; numbered look-alikes never merge.
- Router: direct, 1 transfer, 2 transfers, no result, same origin and destination; no repeated route.
- Trust: weakest segment wins; Disputed overrides.
- API: moderator endpoints reject requests without a moderator login. Tests use a fake store, never the live project.
- Feedback: pending has no effect; approve and undo restore state exactly; raw CSV hash unchanged.

## Definition of done
Requirement met, tests pass, raw CSV unchanged, only your paths edited, no unapproved assumptions.
