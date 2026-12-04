from __future__ import annotations

import re
from typing import Optional

from app.providers.base import CandidateBiblio, strip_retraction_title_prefix
from app.schemas import CandidateRecord, FormattedCitations


def _clean_title_for_citation(title: str) -> str:
    clean_title, _ = strip_retraction_title_prefix(title)
    return clean_title.rstrip(".")


def _normalize_pages_en_dash(pages: str) -> str:
    return re.sub(r"\s*[-–—]+\s*", "–", pages.strip())


def _normalize_pages_bibtex(pages: str) -> str:
    return re.sub(r"\s*[-–—]+\s*", "--", pages.strip())


def _split_author_name(name: str) -> tuple[str, list[str]]:
    cleaned = re.sub(r"\s+", " ", name.strip())
    if not cleaned:
        return "", []
    if "," in cleaned:
        parts = [p.strip() for p in cleaned.split(",") if p.strip()]
        surname = parts[0]
        given_parts = [g for g in re.split(r"[\s.]+", " ".join(parts[1:])) if g]
        return surname, given_parts
    tokens = [t.strip(".") for t in cleaned.split() if t.strip(".")]
    if len(tokens) == 1:
        return tokens[0], []
    return tokens[-1], tokens[:-1]


def _format_apa_author(name: str) -> str:
    surname, given = _split_author_name(name)
    if not surname:
        return name
    if not given:
        return surname
    initials = " ".join(f"{g[0].upper()}." for g in given if g)
    return f"{surname}, {initials}" if initials else surname


def _format_ieee_author(name: str) -> str:
    surname, given = _split_author_name(name)
    if not surname:
        return name
    if not given:
        return surname
    initials = " ".join(f"{g[0].upper()}." for g in given if g)
    return f"{initials} {surname}" if initials else surname


def _format_bibtex_key(cand: CandidateRecord) -> str:
    first_sur = "citeguard"
    if cand.authors:
        sur, _ = _split_author_name(cand.authors[0])
        clean_sur = re.sub(r"[^a-zA-Z0-9]", "", sur).lower()
        if clean_sur:
            first_sur = clean_sur
    year = str(cand.year) if cand.year else "nd"
    first_word = ""
    for word in re.findall(r"[a-zA-Z0-9]+", cand.title.lower()):
        if word not in {"a", "an", "the", "on", "of", "in", "for", "and"}:
            first_word = word
            break
    return f"{first_sur}{year}{first_word}"


def format_apa(
    cand: CandidateRecord,
    biblio: Optional[CandidateBiblio] = None,
) -> Optional[str]:
    if not cand.title:
        return None
    parts: list[str] = []
    if cand.authors:
        formatted = [_format_apa_author(a) for a in cand.authors[:20]]
        if len(formatted) == 1:
            parts.append(formatted[0])
        elif len(formatted) <= 20:
            parts.append(", ".join(formatted[:-1]) + ", & " + formatted[-1])
        else:
            parts.append(", ".join(formatted[:19]) + ", ... " + formatted[-1])
    if cand.year:
        parts.append(f"({cand.year}).")
    else:
        parts.append("(n.d.).")

    title_clean = _clean_title_for_citation(cand.title)
    parts.append(f"{title_clean}.")

    volume = biblio.volume if biblio else None
    issue = biblio.issue if biblio else None
    pages = biblio.pages if biblio else None
    article_number = biblio.article_number if biblio else None

    if cand.venue:
        pub_lower = (cand.publication_type or "").lower()
        is_journal = (
            "journal" in pub_lower
            or pub_lower == "article"
            or bool(volume or issue or article_number)
        ) and "proceedings" not in pub_lower and "conference" not in pub_lower

        venue_segments = [cand.venue.rstrip(".")]
        if volume and issue:
            venue_segments.append(f"{volume}({issue})")
        elif volume:
            venue_segments.append(volume)

        if article_number:
            venue_segments.append(f"Article {article_number}")
        elif pages:
            norm_pages = _normalize_pages_en_dash(pages)
            venue_segments.append(norm_pages if is_journal else f"pp. {norm_pages}")

        parts.append(", ".join(venue_segments) + ".")

    if cand.doi:
        parts.append(f"https://doi.org/{cand.doi}")
    elif cand.arxiv_id:
        parts.append(f"https://arxiv.org/abs/{cand.arxiv_id}")
    elif cand.url:
        parts.append(cand.url)

    return " ".join(parts)


