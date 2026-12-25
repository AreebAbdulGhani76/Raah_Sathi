import csv
import hashlib
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from raah_sathi.data import RAW_CSV_PATH, DataError, load_csv, load_karachi_dataset

FIXTURE = Path(__file__).parent / "fixtures" / "fake_routes.csv"
RAW_SHA256 = "ce4344cc1cdb952f380d4c7fe375c0f0daef3e3e57f30277d15b11f5bc2e0452"


def write_csv(tmp_path, text, encoding="utf-8-sig"):
    path = tmp_path / "routes.csv"
    path.write_text(text, encoding=encoding)
    return path


def fixture_text():
    return FIXTURE.read_text(encoding="utf-8")


def load_changed(tmp_path, old, new):
    text = fixture_text()
    assert old in text
    return load_csv(write_csv(tmp_path, text.replace(old, new, 1)))


# The supplied file


def test_real_file_matches_baseline():
    dataset = load_karachi_dataset()
    report = dataset.report
    assert (report.row_count, report.route_count, report.stop_count) == (1279, 52, 563)
    assert report.category_counts == {"Mini Bus": 725, "Coach": 384, "Other Bus": 170}
    assert report.coord_status_counts == {
        "geocoded_unverified": 989,
        "estimated": 289,
        "missing": 1,
    }
    assert report.errors == [] and report.warnings == []

    sequences = {}
    for row in dataset.rows:
        sequences.setdefault(row.route_id, []).append(row.stop_sequence)
    assert all(s == list(range(1, len(s) + 1)) for s in sequences.values())


def test_real_missing_coordinate_row_is_kept():
    missing = [r for r in load_karachi_dataset().rows if r.coord_status == "missing"]
    assert [(r.route_id, r.stop_sequence, r.stop_name) for r in missing] == [
        ("7 Star", 1, "Orangi Zahoor Chowk 11½")
    ]
    assert missing[0].latitude is None and missing[0].longitude is None


def test_every_real_row_traces_to_its_source_line():
    lines = RAW_CSV_PATH.read_text(encoding="utf-8-sig").splitlines()
    rows = load_karachi_dataset().rows
    assert [r.source_line for r in rows] == list(range(2, 1281))
    for row in rows:
        source = next(csv.reader([lines[row.source_line - 1]]))
        assert source[:4] == [row.route_id, row.category, str(row.stop_sequence), row.stop_name]
        assert [float(v) if v else None for v in source[4:6]] == [row.latitude, row.longitude]
        assert source[6] == row.coord_status


def test_raw_csv_is_unchanged():
    report = load_karachi_dataset().report
    assert hashlib.sha256(RAW_CSV_PATH.read_bytes()).hexdigest() == RAW_SHA256
    assert report.sha256 == RAW_SHA256


def test_only_the_canonical_file_name_is_accepted(tmp_path):
    path = tmp_path / "red_bus.csv"
    path.write_bytes(RAW_CSV_PATH.read_bytes())
    with pytest.raises(DataError, match="karachi_local_buses.csv"):
        load_karachi_dataset(path)


def test_truncated_real_file_is_rejected(tmp_path):
    lines = RAW_CSV_PATH.read_text(encoding="utf-8-sig").splitlines()
    path = tmp_path / RAW_CSV_PATH.name
    path.write_text("\n".join(lines[:-1]), encoding="utf-8-sig")
    with pytest.raises(DataError, match="1279"):
        load_karachi_dataset(path)


def test_changed_file_with_same_counts_is_flagged(tmp_path):
    path = tmp_path / RAW_CSV_PATH.name
    path.write_bytes(RAW_CSV_PATH.read_bytes().replace(b"\r\n", b"\n"))
    warnings = load_karachi_dataset(path).report.warnings
    assert len(warnings) == 1
    assert "checksum" in warnings[0].message


# Valid input


def test_values_order_and_missing_coordinates_are_kept(tmp_path):
    now = datetime(2026, 1, 2, tzinfo=UTC)
    dataset = load_csv(write_csv(tmp_path, fixture_text()), now=now)
    assert [r.stop_name for r in dataset.rows[:3]] == ["Testpur 5", "Testpur 5½", "Dummyabad"]
    assert dataset.rows[0].latitude == 1.0
    assert dataset.rows[2].latitude is None
    assert dataset.report.validated_at == now


def test_numeric_route_id_stays_text(tmp_path):
    text = fixture_text().replace("FAKE-2", "007")
    assert load_csv(write_csv(tmp_path, text)).rows[-1].route_id == "007"


