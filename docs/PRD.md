Raah_Sathi — Product Requirements Document (PRD)
Product name: Raah_Sathi
Document: Product Requirements Document
Version: 2.0
Status: Baseline product specification
Primary geography: Karachi, Pakistan
Transport scope: Karachi local buses represented in karachi_local_buses.csv
Primary product approach: AI-assisted input understanding + deterministic, dataset-driven route search
1. Executive summary
Raah_Sathi is a local-bus route-finding assistant for Karachi. A passenger can enter an origin and destination in everyday Roman Urdu, Urdu transliteration, or English—even with common spelling mistakes. Raah_Sathi identifies the intended stops, searches the local-bus network, and presents direct journeys first, followed by journeys requiring one or two transfers.

Raah_Sathi is not an AI chatbot that invents travel instructions. AI is used only to understand the passenger's language and help resolve place-name spelling. A deterministic route-search engine calculates every journey from the canonical local-bus dataset. Every result explains what is known, what is only listed in the dataset, and what still needs verification.

The sole route-network source for the MVP is karachi_local_buses.csv. Red Bus datasets and fare-related files are explicitly excluded.
2. Product vision
Make Karachi's available local-bus route information easier to search for passengers who may know a place by its everyday name but do not know the route number or formal spelling.
Product promise
Tell Raah_Sathi where you want to go. It will match your stops, find a dataset-supported local-bus journey, explain where to board and change buses, and show how reliable the information is.

Product principles
1. Understand the passenger; do not hallucinate the journey.
2. Dataset first: route legs and transfers must be validated by code against the canonical data.
3. Direct journeys first: show simpler journeys before journeys with transfers.
4. Be transparent: distinguish dataset-listed information from field/operator-verified information.
5. Human-reviewed corrections: rider feedback is evidence for review, not an automatic change to route data.
6. Keep the MVP focused: no Red Bus, fares, live tracking, schedules, or unsupported travel-time claims.
7. Problem statement
Passengers may know their origin and destination but not:
- The local bus route that serves both places.
- The stop name as written in a route dataset.
- Whether they need to change buses.
- Which stop is the transfer point.
- Whether the route information is current or verified.
Traditional route lists are difficult to search when a passenger uses informal Roman Urdu spelling. A conversational AI answer alone is not reliable enough because it can produce plausible but incorrect route numbers or transfer points.

Raah_Sathi addresses this by combining tolerant language input with a deterministic route engine and an explicit evidence/verification layer.
4. Goals and non-goals
4.1 MVP goals
- Accept origin and destination phrases in Roman Urdu and English.
- Understand common informal wording and spelling variation.
- Resolve phrases to canonical stop names from the dataset.
- Ask the passenger to choose when a stop match is ambiguous.
- Find direct journeys.
- If no direct journey exists, find journeys with one transfer and then two transfers.
- Explain each leg: boarding stop, route, alighting/transfer stop.
- Show an evidence-based verification label and its reasons on every result.
- Allow riders to report suspected stop or route-data errors.
- Allow an authorized reviewer to review reports without silently changing the source data.
- Work on mobile and desktop.
4.2 Non-goals for the MVP
- Red Bus routes or Red Bus data.
- Fare information, fare estimates, or fare comparisons.
- Live bus locations or GPS tracking.
- Live arrival predictions.
- Timetables, service frequency, headways, or operating hours.
- Guaranteed journey duration or fastest-route claims.
- Ticketing, payments, bookings, or operator integrations.
- Automatic route discovery from the internet.
- Automatically changing route data from passenger feedback.
- Walking transfers between differently named stops based only on nearby coordinates.
- A general-purpose chatbot or open-domain travel assistant.
5. Dataset of record
5.1 Source file
karachi_local_buses.csv

