"""API behaviour with a stand-in for the database. Stored behaviour is in test_database.py."""

import json
import logging
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from raah_sathi.api import create_app
from raah_sathi.api.auth import AuthUnavailableError, Login, SupabaseAuth, auth_from_settings
from raah_sathi.api.limits import MAX_BODY_BYTES, RateLimiter
from raah_sathi.api.services import build_services
from raah_sathi.db.config import ConfigError
from raah_sathi.models import IssueType, ReportStatus
from raah_sathi.routing import find_journeys
from raah_sathi.verification import ReportEvidence

REVIEWER, STRANGER = uuid4(), uuid4()
REPORT = {"issue_type": "route_outdated", "route_id": "W-11", "description": "Ab nahi chalti"}
SECRET = "s3cret-detail"


class StoreStub:
    def __init__(self, evidence=(), broken=False):
        self.found = tuple(evidence)
        self.broken = broken
        self.submitted = []

    def _use(self):
        if self.broken:
            raise OperationalError(SECRET, {}, Exception(SECRET))

    def ping(self):
        self._use()

    def is_reviewer(self, user_id):
        self._use()
        return user_id == REVIEWER

    def evidence(self, route_ids, stop_names):
        self._use()
        return self.found

    def submit(self, report):
        self._use()
        self.submitted.append(report)
        return uuid4()

    def reports(self, **filters):
        self._use()
        return [], 0


class AuthStub:
    def __init__(self):
        self.ended = []

    def login(self, email, password):
        user_id = self.user_id(email)
        return Login(user_id, email, 3600) if user_id and password == SECRET else None

    def logout(self, token):
        self.ended.append(token)

    def user_id(self, token):
        if token == "down":
            raise AuthUnavailableError(SECRET)
        return {"reviewer": REVIEWER, "stranger": STRANGER}.get(token)


@pytest.fixture
def client(real):
    def build(store=None, auth=None):
        app = create_app(build_services(real[0], store=store, auth=auth))
        return TestClient(app, raise_server_exceptions=False)

    return build


