from __future__ import annotations

import re

from app.schemas import InputMode

_BIBTEX_START_RE = re.compile(r"@([a-zA-Z]+)\s*\{")
_NUMBERED_PREFIX_RE = re.compile(r"^\s*(?:\[\d+\]|\(\d+\)|\d+[.)])\s+")
_DOI_LINE_RE = re.compile(
    r"^\s*(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?10\.\d{4,9}/\S+\s*$", re.IGNORECASE
)
_ARXIV_LINE_RE = re.compile(
    r"^\s*(?:https?://arxiv\.org/(?:abs|pdf)/|arXiv:\s*)(?:\d{4}\.\d{4,5}|[a-z-]+/\d{7})(?:v\d+)?(?:\.pdf)?\s*$",
    re.IGNORECASE,
)
_NEW_ENTRY_START_RE = re.compile(
    r"^(?:[A-Z][A-Za-z'\-]+,\s+[A-Z]\.|"  # APA-style surname + initial
    r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?10\.\d{4,9}/|"  # DOI start
    r"(?:https?://arxiv\.org/|arXiv:\s*))",  # arXiv start
    re.IGNORECASE,
)
_CONTINUATION_START_RE = re.compile(
    r"^(?:[a-z]|https?://|doi:|arXiv:|pp\.|vol\.|no\.|In\b|Proceedings\b|Journal\b|\d+[\s–-]+\d+)",
    re.IGNORECASE,
)


def _split_bibtex_entries(text: str) -> tuple[list[str], list[str]]:
    """Split BibTeX entries using balanced brace scanning; preserve any non-BibTeX text."""
    entries: list[str] = []
    warnings: list[str] = []
    pos = 0
    length = len(text)

    while pos < length:
        match = _BIBTEX_START_RE.search(text, pos)
        if not match:
            remainder = text[pos:].strip()
            if remainder:
                warnings.append(
                    "Found trailing non-BibTeX text while parsing BibTeX; preserved as an entry."
                )
                entries.append(remainder)
            break

        leading = text[pos : match.start()].strip()
        if leading:
            warnings.append(
                "Found non-BibTeX text before a BibTeX entry; preserved as a separate entry."
            )
            entries.append(leading)

        brace_start = match.end() - 1
        depth = 0
        idx = brace_start
        in_quotes = False
        escaped = False
        while idx < length:
            ch = text[idx]
            if escaped:
                escaped = False
            elif ch == "\\" and in_quotes:
                escaped = True
            elif ch == '"' and depth >= 1:
                in_quotes = not in_quotes
            elif not in_quotes:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        idx += 1
                        break
            idx += 1

        entry_text = text[match.start() : idx].strip()
        if depth != 0:
            warnings.append(
                "Detected unclosed braces in BibTeX entry; preserved raw text for best-effort parsing."
            )
        if entry_text:
            entries.append(entry_text)
        pos = idx

    return entries, warnings


def _split_numbered_or_wrapped_block(block: str) -> tuple[list[str], list[str]]:
    """Split a block with no blank lines into numbered entries, identifier lines, or wrapped lines."""
    lines = [line.rstrip() for line in block.splitlines() if line.strip()]
    if not lines:
        return [], []
    if len(lines) == 1:
        return [lines[0].strip()], []

    warnings: list[str] = []

    # Check if numbered prefixes appear on multiple lines or the first line
    numbered_count = sum(1 for line in lines if _NUMBERED_PREFIX_RE.match(line))
    if numbered_count >= 2 or (numbered_count == 1 and _NUMBERED_PREFIX_RE.match(lines[0])):
        entries: list[str] = []
        current: list[str] = []
        for line in lines:
            if _NUMBERED_PREFIX_RE.match(line) and current:
                entries.append(" ".join(part.strip() for part in current))
                current = [line.strip()]
            else:
                current.append(line.strip())
        if current:
            entries.append(" ".join(part.strip() for part in current))
        return entries, warnings

    # Check if every line is a standalone DOI or arXiv identifier
    if all(_DOI_LINE_RE.match(line) or _ARXIV_LINE_RE.match(line) for line in lines):
        return [line.strip() for line in lines], warnings

    # Heuristic: decide whether lines are wrapped parts of one reference or separate references
    # If line 1 looks like a new entry and subsequent lines look like continuations, join them.
    independent_starts = sum(1 for line in lines[1:] if _NEW_ENTRY_START_RE.match(line.strip()))
    continuation_starts = sum(1 for line in lines[1:] if _CONTINUATION_START_RE.match(line.strip()))

    if independent_starts == len(lines) - 1 and continuation_starts == 0:
        warnings.append(
            "Segmented single-spaced lines as separate references because each line starts like a new citation."
        )
        return [line.strip() for line in lines], warnings

    if independent_starts > 0 and independent_starts >= continuation_starts:
        entries = []
        current = []
        for line in lines:
            stripped = line.strip()
            if current and _NEW_ENTRY_START_RE.match(stripped) and not _CONTINUATION_START_RE.match(stripped):
                entries.append(" ".join(current))
                current = [stripped]
            else:
                current.append(stripped)
        if current:
            entries.append(" ".join(current))
        if len(entries) > 1:
            warnings.append(
                "Segmented single-spaced lines into multiple references using citation start patterns; verify line boundaries."
            )
        return entries, warnings

    # Default: treat single-newline block as a single wrapped reference
    warnings.append(
        "Joined multiple lines without blank separators into one reference entry."
    )
    return [" ".join(line.strip() for line in lines)], warnings


def segment_references(raw_text: str, input_mode: InputMode = InputMode.auto) -> tuple[list[str], list[str]]:
    """
    Split user input into ordered individual reference strings while preserving content.
    Returns (entries, warnings).
    """
    cleaned = raw_text.strip()
    if not cleaned:
        return [], []

    warnings: list[str] = []

    if input_mode == InputMode.doi:
        lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
        if len(lines) > 1 and all(_DOI_LINE_RE.match(line) for line in lines):
            warnings.append("Multiple DOIs detected in DOI mode; split by line.")
            return lines, warnings
        if len(lines) > 1:
            warnings.append("Joined multi-line input in DOI mode into a single entry.")
            return [" ".join(lines)], warnings
        return [cleaned], warnings

    if input_mode == InputMode.title:
        lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
        if len(lines) > 1:
            blocks = [b.strip() for b in re.split(r"\n\s*\n", cleaned) if b.strip()]
            if len(blocks) > 1:
                warnings.append("Multiple paragraphs detected in Title mode; split by blank lines.")
                return [" ".join(l.strip() for l in b.splitlines() if l.strip()) for b in blocks], warnings
            return [" ".join(lines)], ["Joined multi-line title input into one entry."]
        return [cleaned], warnings

    if input_mode == InputMode.bibtex or (
        input_mode == InputMode.auto and _BIBTEX_START_RE.search(cleaned)
    ):
        entries, bib_warnings = _split_bibtex_entries(cleaned)
        return entries, bib_warnings

    # Raw list or auto mode: split by blank lines first
    blocks = [b.strip() for b in re.split(r"\n\s*\n+", cleaned) if b.strip()]
    all_entries: list[str] = []
    for block in blocks:
        block_entries, block_warnings = _split_numbered_or_wrapped_block(block)
        all_entries.extend(block_entries)
        warnings.extend(block_warnings)

    # Deduplicate warning messages while preserving order
    unique_warnings = list(dict.fromkeys(warnings))
    return all_entries, unique_warnings
