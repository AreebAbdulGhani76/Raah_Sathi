"""Find the origin and destination phrases in Roman Urdu or English text, using rules only.

The phrases are the passenger's own words. They are not stops yet: only stop matching can
decide that. When a role is unclear the phrase is left out, so the passenger is asked.

How it works: words that are never part of a place name split the text into place phrases.
The words around each phrase then decide its role ("X se" is an origin, "X tak" a
destination).
"""

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum


class Language(StrEnum):
    ROMAN_URDU = "roman_urdu"
    ENGLISH = "english"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ParsedQuery:
    origin_phrase: str | None
    destination_phrase: str | None
    language: Language

    @property
    def needs_clarification(self) -> bool:
        return self.origin_phrase is None or self.destination_phrase is None


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


# Roman Urdu words that follow a place and decide its role.
FROM_AFTER = _words("se say sey")
HERE_AFTER = _words("hoon hun hu hoo khara khari khare")
TO_AFTER = _words(
    "tak taak ko liye liay lye taraf "
    "jana jaana janay jane jaane jani jaani jata jaata jati jaati jate jaate "
    "jaun jaoon jaon jao jaye jaaye jayega jaega jayegi jaegi jayen "
    "aana ana aane anay aati aata "
    "pohanchna pohnchna pohanchne pahunchna pahunchne pohonchna puhanchna"
)
# English words that come before a place and decide its role.
FROM_BEFORE = _words("from at in")
TO_BEFORE = _words("to for towards toward till until")
TO_VERBS = _words("go goto going goes reach reaching visit get")

URDU_FILLER = _words(
    "mujhe mujhay mujhko muje mai mein hum humein hamen hame hamein aap ap "
    "hai hay hain hy h tha thi "
    "konsi kaunsi konsa kaunsa konse kaunse kon kaun kya kia kaise kese kesay kahan kidhar "
    "chahiye chaiye chahye chahta chahti chahte "
    "milegi milayegi milti milta batao bata bta batain batayein bataen dein dijiye "
    "raha rahi rahe rha rhi sakta sakti sakte hoga hogi "
    "par pe pr paas pas qareeb yahan wahan "
    "koi ye yeh woh ab abhi aaj kal jaldi rasta raasta bas bhai bhaiya yaar"
)
ENGLISH_FILLER = _words(
    "i we my am is are there any a an the want need wanna would like how can could which what "
    "way travel take takes tell show find"
)
SHARED_FILLER = _words("main me he bus buses local route routes please plz pls")
# Joining words that also occur inside names, such as Khuda Ki Basti.
CONNECTORS = _words("ke kay ka ki k wali wala wale")

URDU = FROM_AFTER | HERE_AFTER | TO_AFTER | URDU_FILLER
ENGLISH = FROM_BEFORE | TO_BEFORE | TO_VERBS | ENGLISH_FILLER
FILLER = URDU | ENGLISH | SHARED_FILLER

BREAK = "<break>"
_TOKEN = re.compile(r"(?P<arrow>->|→)|(?P<stop>[,;!?](?=\s|$)|\n)|(?P<word>\w+)")


@dataclass(frozen=True)
class _Token:
    word: str
    start: int
    end: int


@dataclass(frozen=True)
class _Phrase:
    text: str
    role: str | None  # "origin", "destination" or None when unclear


def parse_sentence(text: str) -> ParsedQuery:
    """Parse one sentence that should name both places."""
    phrases, language = _analyse(text)
    origin = _only(phrases, "origin")
    destination = _only(phrases, "destination")
    # "Gulshan se Tower": the one phrase left over is the destination.
    if origin and not any(p.role == "destination" for p in phrases):
        destination = _only(phrases, None)
    return ParsedQuery(origin, destination, language)


def parse_fields(origin: str, destination: str) -> ParsedQuery:
    """Parse separate origin and destination inputs, which may still contain filler words."""
    from_phrases, from_language = _analyse(origin)
    to_phrases, to_language = _analyse(destination)
    return ParsedQuery(
        _field(from_phrases, "origin"),
        _field(to_phrases, "destination"),
        _language({from_language, to_language}),
    )


