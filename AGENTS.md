AGENTS.md — Raah_Sathi
This file contains mandatory instructions for AI coding agents and human developers working in this repository. Follow it together with PRD.md.
1. Mission
Build Raah_Sathi, a Roman Urdu-friendly, dataset-driven route finder for Karachi local buses only.

The passenger provides an origin and destination. The application understands the wording, resolves both phrases to canonical stops, finds direct journeys first and then journeys with one or two transfers, and explains the evidence behind every result.

This is not a chatbot-led route planner. AI may understand language and suggest spelling variants. Deterministic application code must calculate and validate every route against the canonical dataset.
2. Read before coding
Before making changes:
1. Read PRD.md.
2. Read this AGENTS.md.
3. Inspect the existing repository structure, scripts, dependencies, and tests.
4. Inspect the current dataset import and route-search implementation, if any.
5. Identify the smallest safe implementation change.
6. Do not assume a framework or architecture that is not present in the repository.
If repository conventions conflict with a requirement here, preserve the non-negotiable product and data-integrity rules, and explain the conflict before making a broad rewrite.
2A. Recommended technology stack
Use the stack below as the target only after inspecting the repository. Existing, sound, compatible conventions take priority; do not rewrite a working project just to match this list.
Layer	Preferred choice
Frontend	Next.js App Router, React, TypeScript
Styling	Tailwind CSS
Backend	Python, FastAPI
Validation/contracts	Pydantic v2
Persistence	Supabase (hosted PostgreSQL) + SQLAlchemy 2.x
Migrations	Alembic
CSV ingestion	Python standard csv module or an existing compatible loader
Fuzzy matching	RapidFuzz, behind a dedicated matching module
Query understanding	Rule-based parser; optional provider-neutral LLM adapter only with product-owner approval
Backend tests	pytest
Frontend tests	Vitest + React Testing Library, if compatible
End-to-end tests	Playwright, if compatible
Quality tools	Ruff; existing ESLint/Prettier setup
Stack constraints
- Inspect package manifests, lockfiles, installed dependencies, and runtime versions before proposing changes.
- Add dependencies incrementally, only when needed by the approved task.
- Do not choose an LLM provider, paid API, hosting provider, or authentication vendor without explicit approval.
- The product must remain usable if the LLM is disabled or unavailable.
- Never put provider credentials in frontend code.
- Supabase (PostgreSQL) is application persistence, reached only through the FastAPI backend; karachi_local_buses.csv remains the only canonical route-network source for the MVP.
- Do not let the frontend independently determine route validity.
3. Non-negotiable scope
- The only route-network source for the MVP is karachi_local_buses.csv.
- Do not import, merge, reference, or depend on Red Bus datasets.
- Do not import, merge, reference, or depend on fare-related files.
- Do not add fares, fare estimates, live tracking, GPS bus positions, schedules, frequency, arrival predictions, or guaranteed journey-time features to the MVP.
- Do not scrape or silently substitute external route data.
- Do not claim that a dataset-listed route is currently operating.
- Do not claim operator/field verification unless evidence has been recorded.
- Do not allow an LLM to invent or approve route IDs, stops, transfer points, or route validity.
- Do not let rider feedback directly overwrite canonical route data.
If a task asks for an out-of-scope feature, explain the conflict and ask for explicit product-scope approval rather than quietly implementing it.
4. Canonical dataset contract
Expected source file: karachi_local_buses.csv

