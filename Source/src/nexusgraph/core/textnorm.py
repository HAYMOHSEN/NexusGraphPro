"""Bilingual (Arabic / English) text normalisation, tokenisation and light stemming.

Everything here is pure Python, deterministic and dependency free so that it behaves the
same at index time and at query time.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable, Iterator, List, Tuple

# --------------------------------------------------------------------------- digits
_DIGIT_MAP = {}
for i in range(10):
    _DIGIT_MAP[0x0660 + i] = str(i)  # Arabic-Indic
    _DIGIT_MAP[0x06F0 + i] = str(i)  # Extended Arabic-Indic (Persian/Urdu)
_DIGIT_MAP[0x066B] = "."  # Arabic decimal separator
_DIGIT_MAP[0x066C] = ","  # Arabic thousands separator
_DIGIT_MAP[0x066A] = "%"  # Arabic percent sign
_DIGIT_MAP[0x2212] = "-"  # minus sign
_DIGIT_MAP[0x00A0] = " "  # no-break space
_DIGIT_MAP[0x202F] = " "  # narrow no-break space


def normalize_digits(text: str) -> str:
    """Convert Arabic-Indic digits and separators to ASCII equivalents."""
    return text.translate(_DIGIT_MAP)


# --------------------------------------------------------------------------- arabic letters
_AR_DIACRITICS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_AR_LETTER_MAP = str.maketrans(
    {
        "أ": "ا",  # أ -> ا
        "إ": "ا",  # إ -> ا
        "آ": "ا",  # آ -> ا
        "ٱ": "ا",  # ٱ -> ا
        "ى": "ي",  # ى -> ي
        "ة": "ه",  # ة -> ه
        "ؤ": "و",  # ؤ -> و
        "ئ": "ي",  # ئ -> ي
        "ک": "ك",  # ک -> ك
        "ی": "ي",  # ی -> ي
    }
)


def normalize_arabic(text: str) -> str:
    """Remove diacritics/tatweel and unify common letter variants."""
    return _AR_DIACRITICS.sub("", text).translate(_AR_LETTER_MAP)


def normalize_text(text: str) -> str:
    """Full normalisation used for matching (not for display)."""
    text = unicodedata.normalize("NFKC", text)
    return normalize_arabic(normalize_digits(text)).casefold()


def is_arabic(token: str) -> bool:
    return any("؀" <= ch <= "ۿ" for ch in token)


# --------------------------------------------------------------------------- stop words
EN_STOP = set(
    """