def _field(phrases: list[_Phrase], role: str) -> str | None:
    # The input itself says which place is meant, so a single phrase needs no role words.
    return phrases[0].text if len(phrases) == 1 else _only(phrases, role)


def _only(phrases: list[_Phrase], role: str | None) -> str | None:
    found = [phrase.text for phrase in phrases if phrase.role == role]
    return found[0] if len(found) == 1 else None


def _language(found: set[Language]) -> Language:
    for language in (Language.ROMAN_URDU, Language.ENGLISH):
        if language in found:
            return language
    return Language.UNKNOWN


def _analyse(text: str) -> tuple[list[_Phrase], Language]:
    text = unicodedata.normalize("NFC", text)
    tokens = _tokenize(text)
    is_place = _mark_places(tokens)

    found = set()
    for token, place in zip(tokens, is_place, strict=True):
        if not place and token.word in URDU:
            found.add(Language.ROMAN_URDU)
        elif not place and token.word in ENGLISH:
            found.add(Language.ENGLISH)

    phrases = []
    start = 0
    while start < len(tokens):
        if not is_place[start]:
            start += 1
            continue
        end = start
        while end < len(tokens) and is_place[end]:
            end += 1
        phrases.append(
            _Phrase(
                text[tokens[start].start : tokens[end - 1].end],
                _role(tokens, is_place, start, end),
            )
        )
        start = end
    return phrases, _language(found)


def _tokenize(text: str) -> list[_Token]:
    tokens = []
    for match in _TOKEN.finditer(text):
        word = {"arrow": "to", "stop": BREAK}.get(match.lastgroup, match.group().casefold())
        tokens.append(_Token(word, match.start(), match.end()))
    return tokens


def _mark_places(tokens: list[_Token]) -> list[bool]:
    words = [token.word for token in tokens]
    is_place = [False] * len(words)
    # Backwards, because a connector belongs to a name only if the name goes on after it.
    for i in reversed(range(len(words))):
        word = words[i]
        previous = words[i - 1] if i else BREAK
        following = words[i + 1] if i + 1 < len(words) else BREAK
        if word in CONNECTORS:
            inside = previous != BREAK and previous not in FILLER | CONNECTORS
            goes_on = i + 1 < len(words) and is_place[i + 1]
            is_place[i] = goes_on and (inside or word == "k")  # "K Area" starts with K
        elif word == "mai":
            is_place[i] = following == "kolachi"  # "mai" is "I", except in Mai Kolachi Road
        elif word == "do":
            # "Do Talwar" is a place; "how do I" and "bata do" are not.
            is_place[i] = following not in {"i", "we", "you"} and previous not in {"bata", "bta"}
        else:
            is_place[i] = word != BREAK and word not in FILLER
    return is_place


def _role(tokens: list[_Token], is_place: list[bool], start: int, end: int) -> str | None:
    before = tokens[start - 1].word if start else BREAK
    after = _deciding_word(tokens, is_place, end)
    if after in FROM_AFTER | HERE_AFTER:
        return "origin"
    if before in FROM_BEFORE:
        return "origin"
    if before in TO_BEFORE:
        return "destination"
    if _is_x_to_y(tokens, is_place, end):
        return "origin"
    if after in TO_AFTER or before in TO_VERBS:
        return "destination"
    return None


def _deciding_word(tokens: list[_Token], is_place: list[bool], end: int) -> str | None:
    """The first role word after a phrase and before the next one."""
    for i in range(end, len(tokens)):
        if is_place[i]:
            return None
        if tokens[i].word in FROM_AFTER | HERE_AFTER | TO_AFTER:
            return tokens[i].word
    return None


def _is_x_to_y(tokens: list[_Token], is_place: list[bool], end: int) -> bool:
    """Whether "to" links this phrase to a destination.

    In Roman Urdu "to" also means "then", as in "Tower jana hai to Gulshan se".
    """
    if end + 1 >= len(tokens) or tokens[end].word != "to" or not is_place[end + 1]:
        return False
    next_end = end + 1
    while next_end < len(tokens) and is_place[next_end]:
        next_end += 1
    return _deciding_word(tokens, is_place, next_end) not in FROM_AFTER | HERE_AFTER
