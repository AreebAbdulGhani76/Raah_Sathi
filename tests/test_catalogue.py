from pathlib import Path

import pytest

from raah_sathi.data import load_csv, load_karachi_dataset
from raah_sathi.stops import build_catalogue

FIXTURE = Path(__file__).parent / "fixtures" / "fake_routes.csv"


@pytest.fixture(scope="module")
def real():
    dataset = load_karachi_dataset()
    return dataset, build_catalogue(dataset.rows)


def test_routes_and_source_rows_of_a_stop():
    stop = build_catalogue(load_csv(FIXTURE).rows).get("Dummyabad")
    assert stop.route_ids == ("FAKE-1", "FAKE-2")
    assert [row.source_line for row in stop.occurrences] == [4, 5]


def test_lookup_is_exact():
    catalogue = build_catalogue(load_csv(FIXTURE).rows)
    assert catalogue.get("dummyabad") is None
    assert catalogue.get("Dummy") is None


def test_real_catalogue_contains_exactly_the_source_rows(real):
    dataset, catalogue = real
    assert len(catalogue.stops) == 563
    rows = [row for stop in catalogue.stops.values() for row in stop.occurrences]
    assert sorted(rows, key=lambda row: row.source_line) == list(dataset.rows)
    for name, stop in catalogue.stops.items():
        assert stop.name == name
        assert {row.stop_name for row in stop.occurrences} == {name}


def test_similar_real_names_stay_separate(real):
    _, catalogue = real
    for first, second in (("Saddar", "Sadar"), ("19-D", "19/D"), ("Korangi 5", "Korangi 5½")):
        assert catalogue.get(first) and catalogue.get(second)
        assert catalogue.get(first) != catalogue.get(second)


def test_stops_with_equal_coordinates_stay_separate(real):
    dataset, _ = real
    names = {}
    for row in dataset.rows:
        if row.latitude is not None:
            names.setdefault((row.latitude, row.longitude), set()).add(row.stop_name)
    assert sum(len(found) > 1 for found in names.values()) == 30
