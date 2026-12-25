# Raah_Sathi: architecture and stack plan (T1)

Status: **approved for T2 onward**. Date: 2026-12-25. Each task still needs its own approval.

This document maps [PRD.md](PRD.md) to the repository. If the two disagree, the PRD and [AGENTS.md](../AGENTS.md) win.

## 1. Starting point (at T1)

The working folder contains only the CSV and documents. Commit `084c2ca` also has a strict CSV loader, shared types, loader tests and Python config. These are deleted from the working folder but recoverable. They were written for the earlier PRD 1.0.

There is no API, frontend, database schema or lockfile, so the PRD's target stack does not require rewriting working code.

## 2. Gap matrix (at T1)

"In git" means deleted from the working folder but present in commit `084c2ca`.

| Requirement | Exists now | Gap | Task |
|---|---|---|---|
| FR-01 CSV import and validation | Loader and tests in git | Report every problem instead of stopping at the first; coordinate range checks; source-row reference; metadata; replace pandas with `csv` | T2 |
| FR-02 Stop catalogue | None | Catalogue, route membership, provenance, persistence | T3 |
| FR-03 Query understanding | None | Rule-based parser; LLM adapter only if approved | T5 |
| FR-04 Normalization, aliases, fuzzy matching | Unreviewed alias proposals in git | Everything; no alias is approved yet | T4, T6 |
| FR-05 Ordered routes | Basic route types in git | Stop-to-route index, source references | T7 |
| FR-06 Direction policy | None | Explicit setting, listed order by default | T7 |
| FR-07 Direct search | None | All | T8 |
| FR-08 Transfer search | None | All | T9 |
| FR-09 Result presentation | None | Response contract, then UI | T11, T12 |
| FR-10 Verification | None | Label rules and reasons | T10 |
| FR-11, FR-12 Feedback and review | None | Storage and API contracts, screens, then the full workflow | T11, T12, T13 |
| FR-13 No-result and clarification states | None | Distinct result states from matching through to UI | T6, T9, T11, T12 |
| Section 12 Security and accessibility | None | Reviewer login, rate limits, safe errors, accessible UI | T11, T12, T13 |

## 3. Stack

Versions below are what the package registries resolved on 2026-12-25. They were resolved together. Installed so far: pytest and Ruff (T2), SQLAlchemy, psycopg and Alembic (T3), RapidFuzz (T6), FastAPI, uvicorn, Pydantic and httpx (T11), and the whole frontend set (T12). Exact versions get pinned when a task first adds them.

### Backend

| Part | Choice | Resolved | First needed |
|---|---|---|---|
| Language | Python 3.12 (already installed) | 3.12.16 | T2 |
| CSV | Standard `csv` module | built in | T2 |
| Tests, lint | pytest, Ruff | 9.2.0, 0.17.8 | T2 |
| Database | Supabase (hosted PostgreSQL) | version set by the project | T3 |
| Database access | SQLAlchemy 2.x | 2.1.10 | T3 |
| PostgreSQL driver | psycopg 3 | 3.3.11 | T3 |
| Migrations | Alembic | 1.20.1 | T3 |
| Fuzzy matching | RapidFuzz | 4.0.1 | T6 |
| Validation | Pydantic v2 | 2.14.4 | T11 (T5 has no LLM output to validate) |
| API | FastAPI, uvicorn | 0.168.4, 0.58.0 | T11 |
| API tests | httpx | 0.29.0 | T11 |

The backend set resolves without conflicts, and to the same versions, on Python 3.11, 3.12 and 3.13.

### Frontend (all first needed in T12)

