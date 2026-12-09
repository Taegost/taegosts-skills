#!/usr/bin/env python3
"""Shared grammar for the KTD heading contract.

The single implementation of the plan-sections.md "Key Technical
Decisions (KTDs)" heading grammar, consumed by scripts/extract-ktds.py
(the extractor) and scripts/validate-ktd-format.py (the validation gate)
so both tools accept and reject identically by construction — two
independent parsers of one contract are the drift machine this module
exists to prevent. It provides:

- fence-aware line iteration: lines inside fenced code blocks (``` or
  ~~~ fences) are content, never structure — they never terminate the
  Key Technical Decisions section, never start or bound entries, and are
  never classified as legacy-shaped or unrecognized;
- Key Technical Decisions section discovery (`find_ktd_section`),
  H2-pinned and fence-aware;
- KTD H3 heading parsing (`### KTDn. Title` — no marker slot exists);
- document-wide D-entry H4 heading parsing
  (`#### <prefix>.D<m>. Title`, struck-through superseded headings, and
  the `**Status:**` first line carrying the superseded_by pointer);
- reserved-shape classification of section content (legacy-shaped
  non-heading entries);
- `parse_document()`, a single pass assembling KTD records (whole-body
  spec, reserved-shape spans excepted), D-entry records, and
  classification warnings with 1-based line positions.

This module is a library, not a CLI. Importers add this file's directory
to sys.path before importing, mirroring how update-indexes.py imports
index_common from scripts/lib/.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

# Warning kinds emitted by the grammar. The extractor's empty-section
# warning is extractor policy (the validator treats intro-only sections
# as clean), so it is not produced here.
KIND_LEGACY_SHAPED = "legacy-shaped"
KIND_UNRECOGNIZED = "unrecognized-content"
KIND_MALFORMED_HEADING = "malformed-heading"
KIND_DANGLING_PARENT = "dangling-parent"
# A second non-fenced Key Technical Decisions H2 (U3.D5): the duplicate
# still terminates the first section, but it is reported, never silent.
KIND_DUPLICATE_SECTION = "duplicate-ktd-section"

# Any ATX heading: up to three leading spaces (CommonMark; four or
# more is an indented code block, never a heading — U3.D4), then 1-6
# hashes, then whitespace or end of line.
HEADING_PATTERN = re.compile(r"^ {0,3}(#{1,6})(?:\s+(.*))?$")

# The Key Technical Decisions section heading: exactly H2.
KTD_SECTION_HEADING_PATTERN = re.compile(r"^ {0,3}##\s+Key Technical Decisions\s*$")

# A conforming KTD H3 heading: `### KTDn. Title`. The ID-separating
# period is required, followed by whitespace, then a non-empty title
# (which may end in a period when its own punctuation calls for it).
KTD_HEADING_PATTERN = re.compile(r"^ {0,3}###\s+KTD(\d+)\.\s+(\S.*)$")

# A heading that looks like a KTD H3 attempt (`### KTD...`) but fails
# the grammar above: missing title, non-`KTD<n>` ID (e.g. the retired
# hyphenated form). Marker-bearing headings are deliberately excluded
# here — the marker makes them unrecognized content, not malformed
# attempts (the marker scheme is removed entirely; markers are inert
# text until a conversion pass rewrites them).
KTD_HEADING_ATTEMPT_PATTERN = re.compile(r"^ {0,3}###\s+KTD")

# A marker-bearing KTD heading attempt: a `[` marker slot between the ID
# and the title (pre-removal authoring).
MARKER_BEARING_HEADING_PATTERN = re.compile(r"^ {0,3}###\s+KTD\d*\s*\[")

# A D-entry H4 heading: `#### <prefix>.D<m>. Title`, tolerating any
# word-shaped prefix (KTD1, Requirements, Global, U3, Units, ...).
# Superseded entries carry struck-through headings
# (`#### ~~KTD2.D1.~~ Old ruling`); the strike may wrap either side of
# the ID-and-period.
DENTRY_HEADING_PATTERN = re.compile(
    r"^ {0,3}####\s+(~~)?([A-Za-z0-9][A-Za-z0-9_-]*)\.D(\d+)\.(~~)?\s+(\S.*)$"
)

# The `**Status:**` first line of a D-entry body, and the superseded
# form carrying the replacement pointer.
STATUS_LINE_PATTERN = re.compile(r"^\*\*Status:\*\*\s+(.+)$")
SUPERSEDED_STATUS_PATTERN = re.compile(
    r"^superseded\s+by\s+([A-Za-z0-9][A-Za-z0-9_.-]*)"
)

# The reserved legacy-entry shape, applied after stripping leading
# markers to a fixpoint — any combination of list (`- `/`* `), bold
# (`**`), and ordered-list markers (1-9 digits then `.` or `)` — U3.D3,
# any order, U3.D6): the first
# content token is `KTD<n>` immediately followed by a separator (`.`,
# `:`, `—`) and then whitespace, a closing bold marker, or end of line.
# The retired hyphenated ID (`KTD-<n>`) is the same reserved shape
# (U3.D2): both are non-heading-form KTD content under R9/R11, never
# ordinary prose. A `KTD<n>.D<m>` (or `KTD-<n>.D<m>`) reference is NOT
# this shape — the separator is followed by more ID text, not
# whitespace.
_LIST_MARKER_PREFIX = re.compile(r"^[-*]\s+")
_BOLD_MARKER_PREFIX = re.compile(r"^\*\*")
_ORDERED_LIST_MARKER_PREFIX = re.compile(r"^\d{1,9}[.)]\s+")
RESERVED_SHAPE_PATTERN = re.compile(r"^KTD-?\d+[.:—](?=\s|\*\*|$)")

# A marker-slot content line (pre-removal authoring): after the same
# list/bold/ordered strip (U3.D2, U3.D3), `KTD<n>` followed by
# whitespace and a `[` marker — the content-line sibling of
# MARKER_BEARING_HEADING_PATTERN (U3.D2).
MARKER_SLOT_CONTENT_PATTERN = re.compile(r"^KTD-?\d*\s*\[")

# A KTD-prefixed D-entry parent (`KTD<n>`); only such parents can dangle.
KTD_PARENT_PATTERN = re.compile(r"^KTD\d+$")

# Fence markers: 0-3 leading spaces, then three or more backticks or
# tildes. Backtick fences may carry an info string (no backticks in it).
_FENCE_OPEN_PATTERN = re.compile(r"^ {0,3}(`{3,}|~{3,})")


@dataclass(frozen=True)
class LineInfo:
    """One source line with its fenced-code-block state resolved."""

    lineno: int  # 1-based
    text: str    # line content, no trailing newline
    in_fence: bool


@dataclass(frozen=True)
class SectionSpan:
    """The located Key Technical Decisions section.

    start_lineno is the first body line after the section heading;
    end_lineno is the exclusive upper bound — the 1-based line number of
    the non-fenced H1/H2 heading that terminates the section, or one
    past the last line when the section runs to end of document.
    """

    heading_lineno: int
    start_lineno: int
    end_lineno: int
    text: str


@dataclass
class Ktd:
    """A conforming KTD H3 entry found inside the KTD section."""

    id: str
    title: str
    lineno: int
    heading_text: str
    spec: str = ""


@dataclass
class Dentry:
    """A D-entry H4 found anywhere in the document."""

    id: str
    parent: str
    title: str
    lineno: int
    struck: bool = False
    status: str = "active"
    superseded_by: str | None = None


@dataclass
class ContractWarning:
    """A non-contract-content finding with its 1-based position."""

    kind: str
    lineno: int
    excerpt: str


@dataclass
class DocumentParse:
    """The full grammar-level parse of one plan document."""

    section: SectionSpan | None
    ktds: list[Ktd] = field(default_factory=list)
    dentries: list[Dentry] = field(default_factory=list)
    # KTD H3 ids found anywhere in the document (extraction is
    # section-scoped; dangling-parent existence checks are not).
    ktd_ids: set[str] = field(default_factory=set)
    warnings: list[ContractWarning] = field(default_factory=list)


def _opening_fence(line: str) -> tuple[str, int] | None:
    """Return (fence_char, fence_length) when the line opens a fence."""
    match = _FENCE_OPEN_PATTERN.match(line)
    if not match:
        return None
    fence = match.group(1)
    # A backtick fence's info string may not contain backticks.
    if fence[0] == "`" and "`" in line[match.end():]:
        return None
    return fence[0], len(fence)


def _closing_fence(line: str, fence_char: str, fence_len: int) -> bool:
    """True when the line closes the currently open fence."""
    pattern = (rf"^ {{0,3}}{re.escape(fence_char)}"
               rf"{{{fence_len},}}\s*$")
    return re.match(pattern, line) is not None


def iter_lines(content: str, first_lineno: int = 1) -> Iterator[LineInfo]:
    """Iterate lines fence-aware: track ``` and ~~~ fenced code blocks.

    Fenced lines (including the opening and closing fence lines) are
    yielded with in_fence=True: they are content of the enclosing spec,
    never section structure, never entry headings, never classifiable.
    """
    in_fence = False
    fence_char = ""
    fence_len = 0
    for offset, line in enumerate(content.splitlines()):
        lineno = first_lineno + offset
        if in_fence:
            yield LineInfo(lineno, line, True)
            if _closing_fence(line, fence_char, fence_len):
                in_fence = False
            continue
        opened = _opening_fence(line)
        if opened:
            fence_char, fence_len = opened
            in_fence = True
            yield LineInfo(lineno, line, True)
            continue
        yield LineInfo(lineno, line, False)


def parse_heading(text: str) -> tuple[int, str] | None:
    """Parse an ATX heading line.

    Returns (level, title-with-hashes-stripped), or None when the line
    is not a heading. The title may be empty (a bare `###` line).
    """
    match = HEADING_PATTERN.match(text)
    if not match:
        return None
    return len(match.group(1)), (match.group(2) or "").strip()


def parse_ktd_heading(text: str) -> tuple[str, str] | None:
    """Parse a conforming KTD H3 heading line `### KTDn. Title`.

    Returns (id, title) — e.g. ("KTD1", "Retry policy") — or None when
    the line does not match the grammar. Marker-bearing and titleless
    headings do not match.
    """
    match = KTD_HEADING_PATTERN.match(text)
    if not match:
        return None
    return f"KTD{match.group(1)}", match.group(2).strip()


def parse_dentry_heading(text: str, lineno: int = 0) -> Dentry | None:
    """Parse a D-entry H4 heading line `#### <prefix>.D<m>. Title`.

    Tolerates non-KTD prefixes and struck-through (superseded) headings.
    Returns a Dentry with status "active" (the `**Status:**` first body
    line, parsed separately, upgrades it), or None when the line is not
    D-entry-shaped.
    """
    match = DENTRY_HEADING_PATTERN.match(text)
    if not match:
        return None
    struck_open, parent, seq, struck_close, title = match.groups()
    return Dentry(
        id=f"{parent}.D{seq}",
        parent=parent,
        title=title.strip(),
        lineno=lineno,
        struck=bool(struck_open or struck_close),
    )


def parse_status_line(text: str) -> tuple[str, str | None] | None:
    """Parse a D-entry `**Status:**` line.

    Returns (status_kind, superseded_by) — e.g. ("superseded",
    "KTD2.D2") from `**Status:** superseded by KTD2.D2 (subject)` — or
    None when the line is not a Status line. Status kinds other than
    superseded are normalized to the Status value's first word.
    """
    match = STATUS_LINE_PATTERN.match(text)
    if not match:
        return None
    value = match.group(1).strip()
    superseded = SUPERSEDED_STATUS_PATTERN.match(value)
    if superseded:
        return "superseded", superseded.group(1)
    words = value.split()
    return (words[0].lower() if words else "status"), None


def classify_content_line(text: str) -> str | None:
    """Classify a non-heading, non-fenced line inside the KTD section.

    Returns KIND_LEGACY_SHAPED when the line's first content token —
    after stripping leading markers to a fixpoint: any combination of
    list markers (`-`/`*`), bold markers (`**`), and ordered-list
    markers (`1.`/`2)`, U3.D3) in any order (U3.D6) — is `KTD<n>` (or
    the retired hyphenated `KTD-<n>`) immediately followed by a
    separator (`.`, `:`, `—`) and then whitespace, a closing bold
    marker, or end of line, or by whitespace and a `[` marker slot
    (pre-removal authoring, U3.D2). A `KTD<n>.D<m>` reference is not
    the reserved shape. Returns None for ordinary intro/spec prose.
    """
    rest = text.lstrip()
    # One marker of each kind per round, repeated to a fixpoint, so
    # compounds in any order (`1. **KTD-3: …**`, `**1. KTD-3: …**`,
    # `- **1. KTD5:** …`) all reach the ID token (U3.D6). Each
    # continuing round removes at least one character, so the loop
    # terminates.
    while True:
        stripped = _LIST_MARKER_PREFIX.sub("", rest, count=1)
        stripped = _ORDERED_LIST_MARKER_PREFIX.sub("", stripped, count=1)
        stripped = _BOLD_MARKER_PREFIX.sub("", stripped, count=1)
        if stripped == rest:
            break
        rest = stripped
    if (RESERVED_SHAPE_PATTERN.match(rest)
            or MARKER_SLOT_CONTENT_PATTERN.match(rest)):
        return KIND_LEGACY_SHAPED
    return None


def find_ktd_section_span(content: str) -> SectionSpan | None:
    """Locate the `## Key Technical Decisions` H2 section.

    Returns its span (heading line, body bounds, body text), or None
    when the document has no such section. Section discovery is
    fence-aware: H1/H2 lines inside fenced code blocks never terminate
    the section; non-fenced H1/H2 headings terminate it as before.
    """
    lines = list(iter_lines(content))
    heading_lineno = None
    for info in lines:
        if info.in_fence:
            continue
        if KTD_SECTION_HEADING_PATTERN.match(info.text):
            heading_lineno = info.lineno
            break
    if heading_lineno is None:
        return None

    start = heading_lineno + 1
    end = len(lines) + 1
    for info in lines:
        if info.lineno < start or info.in_fence:
            continue
        heading = parse_heading(info.text)
        if heading is not None and heading[0] <= 2:
            end = info.lineno
            break

    body = [info.text for info in lines if start <= info.lineno < end]
    return SectionSpan(heading_lineno, start, end, "\n".join(body).strip())


def find_ktd_section(content: str) -> str | None:
    """Return the Key Technical Decisions section content, or None.

    Thin convenience wrapper over find_ktd_section_span for callers that
    only need the text.
    """
    span = find_ktd_section_span(content)
    return span.text if span else None


def _excerpt(text: str, limit: int = 60) -> str:
    """First `limit` characters of a stripped line, for warning context."""
    stripped = text.strip()
    return stripped if len(stripped) <= limit else stripped[:limit]


def parse_document(content: str) -> DocumentParse:
    """Parse one plan document against the KTD heading grammar.

    A single fence-aware pass that produces:
    - ktds: conforming KTD H3 entries from INSIDE the section, each with
      its whole-body spec (multi-paragraph, fenced code blocks included,
      `Rationale:` prose included) up to the next heading, with
      reserved-shape (legacy-shaped) spans excepted — they never join
      the spec they follow — and D-entry bodies never joining a spec;
    - dentries: D-entry H4 records from the WHOLE document, with status
      and superseded_by parsed from a `**Status:**` first body line;
    - warnings: legacy-shaped, unrecognized-content, malformed-heading
      findings inside the section (each with a 1-based line position)
      plus dangling-parent findings for KTD-prefixed D-entry parents
      with no matching KTD H3 anywhere in the document.
    """
    lines = list(iter_lines(content))
    span = find_ktd_section_span(content)
    result = DocumentParse(section=span)

    def warn(kind: str, lineno: int, text: str) -> None:
        result.warnings.append(ContractWarning(kind, lineno, _excerpt(text)))

    def in_section(lineno: int) -> bool:
        return span is not None and span.start_lineno <= lineno < span.end_lineno

    current_ktd: Ktd | None = None
    current_body: list[str] = []
    excluding_legacy = False
    # The D-entry whose body is being scanned for its `**Status:**`
    # first content line (blank lines after the heading are skipped).
    status_scan: Dentry | None = None

    def finish_current() -> None:
        nonlocal current_ktd, current_body
        if current_ktd is not None:
            current_ktd.spec = "\n".join(current_body).strip()
            result.ktds.append(current_ktd)
        current_ktd = None
        current_body = []

    for info in lines:
        text, lineno = info.text, info.lineno
        sec = in_section(lineno)

        # A D-entry's Status line is always its first body content line:
        # blank lines directly after the heading are skipped, and any
        # heading or fenced line bounds the (status-less) body.
        if status_scan is not None:
            if not info.in_fence and not text.strip():
                pass  # blank separator — keep scanning
            elif info.in_fence or (parse_heading(text) is not None
                                   and not info.in_fence):
                status_scan = None
            else:
                parsed = parse_status_line(text)
                if parsed is not None:
                    status_scan.status, status_scan.superseded_by = parsed
                status_scan = None

        if info.in_fence:
            # Fenced lines are content: never structure, never bounded,
            # never classified. A fence is also a block boundary — it
            # ends any legacy-span exclusion, so the fenced body stays
            # part of the enclosing KTD's spec (Requirements.D13).
            excluding_legacy = False
            if sec and current_ktd is not None:
                current_body.append(text)
            continue

        heading = parse_heading(text)
        if heading is not None:
            level, _title = heading
            # Every non-fenced heading bounds the current spec body and
            # any legacy exclusion block in progress.
            finish_current()
            excluding_legacy = False

            # A second non-fenced Key Technical Decisions H2 (U3.D5):
            # it still terminates the first section, but it is reported
            # — every KTD after a duplicate heading drops from
            # extraction and count, and an unreported duplicate is the
            # silent-zero mode the grammar exists to kill. Fenced
            # headings never reach this branch.
            if (KTD_SECTION_HEADING_PATTERN.match(text)
                    and span is not None
                    and lineno != span.heading_lineno):
                warn(KIND_DUPLICATE_SECTION, lineno, text)

            if level == 3:
                ktd = parse_ktd_heading(text)
                if ktd is not None:
                    ktd_id, ktd_title = ktd
                    result.ktd_ids.add(ktd_id)
                    if sec:
                        current_ktd = Ktd(
                            id=ktd_id,
                            title=ktd_title,
                            lineno=lineno,
                            heading_text=text,
                        )
                        current_body = []
                    continue
                # Not a conforming KTD heading. Inside the section it is
                # reported, never parsed: marker-bearing headings are
                # unrecognized content (the marker scheme is removed
                # entirely); other `### KTD...` attempts are malformed.
                if sec:
                    if (MARKER_BEARING_HEADING_PATTERN.match(text)
                            and KTD_HEADING_ATTEMPT_PATTERN.match(text)):
                        warn(KIND_UNRECOGNIZED, lineno, text)
                    elif KTD_HEADING_ATTEMPT_PATTERN.match(text):
                        warn(KIND_MALFORMED_HEADING, lineno, text)
                    else:
                        warn(KIND_UNRECOGNIZED, lineno, text)
                continue

            if level == 4:
                dentry = parse_dentry_heading(text, lineno)
                if dentry is not None:
                    result.dentries.append(dentry)
                    status_scan = dentry
                elif sec:
                    # An H4 inside the section with no `<prefix>.D<m>`
                    # shape is unrecognized content (H4 is reserved for
                    # D-entries).
                    warn(KIND_UNRECOGNIZED, lineno, text)
                continue

            # H5/H6 (non-fenced H1/H2 cannot occur inside the span —
            # they terminate it; outside the section they are not this
            # grammar's concern).
            if sec:
                warn(KIND_UNRECOGNIZED, lineno, text)
            continue

        # Non-heading, non-fenced line.
        if not sec:
            continue
        if excluding_legacy:
            # Indented lines continue the legacy-shaped block and stay
            # excluded; anything else ends the block.
            if text[:1] in (" ", "\t"):
                continue
            excluding_legacy = False
        if classify_content_line(text) == KIND_LEGACY_SHAPED:
            warn(KIND_LEGACY_SHAPED, lineno, text)
            excluding_legacy = True
            continue
        if current_ktd is not None:
            current_body.append(text)
        # Prose before the first KTD H3 (intro prose, bold inline group
        # headers) and lines after a D-entry heading are simply not spec.

    finish_current()

    # Dangling parents: a KTD-prefixed parent with no matching KTD H3
    # anywhere in the document. Reported, never dropped; non-KTD
    # prefixes (Global, Requirements, U3, ...) never dangle.
    for dentry in result.dentries:
        if KTD_PARENT_PATTERN.match(dentry.parent) and (
                dentry.parent not in result.ktd_ids):
            warn(KIND_DANGLING_PARENT, dentry.lineno,
                 f"{dentry.id}: no {dentry.parent} heading in document")

    return result
