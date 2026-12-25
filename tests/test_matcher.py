from dataclasses import fields

import pytest

from raah_sathi.data import load_karachi_dataset
from raah_sathi.matching import (
    Alias,
    AliasStatus,
    Candidate,
    MatchResult,
    MatchSettings,
    MatchStatus,
    MatchType,
    StopMatcher,
)

NAMES = sorted({row.stop_name for row in load_karachi_dataset().rows})
MATCHED, SUGGESTED = MatchStatus.MATCHED, MatchStatus.SUGGESTED
AMBIGUOUS, NOT_FOUND = MatchStatus.AMBIGUOUS, MatchStatus.NOT_FOUND


@pytest.fixture(scope="module")
def matcher():
    return StopMatcher(NAMES)


def names(result):
    return [candidate.stop_name for candidate in result.candidates]


def alias(text, stop, status=AliasStatus.APPROVED):
    return Alias(text, stop, status, "test")


# Exact names


def test_every_canonical_name_matches_itself(matcher):
    for name in NAMES:
        result = matcher.match(name)
        assert result.status is MATCHED
        assert result.stop_name == name
        assert result.candidates == (Candidate(name, MatchType.EXACT),)


@pytest.mark.parametrize(
    ("text", "stop"),
    [
        ("TOWER", "Tower"),
        ("  tower ", "Tower"),
        ("gulshan e ghazi", "Gulshan-e-Ghazi"),
        ("korangi 5 1/2", "Korangi 5½"),
        ("bahria complex 1 2 3", "Bahria Complex (1,2,3)"),
    ],
)
def test_case_spacing_and_punctuation_do_not_matter(matcher, text, stop):
    assert matcher.match(text).stop_name == stop


def test_names_that_differ_only_in_punctuation_need_a_choice(matcher):
    result = matcher.match("19 d")
    assert result.status is AMBIGUOUS
    assert names(result) == ["19-D", "19/D"]
    assert result.stop_name is None


def test_a_match_lists_stops_that_could_be_the_same_place(matcher):
    assert matcher.match("Saddar").alternatives == ("Sadar",)
    assert matcher.match("Haidri").alternatives == ("Hyderi", "Hydri")
    assert matcher.match("Korangi 5").alternatives == ()
    assert matcher.match("Tower").alternatives == ()


# Aliases


def test_approved_alias_settles_a_match():
    result = StopMatcher(NAMES, [alias("Merewether", "Tower")]).match("merewether")
    assert result.status is MATCHED
    assert result.candidates == (Candidate("Tower", MatchType.ALIAS),)


@pytest.mark.parametrize("status", [AliasStatus.PENDING, AliasStatus.REJECTED])
def test_unapproved_alias_has_no_effect(status):
    aliases = [alias("Merewether", "Tower", status)]
    assert StopMatcher(NAMES, aliases).match("merewether").status is NOT_FOUND


def test_misspelled_alias_is_only_a_suggestion():
    result = StopMatcher(NAMES, [alias("Merewether", "Tower")]).match("merwether")
    assert result.status is SUGGESTED
    assert result.candidates == (Candidate("Tower", MatchType.FUZZY),)


def test_ambiguous_alias_needs_a_choice():
    aliases = [alias("Purana Adda", "Tower"), alias("Purana Adda", "Keamari")]
    result = StopMatcher(NAMES, aliases).match("purana adda")
    assert result.status is AMBIGUOUS
    assert names(result) == ["Keamari", "Tower"]


def test_exact_name_wins_over_an_alias_but_mentions_it():
    result = StopMatcher(NAMES, [alias("Airport", "Star Gate")]).match("airport")
    assert result.stop_name == "Airport"
    assert result.alternatives == ("Star Gate",)


def test_alias_to_an_unknown_stop_is_ignored():
    assert StopMatcher(["Tower"], [alias("Purana", "Nowhere")]).match("purana").candidates == ()


# Misspellings


