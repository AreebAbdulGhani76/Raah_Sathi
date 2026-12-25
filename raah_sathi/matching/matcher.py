"""Match a passenger's phrase to canonical stops.

Only an exact name or an approved alias settles a match. Everything else is a suggestion the
passenger has to confirm. Scores only rank suggestions. They are not probabilities, so they
are not part of the result.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache

from rapidfuzz import fuzz

from raah_sathi.matching.aliases import Alias, AliasIndex, AliasStatus
from raah_sathi.matching.normalization import normalize, spelling_key


class MatchStatus(StrEnum):
    MATCHED = "matched"  # one stop, by exact name or approved alias
    SUGGESTED = "suggested"  # the first suggestion is clearly best; the passenger must confirm it
    AMBIGUOUS = "ambiguous"  # several possible stops; the passenger must choose
    NOT_FOUND = "not_found"


class MatchType(StrEnum):
    EXACT = "exact"
    ALIAS = "alias"
    FUZZY = "fuzzy"


@dataclass(frozen=True)
class Candidate:
    stop_name: str
    match_type: MatchType


@dataclass(frozen=True)
class MatchResult:
    status: MatchStatus
    candidates: tuple[Candidate, ...] = ()  # best first
    # For a matched stop: other stops whose names could mean the same place.
    alternatives: tuple[str, ...] = ()

    @property
    def stop_name(self) -> str | None:
        """The settled stop, or None while the passenger still has to choose."""
        return self.candidates[0].stop_name if self.status is MatchStatus.MATCHED else None


@dataclass(frozen=True)
class MatchSettings:
    """Tuned on the real stop names; see tests/test_matcher.py."""

    min_score: float = 76  # out of 100; weaker suggestions are dropped
    ambiguity_margin: float = 8  # a clear suggestion leads the next one by at least this
    max_candidates: int = 8


# Words such as "chorangi" occur in many names, so they say little about which stop is meant.
COMMON_WORD_COUNT = 5
COMMON_WORD_WEIGHT = 0.4
# A phrase that covers only part of a name, or has extra words, ranks below a full match.
PART_OF_NAME = 0.95
EXTRA_WORDS = 0.9
SAME_CONSONANTS = 90


@dataclass(frozen=True)
class _Entry:
    stop_name: str
    words: tuple[str, ...]
    joined: str
    consonants: str
    numbers: tuple[str, ...]


def _entry(stop_name: str, text: str) -> _Entry:
    words = tuple(spelling_key(text).split())
    joined = "".join(words)
    return _Entry(stop_name, words, joined, _consonants(joined), _numbers(text))


def _numbers(text: str) -> tuple[str, ...]:
    return tuple(sorted(re.findall(r"\d+½?|½", normalize(text))))


def _consonants(word: str) -> str:
    """Roman Urdu spellings differ mostly in vowels: Haidri, Hyderi and Hydri."""
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouy\d½]", "", word).replace("w", "v"))


def _same_consonants(first: str, second: str) -> bool:
    return len(first) >= 3 and first == second


class StopMatcher:
    def __init__(
        self,
        stop_names: Iterable[str],
        aliases: Iterable[Alias] = (),
        settings: MatchSettings | None = None,
    ):
        self._settings = settings or MatchSettings()
        self._names = frozenset(stop_names)
        self._by_key: dict[str, list[str]] = defaultdict(list)
        for name in sorted(self._names):
            self._by_key[normalize(name)].append(name)

        approved = [
            a for a in aliases if a.status is AliasStatus.APPROVED and a.stop_name in self._names
        ]
        self._aliases = AliasIndex(approved)
        self._entries = {name: _entry(name, name) for name in sorted(self._names)}
        self._search = [*self._entries.values(), *(_entry(a.stop_name, a.alias) for a in approved)]
        self._spellings = [
            (name, normalize(text), spelling_key(text))
            for name, text in [
                *((name, name) for name in sorted(self._names)),
                *((a.stop_name, a.alias) for a in approved),
            ]
        ]
        self._word_counts = Counter(w for e in self._entries.values() for w in set(e.words))

    def match(self, phrase: str) -> MatchResult:
        # The full spelling separates names that only differ in punctuation: 19-D and 19/D.
        if phrase.strip() in self._names:
            return self._settled([phrase.strip()], MatchType.EXACT, phrase)
        key = normalize(phrase)
        if not key:
            return MatchResult(MatchStatus.NOT_FOUND)
        if exact := self._by_key.get(key):
            return self._settled(exact, MatchType.EXACT, phrase)
        if targets := self._aliases.resolve(phrase):
            return self._settled(targets, MatchType.ALIAS, phrase)
        return self._suggest(phrase)

    def complete(self, text: str) -> tuple[str, ...]:
        """Stops for a name that is still being typed, best first. These are only suggestions."""
        written, spelled = normalize(text), spelling_key(text)
        if not written:
            return ()
        ranks: dict[str, int] = {}
        for name, name_written, name_spelled in self._spellings:
            for rank, found in enumerate(
                (
                    name_written.startswith(written),
                    name_spelled.startswith(spelled),
                    f" {written}" in name_written,
                    f" {spelled}" in name_spelled,
                )
            ):
                if found:
                    ranks[name] = min(rank, ranks.get(name, rank))
                    break
        if not ranks:
            return tuple(candidate.stop_name for candidate in self.match(text).candidates)
        ranked = sorted(ranks, key=lambda name: (ranks[name], len(name), name))
        return tuple(ranked[: self._settings.max_candidates])

    def _settled(self, names: Iterable[str], match_type: MatchType, phrase: str) -> MatchResult:
        candidates = tuple(Candidate(name, match_type) for name in names)
        if len(candidates) > 1:
            return MatchResult(MatchStatus.AMBIGUOUS, candidates)
        name = candidates[0].stop_name
        return MatchResult(MatchStatus.MATCHED, candidates, self._alternatives(name, phrase))

    def _alternatives(self, name: str, phrase: str) -> tuple[str, ...]:
        chosen = self._entries[name]
        similar = {
            entry.stop_name
            for entry in self._entries.values()
            if entry.numbers == chosen.numbers
            and (
                entry.joined == chosen.joined
                or _same_consonants(entry.consonants, chosen.consonants)
            )
        }
        return tuple(sorted((similar | set(self._aliases.resolve(phrase))) - {name}))

    def _suggest(self, phrase: str) -> MatchResult:
        wanted = _entry("", phrase)
        scores: dict[str, float] = {}
        for entry in self._search:
            # Korangi 5 must never suggest Korangi 5½ or Korangi 6.
            if wanted.numbers and wanted.numbers != entry.numbers:
                continue
            score = self._score(wanted, entry)
            if score >= max(self._settings.min_score, scores.get(entry.stop_name, 0)):
                scores[entry.stop_name] = score
        if not scores:
            return MatchResult(MatchStatus.NOT_FOUND)

        ranked = sorted(scores, key=lambda name: (-scores[name], len(name), name))
        is_clear = (
            len(ranked) == 1
            or scores[ranked[0]] - scores[ranked[1]] >= self._settings.ambiguity_margin
        )
        return MatchResult(
            MatchStatus.SUGGESTED if is_clear else MatchStatus.AMBIGUOUS,
            tuple(
                Candidate(name, MatchType.FUZZY) for name in ranked[: self._settings.max_candidates]
            ),
        )

    def _score(self, wanted: _Entry, entry: _Entry) -> float:
        whole = fuzz.ratio(wanted.joined, entry.joined)
        if _same_consonants(wanted.consonants, entry.consonants):
            whole = max(whole, SAME_CONSONANTS)
        words = entry.words
        if not wanted.numbers:
            # "orangi town" should be compared with the "orangi" in "Orangi 5".
            words = tuple(word for word in words if not re.fullmatch(r"\d+½?", word))
        if not words:
            return whole
        if len(wanted.words) <= len(words):
            part = PART_OF_NAME * self._word_score(wanted.words, words)
        else:
            part = EXTRA_WORDS * self._word_score(words, wanted.words)
        return max(whole, part)

    def _word_score(self, words: tuple[str, ...], among: tuple[str, ...]) -> float:
        """How well each word is found among the others, as a weighted average."""
        weights = [len(word) * self._word_weight(word) for word in words]
        best = [max(_word_similarity(word, other) for other in among) for word in words]
        return sum(w * b for w, b in zip(weights, best, strict=True)) / sum(weights)

    def _word_weight(self, word: str) -> float:
        return COMMON_WORD_WEIGHT if self._word_counts[word] >= COMMON_WORD_COUNT else 1


@lru_cache(maxsize=50_000)
def _word_similarity(first: str, second: str) -> float:
    similarity = fuzz.ratio(first, second)
    if _same_consonants(_consonants(first), _consonants(second)):
        return max(similarity, SAME_CONSONANTS)
    return similarity