def format_ieee(
    cand: CandidateRecord,
    biblio: Optional[CandidateBiblio] = None,
) -> Optional[str]:
    if not cand.title:
        return None
    parts: list[str] = []
    if cand.authors:
        formatted = [_format_ieee_author(a) for a in cand.authors]
        if len(formatted) == 1:
            parts.append(formatted[0] + ",")
        elif len(formatted) == 2:
            parts.append(f"{formatted[0]} and {formatted[1]},")
        elif len(formatted) <= 6:
            parts.append(", ".join(formatted[:-1]) + ", and " + formatted[-1] + ",")
        else:
            parts.append(f"{formatted[0]} et al.,")

    title_clean = _clean_title_for_citation(cand.title)
    parts.append(f'"{title_clean},"')

    volume = biblio.volume if biblio else None
    issue = biblio.issue if biblio else None
    pages = biblio.pages if biblio else None
    article_number = biblio.article_number if biblio else None

    if cand.venue:
        parts.append(f"{cand.venue.rstrip(',')},")
        if volume:
            parts.append(f"vol. {volume},")
        if issue:
            parts.append(f"no. {issue},")
        if article_number:
            parts.append(f"Art. no. {article_number},")
        elif pages:
            norm_pages = _normalize_pages_en_dash(pages)
            page_prefix = "pp." if "–" in norm_pages else "p."
            parts.append(f"{page_prefix} {norm_pages},")

    has_locator_id = bool(cand.doi or cand.arxiv_id)
    if cand.year:
        parts.append(f"{cand.year}," if (has_locator_id and (volume or issue or pages or article_number)) else f"{cand.year}.")
    if cand.doi:
        parts.append(f"doi: {cand.doi}.")
    elif cand.arxiv_id:
        parts.append(f"arXiv:{cand.arxiv_id}.")

    return " ".join(parts)


def format_bibtex(
    cand: CandidateRecord,
    biblio: Optional[CandidateBiblio] = None,
) -> Optional[str]:
    if not cand.title:
        return None
    entry_type = "article"
    pub_lower = (cand.publication_type or "").lower()
    if "proceedings" in pub_lower or "conference" in pub_lower:
        entry_type = "inproceedings"
    elif "book" in pub_lower:
        entry_type = "book"
    elif "preprint" in pub_lower or (cand.arxiv_id and not cand.doi):
        entry_type = "misc"

    clean_title = _clean_title_for_citation(cand.title)
    key = _format_bibtex_key(cand.model_copy(update={"title": clean_title}))
    lines = [f"@{entry_type}{{{key},"]
    lines.append(f"  title = {{{clean_title}}},")
    if cand.authors:
        lines.append(f"  author = {{{' and '.join(cand.authors)}}},")
    if cand.year:
        lines.append(f"  year = {{{cand.year}}},")
    if cand.venue:
        venue_field = "booktitle" if entry_type == "inproceedings" else "journal"
        lines.append(f"  {venue_field} = {{{cand.venue}}},")
    if biblio:
        if biblio.volume:
            lines.append(f"  volume = {{{biblio.volume}}},")
        if biblio.issue:
            lines.append(f"  number = {{{biblio.issue}}},")
        if biblio.pages:
            lines.append(f"  pages = {{{_normalize_pages_bibtex(biblio.pages)}}},")
        if biblio.article_number:
            lines.append(f"  eid = {{{biblio.article_number}}},")
    if cand.doi:
        lines.append(f"  doi = {{{cand.doi}}},")
    if cand.arxiv_id:
        lines.append(f"  eprint = {{{cand.arxiv_id}}},")
        lines.append("  archivePrefix = {arXiv},")
    if cand.url:
        lines.append(f"  url = {{{cand.url}}},")
    lines.append("}")
    return "\n".join(lines)


def format_corrected_citations(
    cand: CandidateRecord,
    biblio: Optional[CandidateBiblio] = None,
) -> FormattedCitations:
    return FormattedCitations(
        apa=format_apa(cand, biblio=biblio),
        ieee=format_ieee(cand, biblio=biblio),
        bibtex=format_bibtex(cand, biblio=biblio),
    )
