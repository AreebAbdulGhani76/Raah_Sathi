"""What a rider report must refer to, and what the dataset says about it."""

from dataclasses import dataclass

from raah_sathi.models import IssueType, SourceRow
from raah_sathi.routing import RouteNetwork


class InvalidReportError(ValueError):
    """The report does not fit the dataset. The message is safe to show."""


@dataclass(frozen=True)
class NewReport:
    issue_type: IssueType
    description: str
    route_id: str | None = None
    stop_name: str | None = None
    suggested_correction: str | None = None


NEEDS_STOP = {IssueType.STOP_NAME, IssueType.STOP_LOCATION}
NEEDS_ROUTE = {IssueType.STOP_MISSING, IssueType.STOP_ORDER, IssueType.ROUTE_OUTDATED}


def check_report(report: NewReport, network: RouteNetwork) -> None:
    route_id, stop_name = report.route_id, report.stop_name
    if route_id is None and stop_name is None:
        raise InvalidReportError("Name the route or the stop this report is about")
    if route_id is not None and route_id not in network.routes:
        raise InvalidReportError("This route is not in the dataset")
    if stop_name is not None and stop_name not in network.route_ids_by_stop:
        raise InvalidReportError("This stop is not in the dataset")
    if report.issue_type in NEEDS_STOP and stop_name is None:
        raise InvalidReportError("Name the stop this report is about")
    if report.issue_type in NEEDS_ROUTE and route_id is None:
        raise InvalidReportError("Name the route this report is about")
    if route_id is not None and stop_name is not None:
        listed = _listed(network, route_id, stop_name) is not None
        if report.issue_type is IssueType.STOP_MISSING and listed:
            raise InvalidReportError("The dataset already lists this stop on this route")
        if report.issue_type is not IssueType.STOP_MISSING and not listed:
            raise InvalidReportError("The dataset does not list this stop on this route")


def original_value(
    network: RouteNetwork, issue_type: IssueType, route_id: str | None, stop_name: str | None
) -> str | None:
    """The source value a report disputes, kept beside any correction."""
    if stop_name is None:
        return None
    if issue_type is IssueType.STOP_NAME:
        return stop_name
    route_ids = [route_id] if route_id else network.route_ids_by_stop.get(stop_name, ())
    row = _listed(network, route_ids[0], stop_name) if route_ids else None
    if row and issue_type is IssueType.STOP_LOCATION:
        if row.latitude is None:
            return "no coordinates"
        return f"{row.latitude}, {row.longitude} ({row.coord_status})"
    if row and issue_type is IssueType.STOP_ORDER:
        return f"stop {row.stop_sequence}"
    return None


def _listed(network: RouteNetwork, route_id: str, stop_name: str) -> SourceRow | None:
    route = network.routes.get(route_id)
    return next((s for s in route.stops if s.stop_name == stop_name), None) if route else None