This is the only route-network dataset for the MVP. Do not merge in Red Bus files, fare files, or other route lists.
5.2 Inspected dataset profile
The supplied CSV was inspected for this specification and contains:
Dataset property	Observed value
Rows	1,279
Columns	7
Distinct route IDs	52
Distinct stop names	563
Mini Bus rows	725
Coach rows	384
Other Bus rows	170
geocoded_unverified rows	989
estimated rows	289
missing coordinate-status rows	1
Columns:
Column	Meaning / handling
route_id	Route identifier; preserve as text
category	Dataset category, e.g. Mini Bus, Coach, Other Bus
stop_sequence	Listed order of a stop within a route
stop_name	Original stop label; preserve exactly
latitude	Coordinate latitude; may be missing
longitude	Coordinate longitude; may be missing
coord_status	Coordinate-quality/status label from source
Observed validation results:
- No null values were found in route_id, category, stop_sequence, stop_name, or coord_status.
- One row has missing latitude and longitude.
- No duplicate (route_id, stop_sequence) pairs were found.
- No duplicate (route_id, stop_name) pairs were found.
- stop_sequence is represented as an integer in the inspected file.
These counts are dataset-version facts, not permanent assumptions. Re-run validation whenever the source CSV changes.
5.3 Data interpretation constraints
- A route's stops are ordered by stop_sequence.
- The dataset does not explicitly define whether the listed sequence represents one direction only, both directions, or a route's full operational pattern.
- The dataset does not prove that a route is currently operating.
- coord_status describes coordinate quality; it does not prove route operation or stop-name correctness.
- geocoded_unverified must never be called field-verified.
- estimated coordinates must remain identified as estimated.
- missing coordinates must not be fabricated or silently filled.
- Two differently named stops must not be merged merely because their coordinates are equal or close.
- A shared stop name in two routes is a dataset-supported transfer candidate, not proof that a real-world transfer is safe, convenient, or operationally available.
5.4 Source-data preservation
- Keep the original CSV unchanged.
- Store normalized names and aliases separately from stop_name.
- Keep a source-row reference or equivalent traceability metadata.
- Record the dataset version, import timestamp, and file checksum where practical.
- Do not silently discard invalid rows. Report them during import and apply an explicit reject/quarantine policy.
6. Target users and use cases
Primary user — local-bus passenger
A passenger who knows a locality, landmark, or stop name but does not know which local bus to take.
Secondary user — rider reporting a problem
A passenger who notices a stop name, location, sequence, or route listing that may be wrong.
Reviewer / administrator
A trusted person who reviews rider reports and approves or rejects proposed corrections.
Main use cases
1. Passenger enters: “mujhe gulshan se tower jana hai”.
2. Passenger enters a misspelled stop phrase and selects the intended canonical stop.
3. Passenger receives a direct route option.
4. Passenger receives a one- or two-transfer option when a direct journey is unavailable.
5. Passenger checks why a result is marked dataset-listed or needs verification.
6. Passenger reports a suspected incorrect stop or route.
7. Reviewer examines the report and records a decision.
8. Product workflow
7.1 Search journey
1. Passenger opens the search page.
2. Passenger enters origin and destination in Roman Urdu or English.
3. Language-understanding layer extracts the origin phrase and destination phrase.
4. Stop-matching layer searches canonical stop names and reviewed aliases.
5. If matching is ambiguous, Raah_Sathi asks the passenger to select the intended stop.
6. Once both stops are resolved, the deterministic route engine searches:
   - Direct route.
   - One-transfer journeys.
   - Two-transfer journeys.
7. Verification layer attaches evidence and warnings to each journey.
8. UI displays route options in a predictable order.
7.2 Report a correction
1. Passenger opens a stop or journey result and chooses “Report a problem”.
2. Passenger selects an issue type and describes the problem.
3. Report is saved as pending.
4. Reviewer checks the report against the source data and any available evidence.
5. Reviewer accepts, rejects, or requests more information.
6. Accepted changes are recorded as a separate reviewed correction with an audit trail.
7. The canonical source CSV is not overwritten by the passenger submission.
8. Functional requirements
FR-01 — CSV ingestion and validation
The system shall:
- Load only karachi_local_buses.csv for the MVP route network.
- Validate the seven expected columns.
- Preserve route IDs as strings.
- Parse stop_sequence as an integer.
- Validate coordinate ranges when coordinates are present.
- Preserve source coord_status.
- Detect missing required values and duplicate route-sequence pairs.
- Report rejected or suspicious rows rather than silently removing them.
- Expose dataset metadata such as row count, route count, stop count, import time, and dataset version.
Acceptance criteria
- The supplied file loads with 1,279 rows, 52 distinct route IDs, and 563 distinct stop names.
- Red Bus and fare files are not read by the application.
- The one missing-coordinate record is retained with its missing status.
- Import validation produces a readable report.
FR-02 — Canonical stop catalogue
The system shall:
- Build a catalogue of distinct original stop_name values.
- Preserve original spelling and display label.
- Build route membership for each stop.
- Retain coordinate values and coordinate status for each route-stop record.
- Provide stop lookup and stop-detail capabilities.
- Keep aliases separate from canonical names.
Acceptance criteria
- Every searchable canonical stop originates from the CSV or an explicitly reviewed correction.
- The user can see the canonical stop label before route search.
- Original CSV values remain recoverable.
FR-03 — Roman Urdu query understanding
The system shall accept natural-language queries in Roman Urdu and English, including common variations such as:
- “mujhe X se Y jana hai”
- “X say Y tak bus?”
- “Y janay ke liye X se konsi bus?”
- “X to Y local bus route”
The language-understanding component may:
- Extract origin and destination phrases.
- Remove conversational filler that is not part of a place name.
- Suggest spelling variants for matching.
- Ask for clarification if the sentence does not clearly contain both places.
The component must return structured candidate phrases, not route answers.

