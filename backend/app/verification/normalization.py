from __future__ import annotations

import re
import unicodedata
from typing import Optional

_PARTICLES = {"van", "von", "de", "del", "della", "la", "le", "da", "dos", "das", "du", "el", "al"}
_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}

VENUE_ALIASES: dict[str, str] = {
    "neurips": "advances in neural information processing systems",
    "nips": "advances in neural information processing systems",
    "advances in neural information processing systems": "advances in neural information processing systems",
    "cvpr": "ieee conference on computer vision and pattern recognition",
    "ieee cvpr": "ieee conference on computer vision and pattern recognition",
    "ieee conference on computer vision and pattern recognition": "ieee conference on computer vision and pattern recognition",
    "ieee/cvf conference on computer vision and pattern recognition": "ieee conference on computer vision and pattern recognition",
    "iccv": "ieee international conference on computer vision",
    "ieee international conference on computer vision": "ieee international conference on computer vision",
    "eccv": "european conference on computer vision",
    "european conference on computer vision": "european conference on computer vision",
    "icml": "international conference on machine learning",
    "international conference on machine learning": "international conference on machine learning",
    "iclr": "international conference on learning representations",
    "international conference on learning representations": "international conference on learning representations",
    "acl": "annual meeting of the association for computational linguistics",
    "annual meeting of the association for computational linguistics": "annual meeting of the association for computational linguistics",
    "emnlp": "conference on empirical methods in natural language processing",
    "conference on empirical methods in natural language processing": "conference on empirical methods in natural language processing",
    "aaai": "aaai conference on artificial intelligence",
    "aaai conference on artificial intelligence": "aaai conference on artificial intelligence",
    "ijcai": "international joint conference on artificial intelligence",
    "international joint conference on artificial intelligence": "international joint conference on artificial intelligence",
    "kdd": "acm sigkdd international conference on knowledge discovery and data mining",
    "lancet": "the lancet",
    "the lancet": "the lancet",
    "sci rep": "scientific reports",
    "scientific reports": "scientific reports",
    "nature": "nature",
    "science": "science",
    "pnas": "proceedings of the national academy of sciences",
    "proceedings of the national academy of sciences": "proceedings of the national academy of sciences",
    "jmlr": "journal of machine learning research",
    "journal of machine learning research": "journal of machine learning research",
    "arxiv": "arxiv",
    "corr": "arxiv",
    "computing research repository": "arxiv",
}


def strip_diacritics(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def normalize_text(text: Optional[str]) -> str:
    if not text:
        return ""
    cleaned = strip_diacritics(unicodedata.normalize("NFKC", text)).lower()
    cleaned = cleaned.replace("\u2013", "-").replace("\u2014", "-")
    cleaned = re.sub(r"[-_/]+", " ", cleaned)
    cleaned = re.sub(r"[^\w\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_title(title: Optional[str]) -> str:
    return normalize_text(title)


def normalize_venue(venue: Optional[str]) -> str:
    if not venue:
        return ""
    cleaned = strip_diacritics(unicodedata.normalize("NFKC", venue)).lower()
    # Remove leading year like "2016 ieee conference..." and parenthesized acronyms "(cvpr)"
    no_year = re.sub(r"^\b(?:19|20)\d{2}\b\s*", "", cleaned).strip()
    paren_match = re.search(r"\(([a-z0-9/-]{2,12})\)", no_year)
    if paren_match:
        acronym = normalize_text(paren_match.group(1))
        if acronym in VENUE_ALIASES:
            return VENUE_ALIASES[acronym]
    base = normalize_text(re.sub(r"\([^)]*\)", "", no_year))
    if base in VENUE_ALIASES:
        return VENUE_ALIASES[base]
    full_norm = normalize_text(no_year)
    if full_norm in VENUE_ALIASES:
        return VENUE_ALIASES[full_norm]
    return base or full_norm


def parse_person_name(name: str) -> tuple[str, list[str]]:
    """
    Parse an author string into (normalized_surname, ordered_initials).
    Supports 'Surname, Initials', 'Given Middle Surname', and compound surnames.
    """
    cleaned = strip_diacritics(unicodedata.normalize("NFKC", name)).strip()
    cleaned = re.sub(r"[{}]", "", cleaned)
    if not cleaned:
        return "", []

    if "," in cleaned:
        parts = [p.strip() for p in cleaned.split(",") if p.strip()]
        surname_raw = parts[0]
        given_raw = " ".join(parts[1:]) if len(parts) > 1 else ""
        # Remove suffixes like Jr., III
        given_tokens = [
            tok.strip(".")
            for tok in re.split(r"[\s.]+", given_raw)
            if tok.strip(".") and tok.strip(".").lower() not in _SUFFIXES
        ]
        surname = normalize_text(surname_raw)
        initials = [tok[0].lower() for tok in given_tokens if tok]
        return surname, initials

    tokens = [tok.strip(".,") for tok in cleaned.split() if tok.strip(".,")]
    tokens = [tok for tok in tokens if tok.lower() not in _SUFFIXES]
    if not tokens:
        return "", []
    if len(tokens) == 1:
        return normalize_text(tokens[0]), []

    # Check if particle precedes surname (e.g., "J. van der Berg")
    surname_parts = [tokens[-1]]
    idx = len(tokens) - 2
    while idx >= 1 and tokens[idx].lower() in _PARTICLES:
        surname_parts.insert(0, tokens[idx])
        idx -= 1

    given_tokens = []
    for g in tokens[: idx + 1]:
        # Split stuck initials like "A.B." -> ["A", "B"]
        for sub in re.split(r"[.\-]+", g):
            if sub:
                given_tokens.append(sub)

    surname = normalize_text(" ".join(surname_parts))
    initials = [tok[0].lower() for tok in given_tokens if tok]
    return surname, initials


def has_et_al_indicator(raw_text: str, warnings: list[str]) -> bool:
    if re.search(r"\bet\s+al\.?\b", raw_text, re.IGNORECASE):
        return True
    return any("et al." in w.lower() for w in warnings)