| Part | Choice | Resolved |
|---|---|---|
| Framework | Next.js App Router, React | 16.5.3, 19.3.1 |
| Language, styling | TypeScript, Tailwind CSS | 6.0.3, 4.3.5 |
| Components, icons, motion | shadcn/ui (Radix, `cn`, class-variance-authority, tw-animate-css), Lucide, Motion; added for the redesign | radix-ui 1.9.1, lucide-react 1.96.0, motion 15.0.3 |
| Component tests | Vitest, React Testing Library, jsdom | 5.1.2, 16.3.3, 31.3.0 |
| End-to-end tests | Playwright, with the Microsoft Edge that Windows includes | 1.66.1 |
| Lint, format | ESLint, Prettier | 9.39.5, 3.10.3 |

The installed Node 24.19 satisfies every declared Node requirement. npm is the package manager because it is already installed.

### Deviations and additions

- **No pandas.** The old loader used it. The PRD prefers the standard `csv` module, and 1,279 rows do not need pandas.
- **psycopg, uvicorn, httpx and jsdom** are not named in the PRD. They are the database driver, API server, API test client and browser simulation needed by the listed tools.
- **No LLM.** The rule-based parser comes first. An adapter needs separate approval in T5.
- **Supabase instead of local PostgreSQL.** Product-owner decision, 2026-12-25, made before T3 was built. Supabase is PostgreSQL, so SQLAlchemy, psycopg and Alembic stay. No Supabase client library is needed.
- **No Docker.** Nothing in the plan needs it.

## 4. Structure

The existing `raah_sathi/` package name and `data/raw/` location stay. Folders are created only when their task starts.

```text
data/raw/karachi_local_buses.csv   read only
raah_sathi/
  models.py              shared types
  data/                  CSV loading, validation, import metadata
  stops/                 stop catalogue and route membership
  matching/              normalization, aliases, fuzzy ranking
  query_understanding/   rule-based parser, optional LLM adapter
  routing/               ordered routes, direct and transfer search
  verification/          evidence and labels
  feedback/              reports, review, corrections, audit trail
  db/                    SQLAlchemy tables and sessions
  api/                   FastAPI endpoints
migrations/              Alembic
tests/                   backend tests
web/                     Next.js app
```

### Data flow

```text
CSV -> validate -> import to Supabase -> load one dataset version into memory
passenger text -> query_understanding -> matching -> routing -> verification -> api -> web
```

### Boundary rules

- `routing`, `matching` and `verification` work on in-memory data. They do not import `api`, `db` or any LLM code, so their tests need no database.
- Route indexes are built once at startup, not on each search.
- `web` displays what the API returns and never decides whether a route is valid.
- An invalid CSV fails the whole import with a report of every problem found. It never loads partially.
- Dataset version is identified by the file's SHA-256 checksum. Each stop occurrence keeps its source row number.

### Supabase rules

- Only the FastAPI backend and its command-line tools connect to the database. `web` never reads or writes Supabase tables.
- Connect through the **session pooler** (port 5432). The direct connection is IPv6-only on the Free plan, and the transaction pooler (port 6543) does not support prepared statements.
- Tables go in a private `raah_sathi` schema that is not exposed through Supabase's Data API. Row Level Security is also enabled on every table as a second barrier.
- Alembic is the only way the schema changes. Tables are not edited in the Supabase dashboard.
- The database password and any Supabase secret key stay in an uncommitted `.env` file. They never go in `web` or chat.
- Migration tests drop and recreate tables, so they never run against the main project.

Free plan limits, checked on 2026-12-25: 2 active projects, 500 MB per database, no automatic backups, and a project pauses after one week without activity.

## 5. Findings that affect later tasks

1. **Listed direction limits coverage.** With listed order only, 25.6% of ordered stop pairs have no journey within two transfers. Two-way travel would cover all pairs but is unverified. The default stays listed order only.
2. **Spelling variants split the network.** `Saddar` and `Sadar` are separate stops in the CSV. Aliases help a passenger find a name, but under the current rules they do not create a transfer between the two spellings.
3. **`½` needs special handling.** Standard Unicode compatibility normalization (NFKC) turns `5½` into `51⁄2`. T4 must protect `½` and keep numbers distinct, so `Korangi 5` never becomes `Korangi 5½`.
4. **Dataset origin and publishing permission are unknown.** This should be settled before any public release.