Suggested structured output:
{
  "origin_phrase": "gulshan",
  "destination_phrase": "tower",
  "language": "roman_urdu",
  "needs_clarification": false
}
Rules:
- The LLM is optional and replaceable.
- LLM output must be schema-validated.
- The LLM must not invent canonical stop IDs, route IDs, transfer stops, fares, or journey details.
- Every extracted phrase must be resolved against the stop catalogue.
- If the model is unavailable, a simple pattern/rule-based parser and manual origin/destination fields must remain usable.
Acceptance criteria
- Common Roman Urdu query patterns produce origin/destination candidates.
- Missing or ambiguous phrases trigger clarification.
- No route result can be produced directly from an LLM response.
FR-04 — Typo-tolerant stop matching
Matching shall use a layered strategy:
1. Normalize case.
2. Trim leading/trailing whitespace.
3. Collapse repeated whitespace.
4. Normalize safe punctuation and separator variants.
5. Try exact normalized canonical-name match.
6. Try reviewed alias match.
7. Rank fuzzy candidates using a suitable string-similarity method.
8. Ask the user to choose if candidates are ambiguous.
Examples such as gulshan, gulshun, and gulshan e iqbal must not automatically be treated as the same stop unless the alias catalogue explicitly maps the variant to a canonical stop.

Rules:
- Never overwrite canonical names with normalized text.
- Never merge two stops only because fuzzy scores are close.
- Never present a fuzzy score as a probability that the match is correct.
- Keep a configurable minimum match threshold and ambiguity margin.
- If confidence is insufficient, ask the passenger to select from candidates or enter another name.
Acceptance criteria
- Case and whitespace variations resolve.
- Reviewed aliases resolve to their configured canonical stop.
- Clear typos return ranked candidates.
- Ambiguous candidates require user selection.
- Unknown phrases return a no-match response instead of a fabricated stop.
FR-05 — Ordered route representation
The system shall:
- Group rows by route_id.
- Sort each route's stops by stop_sequence.
- Preserve category and source-row references.
- Build an inverted index from canonical stop name to route IDs.
- Use exact canonical stop identity for transfers in the MVP.
- Not infer transfers from coordinate proximity.
FR-06 — Direction policy
The dataset does not define route direction semantics. Therefore:
- The default MVP policy shall follow the listed stop_sequence direction only.
- The engine must not silently reverse a route.
- Direction policy must be configurable so it can be changed after field research.
- If reverse traversal is enabled as an explicit temporary assumption, every affected journey must carry direction_unverified and display a clear warning.
- The UI and API must expose the active direction policy.
Acceptance criteria
- A destination that appears before the origin in the listed sequence is not considered reachable under the conservative default policy.
- Reverse journeys are not returned unless reverse traversal is explicitly enabled.
- Any assumed reverse journey is visibly marked unverified.
FR-07 — Direct route search
Given canonical origin and destination stops, the system shall:
- Find each route containing both stops.
- Confirm that destination appears after origin under the active direction policy.
- Return all valid direct route candidates up to the result limit.
- Include route ID, category, boarding stop, alighting stop, and ordered intermediate stops where useful.
- Return direct journeys before transfer journeys.
Acceptance criteria
- Every direct result is reproducible from the route sequence.
- No stop or route absent from the canonical dataset/reviewed correction set appears in a result.
- Direct routes are shown before journeys with transfers.
FR-08 — One- and two-transfer search
A transfer is valid only where the alighting stop of one leg and boarding stop of the next leg are the same canonical stop in the route data.

The system shall:
- Search one-transfer journeys after direct search.
- Search two-transfer journeys after one-transfer search.
- Respect route direction policy for every leg.
- Require each leg to make forward progress toward the destination.
- Avoid repeated routes, loops, and unnecessary revisits.
- Deduplicate equivalent journey paths.
- Use a configurable maximum result count.
- Return the transfer stop and each leg's boarding/alighting details.
- Stop searching beyond two transfers in the MVP.
Suggested algorithm:
- Build route sequences and stop-to-route indexes at dataset load time.
- For each possible first route, find reachable shared stops after the origin.
- Expand to a second route at a shared stop and check whether destination is reachable.
- If needed, expand to a third route for exactly two transfers.
- Validate every segment's stop order.
- Rank and deduplicate the resulting journey candidates.
Ranking:
1. Fewer transfers first.
2. Fewer total listed stop hops next.
3. Deterministic tie-breaker such as route ID sequence and transfer stop names.
Do not call this ranking fastest, cheapest, or most comfortable.

Acceptance criteria
- Direct, one-transfer, and two-transfer test fixtures work.
- Transfers at non-shared stops are rejected.
- More-than-two-transfer journeys are never returned.
- Duplicate journey candidates are removed.
- Every displayed leg can be traced to a contiguous segment of a route sequence.
FR-09 — Journey result presentation
Every journey card shall show:
- Origin and destination canonical stop names.
- Journey type: direct, one transfer, or two transfers.
- Number of transfers.
- Each route ID and category.
- Boarding stop and alighting stop for each leg.
- Transfer stop(s).
- Relevant intermediate stops when needed for clarity.
- Verification label.
- Short verification explanation.
- Direction warning where applicable.
The system shall not show:
- Fare or estimated fare.
- Arrival time or timetable.
- Live bus location.
- Guaranteed journey duration.
- “Fastest” or “cheapest” claims.
FR-10 — Verification and evidence disclosure
The system must distinguish four evidence dimensions:

