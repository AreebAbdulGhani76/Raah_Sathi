"""Search keys for stop names and passenger text.

Keys are only for comparing text. They are never shown and never replace a stop name.
Two stops may share a key and are still two stops.
"""

import re
import unicodedata

HALF = "½"


def normalize(text: str) -> str:
    """Ignore case, accents, punctuation and spacing. Every number is kept."""
    # Unicode compatibility rules would turn "5½" into "51/2", so ½ is kept out of them.
    text = HALF.join(_plain(part) for part in text.split(HALF)).casefold()
    text = re.sub(r"(\d)[\s-]+1/2(?!\d)", rf"\1{HALF}", text)
    text = re.sub(r"(\d)\.5(?!\d)", rf"\1{HALF}", text)
    text = re.sub(rf"(\d)[\s-]+{HALF}", rf"\1{HALF}", text)
    text = re.sub(r"['’‘`]", "", text)
    return " ".join(re.sub(rf"[^\w{HALF}]|_", " ", text).split())


def spelling_key(text: str) -> str:
    """Also ignore common Roman Urdu spelling differences, such as Sadar and Saddar.

    Equal spelling keys only suggest a candidate. They never prove it is the same stop.
    """
    return " ".join(_simplify(word) if word.isalpha() else word for word in normalize(text).split())


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text).replace("\u2044", "/")
    # Mn: accents. Cf: invisible characters such as zero-width spaces.
    return "".join(c for c in decomposed if unicodedata.category(c) not in {"Mn", "Cf"})


def _simplify(word: str) -> str:
    word = word.replace("ee", "i").replace("oo", "u")
    return re.sub(r"(.)\1+", r"\1", word)