Expected columns, with exact source names:
route_id
category
stop_sequence
stop_name
latitude
longitude
coord_status
Inspected baseline for the currently supplied dataset:
Property	Baseline
Rows	1,279
Distinct routes	52
Distinct stop names	563
Mini Bus rows	725
Coach rows	384
Other Bus rows	170
geocoded_unverified	989
estimated	289
missing	1
Validation observations:
- No nulls in route_id, category, stop_sequence, stop_name, or coord_status.
- One record has missing latitude and longitude.
- No duplicate (route_id, stop_sequence) pairs in the inspected baseline.
- No duplicate (route_id, stop_name) pairs in the inspected baseline.
- stop_sequence is integer-valued.
These are baseline checks, not permanent hardcoded truths. Revalidate the file whenever it changes.
Data integrity rules
- Treat route_id as a string; route IDs may contain letters, hyphens, spaces, or parentheses.
- Parse stop_sequence as an integer.
- Preserve original stop_name exactly.
- Never replace the source stop name with a normalized or AI-corrected string.
- Keep normalized search keys and aliases in separate fields/tables.
- Preserve category, coordinates, and coord_status.
- Keep a stable source-row reference.
- Record dataset version/import metadata where practical.
- Do not silently drop malformed rows.
- Validate latitude/longitude ranges when values are present.
- Missing coordinates remain missing; never fabricate coordinates.
- Do not use coordinates alone to merge stop identities.
5. Separation of responsibilities
Keep these responsibilities independent:
1. Query understanding: extracts origin and destination phrases from natural language.
2. Stop matching: resolves phrases to canonical stop candidates.
3. Route engine: calculates direct and transfer journeys deterministically.
4. Verification engine: explains evidence and uncertainty.
5. Feedback module: records reports and reviewer decisions.
6. API/UI: validates input and presents results.
Do not put route-search rules in prompt text, frontend components, or LLM provider code.
6. Query understanding and LLM policy
An LLM may be used to interpret Roman Urdu or English phrasing.

Allowed outputs:
- origin_phrase
- destination_phrase
- language hint
- clarification requirement
- optional spelling/search variants
Suggested structured schema:
{
  "origin_phrase": "gulshan",
  "destination_phrase": "tower",
  "language": "roman_urdu",
  "needs_clarification": false
}
Rules:
- Validate model output against a strict schema.
- Treat all model output as untrusted input.
- Never trust an LLM-provided canonical stop ID without resolving it through the stop catalogue.
- Never trust an LLM-provided route ID, route sequence, transfer point, fare, arrival time, travel duration, or operating status.
- Do not ask the LLM to produce the final route.
- If the LLM fails, times out, or returns invalid output, use a rule-based parser or direct origin/destination inputs.
- Keep the LLM provider behind an adapter so it can be replaced or disabled.
- Do not expose API keys in frontend code or logs.
7. Stop normalization, aliases, and fuzzy matching
Implement matching as a dedicated service/module.

Recommended pipeline:
1. Unicode normalization where applicable.
2. Lowercase/casefold.
3. Trim leading/trailing whitespace.
4. Collapse repeated internal whitespace.
5. Normalize safe punctuation and separator differences.
6. Exact normalized canonical-name match.
7. Reviewed alias match.
8. Fuzzy candidate ranking.
9. Clarification if ambiguous.
Rules:
- Preserve original query and original canonical display name.
- A fuzzy match is a candidate, not a confirmed identity.
- A similarity score is not a probability.
- Do not merge distinct canonical stops because they sound alike or have nearby/equal coordinates.
- Do not automatically equate locality names with stop names.
- Add aliases only when a reviewer/product owner confirms the canonical target.
- Store alias provenance and review status.
- Use configurable thresholds and an ambiguity margin.
- If no candidate is sufficiently strong, return no match.
- If multiple candidates are close, require passenger selection.
Tests must include exact, case-insensitive, whitespace, punctuation, alias, typo, ambiguous, and unknown-name cases.
8. Route representation and graph rules
- Group dataset records by route_id.
- Sort each route by numeric stop_sequence.
- Represent a route as an ordered sequence of route-stop records.
- Build a stop-to-route index.
- Preserve category and source references for every stop occurrence.
- A transfer is allowed only at the same canonical stop identity in both route legs.
- Do not infer walking transfers between different stop names based on distance.
- Do not merge stops based on coordinates.
- Do not invent missing route segments or stops.
- Every returned leg must map to a contiguous segment of a real route sequence or an explicitly accepted correction.
Stop identity
For MVP routing, use the exact canonical stop_name identity after resolving the user's input to a canonical stop. Do not fuzzy-match route-to-route transfers. Fuzzy matching is for resolving user language, not for joining the route graph.
9. Direction policy — critical
The source CSV does not explicitly define whether route sequences are one-way, bidirectional, or how return services are represented.