## 6. Task plan

| Task | Delivers | Checked by |
|---|---|---|
| T2 | Python config, CSV loader, validation report | Valid and invalid CSV tests, baseline counts, unchanged checksum |
| T3 | Stop catalogue, first migration, import command | Traceability tests, migration up and down |
| T4 | Normalization, alias records | Collision, number and `½` tests |
| T5 | Rule-based query parser | Roman Urdu and English examples, clarification cases |
| T6 | Ranked stop matching | Typo, ambiguous and unknown-name tests |
| T7 | Route indexes, direction setting | Ordering and direction tests |
| T8 | Direct search | Small fixtures and real-data segment checks |
| T9 | One- and two-transfer search | Transfer, loop, ranking and limit tests |
| T10 | Labels and reasons | Label rule tests |
| T11 | API, feedback tables, reviewer protection | API success and failure tests |
| T12 | Passenger and reviewer screens | Component, type, lint and browser checks |
| T13 | Full feedback workflow, documentation, release check | End-to-end tests and PRD Section 13 checklist |

### Commands

Run from the project root in PowerShell. More are added as they become real.

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe -m raah_sathi.data    # validate the CSV and print the report
.venv\Scripts\python.exe -m alembic upgrade head  # create or update the database tables
.venv\Scripts\python.exe -m raah_sathi.db      # validate the CSV and aliases, then import both
.venv\Scripts\python.exe -m uvicorn --factory raah_sathi.api:create_app --no-access-log  # API at http://127.0.0.1:8000/docs
.venv\Scripts\python.exe -m raah_sathi.feedback add USER_ID  # allow a Supabase user to review reports
.venv\Scripts\python.exe -m pytest             # database tests are skipped without TEST_DATABASE_URL
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
```

For the website, in the `web` folder:

```powershell
npm ci                 # install the exact locked packages
npm run dev            # website at http://localhost:3000; the API must be running too
npm run build          # production build; downloads two Google fonts and then serves them itself
npm run typecheck
npm run lint
npm run format:check
npm test               # component tests
npm run test:e2e       # browser tests; run the build first
```

### CSV validation rules (T2)

An **error** rejects the whole file. A **warning** is reported, but the file still loads.

| Result | Cases |
|---|---|
| Error | Unreadable file, wrong columns or field count, blank line, blank or padded required value, unknown category or coordinate status, invalid sequence or coordinate, duplicate or missing sequence number, more than one category on a route, counts that differ from the baseline |
| Warning | The same stop listed twice on a route, or a checksum that differs from the baseline |

Changing the CSV means inspecting the new version and updating the baseline values in `raah_sathi/data/loader.py`.

### Stored data (T3)

Connection settings go in `.env`; copy `.env.example`. All tables are in the private `raah_sathi` schema.

| Table | One row per | Notes |
|---|---|---|
| `dataset_versions` | Imported CSV version | Checksum, file name, import time and counts |
| `stops` | Exact canonical stop name | The ID stays the same across versions |
| `route_stops` | Source CSV row | Line number and every source value |
| `stop_aliases` | Alternative name for a stop | Status, source and reviewer (T4) |
| `feedback_reports` | Rider report | Starts as `pending`; keeps the dataset version (T11) |
| `report_decisions` | Reviewer decision | Only ever added, so it is the audit trail (T11) |
| `corrections` | Accepted report | Original and corrected value; applied to nothing (T11) |
| `reviewers` | Supabase user who may review | Added with a command, never through the API (T11) |

Importing the same file again adds nothing. Every import reads the stored rows back and compares them with the CSV, and a mismatch cancels it. A changed CSV becomes a new version, and the old one is kept.

`raah_sathi.stops` builds the in-memory stop catalogue from source rows. It works the same from the CSV or the database.

### Name matching rules (T4)

Search keys are only used to compare text. Canonical names are stored and shown exactly as in the CSV.

| Key | Ignores | Meaning of a match |
|---|---|---|
| `normalize` | Case, accents, punctuation, spacing | Same written name |
| `spelling_key` | Also `ee`/`i`, `oo`/`u` and doubled letters | A suggestion only |

- Every number is kept. `5½`, `5 1/2` and `5.5` agree, and none of them matches `5`.
- Two stops can share a key: `19-D` and `19/D` do. They stay separate, and the passenger must choose.

Aliases live in `data/aliases.csv`, with the columns `alias, stop_name, status, source, reviewed_by, reviewed_at, note`. The status is `pending`, `approved` or `rejected`, and only approved aliases are used. An approved or rejected alias needs a reviewer and a date. One alias may point to several stops, and then it is ambiguous. The import makes `stop_aliases` match the file, so change the file, not the table.

The file is empty until the product owner decides on the proposals in [alias_review.md](alias_review.md). An alias never merges stops or creates a transfer.

### Query understanding rules (T5)

`parse_sentence` reads one sentence, and `parse_fields` reads separate origin and destination inputs. Both return the passenger's own words, a language hint and whether clarification is needed. They never return stops or routes.

- Words that are never part of a stop name split the text into place phrases. The words around each phrase decide its role: `X se` is an origin, `X tak` or `X jana` a destination.
- If a place is missing, named twice or unclear, it is left empty and the passenger is asked. `Gulshan Tower` alone is unclear.
- `ki`, `wali`, `do`, `mai` and `k` are filler in a sentence but also occur in real names, so they have their own rules. A test runs all 563 names through each sentence pattern.
- Words the rules do not know stay in the phrase, for example `subah Tower`. Stop matching (T6) then has to suggest candidates.

There is no LLM and no network call. An LLM adapter stays a separate decision.

### Stop matching rules (T6)

`StopMatcher.match` tries the exact name, then approved aliases, then fuzzy ranking.

| Status | Meaning | What the passenger does |
|---|---|---|
| `matched` | Exact name or approved alias, one stop | Nothing; can still change it |
| `suggested` | A misspelling with one clearly best stop | Confirms it or picks another |
| `ambiguous` | Several stops fit | Chooses one |
| `not_found` | Nothing is close enough | Types another name |

- A misspelling is never settled without the passenger, however close it is.
- Numbers must be equal. `Nazimabad 3` finds nothing, because the dataset has no such stop.
- Names with the same consonants count as close, because Roman Urdu spellings differ mostly in vowels.
- A matched stop lists `alternatives`: other stops whose names could mean the same place, such as `Sadar` for `Saddar`. They stay separate stops.
- Scores are not in the result, so they cannot be shown as probabilities.
- `MatchSettings` holds the minimum score (76), the ambiguity margin (8) and the maximum number of candidates (8). They were tuned on real stop names with artificial typos, not on passengers' searches.

### Route network and direction policy (T7)

`build_network` groups source rows by route, orders them by stop number and builds the stop-to-route index once. It rejects repeated or missing stop numbers instead of guessing.

- `DirectionPolicy` has one value, `listed_order`: a bus is only ridden from a stop to a later stop on its list. Any other value is an error.
- Reverse travel does not exist in the code. Adding it needs product approval, a new policy value and a `direction_unverified` mark on every journey that uses it.
- If a route ever lists a stop twice, the shortest forward segment is used. The current dataset has no such route.

### Journey search rules (T8, T9)

`find_journeys` takes canonical stop names, not passenger text.

- Each leg is an unbroken run of source rows on one route, so every stop traces to a CSV line.
- Only the fewest-transfer options are returned: one-transfer journeys appear only when there is no direct one, and two-transfer journeys only when there is no one-transfer one. More than two transfers are never searched.
- Buses are changed only at a stop both routes list under the same exact name. A journey never uses a route twice or passes a stop twice.
- When the same routes could be joined at several stops, only the transfer point with the fewest listed stops is returned.
- Order: fewer listed stops, then route IDs, then transfer stop names. This is not a claim about speed or distance.
- No connection gives an empty result. An unknown stop, or the same stop twice, is an error, so the API can tell these cases apart.
- The default limit is 10 results.

### Verification rules (T10)

`verify_journey` labels the whole journey and each leg. The first rule that fits wins.

| Label | Rule |
|---|---|
| Needs verification | A stop has no coordinates, or a reviewer accepted a problem report, or reviewed reports contradict each other |
| Reviewed | One leg whose stops, direction and operation were all confirmed by a reviewer with evidence |
| Partially checked | Some of those details were confirmed, or a journey has reviewed legs but an unchecked transfer |
| Dataset-listed | Everything else |

- Every label comes with reasons in plain English. There is no score or percentage.
- Estimated and geocoded positions are disclosed but do not change the label. Neither is called verified.
- Reports waiting for a decision are mentioned but never change the label, however many there are.
- Reviewer names and evidence are never part of the reasons.
- A leg that does not match the route network is refused.
- A new direction policy must be given its own wording before it can be used.

Reviews are an input to these rules. The PRD describes reviewing rider reports, but no way to record that a route itself was checked, so `Reviewed` and `Partially checked` cannot appear yet.

### API (T11)

FastAPI serves the full contract at `/docs` and `/openapi.json`.

| Method and path | Purpose |
|---|---|
| `GET /api/health` | API status, and whether the database answers |
| `GET /api/dataset/info` | Dataset version, counts and warnings |
| `GET /api/stops/search?q=` | Stop candidates for a text |
| `GET /api/stops` | Every stop with its categories and number of routes (redesign) |
| `GET /api/stops/suggest?q=` | Stop names for a half-typed text (T12) |
| `GET /api/stops/details?name=` | Every source row of one exact stop name |
| `GET /api/routes` | Route IDs and categories (T12) |
| `POST /api/journeys/search` | Journeys from `query`, or from `origin` and `destination` |
| `POST /api/feedback` | Send a rider report |
| `POST /api/reviewer/login`, `/logout` | Start and end a reviewer login (T12) |
| `GET /api/admin/feedback` | List reports, with filters and pages (reviewers) |
| `GET /api/admin/feedback/{id}` | One report with its source rows and decisions (reviewers) |
| `PATCH /api/admin/feedback/{id}` | Accept, reject or ask for more information (reviewers) |

- A search answers with `ok`, `needs_input`, `same_stop` or `no_route`. For `needs_input`, the status of each place says what to ask. The passenger's choice is sent back as `origin_stop` or `destination_stop`.
- Stop details use the name instead of the PRD's suggested `{stop_id}`, because stop identity is the exact name and names like `19/D` contain a slash.
- Search runs from the validated CSV in memory. If the database is down, it still works and says that rider reports could not be checked.
- An accepted or rejected report is final. Contradicting it needs a new report.
- Errors are short messages. Logs hold the type of an error, never a rider's text.
- Bodies are limited to 16 KB. One client address may send 5 reports in 10 minutes, and all addresses together 100, because an address can be made up. The counts are in memory, per server process. `create_app(client_address_header=...)` names a header to take the address from; `server.py` does this for Vercel, which always overwrites `X-Forwarded-For`.

**Reviewer login.** The backend sends the login token to Supabase Auth, which says whose it is, and then looks for that user in `reviewers`. A Supabase account alone gives no access. To set it up:

1. Fill in `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in `.env`. Without them, reviewer endpoints answer 503.
2. Create the user in Supabase under Authentication > Users, and turn off public sign-ups.
3. Run the `raah_sathi.feedback add` command with the user's UID.