def search(client, **body):
    response = client.post("/api/journeys/search", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def login(token):
    return {"Authorization": f"Bearer {token}"}


# Health and dataset


def test_health_reports_the_database(client):
    for store, state in (
        (StoreStub(), "ok"),
        (StoreStub(broken=True), "unavailable"),
        (None, "unavailable"),
    ):
        response = client(store).get("/api/health")
        assert (response.status_code, response.json()) == (200, {"status": "ok", "database": state})


def test_dataset_info(client, real):
    info = client().get("/api/dataset/info").json()
    assert (info["row_count"], info["route_count"], info["stop_count"]) == (1279, 52, 563)
    assert info["dataset_version"] == real[0].report.sha256
    assert info["source_file"] == "karachi_local_buses.csv"  # no server path
    assert info["direction_policy"] == "listed_order"


# Stops


@pytest.mark.parametrize(
    ("text", "status"),
    [("tower", "matched"), ("Keamarri", "suggested"), ("zzzzqqq", "not_found")],
)
def test_stop_search(client, text, status):
    found = client().get("/api/stops/search", params={"q": text}).json()
    assert found["status"] == status
    assert bool(found["candidates"]) == (status != "not_found")


def test_stop_details_trace_to_the_source(client, real):
    for row in real[0].rows[::60]:
        response = client().get("/api/stops/details", params={"name": row.stop_name})
        assert response.status_code == 200
        details = response.json()
        assert details["stop_name"] == row.stop_name
        assert {(r["route_id"], r["source_line"]) for r in details["routes"]} == {
            (r.route_id, r.source_line) for r in real[0].rows if r.stop_name == row.stop_name
        }


def test_half_typed_names_are_completed(client):
    def suggest(text):
        return client().get("/api/stops/suggest", params={"q": text}).json()["stops"]

    assert "Keamari" in suggest("kea")
    assert "Numaish" in suggest("num")
    assert suggest("malir h")[0] == "Malir Halt"
    assert suggest("zzzzqqq") == suggest(" ") == []


def test_all_stops_are_listed(client, real):
    stops = client().get("/api/stops").json()["stops"]
    assert [stop["stop_name"] for stop in stops] == sorted({r.stop_name for r in real[0].rows})
    for stop in stops:
        rows = [r for r in real[0].rows if r.stop_name == stop["stop_name"]]
        assert stop["route_count"] == len({r.route_id for r in rows})
        assert set(stop["categories"]) == {r.category for r in rows}


def test_routes_are_listed(client, real):
    routes = client().get("/api/routes").json()["routes"]
    assert {(r["route_id"], r["category"]) for r in routes} == {
        (r.route_id, r.category) for r in real[0].rows
    }
    assert len(routes) == 52


def test_unknown_stop_is_404(client):
    # A misspelling is not silently resolved here.
    assert client().get("/api/stops/details", params={"name": "tower"}).status_code == 404


# Journeys


def test_sentence_gives_the_route_engines_journeys(client, real):
    result = search(client(StoreStub()), query="Mujhe Malir Halt se Keamari jana hai")
    assert result["status"] == "ok"
    assert result["origin"]["stop_name"] == "Malir Halt"
    assert result["destination"]["match_type"] == "exact"
    expected = find_journeys(real[1], "Malir Halt", "Keamari")
    assert len(result["journeys"]) == len(expected)
    for got, want in zip(result["journeys"], expected, strict=True):
        assert got["journey_type"] == want.journey_type.value
        assert got["transfer_stops"] == list(want.transfer_stops)
        assert [
            [(s["stop_name"], s["source_line"]) for s in leg["stops"]] for leg in got["legs"]
        ] == [[(s.stop_name, s.source_line) for s in leg.stops] for leg in want.legs]
        for part in (got, *got["legs"]):
            assert part["verification"]["label"] == "Dataset-listed"
            assert part["verification"]["reasons"]
            assert part["verification"]["direction_policy"] == "listed_order"


def test_response_has_no_unsupported_fields(client):
    result = search(client(StoreStub()), origin="Malir Halt", destination="Keamari")
    keys = set()

    def collect(value):
        if isinstance(value, dict):
            keys.update(value)
            value = list(value.values())
        if isinstance(value, list):
            for item in value:
                collect(item)

    collect(result)
    banned = ("fare", "price", "time", "duration", "schedule", "confidence", "score", "live")
    assert not [key for key in keys if any(word in key for word in banned)]


def test_misspelling_must_be_confirmed(client):
    api = client(StoreStub())
    result = search(api, origin="Malir Halt", destination="Keamarri")
    assert result["status"] == "needs_input"
    assert result["journeys"] == []
    place = result["destination"]
    assert (place["status"], place["stop_name"]) == ("suggested", None)
    chosen = place["candidates"][0]["stop_name"]
    confirmed = search(api, origin="Malir Halt", destination="Keamarri", destination_stop=chosen)
    assert confirmed["status"] == "ok"
    assert confirmed["destination"]["match_type"] == "selected"


def test_missing_place_is_asked_for(client):
    result = search(client(), query="Tower jana hai")
    assert result["status"] == "needs_input"
    assert result["origin"]["status"] == "missing"
    assert result["destination"]["stop_name"] == "Tower"


def test_every_stop_name_works_in_a_field(client, real):
    api = client()
    for name in sorted({row.stop_name for row in real[0].rows})[::7]:
        place = search(api, origin=name, destination_stop="Tower")["origin"]
        names = {place["stop_name"], *(c["stop_name"] for c in place["candidates"])}
        assert name in names


def test_same_stop_and_no_route_are_distinct(client, real):
    api = client(StoreStub())
    assert search(api, origin="Tower", destination="tower")["status"] == "same_stop"
    names = sorted(real[1].route_ids_by_stop)
    origin, destination = next(
        (a, b) for a in names for b in names if a != b and not find_journeys(real[1], a, b)
    )
    result = search(api, origin_stop=origin, destination_stop=destination)
    assert (result["status"], result["journeys"]) == ("no_route", [])


def test_max_transfers_is_passed_on(client):
    api = client(StoreStub())
    pair = {"origin_stop": "Malir Halt", "destination_stop": "Keamari"}
    assert search(api, **pair, max_transfers=0)["status"] == "no_route"
    assert search(api, **pair, max_transfers=1)["status"] == "ok"


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"origin": "Tower"},
        {"query": "a se b", "origin": "Tower"},
        {"query": "x" * 301},
        {"query": 5},
        {"origin": "Tower", "destination": "Saddar", "max_transfers": 3},
        {"origin": "Tower", "destination": "Saddar", "route_id": "W-11"},
        {"origin_stop": "Invented", "destination_stop": "Tower"},
    ],
)
def test_invalid_searches_are_refused(client, body):
    assert client().post("/api/journeys/search", json=body).status_code == 422


