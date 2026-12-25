import pytest

from raah_sathi.data import load_karachi_dataset
from raah_sathi.matching import normalize
from raah_sathi.query_understanding import Language, parse_fields, parse_sentence
from raah_sathi.query_understanding.parser import CONNECTORS, FILLER

NAMES = sorted({row.stop_name for row in load_karachi_dataset().rows})
UR, EN, UNKNOWN = Language.ROMAN_URDU, Language.ENGLISH, Language.UNKNOWN


@pytest.mark.parametrize(
    ("text", "language"),
    [
        # Patterns named in the PRD
        ("mujhe Gulshan se Tower jana hai", UR),
        ("Gulshan say Tower tak bus?", UR),
        ("Tower janay ke liye Gulshan se konsi bus?", UR),
        ("Gulshan to Tower local bus route", EN),
        # Roman Urdu
        ("Gulshan se Tower", UR),
        ("MUJHE Gulshan SE Tower JANA HAI", UR),
        ("Gulshan se Tower ke liye bus", UR),
        ("Gulshan se Tower ki bus", UR),
        ("Gulshan se Tower wali bus", UR),
        ("Tower jana hai Gulshan se", UR),
        ("Tower, Gulshan se", UR),
        ("mujhe Tower jana hai to Gulshan se konsi bus milegi", UR),
        ("Tower to Gulshan se kaise jaun", UR),
        ("main Gulshan mein hoon, Tower jana hai", UR),
        ("mai Gulshan ke paas khara hun mujhe Tower jana h", UR),
        ("main to Gulshan mein hoon Tower jana hai", UR),
        ("mai Gulshan se Tower jana chahta hu", UR),
        ("bhai Gulshan se jaldi Tower pohanchna hai", UR),
        ("konsi bus Gulshan se Tower jati hai?", UR),
        ("bata do Gulshan se Tower kaise jaun", UR),
        # English
        ("from Gulshan to Tower", EN),
        ("to Tower from Gulshan", EN),
        ("I want to go to Tower from Gulshan", EN),
        ("I want to go from Gulshan to Tower", EN),
        ("How do I get to Tower from Gulshan?", EN),
        ("how to reach Tower from Gulshan", EN),
        ("Which bus goes from Gulshan to Tower please", EN),
        ("I am at Gulshan, I need to go to Tower", EN),
        ("Gulshan -> Tower", EN),
        ("Gulshan → Tower", EN),
        # Mixed
        ("Gulshan to Tower jana hai", UR),
    ],
)
def test_both_places_are_found(text, language):
    query = parse_sentence(text)
    assert (query.origin_phrase, query.destination_phrase) == ("Gulshan", "Tower")
    assert query.language is language
    assert not query.needs_clarification


@pytest.mark.parametrize(
    ("text", "origin", "destination"),
    [
        ("mujhe Tower jana hai", None, "Tower"),
        ("how to reach Tower", None, "Tower"),
        ("yahan se Tower jana hai", None, "Tower"),
        ("Gulshan se bus", "Gulshan", None),
        ("Gulshan se kahan jaun", "Gulshan", None),
        ("bus from Gulshan", "Gulshan", None),
        ("Tower", None, None),
        ("Gulshan Tower", None, None),
        ("Gulshan, Tower", None, None),
        ("Tower jana hai Gulshan", None, "Tower"),
        ("Gulshan se Saddar se Tower jana hai", None, "Tower"),
        ("Gulshan to Tower to Saddar", "Gulshan", None),
        # Nothing separates the two names, so splitting them would be a guess.
        ("from Gulshan Tower jana hai", "Gulshan Tower", None),
        ("Gulshan se Tower tak Saddar tak", "Gulshan", None),
        ("mujhe bus chahiye", None, None),
        ("", None, None),
        ("?!", None, None),
    ],
)
def test_missing_or_unclear_places_need_clarification(text, origin, destination):
    query = parse_sentence(text)
    assert (query.origin_phrase, query.destination_phrase) == (origin, destination)
    assert query.needs_clarification


@pytest.mark.parametrize(
    ("origin", "destination", "language"),
    [
        ("Gulshan", "Tower", UNKNOWN),
        ("mujhe Gulshan se", "Tower jana hai", UR),
        ("from Gulshan", "to Tower", EN),
        ("  Gulshan  ", "Tower?", UNKNOWN),
        ("main Gulshan mein hoon", "Tower tak", UR),
        ("Gulshan se Tower", "Tower", UR),
    ],
)
def test_separate_fields(origin, destination, language):
    query = parse_fields(origin, destination)
    assert (query.origin_phrase, query.destination_phrase) == ("Gulshan", "Tower")
    assert query.language is language


def test_empty_field_needs_clarification():
    assert parse_fields("", "Tower").origin_phrase is None
    assert parse_fields("Gulshan", "mujhe jana hai").destination_phrase is None
    assert parse_fields("Gulshan", "").needs_clarification


def test_phrase_keeps_the_passengers_own_words():
    query = parse_sentence("mujhe  gulSHUN   e-iqbaal se Korangi 5 1/2 jana hai")
    assert query.origin_phrase == "gulSHUN   e-iqbaal"
    assert query.destination_phrase == "Korangi 5 1/2"


@pytest.mark.parametrize(
    "pattern",
    [
        "mujhe {a} se {b} jana hai",
        "mai {a} se {b} jana chahta hu",
        "{a} say {b} tak bus?",
        "{b} janay ke liye {a} se konsi bus?",
        "{a} se {b} ki bus",
        "{a} to {b} local bus route",
        "from {a} to {b}",
        "how do I get to {b} from {a}?",
    ],
)
def test_every_real_stop_name_survives(pattern):
    failures = []
    for name in NAMES:
        for a, b in ((name, "Tower"), ("Tower", name)):
            query = parse_sentence(pattern.format(a=a, b=b))
            found = (query.origin_phrase or "", query.destination_phrase or "")
            if tuple(map(normalize, found)) != (normalize(a), normalize(b)):
                failures.append((a, b, found))
    assert failures == []


def test_every_real_stop_name_survives_in_a_field():
    for name in NAMES:
        query = parse_fields(name, name)
        assert normalize(query.origin_phrase or "") == normalize(name)
        assert normalize(query.destination_phrase or "") == normalize(name)


def test_filler_words_in_real_names_are_only_the_handled_ones():
    """A new dataset version may add a name that the filler list would cut."""
    words = {word for name in NAMES for word in normalize(name).split()}
    assert words & FILLER == {"mai"}
    assert words & CONNECTORS == {"k", "ki", "wali"}
