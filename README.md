# RaahSathi

RaahSathi finds Karachi local bus routes. A passenger types where they are and where they want to go, in Roman Urdu or English. The app works out which stops are meant, finds direct buses or journeys with one or two changes, and says how far each result can be trusted.

Every route comes from one file, `data/raw/karachi_local_buses.csv`. Being listed there does not prove that a bus is running today.

- What it must do: [docs/PRD.md](docs/PRD.md)
- How it works, and every rule: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- What has been checked: [docs/MVP_ACCEPTANCE.md](docs/MVP_ACCEPTANCE.md)

## Set up

You need Python 3.12, [uv](https://docs.astral.sh/uv/), Node 24 and a Supabase account. Commands are for PowerShell, run from the project folder.

1. Install the packages.

   ```powershell
   uv venv --python 3.12 .venv
   uv pip install --python .venv\Scripts\python.exe -r requirements.txt
   npm --prefix web ci
   ```

2. Copy `.env.example` to `.env` and fill it in. Never commit it or paste it into a chat.

   | Setting | What it is | Without it |
   |---|---|---|
   | `DATABASE_URL` | Main Supabase project, session pooler, port 5432 | Search works; rider reports do not |
   | `TEST_DATABASE_URL` | A second Supabase project, only for tests, which **delete its data** | Database tests are skipped |
   | `SUPABASE_URL` | Address of the main project | Reviewers cannot log in |
   | `SUPABASE_PUBLISHABLE_KEY` | Its publishable key, never a secret key | Reviewers cannot log in |

   The website has one optional setting of its own, `API_URL`: the address of the backend, `http://127.0.0.1:8000` by default.

3. Create the tables, then check the CSV and import it.

   ```powershell
   .venv\Scripts\python.exe -m alembic upgrade head
   .venv\Scripts\python.exe -m raah_sathi.data
   .venv\Scripts\python.exe -m raah_sathi.db
   ```

   The first import should report 1,279 rows, 52 routes and 563 stops. Importing the same file again changes nothing.

## Run

Start the backend and the website in two terminals, then open <http://localhost:3000>.

```powershell
.venv\Scripts\python.exe -m uvicorn --factory raah_sathi.api:create_app --no-access-log
```

```powershell
npm --prefix web run dev
```

`--no-access-log` keeps what passengers type out of the log. The API is described at <http://127.0.0.1:8000/docs>.

To try everything without touching the main database, start this backend instead. Reports stay in memory, and the made-up logins are in `tests/stand_in_api.py`.

```powershell
.venv\Scripts\python.exe -m uvicorn tests.stand_in_api:app --port 8000
```

## Add a reviewer

1. In Supabase, create the user under Authentication > Users, and turn off public sign-ups.
2. Copy the user's UID and run:

   ```powershell
   .venv\Scripts\python.exe -m raah_sathi.feedback add USER_ID
   ```

3. The reviewer logs in at `/reviewer`. `remove` in place of `add` takes the permission away.

## Test

```powershell
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
```

In the `web` folder:

```powershell
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
npm run test:e2e
```

Set `$env:E2E_DATABASE = "1"` before the last command to run the browser tests on the Supabase test project instead of in memory.

## Deploy on Vercel

`vercel.json` puts the website and the API in one Vercel project: addresses under `/api` go to FastAPI, all others to Next.js. This uses Vercel Services, which is in beta. The database stays on Supabase.

1. In Vercel, choose **Add New > Project** and import this repository. Leave **Root Directory** as it is.
2. Under **Environment Variables**, add `DATABASE_URL`, `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` for **Production** only. Preview deployments then cannot write to the main database. Do not add `TEST_DATABASE_URL` or `API_URL`.
3. Deploy, then open `/api/health` on the new address. It should answer `{"status":"ok","database":"ok"}`.

Good to know:

- Migrations and the CSV import are not part of a deployment. Run them from your computer, as in "Set up", before you deploy code that needs them.
- The API runs in Seoul (`icn1`), next to the Supabase project. If the database moves, change `regions` in `vercel.json`.
- Vercel can run several copies of the API. Each opens at most three database connections, and each counts the report and login limits for itself, so the real limits can be higher than the numbers in the code.

## Before going public

- Settle where the CSV came from and whether it may be published. This is not known.
- Put both parts behind HTTPS. The reviewer login cookie needs it.
- Only the website should be reachable from outside. The report and login limits count per address, so the API has to learn the visitor's real one. On Vercel this is set up in `server.py`.
- Plan backups. The Supabase Free plan has none, and it pauses a project after a week without use.

## Known limits

- Buses are only followed in the order the CSV lists the stops. About a quarter of all stop pairs therefore have no result.
- Different spellings in the CSV, such as `Saddar` and `Sadar`, are separate stops, and buses cannot be changed between them.
- No alternative stop names are approved yet. The proposals are in [docs/alias_review.md](docs/alias_review.md).
- An accepted report changes the label of a journey, never the route itself.
- A rider cannot answer when a reviewer asks for more information, because no contact details are collected.
- The labels `Reviewed` and `Partially checked` cannot appear yet: there is no way to record that a route was checked.
