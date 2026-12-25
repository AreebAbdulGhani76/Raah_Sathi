import pytest

from raah_sathi.data import load_karachi_dataset
from raah_sathi.matching import normalize, spelling_key


@pytest.fixture(scope="module")
def names():
    return sorted({row.stop_name for row in load_karachi_dataset().rows})


def collisions(names, key):
    groups = {}
    for name in names:
        groups.setdefault(key(name), []).append(name)
    return [group for group in groups.values() if len(group) > 1]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("TOWER", "tower"),
        ("  Gulshan \t Chorangi\n", "gulshan chorangi"),
        ("Gulshan-e-Ghazi", "gulshan e ghazi"),
        ("Fazal Mil/Lucky One", "fazal mil lucky one"),
        ("Bahria Complex (1,2,3)", "bahria complex 1 2 3"),
        ("Korangi No.6", "korangi no 6"),
        ("a_b", "a b"),
        ("Jama‘a Qur'an", "jamaa quran"),
        ("Ｔｏｗｅｒ", "tower"),
        ("Qāsim", "qasim"),
        ("To\u200bwer", "tower"),
        ("500 Quarters", "500 quarters"),
        ("", ""),
        ("-- ?", ""),
    ],
)
def test_normalize(text, expected):
    assert normalize(text) == expected


@pytest.mark.parametrize(
    "text", ["Korangi 5½", "korangi 5 ½", "Korangi 5 1/2", "Korangi 5-1/2", "Korangi 5.5"]
)
def test_ways_to_write_a_half_agree(text):
    assert normalize(text) == "korangi 5½"


@pytest.mark.parametrize("text", ["Korangi 5", "Korangi 51/2", "Korangi 5 1/20", "Korangi 5.55"])
def test_other_numbers_are_not_a_half(text):
    assert "½" not in normalize(text)


@pytest.mark.parametrize(
    ("first", "second"),
    [("Saddar", "Sadar"), ("Maleer Halt", "malir halt"), ("Qayoomabad", "Qayumabad")],
)
def test_spelling_key_joins_common_variants(first, second):
    assert normalize(first) != normalize(second)
    assert spelling_key(first) == spelling_key(second)


def test_spelling_key_keeps_every_number():
    assert spelling_key("500 Quarters") == "500 quarters"
    assert spelling_key("Landhi 1") != spelling_key("Landhi 11")
    assert spelling_key("Korangi 5") != spelling_key("Korangi 5½")


def test_no_real_name_becomes_blank(names):
    assert all(normalize(name) and spelling_key(name) for name in names)


def test_known_collisions_between_real_names(names):
    """A new collision means a rule got looser and needs a look."""
    assert collisions(names, normalize) == [["19-D", "19/D"]]
    assert collisions(names, spelling_key) == [
        ["19-D", "19/D"],
        ["Allah Waali Chorangi", "Allah Wali Chorangi"],
        ["Fazal Mil", "Fazal Mill"],
        ["Maleer 15", "Malir 15"],
        ["Maleer Halt", "Malir Halt"],
        ["Qayoomabad", "Qayumabad"],
        ["Sadar", "Saddar"],
        ["Shereen Jinnah Colony", "Sherin Jinnah Colony"],
        ["Teen Hati", "Teen Hatti"],
    ]