### Website (T12, redesigned on 2026-12-25)

| Address | Screen |
|---|---|
| `/` | Search by two stops or by one sentence, example sentences, dataset numbers |
| `/results` | Journeys in groups by transfers. The search is in the address, so Back, reload and sharing work |
| `/journey` | One journey as a timeline. The address holds the search and the buses |
| `/stops` | All stops, with a filter |
| `/stops/details?name=` | One stop, its routes and its coordinate status |
| `/report` | Report form; `route` and `stop` can be filled in by a link |
| `/reviewer/login` | Reviewer login |
| `/reviewer` | Dashboard: number of reports by status, and the newest five |
| `/reviewer/pending`, `/reviewer/reviewed` | Reports by status, with filters |
| `/reviewer/reports/{id}` | One report, its CSV rows, the decision buttons and earlier decisions |
| `/reviewer/dataset` | Facts about the imported CSV |

The look follows the owner's reference design. It differs where the design would say something the data does not support:

- Only journeys with the fewest transfers are shown (decision from T9), so usually one group appears, not three.
- Natural-language search is not called AI, because it is rule-based.
- Stop pages show facts from the CSV instead of a written description of the place, and never a check mark next to unverified coordinates.
- Every route card carries its verification label and reasons.
- The dashboard has a fourth number, for reports where more information was requested.

