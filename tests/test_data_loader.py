import hashlib
from pathlib import Path

import pytest

from raah_sathi.data import RAW_CSV_PATH, DataError, load_karachi_routes, load_routes

FIXTURE = Path(__file__).parent / "fixtures" / "fake_routes.csv"
RAW_SHA256 = "ce4344cc1cdb952f380d4c7fe375c0f0daef3e3e57f30277d15b11f5bc2e0452"


def write_csv(tmp_path, text, encoding="utf-8-sig"):
    path = tmp_path / "routes.csv"
    path.write_text(text, encoding=encoding)
    return path


def test_real_file_matches_audit():
    routes = load_karachi_routes()
    stops = [stop for route in routes for stop in route.stops]
    assert len(routes) == 52
    assert len(stops) == 1279
    assert len({stop.stop_name for stop in stops}) == 563
    for route in routes:
        assert [s.sequence for s in route.stops] == list(range(1, len(route.stops) + 1))


def test_raw_csv_is_unchanged():
    load_karachi_routes()
    assert hashlib.sha256(RAW_CSV_PATH.read_bytes()).hexdigest() == RAW_SHA256


def test_file_order_names_and_missing_coordinates_are_kept(tmp_path):
    routes = load_routes(write_csv(tmp_path, FIXTURE.read_text(encoding="utf-8")))
    assert [r.route_id for r in routes] == ["FAKE-1", "FAKE-2"]
    assert [s.stop_name for s in routes[0].stops] == ["Testpur 5", "Testpur 5½", "Dummyabad"]
    assert routes[0].stops[0].latitude == 1.0
    assert routes[0].stops[2].latitude is None


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("stop_name,", "name,", "columns"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,4", "sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,1", "sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,two", "stop_sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Coach,2", "more than one category"),
        ("FAKE-2,Coach", "FAKE-2,Rocket", "category"),
        ("Nowhere Chowk", "", "stop_name"),
        ("Nowhere Chowk", " Nowhere Chowk", "stop_name"),
        ("1.2,2.2,estimated", "1.2,2.2,verified", "coord_status"),
        ("1.2,2.2,estimated", "abc,2.2,estimated", "latitude"),
        ("1.2,2.2,estimated", "nan,2.2,estimated", "latitude"),
        ("1.2,2.2,estimated", ",2.2,estimated", "latitude"),
        ("1.2,2.2,estimated", "1.2,2.2,missing", "missing"),
        ("1.2,2.2,estimated", "1.2", "coord_status is blank"),
        ("1.2,2.2,estimated", "1.2,2.2,estimated,extra", "read"),
    ],
)
def test_bad_input_stops_with_clear_error(tmp_path, old, new, message):
    text = FIXTURE.read_text(encoding="utf-8")
    assert old in text
    with pytest.raises(DataError, match=message):
        load_routes(write_csv(tmp_path, text.replace(old, new, 1)))


def test_extra_field_on_every_row_is_rejected(tmp_path):
    header, *rows = FIXTURE.read_text(encoding="utf-8").splitlines()
    text = "\n".join([header, *(row + ",extra" for row in rows)])
    with pytest.raises(DataError, match="more fields"):
        load_routes(write_csv(tmp_path, text))


def test_empty_missing_and_wrongly_encoded_files_are_rejected(tmp_path):
    header = FIXTURE.read_text(encoding="utf-8").splitlines()[0]
    with pytest.raises(DataError, match="no rows"):
        load_routes(write_csv(tmp_path, header))
    with pytest.raises(DataError, match="read"):
        load_routes(write_csv(tmp_path, ""))
    with pytest.raises(DataError, match="read"):
        load_routes(tmp_path / "absent.csv")
    with pytest.raises(DataError, match="read"):
        load_routes(write_csv(tmp_path, FIXTURE.read_text(encoding="utf-8"), "cp1252"))


def test_truncated_real_file_is_rejected(tmp_path):
    lines = RAW_CSV_PATH.read_text(encoding="utf-8-sig").splitlines()
    path = write_csv(tmp_path, "\n".join(lines[:-1]))
    with pytest.raises(DataError, match="1279"):
        load_karachi_routes(path)