Therefore:
- Default to listed sequence direction only.
- Do not silently reverse route sequences.
- Make direction policy explicit/configurable in code.
- Do not assume a route is bidirectional because that is common in transport networks.
- If reverse traversal is explicitly enabled as a temporary assumption, mark every affected result direction_unverified.
- Surface the assumption in the UI and API.
- Add tests for the conservative default and any enabled alternate policy.
A route that contains both stops is not automatically a valid journey: destination must be reachable after origin under the active direction policy.
10. Deterministic route-search requirements
Search order:
1. Direct route.
2. One-transfer journey.
3. Two-transfer journey.
Direct route
- Find route sequences containing both canonical stops.
- Verify destination index is after origin index under the active direction policy.
- Return valid route segments only.
One transfer
- Find a first route from origin to a shared transfer stop.
- Find a second route from that exact canonical transfer stop to destination.
- Validate each leg's stop order independently.
Two transfers
- Find three route legs connected by two exact shared canonical stops.
- Validate every leg's stop order.
- Reject loops and unnecessary revisits.
General rules
- Maximum transfers in MVP is two.
- Do not return more than three route legs.
- Avoid reusing the same route in a journey unless an explicit, tested use case requires it.
- Require progress toward the destination; avoid cycles.
- Deduplicate equivalent journeys.
- Use a configurable result limit.
- Use deterministic ranking:
  1. Fewer transfers.
  2. Fewer total listed stop hops.
  3. Stable tie-breaker (route ID sequence, then transfer stop names).
- Do not call the ranking fastest, cheapest, shortest-time, or most comfortable.
- If no journey is found within the limit, return a clear no-route result.
- Never fabricate a fallback journey.
Build route indexes once during dataset load/import; do not repeatedly scan the entire CSV for every candidate expansion if an index can be used.
11. Journey response contract
Every returned journey must include, at minimum:
- canonical origin
- canonical destination
- journey type (direct, one_transfer, two_transfers)
- transfer count
- ordered legs
- route ID and category for each leg
- boarding stop and alighting stop for each leg
- transfer stop(s)
- verification label
- verification reasons
- direction status / warning where relevant
- dataset version or provenance reference
Every leg must be traceable to the route data.

Never return unsupported:
- fares
- estimated fares
- arrival times
- timetables
- live bus location
- guaranteed travel duration
- current operating status
12. Verification and confidence policy
Do not invent a numeric confidence percentage.

Track separate evidence dimensions:
Dataset evidence
- Does the route-stop segment exist in the canonical CSV or accepted correction set?
- CSV-only result wording: Listed in dataset.
- Dataset presence is not operator verification.
Coordinate evidence
- Preserve geocoded_unverified, estimated, and missing.
- Report coordinate quality separately from route validity.
- Do not call geocoded_unverified verified.
Rider-feedback evidence
- Track relevant reports as pending, accepted, rejected, or conflicting.
- A pending report is not proof.
- Multiple reports may increase review priority but do not establish truth.
Direction evidence
- Listed sequence direction.
- Confirmed direction, only when evidence exists.
- direction_unverified for an explicitly enabled reverse assumption.
Allowed overall labels:
- Dataset-listed
- Partially checked
- Needs verification
- Reviewed
Only use Reviewed when an authorized reviewer records a decision and evidence. Every label must have one or more human-readable reasons. Keep label assignment deterministic and unit-tested.
13. Rider feedback and correction governance
Supported report types:
- Incorrect stop name.
- Incorrect/misplaced coordinates.
- Stop missing from route.
- Incorrect stop order.
- Route may be outdated/no longer operating.
- Other.
New reports must default to pending.