def test_reports_reach_the_labels(client):
    accepted = ReportEvidence(IssueType.ROUTE_OUTDATED, ReportStatus.ACCEPTED, "Muslim")
    result = search(client(StoreStub([accepted])), origin="Malir Halt", destination="Keamari")
    affected = [
        journey["verification"]["label"]
        for journey in result["journeys"]
        if any(leg["route_id"] == "Muslim" for leg in journey["legs"])
    ]
    assert affected and set(affected) == {"Needs verification"}


@pytest.mark.parametrize("store", [None, StoreStub(broken=True)])
def test_search_survives_without_the_database(client, store):
    result = search(client(store), origin="Malir Halt", destination="Keamari")
    assert result["status"] == "ok"
    verification = result["journeys"][0]["verification"]
    assert verification["feedback"] == "unavailable"
    assert "Rider reports could not be checked right now." in verification["reasons"]


# Rider reports


def test_report_is_stored_as_pending(client):
    store = StoreStub()
    body = {**REPORT, "description": "  Ab\u200b nahi\x07 chalti  "}
    response = client(store).post("/api/feedback", json=body)
    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert UUID(response.json()["feedback_id"])
    assert store.submitted[0].description == "Ab nahi chalti"


@pytest.mark.parametrize(
    "change",
    [
        {"description": " \u200b "},
        {"description": "x" * 1001},
        {"issue_type": "fare"},
        {"route_id": "Invented"},
        {"route_id": None},
        {"stop_name": "Invented"},
        {"status": "accepted"},
        {"issue_type": "incorrect_stop_name"},  # needs a stop
        {"issue_type": "stop_missing_from_route", "stop_name": "Tower"},  # already listed
        {"issue_type": "incorrect_stop_order", "stop_name": "Safoora Goth"},  # not on W-11
    ],
)
def test_invalid_reports_are_refused(client, change):
    store = StoreStub()
    assert client(store).post("/api/feedback", json={**REPORT, **change}).status_code == 422
    assert store.submitted == []


def test_reports_are_rate_limited(client):
    api = client(StoreStub())
    codes = [api.post("/api/feedback", json=REPORT).status_code for _ in range(6)]
    assert codes == [201] * 5 + [429]


@pytest.mark.parametrize("header, blocked", [(None, True), ("x-forwarded-for", False)])
def test_the_address_header_counts_only_where_the_host_sets_it(real, header, blocked):
    services = build_services(real[0], store=StoreStub())
    api = TestClient(create_app(services, client_address_header=header))
    for number in range(5):
        sent = api.post("/api/feedback", json=REPORT, headers={"X-Forwarded-For": "203.0.113.1"})
        assert sent.status_code == 201, number
    other = api.post("/api/feedback", json=REPORT, headers={"X-Forwarded-For": "203.0.113.2"})
    assert (other.status_code == 429) == blocked
    same = api.post("/api/feedback", json=REPORT, headers={"X-Forwarded-For": "203.0.113.1"})
    assert same.status_code == 429


def test_rate_limit_is_per_client_and_expires():
    now = [0.0]
    limiter = RateLimiter(2, 60, total=100, clock=lambda: now[0])
    assert [limiter.allow("a") for _ in range(3)] == [True, True, False]
    assert limiter.allow("b")
    now[0] = 60.0
    assert limiter.allow("a")


def test_made_up_addresses_do_not_escape_the_total_limit():
    now = [0.0]
    limiter = RateLimiter(5, 60, total=3, clock=lambda: now[0])
    assert [limiter.allow(str(n)) for n in range(5)] == [True] * 3 + [False] * 2
    now[0] = 60.0
    assert limiter.allow("another")