- The website only shows what the API returns. It has no route logic, no database access and no Supabase settings.
- The browser calls `/api` on the website itself, and `web/src/proxy.ts` passes it on to the backend. `API_URL` changes the backend address from `http://127.0.0.1:8000`.
- A reviewer's password goes to the backend, which checks it with Supabase Auth and that the user is in `reviewers`. The login token is then kept in a `HttpOnly`, `Secure`, `SameSite=Strict` cookie that page scripts cannot read. It ends after the time Supabase sets, one hour by default, and the reviewer logs in again.
- Login attempts are limited to 10 per client address in 10 minutes, and 100 in total.
- Rejected input is never repeated in an error, because it could be a password.
- Text is in plain English, as in the reference design. Searches can be in Roman Urdu or English.
- Browser tests run at phone and desktop size against `tests/stand_in_api.py`: the real API and CSV, with made-up accounts. Reports are kept in memory, or in the Supabase test project when `E2E_DATABASE=1`. That run empties the test project first and leaves its reports there until the next database test. The main project is never used.

### Deployment (Vercel)

`vercel.json` defines two Vercel Services in one project: `api` (`server.py`) and `web`. `/api` goes straight to FastAPI, so `web/src/proxy.ts` is only used outside Vercel. Each copy of the API keeps one database connection and opens at most three, because Supabase's session pooler allows few in total.