a about above after again against all also am an and any are aren as at be because been before being below
between both but by can cannot could did do does doing don down during each either etc few for from further
had has have having he her here hers herself him himself his how however i if in into is isn it its itself
just let may me might more most must my myself no nor not now of off on once only or other ought our ours
ourselves out over own per same shall she should so some such than that the their theirs them themselves then
there these they this those through thus to too under until up upon us very via was we were what when where
which while who whom whose why will with within without would yet you your yours yourself yourselves
one two three four five six seven eight nine ten first second third new use used using based within across
include includes including page pages row rows line lines slide slides section table figure fig see per
""".split()
)

AR_STOP_RAW = """
في من على الى إلى عن مع هذا هذه ذلك تلك هو هي هم هن انا أنا نحن انت أنت التي الذي الذين اللذين اللتين
كان كانت يكون تكون كانوا ان أن إن لا لم لن ما ماذا لماذا كيف اين أين متى قد ثم او أو اذا إذا بل لكن
كل بعض غير بين حتى عند عندما فيه فيها منه منها عليه عليها اليه إليه اليها إليها به بها له لها لهم
ذات قبل بعد خلال حول ضمن دون تحت فوق امام أمام وراء حيث كما ايضا أيضا جدا هناك هنا يتم تم وقد وفي
ومن وعلى والى وإلى وعن ومع هذه وهذا وهو وهي اي أي ايه أية كلا سوف لدى منذ نحو عبر لقد مما فقط
صفحه صفحة جدول شكل سطر شريحه شريحة قسم
"""
AR_STOP = {normalize_arabic(w) for w in AR_STOP_RAW.split()}

STOP_WORDS = EN_STOP | AR_STOP

# --------------------------------------------------------------------------- tokenisation
# A token is a run of letters/digits/underscore that contains at least one letter.
_TOKEN_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)


def iter_tokens(text: str) -> Iterator[Tuple[int, int, str]]:
    """Yield (start, end, surface) for every word token in ``text`` (original offsets)."""
    for m in _TOKEN_RE.finditer(text):
        surface = m.group(0)
        if any(ch.isalpha() for ch in surface):
            yield m.start(), m.end(), surface


def norm_token(surface: str) -> str:
    return normalize_text(surface).replace("’", "'")


# --------------------------------------------------------------------------- stemming
_AR_PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال")
_AR_SUFFIXES = ("ها", "ان", "ات", "ون", "ين", "يه", "يي", "ه", "ي")


def stem_arabic(tok: str) -> str:
    """Light stemmer in the spirit of Larkey's light10, tuned to keep short words intact."""
    if len(tok) > 3 and tok.startswith("و") and not tok.startswith("وال"):
        tok = tok[1:]
    for pre in _AR_PREFIXES:
        if tok.startswith(pre) and len(tok) - len(pre) >= 2:
            tok = tok[len(pre):]
            break
    changed = True
    while changed and len(tok) > 3:
        changed = False
        for suf in _AR_SUFFIXES:
            if tok.endswith(suf) and len(tok) - len(suf) >= 3:
                tok = tok[: -len(suf)]
                changed = True
                break
    return tok


_VOWELS = set("aeiouy")


def _has_vowel(s: str) -> bool:
    return any(c in _VOWELS for c in s)


def stem_english(tok: str) -> str:
    """Small, predictable suffix stripper (plurals, -ing, -ed, -ly, -ation)."""
    if len(tok) <= 3 or not tok.isascii():
        return tok
    if tok.endswith("ies") and len(tok) > 4:
        tok = tok[:-3] + "y"
    elif tok.endswith("sses"):
        tok = tok[:-2]
    elif tok.endswith(("ches", "shes", "xes", "zes")):
        tok = tok[:-2]
    elif tok.endswith("s") and not tok.endswith(("ss", "us", "is")):
        tok = tok[:-1]
    for suf in ("ing", "ed", "ly"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 3 and _has_vowel(tok[: -len(suf)]):
            tok = tok[: -len(suf)]
            if suf in ("ing", "ed") and len(tok) >= 3 and tok[-1] == tok[-2] and tok[-1] not in "lsz":
                tok = tok[:-1]
            break
    if tok.endswith("e") and len(tok) > 4:
        tok = tok[:-1]
    return tok


def stem(tok: str) -> str:
    return stem_arabic(tok) if is_arabic(tok) else stem_english(tok)


def is_indexable(norm: str) -> bool:
    if len(norm) < 2 or norm in STOP_WORDS:
        return False
    if norm.isdigit():
        return False
    return True


def index_terms(text: str) -> List[str]:
    """Stemmed terms used for the inverted index and for queries."""
    out: List[str] = []
    for _s, _e, surface in iter_tokens(text):
        n = norm_token(surface)
        if is_indexable(n):
            out.append(stem(n))
    return out


def concept_words(text: str) -> List[Tuple[str, str]]:
    """(stem, surface) pairs suitable for concept extraction (length >= 3, no stop words)."""
    out: List[Tuple[str, str]] = []
    for _s, _e, surface in iter_tokens(text):
        n = norm_token(surface)
        if len(n) >= 3 and is_indexable(n) and not any(ch.isdigit() for ch in n):
            out.append((stem(n), surface))
    return out


def concept_key(words: Iterable[str]) -> str:
    """Stable matching key for a phrase: stems joined by a space."""
    return " ".join(stem(norm_token(w)) for w in words if w)