A. Dataset presence
- Is the route and its ordered stop segment present in the canonical CSV or reviewed correction set?
- User-facing wording for CSV-only evidence: Listed in dataset.
- This is not operator or field verification.
B. Coordinate quality
- Preserve geocoded_unverified, estimated, and missing.
- Summarize the coordinate statuses for all stops used in the journey.
- A missing coordinate must be disclosed if a map or location display depends on it.
C. Rider feedback
- Show whether relevant reports are absent, pending, accepted, rejected, or conflicting.
- Pending feedback must not automatically downgrade or upgrade a route as if it were proven.
D. Direction evidence
- Confirmed direction semantics, or
- direction_unverified when a reverse-direction assumption is used.
Suggested overall labels:
- Dataset-listed: all route legs are present in the source dataset, but independent operational/field verification has not been established.
- Partially checked: some relevant evidence has been reviewed, but at least one material detail remains unverified.
- Needs verification: a relevant stop, coordinate, direction, or route detail is missing or has unresolved conflict.
- Reviewed: an authorized reviewer has recorded a specific review outcome and evidence.
Rules:
- Never create an arbitrary numeric confidence percentage.
- Never equate geocoding with route verification.
- Never claim that a route is currently operating based only on CSV presence.
- Show a short reason beside every label.
- Define and test deterministic rules for assigning overall labels.
FR-11 — Rider feedback
Supported feedback categories:
- Incorrect stop name.
- Incorrect/misplaced stop location.
- Stop missing from a route.
- Incorrect stop order.
- Route may be outdated or no longer operating.
- Other issue.
Feedback fields:
- feedback_id
- issue_type
- route_id (optional where not applicable)
- stop_name (optional where not applicable)
- suggested_stop_name or suggested correction (optional)
- description
- created_at
- status
- reviewer_note (reviewer only)
- reviewed_at
- reviewer_id (reviewer only)
Statuses:
- pending
- accepted
- rejected
- needs_more_information
Rules:
- Every new report starts as pending.
- Feedback must not directly update the canonical CSV or active route graph.
- A reviewer must assess the report before acceptance.
- Accepted corrections must be stored separately with source reference, reviewer, timestamp, and reason.
- Preserve the original value and audit history.
- Multiple reports can raise review priority but do not prove a correction.
- Collect no sensitive personal information by default; contact details, if ever introduced, must be optional and justified.
FR-12 — Feedback review
An authorized reviewer shall be able to:
- View pending reports.
- Filter by issue type, route, stop, and status.
- Inspect the referenced CSV route/stop sequence.
- Accept, reject, or request more information.
- Add a reviewer note.
- See the audit history of a report and accepted correction.
Reviewer actions must be authorized and auditable.
FR-13 — No-result and clarification states
The application shall distinguish:
- Origin not matched.
- Destination not matched.
- Origin ambiguous.
- Destination ambiguous.
- Both stops matched but no direct or transfer journey found within the two-transfer limit.
- Dataset unavailable or invalid.
The UI shall not turn a no-route result into a guessed route.
9. User experience requirements
9.1 Search screen
- Clear origin and destination inputs.
- Placeholder examples in Roman Urdu.
- Search button.
- Stop suggestions with canonical names.
- Ability to correct a selected stop before searching.
- Mobile-first layout.
9.2 Results screen
- Direct routes first.
- One-transfer section second.
- Two-transfer section third.
- Journey cards with clear leg-by-leg instructions.
- Verification label and “Why this status?” explanation.
- No unsupported fare/time details.
9.3 Stop details
- Canonical stop name.
- Routes that list the stop.
- Coordinate status.
- Report-an-issue action.
9.4 Feedback form
- Issue category.
- Relevant route/stop.
- Description.
- Optional suggested correction.
- Submission confirmation and report reference.
9.5 Reviewer screen
- Pending feedback queue.
- Route/stop source context.
- Review actions.
- Audit history.
9.6 Language
- Passenger-facing language should be simple Roman Urdu or plain English.
- Avoid technical labels such as “graph traversal” in the passenger UI.
- Show original canonical stop names to help passengers recognize the match.
10. Suggested technical architecture
The implementation should keep AI input understanding separate from deterministic routing.
Passenger UI (Next.js)
        |
        v
FastAPI application
        |
        +--> Query Understanding (LLM / rules)
        |         |
        |         v
        +--> Stop Matching Engine
        |         |
        |         v
        +--> Deterministic Route Engine
        |         |
        |         v
        +--> Verification Engine
        |
        +--> Feedback & Review Module
        |
        v
