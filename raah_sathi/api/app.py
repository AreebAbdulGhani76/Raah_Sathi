"""The HTTP API. Run it with: uvicorn --factory raah_sathi.api:create_app"""

import logging
from dataclasses import asdict
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError

from raah_sathi.api.auth import AuthUnavailableError
from raah_sathi.api.journeys import candidates_out, search_journeys
from raah_sathi.api.limits import BodyLimit
from raah_sathi.api.schemas import (
    DatasetOut,
    DecisionOut,
    DecisionRequest,
    FeedbackReceipt,
    FeedbackRequest,
    HealthOut,
    JourneyRequest,
    JourneySearchOut,
    LoginRequest,
    Name,
    ReportDetailsOut,
    ReportOut,
    ReportPageOut,
    RouteOut,
    RoutesOut,
    SearchText,
    SourceRowOut,
    StopDetailsOut,
    StopSearchOut,
    StopsOut,
    StopSummaryOut,
    SuggestionsOut,
)
from raah_sathi.api.services import Services, services_from_settings
from raah_sathi.db.datasets import StoredDataError
from raah_sathi.feedback import (
    FeedbackStore,
    InvalidReportError,
    NewReport,
    ReportClosedError,
    ReportNotFoundError,
    ReportView,
    check_report,
    original_value,
)
from raah_sathi.models import IssueType, ReportStatus, SourceRow
from raah_sathi.routing import UnknownStopError

logger = logging.getLogger(__name__)

LOGIN_COOKIE = "reviewer_login"
# Strict: other websites can never make the browser send it.
COOKIE = {"path": "/api", "secure": True, "httponly": True, "samesite": "strict"}
UNAVAILABLE = "This is not available right now. Please try again later"


def get_services(request: Request) -> Services:
    return request.app.state.services


CurrentServices = Annotated[Services, Depends(get_services)]


def get_store(services: CurrentServices) -> FeedbackStore:
    if services.store is None:
        raise HTTPException(503, UNAVAILABLE)
    return services.store


CurrentStore = Annotated[FeedbackStore, Depends(get_store)]


LoginCookie = Annotated[str | None, Cookie(alias=LOGIN_COOKIE, include_in_schema=False)]


def get_reviewer(
    response: Response,
    services: CurrentServices,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
    cookie: LoginCookie = None,
) -> UUID:
    response.headers["Cache-Control"] = "no-store"  # reports must not stay in any cache
    token = credentials.credentials if credentials else cookie
    if not token:
        raise HTTPException(401, "Please log in", {"WWW-Authenticate": "Bearer"})
    if services.auth is None:
        raise HTTPException(503, UNAVAILABLE)
    user_id = services.auth.user_id(token)
    if user_id is None:
        raise HTTPException(401, "Please log in again", {"WWW-Authenticate": "Bearer"})
    if not get_store(services).is_reviewer(user_id):
        raise HTTPException(403, "This account may not review reports")
    return user_id


Reviewer = Annotated[UUID, Depends(get_reviewer)]

public = APIRouter(prefix="/api")
# Every route on this router needs a reviewer, including ones added later.
admin = APIRouter(prefix="/api/admin", dependencies=[Depends(get_reviewer)])


@public.get("/health")
def health(services: CurrentServices) -> HealthOut:
    database = "unavailable"
    if services.store is not None:
        try:
            services.store.ping()
            database = "ok"
        except SQLAlchemyError:
            pass
    return HealthOut(status="ok", database=database)


@public.get("/dataset/info")
def dataset_info(services: CurrentServices) -> DatasetOut:
    report = services.dataset.report
    return DatasetOut(
        source_file=Path(report.source).name,
        dataset_version=report.sha256,
        validated_at=report.validated_at,
        row_count=report.row_count,
        route_count=report.route_count,
        stop_count=report.stop_count,
        category_counts=report.category_counts,
        coord_status_counts=report.coord_status_counts,
        warnings=[str(warning) for warning in report.warnings],
        direction_policy=services.network.direction_policy,
    )