def test_large_bodies_are_refused(client):
    api = client(StoreStub())
    big = b'{"query": "' + b"x" * MAX_BODY_BYTES + b'"}'
    assert api.post("/api/journeys/search", content=big).status_code == 413
    # Without a Content-Length header.
    assert api.post("/api/journeys/search", content=iter([big])).status_code == 413


# Reviewer access

ADMIN = [
    ("GET", "/api/admin/feedback"),
    ("GET", f"/api/admin/feedback/{uuid4()}"),
    ("PATCH", f"/api/admin/feedback/{uuid4()}"),
]


@pytest.mark.parametrize(("method", "path"), ADMIN)
@pytest.mark.parametrize(
    ("token", "code"), [(None, 401), ("expired", 401), ("stranger", 403), ("down", 503)]
)
def test_reviewer_endpoints_are_protected(client, method, path, token, code):
    headers = login(token) if token else {}
    body = {"status": "accepted", "note": "ok"} if method == "PATCH" else None
    api = client(StoreStub(), AuthStub())
    assert api.request(method, path, headers=headers, json=body).status_code == code


def test_every_admin_path_is_covered_above(client):
    paths = client().app.openapi()["paths"]
    found = {(m.upper(), p) for p, ms in paths.items() if p.startswith("/api/admin") for m in ms}
    assert len(found) == len(ADMIN)


def test_reviewer_can_list_and_login_must_be_set_up(client):
    path, headers = "/api/admin/feedback", login("reviewer")
    allowed = client(StoreStub(), AuthStub()).get(path, headers=headers)
    assert (allowed.status_code, allowed.headers["cache-control"]) == (200, "no-store")
    assert client(StoreStub()).get(path, headers=headers).status_code == 503
    assert client(None, AuthStub()).get(path, headers=headers).status_code == 503


def test_login_cookie_opens_reviewer_endpoints_until_logout(client):
    auth = AuthStub()
    api = client(StoreStub(), auth)
    api.base_url = "https://testserver"
    path = "/api/admin/feedback"
    response = api.post("/api/reviewer/login", json={"email": "reviewer", "password": SECRET})
    assert (response.status_code, response.text) == (204, "")
    cookie = response.headers["set-cookie"].lower()
    for rule in ("httponly", "secure", "samesite=strict", "path=/api", "max-age=3600"):
        assert rule in cookie
    assert api.get(path).status_code == 200
    assert api.post("/api/reviewer/logout").status_code == 204
    assert auth.ended == ["reviewer"]
    assert api.get(path).status_code == 401


@pytest.mark.parametrize(
    ("email", "password", "code"),
    [
        ("reviewer", "wrong", 401),
        ("nobody", SECRET, 401),
        ("stranger", SECRET, 403),
        ("down", SECRET, 503),
        ("reviewer", "", 422),
    ],
)
def test_failed_logins_set_no_cookie(client, email, password, code):
    api = client(StoreStub(), AuthStub())
    response = api.post("/api/reviewer/login", json={"email": email, "password": password})
    assert response.status_code == code
    assert "set-cookie" not in response.headers


