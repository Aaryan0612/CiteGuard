from __future__ import annotations

import re
from typing import Optional

import bibtexparser
from bibtexparser.bparser import BibTexParser

from app.schemas import InputMode, ParsedCitation

_DOI_URL_OR_PREFIX_RE = re.compile(
    r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)(10\.\d{4,9}/[^\s\"'<>]+)",
    re.IGNORECASE,
)
_BARE_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>]+)", re.IGNORECASE)
_ARXIV_URL_RE = re.compile(
    r"https?://arxiv\.org/(?:abs|pdf)/([a-z-]+/\d{7}|\d{4}\.\d{4,5})(v\d+)?(?:\.pdf)?",
    re.IGNORECASE,
)
_ARXIV_PREFIX_RE = re.compile(
    r"\barXiv:\s*([a-z-]+/\d{7}|\d{4}\.\d{4,5})(v\d+)?",
    re.IGNORECASE,
)
_NUMBER_PREFIX_RE = re.compile(r"^\s*(?:\[\d+\]|\(\d+\)|\d+[.)])\s+")
_YEAR_PARENS_RE = re.compile(r"\(((?:19|20)\d{2})[a-z]?\)\s*\.?")
_YEAR_STANDALONE_RE = re.compile(r"\b((?:19|20)\d{2})\b")
_QUOTED_TITLE_RE = re.compile(r"[\"\u201c]([^\"\u201d]{4,})[\"\u201d]")
_BIBTEX_ENTRY_RE = re.compile(r"^\s*@\w+\s*\{", re.DOTALL)


def _strip_trailing_doi_punctuation(doi: str) -> str:
    """Strip trailing punctuation while preserving balanced parentheses inside DOIs."""
    cleaned = doi.strip()
    while cleaned and cleaned[-1] in ".,;]}>\"'":
        cleaned = cleaned[:-1]
    while cleaned.endswith(")") and cleaned.count(")") > cleaned.count("("):
        cleaned = cleaned[:-1]
        while cleaned and cleaned[-1] in ".,;]}>\"'":
            cleaned = cleaned[:-1]
    return cleaned