### Running the database tests faster (T11)

The migration test must finish first. The other two parts can then run at the same time, each in its own terminal with `TEST_TABLES_READY=1` set: `tests/test_database.py` and `tests/test_feedback_database.py`. A plain `pytest` still runs everything in order.

## 7. Decisions

### Approved with T2

| # | Decision | Approved choice |
|---|---|---|
| 1 | Restore the deleted work? | Restore the config files, loader, types, tests and alias review list from `084c2ca`, then adapt them in T2. The alias list stays unapproved |
| 2 | Python version | 3.12 |
| 3 | Backend dependencies and deviations in Section 3 | Approve, each added only in the task that needs it |
| 4 | Where the database runs (approved with T3) | One main Supabase project and a second one for tests |
| 7 | Transfer options when a simpler journey exists (approved with T9) | Not shown |
| 8 | Reviewer login (approved with T11) | Supabase Auth, plus our own list of reviewers |
| 9 | Accepted corrections (approved with T13) | Only recorded. They affect labels, never routes |
| 10 | Recording that a route itself was checked (T11) | Not built. `Reviewed` cannot appear until the product owner asks for it |

### Needed later

| # | Decision | When |
|---|---|---|
| 5 | Which alias proposals are correct. Nothing is approved yet, and later tasks work without them | Any time |
| 6 | Whether to add an LLM adapter, and which provider. T5 was built with rules only | Any time |
| 11 | Whether to replace httpx with httpx2 in API tests. Starlette now warns that httpx support is deprecated | Any time |
