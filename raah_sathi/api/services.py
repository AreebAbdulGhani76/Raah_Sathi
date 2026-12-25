"""Everything the endpoints need, built once when the application starts."""

from dataclasses import dataclass, field

from sqlalchemy.orm import sessionmaker

from raah_sathi.api.auth import SupabaseAuth, auth_from_settings
from raah_sathi.api.limits import RateLimiter
from raah_sathi.data import Dataset, load_karachi_dataset
from raah_sathi.db.config import database_url, make_engine, read_setting
from raah_sathi.feedback import FeedbackStore
from raah_sathi.matching import Alias, StopMatcher, load_aliases
from raah_sathi.routing import RouteNetwork, build_network
from raah_sathi.stops import StopCatalogue, build_catalogue


@dataclass(frozen=True)
class Services:
    dataset: Dataset
    catalogue: StopCatalogue
    network: RouteNetwork
    matcher: StopMatcher
    store: FeedbackStore | None  # None without a database
    auth: SupabaseAuth | None  # None when reviewer login is not set up
    feedback_limit: RateLimiter = field(default_factory=lambda: RateLimiter(5, 600, total=100))
    login_limit: RateLimiter = field(default_factory=lambda: RateLimiter(10, 600, total=100))


def build_services(
    dataset: Dataset,
    aliases: tuple[Alias, ...] = (),
    store: FeedbackStore | None = None,
    auth: SupabaseAuth | None = None,
) -> Services:
    catalogue = build_catalogue(dataset.rows)
    return Services(
        dataset,
        catalogue,
        build_network(dataset.rows),
        StopMatcher(catalogue.stops, aliases),
        store,
        auth,
    )


def services_from_settings() -> Services:
    """Search runs from the validated CSV, so it keeps working if the database is down."""
    dataset = load_karachi_dataset()
    aliases = load_aliases(build_catalogue(dataset.rows).stops)
    store = None
    if read_setting("DATABASE_URL"):
        engine = make_engine(database_url(), connect_timeout=3)
        store = FeedbackStore(sessionmaker(engine), dataset.report.sha256)
    return build_services(dataset, aliases, store, auth_from_settings())