Supabase (PostgreSQL) / canonical dataset import
        |
        v
karachi_local_buses.csv
Component responsibilities
Component	Responsibility	Must not do
Query understanding	Extract origin/destination phrases from Roman Urdu/English	Generate routes
Stop matching	Resolve phrases to canonical stops	Silently merge ambiguous stops
Route engine	Direct and transfer route calculation	Use LLM guesses
Verification engine	Attach evidence and reasons	Invent confidence percentages
Feedback module	Store and review reports	Auto-overwrite canonical data
API	Validate requests and serialize results	Bypass business rules
Frontend	Collect input and display journeys	Recalculate route truth independently
Suggested stack (implementation choice)
Recommended implementation stack
Layer	Technology	Responsibility / constraint
Frontend framework	Next.js (App Router)	Passenger search, stop selection, journey results, stop details, feedback, and reviewer UI
Frontend language	TypeScript	Typed UI, API contracts, and predictable component behavior
UI styling	Tailwind CSS	Responsive, mobile-first interface
Backend language	Python 3.12+ (or the repository's supported Python version)	Core application and domain logic
Backend framework	FastAPI	HTTP API, dependency injection, health checks, and reviewer endpoints
API schemas	Pydantic v2	Request/response validation, including strict validation of LLM output
ORM / database access	SQLAlchemy 2.x	Persistent route records, aliases, feedback, corrections, and audit history
Database	Supabase (hosted PostgreSQL)	Application persistence; canonical CSV remains the sole MVP route-network source
Schema migrations	Alembic	Versioned database schema changes
CSV ingestion	Python standard csv module (or an already-used compatible loader)	Validate and import only karachi_local_buses.csv; preserve source-row traceability
Stop matching	Unicode normalization + curated aliases + RapidFuzz	Deterministic candidate ranking; fuzzy scores are not probabilities
Query understanding	Rule-based parser first; optional provider-neutral LLM adapter	Extract origin/destination phrases only; never generate route answers
Backend tests	pytest	Dataset, matching, routing, verification, feedback, and API tests
Frontend tests	Vitest + React Testing Library (if compatible with the existing repo)	Component and interaction tests
End-to-end tests	Playwright (if compatible with the existing repo)	Critical passenger and reviewer workflows
Code quality	Ruff (Python) and ESLint/Prettier (TypeScript)	Linting and consistent formatting
Stack adoption rules
1. This is the recommended target stack, not permission to replace a working repository.
2. First inspect the existing repository, lockfiles, runtime versions, and conventions. Keep compatible existing choices.
3. Add a dependency only when a task needs it; avoid installing the entire stack up front.
4. Do not select or hardcode an LLM provider until the product owner approves one. The application must remain usable without an LLM.
5. Keep all provider secrets on the server and in environment variables or approved secret storage.
6. Supabase (PostgreSQL) stores application records and imported/traceable route data. The original CSV must remain unchanged.
7. The frontend displays backend results; it must not independently calculate route validity.
The stack is a recommendation, not a reason to rewrite an existing repository if it already has sound conventions.
11. API capabilities
Suggested endpoints (exact URL naming may follow repository conventions):
Method	Endpoint	Purpose
GET	/api/stops/search?q=	Find canonical stop candidates
GET	/api/stops/{stop_id}	Stop details and serving routes
POST	/api/journeys/search	Resolve/search origin and destination
POST	/api/feedback	Submit rider feedback
GET	/api/admin/feedback	List reports for authorized reviewers
PATCH	/api/admin/feedback/{id}	Record reviewer decision
GET	/api/health	Service health
GET	/api/dataset/info	Dataset version and validation summary
Suggested journey request:
{
  "origin": "mujhe gulshan se",
  "destination": "tower jana hai",
  "max_transfers": 2
}
Suggested response shape:
{
  "resolved_origin": {
    "stop_name": "Canonical origin name",
    "match_type": "exact"
  },
  "resolved_destination": {
    "stop_name": "Canonical destination name",
    "match_type": "fuzzy_confirmed"
  },
  "journeys": [
    {
      "journey_type": "one_transfer",
      "transfer_count": 1,
      "legs": [
        {
          "route_id": "route-id-from-dataset",
          "category": "Mini Bus",
          "board_stop": "Canonical stop",
          "alight_stop": "Shared transfer stop"
        },
        {
          "route_id": "another-route-id-from-dataset",
          "category": "Coach",
          "board_stop": "Shared transfer stop",
          "alight_stop": "Canonical destination"
        }
      ],
      "verification": {
        "label": "Dataset-listed",
        "reasons": [
          "Both route legs are present in the source dataset.",
          "Operational status has not been independently confirmed."
        ]
      }
    }
  ]
}
These are contract examples, not hardcoded route facts. Actual route IDs and stop names must come from the loaded dataset.
12. Non-functional requirements
Reliability
- Same dataset version and same resolved stops should produce deterministic results.
- Invalid dataset imports must fail visibly and safely.
- One malformed row must not be silently ignored.
Performance
- Build route indexes at import/startup rather than scanning the entire CSV for every query.
- Stop suggestions and route searches should feel responsive for a dataset of this size.
- Establish and measure performance targets during implementation; do not claim unmeasured latency.
Security and privacy
- Validate and sanitize all user input.
- Protect reviewer endpoints with authentication and authorization.
- Do not expose reviewer-only notes to public users.
- Do not collect personal contact information unless required.
- Keep secrets out of source control and frontend bundles.
- Apply rate limits to public feedback submission if exposed publicly.
Maintainability
- Keep query understanding, matching, routing, verification, and feedback as separate modules.
- Keep provider-specific LLM code behind an adapter.
- Add tests for all routing and verification rules.
- Document dataset schema and import process.
Accessibility and usability
- Mobile-first responsive UI.
- Keyboard-operable search and candidate selection.
- Clear labels and readable contrast.
- Do not rely on color alone for verification status.
13. Acceptance criteria / definition of MVP
Dataset
- [ ] Only karachi_local_buses.csv is used for the route network.
- [ ] Import validates all seven columns.
- [ ] Supplied dataset baseline is reported as 1,279 rows, 52 routes, 563 unique stop names.
- [ ] Missing and estimated coordinates are retained and disclosed.
- [ ] Source values remain traceable.
Language and matching
- [ ] Roman Urdu and English query patterns are supported.
- [ ] Origin and destination phrases are extracted separately.
- [ ] Case/whitespace/punctuation normalization works.
- [ ] Reviewed aliases work.
- [ ] Fuzzy matches are ranked.
- [ ] Ambiguous matches require user confirmation.
- [ ] LLM output cannot directly create a route.
Routing
- [ ] Direct routes are found and shown first.
- [ ] One-transfer routes are supported.
- [ ] Two-transfer routes are supported.
- [ ] Transfers require an exact shared canonical stop.
- [ ] Route direction policy is enforced.
- [ ] Every route leg is a valid ordered segment from the dataset.
- [ ] More than two transfers are never returned.
- [ ] No unsupported time/fare/operating claims are shown.
Verification
- [ ] Every result has a verification label.
- [ ] Every label has human-readable reasons.
- [ ] Coordinate status and route-operation status remain distinct.
- [ ] Unverified direction assumptions are disclosed.
- [ ] No arbitrary confidence percentage is shown.
Feedback
- [ ] Riders can submit the supported issue types.
- [ ] Reports start as pending.
- [ ] Rider reports do not directly mutate canonical route data.
- [ ] Reviewer decisions are protected and auditable.
- [ ] Accepted corrections are stored separately from the original CSV.
Quality
- [ ] Automated tests cover matching, direct routing, transfers, direction, verification, and feedback.
- [ ] Backend tests and frontend checks pass.
- [ ] Setup and dataset-import instructions are documented.
14. Success metrics
Measure MVP quality with reviewed test cases rather than raw result volume.
- Stop matching accuracy on a manually labelled Roman Urdu test set.
- Ambiguous-match handling accuracy.
- Direct-route correctness on manually checked origin/destination pairs.
- One-transfer and two-transfer correctness.
- Invalid-transfer rejection rate.
- Percentage of results with complete verification explanations.
- Rider report volume and reviewer turnaround time.
- Accepted corrections with documented evidence.
Do not claim real-world route accuracy from dataset row counts alone.
15. Risks and open questions
Risk / unknown	Why it matters	MVP response
Direction semantics are undocumented	Reverse journeys may be wrong	Listed-order-only default; confirm through field research
Route operation status is unknown	A listed route may not currently operate	Say Listed in dataset; never claim active service
Coordinates are unverified/estimated	Map pins may be inaccurate	Expose coordinate status; do not call them verified
Similar stop names may refer to different places	Wrong matching can misdirect passengers	Require confirmation for ambiguous matches
Same-name shared stops may not be practical transfer points	Graph-valid transfer may be inconvenient	Label as dataset-based; field validation is future work
No fares or timetables exist	Fare/time comparison is impossible	Keep out of MVP
Feedback may be inaccurate or malicious	Data integrity risk	Human review and audit trail
16. Future enhancements (not MVP commitments)
Only consider after core routing and validation work:
- Field-verified route direction and operating status.
- Reviewed stop aliases and locality/landmark mapping.
- Optional map display after coordinate validation.
- More than two transfers, if user research justifies it.
- Operator/authority data partnerships.
- Separate data sources, only with explicit product approval and provenance.
- Urdu-script input, voice input, and accessibility enhancements.
17. Final product rule
AI understands the request; the dataset and deterministic route engine decide the journey.

If the system cannot prove a route connection from the active data and direction policy, it must not show that connection as a valid journey. When evidence is incomplete, Raah_Sathi must explain the limitation rather than sound certain.
18. Implementation roadmap — T0 to T13
The following 14 tasks are executed sequentially. Each task has a defined scope and acceptance criteria. The task list is a plan, not blanket authorization to execute all tasks.
Global task-gate rules
- Complete one approved task only at a time.
- Before starting a task, state its ID, scope, intended files/modules, and validation plan. Wait for the user's approval if that task has not already been explicitly authorized.
- After implementation, run the relevant tests and checks, report exact commands and actual outcomes, and stop.
- Ask: “Task [ID] complete. Should I proceed to Task [next ID]?” Do not start the next task until the user explicitly approves it.
- If a task requires a new paid service, LLM provider choice, material dependency, destructive operation, schema migration, or product-scope decision, ask before making that decision or implementing it.
- If blocked, report the blocker and ask one focused question. Never silently skip a task.
T0 — Repository discovery (read-only)
Scope: Inspect repository structure, package manifests, lockfiles, runtime versions, existing architecture, dataset location, current implementation, and tests. Do not modify code or data.

Acceptance criteria:
- A repository inventory identifies frontend, backend, data, configuration, and test locations.
- Existing technologies and runnable commands are recorded from actual repository files.
- The canonical karachi_local_buses.csv location is identified, if present; no alternative route/fare source is adopted.
- Existing functionality, gaps, risks, and blockers are summarized.
- No files are modified. The agent reports findings and asks permission before T1.
T1 — Architecture and stack confirmation
Scope: Map the PRD to the existing repository and confirm an incremental implementation plan using Next.js, TypeScript, Tailwind CSS, FastAPI, Python, Supabase (PostgreSQL), an optional provider-neutral LLM adapter, fuzzy matching, and testing tools.

Acceptance criteria:
- A requirement-to-code gap matrix is produced.
- Compatibility of Next.js, TypeScript, Tailwind CSS, FastAPI, Python, Supabase (PostgreSQL), Pydantic, SQLAlchemy/Alembic, RapidFuzz, and test tools is checked against the actual repository.
- The exact stack and any justified deviations are documented.
- No LLM vendor, paid service, or material new dependency is selected without approval.
- The user approves the implementation plan before T2 begins.
T2 — Canonical dataset validation and import foundation
Scope: Locate and validate karachi_local_buses.csv; implement safe CSV parsing, schema checks, import reporting, and source traceability.

Acceptance criteria:
- Only karachi_local_buses.csv is treated as the MVP route-network source.
- Required columns and value types are validated; route_id remains text and stop_sequence is an integer.
- Missing/invalid values and duplicate keys are reported explicitly; malformed rows are not silently discarded.
- Original stop labels and source file remain unchanged.
- Automated tests cover valid and invalid CSV cases, and an import/validation report is produced.
T3 — Canonical stop catalogue and persistence foundation
Scope: Build source-backed route and stop records/indexes and the minimum approved persistence structure, including dataset version and source-row references.

Acceptance criteria:
- Every canonical stop and route membership can be traced to a source CSV row.
- Original stop names, route IDs, categories, sequence, coordinates, and coordinate status are preserved.
- Dataset version/checksum and import metadata are recorded.
- Any Supabase (PostgreSQL) schema changes are versioned and reversible through the approved migration approach.
- Tests verify catalogue integrity and source traceability.
T4 — Name normalization and reviewed aliases
Scope: Implement safe Roman Urdu/English search normalization and separately stored, provenance-aware aliases.

Acceptance criteria:
- Case, whitespace, punctuation, Unicode, and common transliteration variations are handled by tested normalization rules.
- Canonical display names are never overwritten by normalized values.
- Alias records retain source/provenance and review status.
- Only approved aliases are treated as trusted mappings; ambiguous aliases remain distinguishable.
- Unit tests cover normalization, approved aliases, unreviewed aliases, and collisions.
T5 — Query understanding and optional LLM adapter
Scope: Parse passenger text into origin/destination phrases using deterministic rules first; add a provider-neutral LLM adapter only if separately approved.

Acceptance criteria:
- Roman Urdu and English examples produce validated structured origin/destination fields.
- Missing or unclear locations trigger clarification rather than guessing.
- If an LLM adapter is approved, its output is schema-validated and restricted to phrase extraction/language hints/spelling variants.
- Timeout, provider failure, malformed output, or disabled LLM falls back safely to the rule-based path.
- Tests prove LLM output cannot create stops, routes, transfers, or route validity.
T6 — Fuzzy stop matching and ambiguity handling
Scope: Implement RapidFuzz-backed (or repository-compatible) candidate ranking against canonical names and approved aliases.

Acceptance criteria:
- Exact matches are preferred over fuzzy matches.
- Typo-tolerant candidates are drawn only from canonical stops and approved aliases.
- Ambiguous matches return multiple candidates for passenger selection; low/no-match cases request clarification.
- Fuzzy scores are not displayed or described as probabilities/confidence percentages.
- Tests cover misspellings, close candidates, aliases, unknown stops, and deterministic ordering.
T7 — Route representation and direction policy
Scope: Build ordered route representations and stop-to-route indexes; implement the documented direction policy.

Acceptance criteria:
- Stops are ordered by integer stop_sequence.
- Route IDs are treated as strings.
- Listed-sequence-only is the default; reverse travel is not silently assumed.
- Any configurable reverse-direction behavior requires explicit product approval and is clearly disclosed.
- Tests cover ordering, indexing, repeated/invalid sequence data, and direction behavior.
T8 — Direct journey search
Scope: Implement deterministic direct-route discovery and stable result ordering/contracts.

Acceptance criteria:
- Direct journeys are searched and displayed before transfer journeys.
- Every direct result is a contiguous source-backed segment on a single route and follows the active direction policy.
- Route ID, boarding stop, alighting stop, and leg stop sequence are returned from canonical data.
- No result can be created by an LLM or frontend guess.
- Tests cover valid direct journeys, absent journeys, direction constraints, and duplicate suppression.
T9 — One- and two-transfer journey search
Scope: Implement one-transfer then two-transfer search using exact shared canonical stop identity.

Acceptance criteria:
- One-transfer options are ordered before two-transfer options.
- Each transfer joins two route legs at the exact same canonical stop identity.
- Coordinate proximity or differently named stops alone never establish a transfer.
- Cycles, repeated legs, duplicate journeys, and invalid transfer combinations are prevented.
- Tests cover valid/invalid transfers, two-transfer journeys, loops, ranking, and maximum transfer limits.
T10 — Verification labels and evidence explanations
Scope: Attach evidence and deterministic verification labels to each journey and leg.

Acceptance criteria:
- Supported labels remain: Dataset-listed, Partially checked, Needs verification, and Reviewed.
- Every result explains its label with human-readable evidence/reasons.
- Coordinate status is represented accurately; geocoded_unverified is never called field-verified.
- Pending rider feedback is not treated as proof, and direction assumptions are disclosed.
- No numeric confidence percentage or unsupported claim that a bus is operating is shown.
- Unit/integration tests cover label selection and evidence explanations.
T11 — FastAPI services, Supabase-backed APIs, and validation
Scope: Implement or complete the approved FastAPI endpoints, Pydantic contracts, Supabase (PostgreSQL) persistence, migrations, request validation, and error handling.

Acceptance criteria:
- Health, stop search/detail, journey search, dataset metadata, and required feedback/reviewer API contracts are documented and tested as applicable.
- API journey results come exclusively from the deterministic route engine.
- Pydantic validates request and response structures, including any LLM extraction schema.
- Supabase (PostgreSQL) migrations apply cleanly and preserve source provenance.
- Invalid input and failure paths return safe errors without exposing stack traces or secrets.
- API tests cover success, validation failure, no-result, and dependency failure paths.
T12 — Next.js passenger and reviewer interface
Scope: Build the responsive Next.js App Router interface with TypeScript and Tailwind CSS for search, stop selection, journey results, verification explanations, stop details, feedback, and authorized reviewer views.

Acceptance criteria:
- Passenger can enter origin/destination in Roman Urdu or English and select canonical suggestions when ambiguous.
- Direct, one-transfer, and two-transfer results appear in the required order with leg-by-leg instructions.
- Verification labels, direction limitations, and no-result/clarification states are visible.
- UI displays backend results and does not independently decide route validity.
- Mobile/desktop layouts, accessible labels, loading/error states, and key interactions are tested.
- Reviewer-only screens/actions are not exposed to unauthorized users.
T13 — Feedback workflow, end-to-end validation, and release readiness
Scope: Complete rider feedback/reviewer decisions, integrate the full passenger flow, run quality/security checks, document setup, and assess MVP acceptance.

Acceptance criteria:
- Rider reports persist with pending status and valid source references.
- Authorized reviewers can inspect, accept, reject, or request more information with an audit trail.
- Accepted feedback remains separate from the canonical CSV and cannot silently overwrite it.
- End-to-end tests cover query → stop matching → direct/transfer search → result explanation, plus feedback/reviewer flow.
- Relevant backend/frontend tests, lint, type checks, and security/data-integrity checks are run; exact commands and outcomes are reported.
- Setup, environment variables, dataset import, and known limitations are documented.
- Each Section 13 MVP criterion is marked Pass, Fail, or Not tested with evidence.
Cross-task completion rule
A task is complete only when its acceptance criteria are checked, relevant tests/checks are run (or explicitly marked not run with reason), changed files and decisions are reported, and the agent stops for the user's explicit approval before the next task.
19. Final product rule
AI understands the request; the dataset and deterministic route engine decide the journey.

If the system cannot prove a route connection from the active data and direction policy, it must not show that connection as a valid journey. When evidence is incomplete, Raah_Sathi must explain the limitation rather than sound certain.