@public.get("/stops")
def list_stops(services: CurrentServices) -> StopsOut:
    """Every stop name in the dataset, in alphabetical order."""
    stops = [services.catalogue.get(name) for name in sorted(services.catalogue.stops)]
    return StopsOut(
        stops=[
            StopSummaryOut(
                stop_name=stop.name,
                categories=sorted({row.category for row in stop.occurrences}),
                route_count=len({row.route_id for row in stop.occurrences}),
            )
            for stop in stops
        ]
    )


@public.get("/stops/search")
def search_stops(q: Annotated[SearchText, Query()], services: CurrentServices) -> StopSearchOut:
    result = services.matcher.match(q)
    return StopSearchOut(
        status=result.status,
        candidates=candidates_out(result),
        alternatives=list(result.alternatives),
    )


@public.get("/stops/suggest")
def suggest_stops(q: Annotated[SearchText, Query()], services: CurrentServices) -> SuggestionsOut:
    """Stop names for a half-typed text."""
    return SuggestionsOut(stops=list(services.matcher.complete(q)))


@public.get("/routes")
def routes(services: CurrentServices) -> RoutesOut:
    found = sorted(services.network.routes.values(), key=lambda route: route.route_id)
    return RoutesOut(routes=[RouteOut(route_id=r.route_id, category=r.category) for r in found])


# The name is a query parameter because names such as "19/D" contain a slash.
@public.get("/stops/details")
def stop_details(name: Annotated[Name, Query()], services: CurrentServices) -> StopDetailsOut:
    stop = services.catalogue.get(name)
    if stop is None:
        raise HTTPException(404, "This stop is not in the dataset")
    return StopDetailsOut(
        stop_name=stop.name,
        routes=[_source_row(row) for row in stop.occurrences],
        dataset_version=services.dataset.report.sha256,
    )


@public.post("/journeys/search")
def journeys(body: JourneyRequest, services: CurrentServices) -> JourneySearchOut:
    return search_journeys(body, services)


@public.post("/feedback", status_code=201)
def submit_feedback(
    body: FeedbackRequest, request: Request, services: CurrentServices, store: CurrentStore
) -> FeedbackReceipt:
    report = NewReport(
        body.issue_type,
        body.description,
        body.route_id,
        body.stop_name,
        body.suggested_correction,
    )
    check_report(report, services.network)
    if not services.feedback_limit.allow(_client(request)):
        raise HTTPException(429, "Too many reports. Please try again later")
    return FeedbackReceipt(feedback_id=store.submit(report), status=ReportStatus.PENDING)


@public.post("/reviewer/login", status_code=204)
def reviewer_login(
    body: LoginRequest,
    request: Request,
    response: Response,
    services: CurrentServices,
    store: CurrentStore,
) -> None:
    """Log a reviewer in. The token goes in a cookie that page scripts cannot read."""
    if services.auth is None:
        raise HTTPException(503, UNAVAILABLE)
    if not services.login_limit.allow(_client(request)):
        raise HTTPException(429, "Too many attempts. Please try again later")
    login = services.auth.login(body.email.strip(), body.password.get_secret_value())
    if login is None:
        raise HTTPException(401, "The email or password is not correct")
    if not store.is_reviewer(login.user_id):
        services.auth.logout(login.token)
        raise HTTPException(403, "This account may not review reports")
    response.set_cookie(LOGIN_COOKIE, login.token, max_age=login.expires_in, **COOKIE)


@public.post("/reviewer/logout", status_code=204)
def reviewer_logout(
    response: Response, services: CurrentServices, cookie: LoginCookie = None
) -> None:
    if cookie and services.auth is not None:
        services.auth.logout(cookie)
    response.delete_cookie(LOGIN_COOKIE, **COOKIE)