Required data:
- unique feedback ID
- issue type
- referenced route and/or stop
- description
- optional suggested correction
- submission timestamp
- review status
- reviewer identity/note/timestamp for reviewed actions
Rules:
- Rider feedback must not mutate the canonical CSV or active graph directly.
- Only authorized reviewers may accept/reject/request more information.
- Accepted corrections must be stored separately with provenance, reviewer, timestamp, and reason.
- Keep the original source value and audit trail.
- Validate and sanitize descriptions.
- Do not collect sensitive personal information by default.
- Protect reviewer endpoints with authorization.
14. API and module boundaries
Follow existing repository conventions, but preserve these logical boundaries:
- data: CSV loading, schema validation, import metadata, source references.
- stops: canonical stop catalogue and route membership.
- matching: normalization, alias resolution, fuzzy candidate ranking.
- query_understanding: LLM/rule parser and structured output validation.
- routing: ordered routes, direct search, transfer search, deduplication/ranking.
- verification: evidence aggregation and explanation.
- feedback: report creation, review, accepted corrections, audit trail.
- api: request validation, authentication/authorization, response serialization.
- frontend: search, candidate selection, journey results, stop details, feedback, reviewer views.
Suggested API capabilities:
- Search stop candidates.
- Get stop details and routes.
- Parse/search a journey.
- Submit feedback.
- List/review feedback (authorized only).
- Read dataset metadata and health.
Do not let the frontend independently determine whether a route is valid.
15. Security, privacy, and operational rules
- Validate all API inputs with typed schemas.
- Sanitize rider descriptions and reviewer notes.
- Protect reviewer actions with authentication and role checks.
- Keep secrets in environment variables or approved secret storage.
- Never expose LLM/API secrets to the browser.
- Avoid logging unnecessary passenger information.
- Apply sensible request-size and feedback rate limits.
- Handle LLM timeout/failure without breaking deterministic route search.
- Handle missing/invalid CSV data with clear startup/import errors.
- Do not silently fall back to an unrelated dataset.
- Do not expose stack traces to passengers.
16. Testing requirements
Do not consider a feature complete without tests.
Dataset tests
- Expected columns present.
- Required fields non-null.
- Route IDs preserved as strings.
- Sequence parsed and sorted numerically.
- Duplicate (route_id, stop_sequence) detected.
- Missing coordinates retained.
- Coordinate ranges validated when present.
- Dataset baseline counts checked for the supplied version.
Query-understanding tests
- Roman Urdu origin/destination extraction.
- English extraction.
- Common filler words.
- Missing origin/destination.
- Ambiguous query.
- Invalid LLM output.
- LLM timeout/failure fallback.
- Model output never directly creates a route.
Stop-matching tests
- Exact match.
- Case variation.
- Whitespace variation.
- Punctuation variation.
- Reviewed alias.
- Clear typo.
- Ambiguous typo.
- Unknown stop.
- Distinct canonical stops are not merged.
Routing tests
- Direct route.
- No direct route.
- One transfer at exact shared stop.
- Two transfers at exact shared stops.
- More than two transfers rejected.
- Non-shared transfer rejected.
- Invalid sequence order rejected.
- Reverse direction disabled by default.
- Reverse direction marked unverified if explicitly enabled.
- No unknown route/stop in output.
- No cycles or duplicate journeys.
- Stable ranking for identical input/data.
Verification tests
- CSV-only route is Dataset-listed, not operator-verified.
- Coordinate statuses aggregate correctly.
- Missing coordinates create an explanation.
- Pending feedback does not become proof.
- Direction assumption is visible.
- Reviewed requires reviewer evidence.
- Every label includes reasons.
Feedback tests
- New report is pending.
- Invalid route/stop reference is rejected or flagged.
- Public report cannot mutate canonical route data.
- Unauthorized review is rejected.
- Accept/reject/request-more-information actions are auditable.
- Accepted correction is stored separately and traceably.
API/UI tests
- Invalid request handling.
- Ambiguous stop selection.
- No-route state.
- Direct/transfer results display.
- Verification reasons display.
- Reviewer-only content is not exposed publicly.
17. UX and language rules
- Design mobile-first.
- Use simple Roman Urdu or plain English for passenger-facing explanations.
- Present canonical stop names after matching.
- Ask one clear clarification when a stop is ambiguous.
- Show direct options before transfer options.
- Show each leg as: board → route → get off.
- Make transfer points visually obvious.
- Show verification label and its reason on every journey.
- Never rely on color alone for status.
- Do not show unsupported fares, schedules, or travel times.
18. Development workflow for agents
Follow the mandatory task-by-task approval protocol in Section 18A. The T0–T13 roadmap in PRD.md is executed sequentially, one approved task at a time.