def normalize_doi(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    text = raw.strip()
    match = _DOI_URL_OR_PREFIX_RE.search(text)
    if match:
        candidate = _strip_trailing_doi_punctuation(match.group(1))
        return candidate.lower() if candidate else None
    match = _BARE_DOI_RE.search(text)
    if match:
        candidate = _strip_trailing_doi_punctuation(match.group(1))
        return candidate.lower() if candidate else None
    return None


def extract_arxiv_id(raw: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    """Extract canonical arXiv ID (without version) and optional version suffix (e.g. 'v2')."""
    if not raw:
        return None, None
    text = raw.strip()
    for pattern in (_ARXIV_URL_RE, _ARXIV_PREFIX_RE):
        match = pattern.search(text)
        if match:
            arxiv_id = match.group(1).lower()
            version = match.group(2).lower() if match.group(2) else None
            return arxiv_id, version
    return None, None


def _clean_latex_braces(value: str) -> str:
    cleaned = re.sub(r"[{}]", "", value)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_authors_string(author_str: str) -> tuple[list[str], bool]:
    """
    Parse an author list string (BibTeX 'and', APA 'Surname, I., & Surname2, I2.',
    or IEEE 'I. Surname and I2. Surname2') preserving order, initials, particles, and suffixes.
    Returns (authors, has_et_al).
    """
    text = re.sub(r"\s+", " ", author_str).strip()
    if not text:
        return [], False

    has_et_al = False
    if re.search(r"\bet\s+al\.?\b", text, re.IGNORECASE):
        has_et_al = True
        text = re.sub(r",?\s*(?:&\s*)?\bet\s+al\.?", "", text, flags=re.IGNORECASE).strip()

    text = re.sub(r"[,\s&]+$", "", text).strip()
    if not text:
        return [], has_et_al

    # BibTeX or ' and ' separated
    if re.search(r"\s+and\s+", text, re.IGNORECASE):
        parts = [p.strip(" ,") for p in re.split(r"\s+and\s+", text, flags=re.IGNORECASE) if p.strip(" ,")]
        authors: list[str] = []
        initials_only_re = re.compile(r"^(?:[A-Z]\.(?:\s*[A-Z]\.)*|[A-Z]{1,3}|Jr\.?|Sr\.?|II|III|IV)$")
        for part in parts:
            subparts = [s.strip(" ,") for s in re.split(r"\s*&\s*", part) if s.strip(" ,")]
            for sub in subparts:
                if "," in sub:
                    comma_pieces = [c.strip() for c in sub.split(",") if c.strip()]
                    # If comma pieces look like "I. Surname, I2. Surname2" (each piece has >=2 words and none are just initials), split them
                    if len(comma_pieces) >= 2 and all(
                        " " in piece and not initials_only_re.match(piece) for piece in comma_pieces
                    ):
                        authors.extend(comma_pieces)
                        continue
                authors.append(sub)
        return authors, has_et_al

    # APA-style "Surname, I. B., Surname2, C., & Surname3, D."
    # Tokenize by comma and re-pair "Surname" + "Initials/Given" when a token looks like initials
    if "," in text:
        # Replace ", &" or " & " with a clear delimiter if initials precede it
        normalized = re.sub(r",\s*&\s*", ", ", text)
        normalized = re.sub(r"\s+&\s+", ", ", normalized)
        tokens = [t.strip() for t in normalized.split(",") if t.strip()]

        # Heuristic: pair "Surname" + "Initials/Given" when a token looks like initials
        # or a single-author MLA "Surname, Given" entry.
        initials_re = re.compile(r"^(?:[A-Z]\.(?:\s*[A-Z]\.)*|[A-Z]{1,3}|Jr\.?|Sr\.?|II|III|IV)$")
        given_name_re = re.compile(r"^[A-Z][a-z]{1,20}(?:\s+[A-Z]\.?)?$")
        paired: list[str] = []
        idx = 0
        while idx < len(tokens):
            tok = tokens[idx]
            if idx + 1 < len(tokens) and (
                initials_re.match(tokens[idx + 1])
                or (
                    len(tokens) == 2
                    and " " not in tok
                    and given_name_re.match(tokens[idx + 1])
                )
            ):
                surname = tok
                given = tokens[idx + 1]
                idx += 2
                # Check for suffix like Jr.
                if idx < len(tokens) and re.match(r"^(?:Jr\.?|Sr\.?|II|III|IV)$", tokens[idx]):
                    paired.append(f"{surname}, {given}, {tokens[idx]}")
                    idx += 1
                else:
                    paired.append(f"{surname}, {given}")
            else:
                paired.append(tok)
                idx += 1

        # If pairing produced multiple authors or one valid "Surname, Initials", return it
        if paired:
            return paired, has_et_al

    # Split on '&'
    if "&" in text:
        return [p.strip(" ,") for p in text.split("&") if p.strip(" ,")], has_et_al

    return [text], has_et_al


def _parse_bibtex(raw_text: str) -> ParsedCitation:
    warnings: list[str] = []
    parser = BibTexParser(common_strings=True)
    parser.ignore_nonstandard_types = False
    try:
        bib_db = bibtexparser.loads(raw_text, parser=parser)
    except Exception as exc:
        warnings.append(f"BibTeX parser failed ({exc}); falling back to regex heuristics.")
        return _parse_free_text(raw_text, warnings)

    if not bib_db.entries:
        warnings.append("No valid BibTeX entry found; falling back to free-text extraction.")
        return _parse_free_text(raw_text, warnings)

    entry = bib_db.entries[0]
    pub_type = entry.get("ENTRYTYPE")
    title = _clean_latex_braces(entry["title"]) if entry.get("title") else None

    authors: list[str] = []
    if entry.get("author"):
        raw_auth = _clean_latex_braces(entry["author"])
        authors, has_et_al = _parse_authors_string(raw_auth)
        if has_et_al:
            warnings.append("Author list contains 'et al.'; remaining co-authors are omitted.")
    elif entry.get("editor"):
        raw_ed = _clean_latex_braces(entry["editor"])
        authors, _ = _parse_authors_string(raw_ed)

    year: Optional[int] = None
    if entry.get("year"):
        y_match = _YEAR_STANDALONE_RE.search(str(entry["year"]))
        if y_match:
            year = int(y_match.group(1))
        else:
            warnings.append(f"Could not parse BibTeX year '{entry['year']}'.")

    venue_raw = entry.get("journal") or entry.get("booktitle") or entry.get("publisher")
    venue = _clean_latex_braces(venue_raw) if venue_raw else None

    doi = normalize_doi(entry.get("doi")) or normalize_doi(entry.get("url"))
    arxiv_id, _ = extract_arxiv_id(
        " ".join(filter(None, [entry.get("eprint"), entry.get("url"), entry.get("journal"), entry.get("note")]))
    )
    if not arxiv_id and entry.get("archiveprefix", "").lower() == "arxiv" and entry.get("eprint"):
        arxiv_id = entry["eprint"].strip().lower()

    if not title:
        warnings.append("BibTeX entry is missing a title field.")

    return ParsedCitation(
        raw_text=raw_text,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        doi=doi,
        arxiv_id=arxiv_id,
        publication_type=pub_type,
        extraction_method="deterministic",
        extraction_warnings=warnings,
    )


def _clean_venue(venue_segment: str) -> Optional[str]:
    v = venue_segment.strip(" .,;:")
    if not v:
        return None
    # Strip trailing volume/issue/page numbers like ", 13, 14045" or ", 351(9103), 637–641" or ", 770–778"
    v = re.sub(r",\s*(?:vol\.?\s*)?\d+(?:\s*\([^)]+\))?(?:\s*,\s*(?:pp\.?\s*)?[\d–-]+)?\s*$", "", v, flags=re.IGNORECASE)
    v = re.sub(r",\s*(?:pp\.?\s*)?[\d]+\s*[–-]\s*[\d]+\s*$", "", v, flags=re.IGNORECASE)
    v = re.sub(r"\b(?:pp\.?\s*)?\d+\s*[–-]\s*\d+\s*$", "", v, flags=re.IGNORECASE)
    # Strip trailing standalone year or page number
    v = re.sub(r",\s*(?:19|20)\d{2}\s*$", "", v)
    v = v.strip(" .,;:")
    return v or None


def _strip_identifiers_from_text(text: str) -> str:
    cleaned = _DOI_URL_OR_PREFIX_RE.sub("", text)
    cleaned = _ARXIV_URL_RE.sub("", cleaned)
    cleaned = _ARXIV_PREFIX_RE.sub("", cleaned)
    # Also remove bare URLs remaining
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip(" .,;")


def _parse_free_text(raw_text: str, initial_warnings: Optional[list[str]] = None) -> ParsedCitation:
    warnings = list(initial_warnings or [])

    # Extract identifiers from full raw text first
    doi = normalize_doi(raw_text)
    arxiv_id, arxiv_version = extract_arxiv_id(raw_text)
    if arxiv_version:
        warnings.append(f"Detected arXiv version suffix '{arxiv_version}' in reference.")

    # Remove leading reference number like [1] or 1.
    body = _NUMBER_PREFIX_RE.sub("", raw_text.strip(), count=1).strip()

    # Check if the input is purely a DOI or arXiv identifier
    stripped_of_ids = _strip_identifiers_from_text(body)
    if (doi or arxiv_id) and not stripped_of_ids:
        pub_type = "preprint" if arxiv_id and not doi else None
        return ParsedCitation(
            raw_text=raw_text,
            title=None,
            authors=[],
            year=None,
            venue=None,
            doi=doi,
            arxiv_id=arxiv_id,
            publication_type=pub_type,
            extraction_method="deterministic",
            extraction_warnings=warnings,
        )

    # Work on text without trailing DOI/arXiv URLs for bibliographic field extraction
    bib_text = stripped_of_ids if stripped_of_ids else body

    authors: list[str] = []
    title: Optional[str] = None
    year: Optional[int] = None
    venue: Optional[str] = None
    pub_type: Optional[str] = "preprint" if (arxiv_id and not doi) else None

    # Pattern 1: Quoted title (IEEE or MLA)
    quoted_match = _QUOTED_TITLE_RE.search(bib_text)
    if quoted_match:
        title = quoted_match.group(1).strip(" .,")
        before_quote = bib_text[: quoted_match.start()].strip(" .,")
        after_quote = bib_text[quoted_match.end() :].strip(" .,")

        if before_quote:
            # Check if year is in before_quote (MLA or Author (Year) "Title")
            ym = _YEAR_PARENS_RE.search(before_quote)
            if ym:
                year = int(ym.group(1))
                before_quote = before_quote[: ym.start()].strip(" .,")
            authors, has_et_al = _parse_authors_string(before_quote)
            if has_et_al:
                warnings.append("Author list contains 'et al.'; remaining co-authors are omitted.")

        if after_quote:
            # Extract year from after_quote
            ym_parens = _YEAR_PARENS_RE.search(after_quote)
            if ym_parens and year is None:
                year = int(ym_parens.group(1))
                after_quote = (after_quote[: ym_parens.start()] + " " + after_quote[ym_parens.end() :]).strip()
            else:
                ym_any = list(_YEAR_STANDALONE_RE.finditer(after_quote))
                if ym_any and year is None:
                    year = int(ym_any[-1].group(1))
                    after_quote = after_quote[: ym_any[-1].start()].strip(" .,")
            venue = _clean_venue(after_quote)

        return ParsedCitation(
            raw_text=raw_text,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            doi=doi,
            arxiv_id=arxiv_id,
            publication_type=pub_type,
            extraction_method="deterministic",
            extraction_warnings=warnings,
        )

    # Pattern 2: APA style with "(YYYY)."
    year_match = _YEAR_PARENS_RE.search(bib_text)
    if year_match:
        year = int(year_match.group(1))
        before_year = bib_text[: year_match.start()].strip(" ,")
        after_year = bib_text[year_match.end() :].strip()

        if before_year:
            # Check if before_year looks like a title (e.g. "Deep Residual Learning for Image Recognition (2016).")
            # vs authors ("Vaswani, A., & Smith, J.")
            looks_like_authors = (
                "," in before_year
                or "&" in before_year
                or bool(re.search(r"\bet\s+al\.?\b", before_year, re.IGNORECASE))
                or bool(re.search(r"\b[A-Z]\.", before_year))
            )
            if looks_like_authors:
                authors, has_et_al = _parse_authors_string(before_year)
                if has_et_al:
                    warnings.append("Author list contains 'et al.'; remaining co-authors are omitted.")
            elif not after_year:
                # e.g., "Deep Residual Learning for Image Recognition (2016)."
                title = before_year
                warnings.append("Authors omitted before publication year; treated leading text as title.")
            else:
                authors, has_et_al = _parse_authors_string(before_year)
                if has_et_al:
                    warnings.append("Author list contains 'et al.'; remaining co-authors are omitted.")

        if after_year:
            # Split title from venue at sentence boundary (period followed by space/capital or end)
            # Avoid splitting on abbreviations like "U.S." or single initials if possible
            parts = re.split(r"(?<!\b[A-Z])\.\s+", after_year, maxsplit=1)
            title = parts[0].strip(" .")
            if len(parts) > 1 and parts[1].strip():
                venue = _clean_venue(parts[1])
        elif not title:
            warnings.append("Could not separate title after publication year.")

        return ParsedCitation(
            raw_text=raw_text,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            doi=doi,
            arxiv_id=arxiv_id,
            publication_type=pub_type,
            extraction_method="deterministic",
            extraction_warnings=warnings,
        )

    # Pattern 3: No parenthesized year — e.g. incomplete citations with authors + title, or plain title
    # Find the boundary after the final author initial ("I.") or "et al." where the title starts.
    author_end_idx: Optional[int] = None
    for m in re.finditer(r"(?:\b[A-Z]\.|et al\.)\s+(?=(?:[A-Z][a-z]+|[A-Z]{2,}|A\s|I\s))", bib_text):
        prefix = bib_text[: m.start()].strip()
        if "," in prefix or "&" in prefix or "et al" in bib_text[: m.end()].lower():
            # Verify the remaining text looks like a substantial title
            candidate_rest = bib_text[m.end() :].strip(" .")
            if len(candidate_rest) >= 6:
                author_end_idx = m.end()
                # Take the first valid boundary after the author block if rest has no author conjunctions
                if not re.match(r"^(?:and\b|&|[A-Z]\.)", candidate_rest):
                    break

    if author_end_idx is not None:
        authors_raw = bib_text[:author_end_idx].strip()
        rest = bib_text[author_end_idx:].strip(" .")
        authors, has_et_al = _parse_authors_string(authors_raw)
        if has_et_al:
            warnings.append("Author list contains 'et al.'; remaining co-authors are omitted.")
        # Check if rest contains a period separating title and venue
        parts = re.split(r"\.\s+", rest, maxsplit=1)
        title = parts[0].strip(" .")
        if len(parts) > 1:
            venue_cand = _clean_venue(parts[1])
            if venue_cand:
                venue = venue_cand
        warnings.append("Publication year was not found in the reference text.")
        return ParsedCitation(
            raw_text=raw_text,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            doi=doi,
            arxiv_id=arxiv_id,
            publication_type=pub_type,
            extraction_method="deterministic",
            extraction_warnings=warnings,
        )

    # Pattern 4: Plain title (or unstructured single string)
    title = bib_text.strip(" .") or None
    if title:
        if len(title.split()) <= 2 and not doi and not arxiv_id:
            warnings.append("Very short input; extraction may be insufficient for reliable matching.")
        else:
            warnings.append("Parsed as plain title or unstructured reference; authors/year/venue were not separated.")
    else:
        warnings.append("Could not extract bibliographic fields from input.")

    return ParsedCitation(
        raw_text=raw_text,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        doi=doi,
        arxiv_id=arxiv_id,
        publication_type=pub_type,
        extraction_method="deterministic",
        extraction_warnings=warnings,
    )


def parse_citation_deterministic(
    raw_text: str, input_mode: InputMode = InputMode.auto
) -> ParsedCitation:
    """Parse a single citation entry deterministically while preserving raw_text verbatim."""
    stripped = raw_text.strip()
    if not stripped:
        return ParsedCitation(
            raw_text=raw_text,
            extraction_method="deterministic",
            extraction_warnings=["Empty reference entry."],
        )

    if input_mode == InputMode.doi:
        doi = normalize_doi(stripped)
        warnings = [] if doi else ["Input mode was DOI, but no valid DOI pattern (10.xxxx/...) was detected."]
        return ParsedCitation(
            raw_text=raw_text,
            doi=doi,
            extraction_method="deterministic",
            extraction_warnings=warnings,
        )

    if input_mode == InputMode.title:
        return ParsedCitation(
            raw_text=raw_text,
            title=stripped.rstrip("."),
            extraction_method="deterministic",
            extraction_warnings=["Parsed in title-only mode; authors, year, venue, and identifiers were not extracted."],
        )

    if input_mode == InputMode.bibtex or _BIBTEX_ENTRY_RE.match(stripped):
        return _parse_bibtex(raw_text)

    return _parse_free_text(raw_text)