@admin.get("/feedback")
def list_feedback(
    store: CurrentStore,
    status: ReportStatus | None = None,
    issue_type: IssueType | None = None,
    route_id: Name | None = None,
    stop_name: Name | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> ReportPageOut:
    found, total = store.reports(
        status=status,
        issue_type=issue_type,
        route_id=route_id,
        stop_name=stop_name,
        limit=limit,
        offset=offset,
    )
    return ReportPageOut(total=total, reports=[ReportOut(**_report(view)) for view in found])


@admin.get("/feedback/{feedback_id}")
def feedback_details(
    feedback_id: UUID, services: CurrentServices, store: CurrentStore
) -> ReportDetailsOut:
    return _details(store.report(feedback_id), services)


@admin.patch("/feedback/{feedback_id}")
def decide_feedback(
    feedback_id: UUID,
    body: DecisionRequest,
    reviewer: Reviewer,
    services: CurrentServices,
    store: CurrentStore,
) -> ReportDetailsOut:
    original = None
    if body.status is ReportStatus.ACCEPTED:
        view = store.report(feedback_id)
        original = original_value(services.network, view.issue_type, view.route_id, view.stop_name)
    decided = store.decide(
        feedback_id, body.status, body.note, reviewer, original, body.corrected_value
    )
    return _details(decided, services)


def _client(request: Request) -> str:
    """The address that report and login limits are counted by."""
    header = request.app.state.client_address_header
    if header and (address := request.headers.get(header)):
        return address
    return request.client.host if request.client else "unknown"


def _source_row(row: SourceRow) -> SourceRowOut:
    return SourceRowOut(**asdict(row))


def _report(view: ReportView) -> dict:
    fields = {name: getattr(view, name) for name in ReportOut.model_fields if name != "feedback_id"}
    return {"feedback_id": view.id, **fields}


def _details(view: ReportView, services: Services) -> ReportDetailsOut:
    route = services.network.routes.get(view.route_id)
    stop = services.catalogue.get(view.stop_name)
    rows = route.stops if route else stop.occurrences if stop else ()
    return ReportDetailsOut(
        **_report(view),
        decisions=[DecisionOut(**asdict(decision)) for decision in view.decisions],
        source_rows=[_source_row(row) for row in rows],
    )


def _error(status: int, detail: str) -> JSONResponse:
    return JSONResponse({"detail": detail}, status)


def create_app(
    services: Services | None = None, client_address_header: str | None = None
) -> FastAPI:
    """Name a client address header only if the host always sets it, or anyone can fake it."""
    app = FastAPI(title="Raah_Sathi API")
    app.state.client_address_header = client_address_header
    app.state.services = services or services_from_settings()
    app.add_middleware(BodyLimit)
    app.include_router(public)
    app.include_router(admin)

    @app.exception_handler(RequestValidationError)
    def invalid_request(request, error):
        # Without the rejected input, which could be a password.
        problems = [{k: e[k] for k in ("type", "loc", "msg")} for e in error.errors()]
        return JSONResponse({"detail": problems}, 422)

    @app.exception_handler(UnknownStopError)
    def unknown_stop(request, error):
        return _error(422, "A chosen stop is not in the dataset")

    @app.exception_handler(InvalidReportError)
    def invalid_report(request, error):
        return _error(422, str(error))

    @app.exception_handler(ReportNotFoundError)
    def report_not_found(request, error):
        return _error(404, "There is no such report")

    @app.exception_handler(ReportClosedError)
    def report_closed(request, error):
        return _error(409, "This report already has a final decision")

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(StoredDataError)
    @app.exception_handler(AuthUnavailableError)
    def dependency_failed(request, error):
        # Only the type: the message could contain a rider's text.
        logger.error("%s %s failed: %s", request.method, request.url.path, type(error).__name__)
        return _error(503, UNAVAILABLE)

    @app.exception_handler(Exception)
    def unexpected(request, error):
        return _error(500, "Something went wrong")

    return app