def test_quoted_comma_is_part_of_the_name(tmp_path):
    dataset = load_changed(tmp_path, "Nowhere Chowk", '"Nowhere, Chowk"')
    assert dataset.rows[-1].stop_name == "Nowhere, Chowk"


def test_rows_out_of_file_order_are_accepted(tmp_path):
    header, first, second, *rest = fixture_text().splitlines()
    text = "\n".join([header, second, first, *rest])
    rows = load_csv(write_csv(tmp_path, text)).rows
    assert [(r.source_line, r.stop_sequence) for r in rows[:2]] == [(2, 2), (3, 1)]


def test_repeated_stop_on_a_route_is_a_warning(tmp_path):
    dataset = load_changed(tmp_path, "Nowhere Chowk", "Dummyabad")
    assert len(dataset.rows) == 5
    assert [w.line for w in dataset.report.warnings] == [6]
    assert "line 5" in dataset.report.warnings[0].message


# Invalid input


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("stop_name,", "name,", "columns"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,4", "sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,1", "duplicate stop_sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,two", "stop_sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,2.0", "stop_sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,0", "stop_sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Mini Bus,", "stop_sequence"),
        ("FAKE-1,Mini Bus,2", "FAKE-1,Coach,2", "more than one category"),
        ("FAKE-1,Mini Bus,2", ",Mini Bus,2", "route_id"),
        ("FAKE-2,Coach", "FAKE-2,Rocket", "category"),
        ("Nowhere Chowk", "", "stop_name"),
        ("Nowhere Chowk", " Nowhere Chowk", "stop_name"),
        ("1.2,2.2,estimated", "1.2,2.2,verified", "coord_status"),
        ("1.2,2.2,estimated", "1.2,2.2,", "coord_status"),
        ("1.2,2.2,estimated", "abc,2.2,estimated", "latitude"),
        ("1.2,2.2,estimated", "nan,2.2,estimated", "latitude"),
        ("1.2,2.2,estimated", ",2.2,estimated", "latitude"),
        ("1.2,2.2,estimated", "90.1,2.2,estimated", "latitude.*outside"),
        ("1.2,2.2,estimated", "1.2,-180.1,estimated", "longitude.*outside"),
        ("1.2,2.2,estimated", "1.2,2.2,missing", "missing"),
        ("1.2,2.2,estimated", "1.2", "5 fields"),
        ("1.2,2.2,estimated", "1.2,2.2,estimated,extra", "8 fields"),
        ("Nowhere Chowk", '"Nowhere Chowk', "Cannot read"),
    ],
)
def test_bad_input_stops_with_clear_error(tmp_path, old, new, message):
    with pytest.raises(DataError, match=message):
        load_changed(tmp_path, old, new)


def test_every_problem_is_reported_with_its_line(tmp_path):
    text = (
        fixture_text()
        .replace("1.0,2.0", "95,200")
        .replace("Dummyabad", "", 1)
        .replace("FAKE-2,Coach,2", "FAKE-2,Coach,x")
    )
    with pytest.raises(DataError) as caught:
        load_csv(write_csv(tmp_path, text))
    report = caught.value.report
    assert [e.line for e in report.errors] == [2, 2, 4, 6]
    assert report.row_count == 5
    assert all(f"line {n}:" in report.to_text() for n in (2, 4, 6))


def test_extra_field_on_every_row_is_rejected(tmp_path):
    header, *rows = fixture_text().splitlines()
    text = "\n".join([header, *(row + ",extra" for row in rows)])
    with pytest.raises(DataError) as caught:
        load_csv(write_csv(tmp_path, text))
    assert len(caught.value.report.errors) == 5


def test_blank_line_is_reported(tmp_path):
    header, *rows = fixture_text().splitlines()
    with pytest.raises(DataError, match="line 2: .*blank"):
        load_csv(write_csv(tmp_path, "\n".join([header, "", *rows])))


def test_empty_missing_and_wrongly_encoded_files_are_rejected(tmp_path):
    header = fixture_text().splitlines()[0]
    with pytest.raises(DataError, match="no rows"):
        load_csv(write_csv(tmp_path, header))
    with pytest.raises(DataError, match="columns"):
        load_csv(write_csv(tmp_path, ""))
    with pytest.raises(DataError, match="Cannot read"):
        load_csv(tmp_path / "absent.csv")
    with pytest.raises(DataError, match="Cannot read"):
        load_csv(write_csv(tmp_path, fixture_text(), "cp1252"))


# Command


def test_command_prints_report():
    result = subprocess.run(
        [sys.executable, "-m", "raah_sathi.data"],
        cwd=Path(__file__).parents[1],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    for expected in ("PASSED", "1279", RAW_SHA256, "Missing coordinates", "7 Star"):
        assert expected in result.stdout
