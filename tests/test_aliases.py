from datetime import date

import pytest

from raah_sathi.data import load_karachi_dataset
from raah_sathi.matching import Alias, AliasError, AliasIndex, AliasStatus, load_aliases
from raah_sathi.stops import build_catalogue

HEADER = "alias,stop_name,status,source,reviewed_by,reviewed_at,note\n"
STOPS = {"Testpur", "Dummyabad"}


def load(tmp_path, *lines, header=HEADER):
    path = tmp_path / "aliases.csv"
    path.write_text(header + "".join(f"{line}\n" for line in lines), encoding="utf-8")
    return load_aliases(STOPS, path)


def alias(text, stop, status=AliasStatus.APPROVED):
    return Alias(text, stop, status, "test")


def test_project_alias_file_is_valid():
    load_aliases(build_catalogue(load_karachi_dataset().rows).stops)


def test_values_are_kept(tmp_path):
    found = load(
        tmp_path,
        "Test Pur,Testpur,approved,rider,R1,2026-01-02,checked",
        "Dumyabad,Dummyabad,pending,rider,,,",
    )
    assert found == (
        Alias(
            "Test Pur", "Testpur", AliasStatus.APPROVED, "rider", "R1", date(2026, 1, 2), "checked"
        ),
        Alias("Dumyabad", "Dummyabad", AliasStatus.PENDING, "rider"),
    )


def test_approved_alias_is_found_despite_case_and_punctuation():
    index = AliasIndex([alias("Test Pur", "Testpur")])
    assert index.resolve(" TEST-pur ") == ("Testpur",)
    assert index.resolve("other") == ()


@pytest.mark.parametrize("status", [AliasStatus.PENDING, AliasStatus.REJECTED])
def test_unapproved_alias_is_not_used(status):
    assert AliasIndex([alias("Test Pur", "Testpur", status)]).resolve("Test Pur") == ()


def test_ambiguous_alias_returns_every_stop():
    index = AliasIndex([alias("Purana Adda", "Testpur"), alias("purana-adda", "Dummyabad")])
    assert index.resolve("Purana Adda") == ("Dummyabad", "Testpur")


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("Test Pur,Nowhere,pending,rider,,,", "not a canonical stop name"),
        ("Test Pur,testpur,pending,rider,,,", "not a canonical stop name"),
        ("TESTPUR,Testpur,pending,rider,,,", "already matches"),
        ("--,Testpur,pending,rider,,,", "alias is blank"),
        ("Test Pur,Testpur,pending,,,,", "source is blank"),
        ("Test Pur,Testpur,yes,rider,,,", "unknown status"),
        ("Test Pur,Testpur,approved,rider,,,", "needs reviewed_by"),
        ("Test Pur,Testpur,rejected,rider,R1,,", "needs reviewed_by"),
        ("Test Pur,Testpur,pending,rider,R1,2026-01-02,", "pending alias cannot"),
        ("Test Pur,Testpur,approved,rider,R1,2 Jan,", "must be a date"),
        (" Test Pur,Testpur,pending,rider,,,", "outer spaces"),
        ("Test Pur,Testpur", "found 2 fields"),
    ],
)
def test_bad_line_is_rejected(tmp_path, line, message):
    with pytest.raises(AliasError, match=f"line 2: .*{message}"):
        load(tmp_path, line)


def test_every_problem_is_reported(tmp_path):
    with pytest.raises(AliasError) as caught:
        load(
            tmp_path,
            "Test Pur,Testpur,pending,rider,,,",
            "TEST PUR,Testpur,pending,rider,,,",
            "Other,Nowhere,pending,rider,,,",
        )
    assert "line 3: repeats the alias on line 2" in str(caught.value)
    assert "line 4:" in str(caught.value)


def test_wrong_header_and_missing_file_are_rejected(tmp_path):
    with pytest.raises(AliasError, match="columns"):
        load(tmp_path, header="alias,stop\n")
    with pytest.raises(AliasError, match="Cannot read"):
        load_aliases(STOPS, tmp_path / "absent.csv")