Before implementation:
1. Inspect repository and current tests.
2. Read PRD and this file.
3. Confirm the task is within scope.
4. Identify impacted modules and data contracts.
5. Write/adjust tests for the intended behavior.
During implementation:
- Make focused changes.
- Follow existing code style.
- Avoid unnecessary dependencies.
- Keep deterministic route logic independent from LLM code.
- Preserve source data.
- Do not add hidden external data sources.
- Do not weaken tests to make a feature pass.
Before completion:
1. Run relevant backend tests.
2. Run frontend tests/type checks/lint where available.
3. Report exact commands and outcomes.
4. List changed files.
5. Document assumptions and unresolved limitations.
6. State clearly if any test could not be run.
7. Never claim real-world verification without evidence.
8. Definition of done
A task is done only when:
- It follows the local-bus-only data boundary.
- It preserves source provenance.
- AI does not make route decisions.
- All route legs and transfers are deterministic and dataset-backed.
- Direction policy is respected and disclosed.
- Verification wording is evidence-based.
- Rider feedback is review-governed.
- Relevant tests pass.
- Documentation is updated for changed contracts or behavior.
20. The one rule agents must always remember
AI understands the passenger. The canonical dataset and deterministic route engine decide the journey.

If the data does not support a route connection under the active direction policy, do not show it as a valid route. If evidence is incomplete, explain the uncertainty.
18A. Mandatory task-by-task approval protocol
This protocol is mandatory and overrides any tendency to execute the entire roadmap in one run.
Before each task
1. Read PRD.md and this AGENTS.md (including the roadmap and this approval protocol).
2. Identify the exact task ID and its scope.
3. Inspect the relevant repository code and tests.
4. State briefly what you intend to change and which files/modules are likely affected.
5. If the task requires a product decision, new dependency with material impact, paid service, provider choice, destructive action, schema migration, or scope change, ask first and wait.
6. Do not begin a later task while the current task is awaiting approval or review.
During each task
- Implement only the approved task.
- Do not bundle “small extras” from later tasks.
- Keep changes focused and reversible where practical.
- Add or update tests for the task's behavior.
- Preserve the canonical CSV and all source provenance.
- If a blocker or ambiguity appears, stop and ask instead of guessing.
- Never weaken or delete a test simply to make the task pass.
Required completion report
At the end of every task, stop coding and provide this report:
TASK: [ID and title]
STATUS: Complete / Blocked / Partially complete

WHAT CHANGED:
- ...

FILES CHANGED:
- ...

VALIDATION:
- Command: ...
  Result: PASS / FAIL / NOT RUN
- ...

ASSUMPTIONS / DECISIONS:
- ...

KNOWN LIMITATIONS / BLOCKERS:
- ...

NEXT TASK:
- [next task ID and title, or None]

APPROVAL REQUIRED:
Task [ID] is complete. Should I proceed to [next task ID]?
Approval rules
- Ask the user after every task, not merely after every phase.
- Do not automatically continue to the next task after reporting completion.
- Continue only after a clear affirmative response that authorizes the next task (for example, “Yes, proceed to T1”).
- If the user requests changes to the completed task, treat those changes as the current task's revision; do not silently advance.
- If the user says “stop”, “wait”, or asks a question, do not start another task.
- If the user approves a whole phase explicitly, that approval still does not cancel the per-task checkpoint requirement unless the user explicitly changes this protocol.
- Never claim a task or test is complete without evidence.
First-run behavior
When starting work in a repository for the first time, begin with T0 only (read-only repository inspection). Report findings and ask permission before T1. Do not implement features during T0.