def test_login_attempts_are_limited_and_need_setup(client):
    body = {"email": "reviewer", "password": "wrong"}
    api = client(StoreStub(), AuthStub())
    codes = [api.post("/api/reviewer/login", json=body).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
    assert client(StoreStub()).post("/api/reviewer/login", json=body).status_code == 503


def test_rejected_input_is_not_repeated(client):
    body = {"email": "reviewer", "password": SECRET * 50}
    response = client(StoreStub(), AuthStub()).post("/api/reviewer/login", json=body)
    assert response.status_code == 422
    assert SECRET not in response.text


# Safe errors


def test_database_failure_is_a_safe_error(client, caplog):
    caplog.set_level(logging.DEBUG)
    response = client(StoreStub(broken=True)).post("/api/feedback", json=REPORT)
    assert response.status_code == 503
    assert SECRET not in response.text
    assert SECRET not in caplog.text


def test_unexpected_failure_is_a_safe_error(client):
    store = StoreStub()
    store.submit = lambda report: 1 / 0
    response = client(store).post("/api/feedback", json=REPORT)
    assert (response.status_code, response.json()) == (500, {"detail": "Something went wrong"})


# Supabase Auth


def supabase(answer):
    return SupabaseAuth("https://x.supabase.co", "key", httpx.MockTransport(answer))


def test_token_is_checked_with_supabase():
    seen = []

    def answer(request):
        seen.append(request)
        return httpx.Response(200, json={"id": str(REVIEWER)})

    assert supabase(answer).user_id("token") == REVIEWER
    assert str(seen[0].url) == "https://x.supabase.co/auth/v1/user"
    assert seen[0].headers["authorization"] == "Bearer token"
    assert seen[0].headers["apikey"] == "key"


def test_password_login_with_supabase():
    seen = []

    def answer(request):
        seen.append(request)
        body = {"access_token": SECRET, "expires_in": 3600, "user": {"id": str(REVIEWER)}}
        return httpx.Response(200, json=body)

    login = supabase(answer).login("a@example.test", "password")
    assert (login.user_id, login.token, login.expires_in) == (REVIEWER, SECRET, 3600)
    assert SECRET not in repr(login)
    assert seen[0].url.path == "/auth/v1/token"
    assert "password" not in str(seen[0].url.params).replace("grant_type=password", "")
    assert supabase(lambda request: httpx.Response(400)).login("a", "b") is None
    for strange in (httpx.Response(500), httpx.Response(429), httpx.Response(200, json={})):
        with pytest.raises(AuthUnavailableError):
            supabase(lambda request, r=strange: r).login("a", "b")
    supabase(lambda request: httpx.Response(500)).logout("token")


@pytest.mark.parametrize("code", [401, 403])
def test_rejected_token_is_not_a_user(code):
    assert supabase(lambda request: httpx.Response(code)).user_id("token") is None
    assert supabase(lambda request: 1 / 0).user_id("tokén") is None


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={}),
        httpx.Response(200, json=[]),
        httpx.Response(200, json={"id": "not a uuid"}),
        httpx.Response(302, headers={"location": "https://elsewhere.example"}),
    ],
)
def test_strange_answers_do_not_log_anyone_in(response):
    with pytest.raises(AuthUnavailableError):
        supabase(lambda request: response).user_id("token")


def test_no_connection_does_not_log_anyone_in():
    def answer(request):
        raise httpx.ConnectTimeout("slow")

    with pytest.raises(AuthUnavailableError):
        supabase(answer).user_id("token")


def test_auth_settings(monkeypatch):
    settings = {}
    monkeypatch.setattr("raah_sathi.api.auth.read_setting", settings.get)
    assert auth_from_settings() is None
    settings.update(
        SUPABASE_URL="https://x.supabase.co/", SUPABASE_PUBLISHABLE_KEY="sb_publishable_1"
    )
    assert auth_from_settings() is not None
    settings["SUPABASE_PUBLISHABLE_KEY"] = f"sb_secret_{SECRET}"
    with pytest.raises(ConfigError, match="secret key") as caught:
        auth_from_settings()
    assert SECRET not in str(caught.value)
    settings.update(SUPABASE_URL="http://x.supabase.co", SUPABASE_PUBLISHABLE_KEY="k")
    with pytest.raises(ConfigError, match="https"):
        auth_from_settings()


def test_the_contract_is_documented(client):
    contract = client().get("/openapi.json").json()
    assert set(contract["paths"]) == {
        "/api/health",
        "/api/dataset/info",
        "/api/stops",
        "/api/stops/search",
        "/api/stops/suggest",
        "/api/stops/details",
        "/api/routes",
        "/api/reviewer/login",
        "/api/reviewer/logout",
        "/api/journeys/search",
        "/api/feedback",
        "/api/admin/feedback",
        "/api/admin/feedback/{feedback_id}",
    }
    # Reviewer data is only described for reviewer endpoints.
    public = {p: v for p, v in contract["paths"].items() if "/admin/" not in p}
    assert "ReportDetailsOut" not in json.dumps(public)