@pytest.mark.parametrize(
    ("text", "best"),
    [
        ("numaysh", "Numaish"),
        ("jauhar mor", "Johar Mor"),
        ("sea vew", "Sea View"),
        ("daar ul uloom", "Darul-Uloom"),
        ("subah tower", "Tower"),
        ("banaras chowk", "Banaras"),
    ],
)
def test_clear_misspelling_is_suggested_but_not_settled(matcher, text, best):
    result = matcher.match(text)
    assert result.status is SUGGESTED
    assert result.candidates[0] == Candidate(best, MatchType.FUZZY)
    assert result.stop_name is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("gulshan", {"Gulshan Bahar", "Gulshan Chorangi", "Gulshan Hadeed", "Gulshan-e-Ghazi"}),
        ("gulshun", {"Gulshan Bahar", "Gulshan Chorangi", "Gulshan Hadeed", "Gulshan-e-Ghazi"}),
        ("kemari", {"Keamari", "Keemari"}),
        ("tawar", {"Tower", "Do Talwar"}),
        ("korngi 5", {"Korangi 5", "Orangi 5"}),
        ("orangi town", {"Orangi 1", "Orangi 5"}),
    ],
)
def test_unclear_phrase_needs_a_choice(matcher, text, expected):
    result = matcher.match(text)
    assert result.status is AMBIGUOUS
    assert expected <= set(names(result))


def test_a_different_area_is_not_the_best_suggestion(matcher):
    assert names(matcher.match("orangi town"))[0].startswith("Orangi")


@pytest.mark.parametrize(
    "text",
    ["", "  ", "?!", "xyz", "lahore", "peshawar", "quetta", "hyderabad", "gulshan e iqbal"],
)
def test_unknown_place_is_not_found(matcher, text):
    assert matcher.match(text) == MatchResult(NOT_FOUND)


def test_numbers_are_never_changed(matcher):
    assert matcher.match("nazimabad 3").status is NOT_FOUND
    assert "Korangi 5½" not in names(matcher.match("korngi 5"))
    assert names(matcher.match("korngi 5.5"))[0] == "Korangi 5½"


def test_a_missing_letter_still_finds_the_stop(matcher):
    """Drops the middle letter of every longer name and looks for it in the first three."""
    tried = missed = 0
    for name in NAMES:
        middle = len(name) // 2
        if len(name) < 6 or not name[middle].isalpha():
            continue
        tried += 1
        result = matcher.match(name[:middle] + name[middle + 1 :])
        # The typo may itself be a real stop, such as Sadar. Then the other is an alternative.
        found = [*names(result)[:3], *result.alternatives]
        missed += name not in found
    assert tried > 400
    assert missed / tried <= 0.03


# General rules


def test_results_contain_only_canonical_stops(matcher):
    for text in ("gulshan", "road", "chorangi", "colony", "orangi", "sadr"):
        result = matcher.match(text)
        assert set(names(result)) <= set(NAMES)
        assert len(names(result)) == len(set(names(result))) <= 8


def test_order_does_not_depend_on_input_order():
    first, second = StopMatcher(NAMES), StopMatcher(reversed(NAMES))
    for text in ("gulshan", "road", "sadr", "kemari", "19 d"):
        assert first.match(text) == second.match(text) == first.match(text)


def test_settings_change_the_limits():
    assert (
        len(StopMatcher(NAMES, settings=MatchSettings(max_candidates=2)).match("road").candidates)
        == 2
    )
    assert (
        StopMatcher(NAMES, settings=MatchSettings(min_score=99)).match("numaysh").candidates == ()
    )
    strict = StopMatcher(NAMES, settings=MatchSettings(ambiguity_margin=60))
    assert strict.match("tawar").status is AMBIGUOUS


def test_scores_are_not_exposed():
    exposed = {field.name for kind in (Candidate, MatchResult) for field in fields(kind)}
    assert exposed == {"stop_name", "match_type", "status", "candidates", "alternatives"}


def test_completion_ranks_beginnings_first():
    matcher = StopMatcher(["Old Haji Camp", "Haji Camp", "Hajji Goth", "Camp", "Tower"])
    assert matcher.complete("haj") == ("Haji Camp", "Hajji Goth", "Old Haji Camp")
    assert matcher.complete("Hajji c") == ("Haji Camp", "Old Haji Camp")
    assert matcher.complete("towar") == ("Tower",)  # nothing begins like this, so a misspelling
    assert matcher.complete("  ") == ()


def test_every_real_stop_completes_from_its_own_beginning(real):
    names = {row.stop_name for row in real[0].rows}
    matcher = StopMatcher(names)
    for name in names:
        assert name in matcher.complete(name)
