"""Unit tests for scripts/lib/ktd_contract.py — the shared KTD grammar.

Covers the module's public API directly (no subprocess):

- iter_lines: backtick and tilde fence tracking, info strings, closing
  rules (same fence char, at least the opening length, whitespace-only
  tail), and first_lineno offsets
- find_ktd_section_span / find_ktd_section: exact-H2 pin (same-title
  H1/H3/H4 never match), H1/H2 termination, fence-aware termination
  (Requirements.D15), a fenced section heading before the real H2 never
  discovered (Requirements.D15), span bounds, and the absent-section
  None
- parse_heading: ATX levels, bare headings, non-headings
- parse_ktd_heading: conforming `### KTDn. Title` (titles may keep their
  own trailing period, KTD1.D1), marker-bearing, titleless, and
  hyphenated-ID rejections
- parse_dentry_heading: KTD / plan-wide / section-local prefixes,
  struck-through superseded headings, and non-D-entry H4 rejection
- parse_status_line: the superseded pointer, other kinds normalized to
  the Status value's first word, and non-Status lines
- classify_content_line: the reserved legacy shape after list, bold,
  and ordered-list (U3.D3) markers across the `.`, `:`, and `—`
  separators, the retired hyphenated ID and marker-slot content lines
  (U3.D2), `KTD<n>.D<m>` references not reserved, and clean prose
- parse_document: integration over ktds / dentries / warnings / ktd_ids,
  including the document-wide D-entry scan, dangling-parent reporting,
  the fenced-content exemptions, and duplicate-section reporting
  (U3.D5)

Import bootstrap mirrors tests/scripts/test_update_indexes.py and
tests/scripts/test_index_common.py: scripts/lib/ is not on sys.path, so
the directory is added before the import below.
"""

import sys
from pathlib import Path

_LIB_DIR = str(
    Path(__file__).resolve().parent.parent.parent / "scripts" / "lib")
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

from ktd_contract import (  # noqa: E402
    KIND_DANGLING_PARENT,
    KIND_DUPLICATE_SECTION,
    KIND_LEGACY_SHAPED,
    KIND_MALFORMED_HEADING,
    KIND_UNRECOGNIZED,
    Dentry,
    classify_content_line,
    find_ktd_section,
    find_ktd_section_span,
    iter_lines,
    parse_dentry_heading,
    parse_document,
    parse_heading,
    parse_ktd_heading,
    parse_status_line,
)


# ----------------------------------------------------------------- iter_lines


def _flags(content):
    return [info.in_fence for info in iter_lines(content)]


def test_iter_lines_unfenced_content_all_clean_with_linenos():
    infos = list(iter_lines("a\n\n# Heading\n"))
    assert [i.in_fence for i in infos] == [False, False, False]
    assert [i.lineno for i in infos] == [1, 2, 3]
    assert [i.text for i in infos] == ["a", "", "# Heading"]


def test_iter_lines_tracks_backtick_fence_with_info_string():
    flags = _flags("before\n```python\ncode\n```\nafter\n")
    assert flags == [False, True, True, True, False]


def test_iter_lines_tracks_tilde_fence():
    flags = _flags("a\n~~~\nb\n~~~\nc\n")
    assert flags == [False, True, True, True, False]


def test_iter_lines_tilde_fence_allows_info_string():
    # Only backtick fences restrict their info strings
    flags = _flags("~~~text\ninside\n~~~\n")
    assert flags == [True, True, True]


def test_iter_lines_backtick_in_info_string_opens_no_fence():
    flags = _flags("```py`thon\nplain\n")
    assert flags == [False, False]


def test_iter_lines_closing_fence_needs_same_char():
    # A tilde line does not close a backtick fence
    flags = _flags("```\n~~~\n```\nout\n")
    assert flags == [True, True, True, False]


def test_iter_lines_closing_fence_needs_opening_length():
    # Four backticks open; three do not close; four close
    flags = _flags("````\n```\n````\nout\n")
    assert flags == [True, True, True, False]


def test_iter_lines_closing_fence_rejects_trailing_text():
    flags = _flags("```\ncode\n```x\n```\n")
    assert flags == [True, True, True, True]


def test_iter_lines_first_lineno_offset():
    infos = list(iter_lines("a\nb", first_lineno=10))
    assert [i.lineno for i in infos] == [10, 11]


# ------------------------------------------- find_ktd_section_span / section


def test_span_bounds_and_termination_at_h2():
    content = "# Plan\n\n## Key Technical Decisions\n\nbody\n\n## Next\n\nlater\n"
    span = find_ktd_section_span(content)
    assert span is not None
    assert span.heading_lineno == 3
    assert span.start_lineno == 4
    assert span.end_lineno == 7  # the terminating H2's 1-based line
    assert span.text == "body"


def test_span_runs_to_end_of_document():
    content = "## Key Technical Decisions\n\nbody\n"
    span = find_ktd_section_span(content)
    assert span is not None
    assert span.end_lineno == 4  # one past the last line
    assert span.text == "body"


def test_h1_also_terminates():
    content = "## Key Technical Decisions\n\nbody\n\n# Appendix\n\nx\n"
    span = find_ktd_section_span(content)
    assert span is not None
    assert span.text == "body"
    assert "Appendix" not in span.text


def test_h3_h4_do_not_terminate():
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. T\n\n"
        "b\n\n"
        "#### KTD1.D1. T2\n\n"
        "c\n"
    )
    section = find_ktd_section(content)
    assert section is not None
    assert "KTD1.D1" in section
    assert section.endswith("c")


def test_section_discovery_is_h2_pinned():
    # Same title at any other level never matches; a typo'd title neither
    for heading in (
        "# Key Technical Decisions",
        "### Key Technical Decisions",
        "#### Key Technical Decisions",
        "## Key Technical Decision",
    ):
        assert find_ktd_section(f"{heading}\n\nbody\n") is None


def test_fenced_h1_h2_do_not_terminate():
    # Requirements.D15: H1/H2 lines inside fenced code blocks never
    # terminate the section
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. T\n\n"
        "```markdown\n"
        "## Example\n"
        "# Example too\n"
        "```\n\n"
        "tail\n"
    )
    span = find_ktd_section_span(content)
    assert span is not None
    assert "## Example" in span.text
    assert "tail" in span.text


def test_fenced_section_heading_before_real_section_not_discovered():
    # Requirements.D15 (round-5 coverage): a fenced `## Key Technical
    # Decisions` line before the real H2 is content, never the section
    # heading — discovery returns the real section's span
    content = (
        "# Plan\n\n"
        "```markdown\n"
        "## Key Technical Decisions\n"
        "```\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n"
    )
    span = find_ktd_section_span(content)
    assert span is not None
    # The real heading at line 7, not the fenced line at line 4
    assert span.heading_lineno == 7
    assert span.text.startswith("### KTD1. Entry")
    # A fenced heading alone creates no section at all
    assert find_ktd_section_span(
        "```markdown\n## Key Technical Decisions\n```\n"
    ) is None


def test_span_terminates_at_indented_h2_up_to_three_spaces():
    # U3.D4: `   ## Next` (0-3 leading spaces) terminates the section;
    # `    ## Next` (4 spaces, an indented code block) never does
    content = "## Key Technical Decisions\n\nbody\n\n   ## Next\n\nlater\n"
    span = find_ktd_section_span(content)
    assert span is not None
    assert span.text == "body"

    content4 = "## Key Technical Decisions\n\nbody\n\n    ## Next\n\nlater\n"
    span4 = find_ktd_section_span(content4)
    assert span4 is not None
    assert "    ## Next" in span4.text
    assert "later" in span4.text


def test_find_ktd_section_absent_returns_none():
    assert find_ktd_section("# Plan\n\nbody\n") is None


# --------------------------------------------------------------- parse_heading


def test_parse_heading_levels_and_non_headings():
    assert parse_heading("## Title") == (2, "Title")
    assert parse_heading("###### Six") == (6, "Six")
    assert parse_heading("###") == (3, "")
    assert parse_heading("plain text") is None
    assert parse_heading("#hashtag") is None


# ----------------------------------------------------------- parse_ktd_heading


def test_parse_ktd_heading_conforming():
    assert parse_ktd_heading("### KTD1. Retry policy") == ("KTD1", "Retry policy")
    assert parse_ktd_heading("### KTD12. Title") == ("KTD12", "Title")


def test_parse_ktd_heading_allows_title_owned_trailing_period():
    # KTD1.D1: titles may end in a period when their own punctuation
    # calls for it — only the ID-separating period is required
    assert parse_ktd_heading("### KTD1. Keep the retry cap at 3.") == (
        "KTD1", "Keep the retry cap at 3."
    )


def test_parse_ktd_heading_rejections():
    assert parse_ktd_heading("### KTD3 [literal]. Title") is None  # marker-bearing
    assert parse_ktd_heading("### KTD4.") is None  # missing title
    assert parse_ktd_heading("### KTD4") is None  # no ID-separating period
    assert parse_ktd_heading("### KTD-1. Title") is None  # retired hyphenated ID
    assert parse_ktd_heading("### Notes. Title") is None  # not a KTD heading
    assert parse_ktd_heading("#### KTD1. Title") is None  # wrong level


def test_parse_ktd_heading_accepts_up_to_three_leading_spaces():
    # U3.D4: CommonMark allows 0-3 leading spaces on ATX headings;
    # four or more is an indented code block, never a heading
    assert parse_ktd_heading("  ### KTD5. Title") == ("KTD5", "Title")
    assert parse_ktd_heading("   ### KTD5. Title") == ("KTD5", "Title")
    assert parse_ktd_heading("    ### KTD5. Title") is None


# --------------------------------------------------------- parse_dentry_heading


def test_parse_dentry_heading_ktd_parent_defaults():
    dentry = parse_dentry_heading("#### KTD1.D1. Opaque cursor token", lineno=12)
    assert isinstance(dentry, Dentry)
    assert dentry.id == "KTD1.D1"
    assert dentry.parent == "KTD1"
    assert dentry.title == "Opaque cursor token"
    assert dentry.lineno == 12
    assert dentry.struck is False
    assert dentry.status == "active"
    assert dentry.superseded_by is None


def test_parse_dentry_heading_non_ktd_prefixes():
    for text, parent in (
        ("#### Global.D1. Ruling", "Global"),
        ("#### Requirements.D15. Fence-aware discovery", "Requirements"),
        ("#### U3.D1. Help ownership", "U3"),
    ):
        dentry = parse_dentry_heading(text)
        assert dentry is not None
        assert dentry.parent == parent


def test_parse_dentry_heading_struck_through():
    dentry = parse_dentry_heading("#### ~~KTD2.D1.~~ Old ruling")
    assert dentry is not None
    assert dentry.id == "KTD2.D1"
    assert dentry.parent == "KTD2"
    assert dentry.title == "Old ruling"
    assert dentry.struck is True


def test_parse_dentry_heading_accepts_leading_spaces():
    # U3.D4: 0-3 leading spaces are CommonMark heading whitespace;
    # four or more is an indented code block, never a D-entry heading
    dentry = parse_dentry_heading("  #### KTD1.D1. Indented entry", lineno=9)
    assert dentry is not None
    assert dentry.id == "KTD1.D1"
    assert dentry.parent == "KTD1"
    assert dentry.lineno == 9
    assert parse_dentry_heading("    #### KTD1.D1. Code block") is None


def test_parse_dentry_heading_rejections():
    assert parse_dentry_heading("#### Notes on measurement") is None
    assert parse_dentry_heading("#### KTD1.D1 Title") is None  # no trailing period
    assert parse_dentry_heading("#### KTD1.D1.") is None  # missing title
    assert parse_dentry_heading("### KTD1.D1. Title") is None  # wrong level


# ----------------------------------------------------------- parse_status_line


def test_parse_status_line_superseded_pointer():
    assert parse_status_line(
        "**Status:** superseded by KTD2.D2 (opaque cursor token)"
    ) == ("superseded", "KTD2.D2")
    assert parse_status_line(
        "**Status:** superseded by Global.D2 (later ruling)"
    ) == ("superseded", "Global.D2")


def test_parse_status_line_other_kinds_normalized():
    assert parse_status_line("**Status:** Active") == ("active", None)
    assert parse_status_line("**Status:** Deferred to #135") == ("deferred", None)


def test_parse_status_line_non_status_lines():
    assert parse_status_line("**Decision:** Use the codec.") is None
    assert parse_status_line("Status: superseded by KTD2.D2") is None  # unbolded
    assert parse_status_line("plain prose") is None


# ------------------------------------------------------- classify_content_line


def test_classify_reserved_shape_list_markers():
    assert classify_content_line("- KTD5: example") == KIND_LEGACY_SHAPED
    assert classify_content_line("* KTD5: example") == KIND_LEGACY_SHAPED
    assert classify_content_line("  - KTD5: indented") == KIND_LEGACY_SHAPED


def test_classify_reserved_shape_bold_marker():
    assert classify_content_line(
        "**KTD1. Alpha approach.** Offset breaks."
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "- KTD1. **Bold decision.** Rationale."
    ) == KIND_LEGACY_SHAPED


def test_classify_reserved_shape_separators():
    assert classify_content_line("KTD1. Period form") == KIND_LEGACY_SHAPED
    assert classify_content_line("KTD1: Colon form") == KIND_LEGACY_SHAPED
    assert classify_content_line("KTD1— Em-dash form") == KIND_LEGACY_SHAPED
    assert classify_content_line("KTD1.") == KIND_LEGACY_SHAPED  # end of line


def test_classify_reserved_shape_hyphenated_ids():
    # U3.D2: the retired hyphenated ID is the same reserved shape
    assert classify_content_line("- KTD-3: hyphenated list") == KIND_LEGACY_SHAPED
    assert classify_content_line("**KTD-3:** hyphenated bold") == KIND_LEGACY_SHAPED
    assert classify_content_line("KTD-3. period form") == KIND_LEGACY_SHAPED


def test_classify_marker_slot_content_line():
    # U3.D2: a marker-slot content line (pre-removal authoring) is
    # legacy-shaped non-heading-form KTD content, not ordinary prose
    assert classify_content_line(
        "**KTD2 [literal]. Token format.** Tail."
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "- KTD3 [behavioral]. List form"
    ) == KIND_LEGACY_SHAPED


def test_classify_reserved_shape_ordered_list_marker():
    # U3.D3: an ordered-list marker (1-9 digits then `.` or `)`) joins
    # the reserved-shape strip — numbered legacy entries are
    # legacy-shaped, not ordinary prose absorbed into the enclosing spec
    assert classify_content_line(
        "1. KTD-3: Retry policy"
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line("2. KTD4: plain") == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "3. KTD2 [literal]. Token format"
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "12) KTD5: multi-digit number"
    ) == KIND_LEGACY_SHAPED


def test_classify_reserved_shape_compound_markers():
    # U3.D6: the marker strip reaches a fixpoint — list, ordered-list,
    # and bold markers in any order and combination all reach the ID
    # token, so compound legacy entries never absorb into the spec
    assert classify_content_line(
        "1. **KTD-3: Retry policy**"
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "2) **KTD2 [literal]. Token format.** tail"
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "**1. KTD-3: entry**"
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "- **1. KTD5: nested**"
    ) == KIND_LEGACY_SHAPED
    assert classify_content_line(
        "- 1. KTD5: doubly nested"
    ) == KIND_LEGACY_SHAPED
    # Prose keeps its emphasis and numbering
    assert classify_content_line("1. **Important:** note") is None
    assert classify_content_line("**Bold intro** text") is None


def test_classify_dentry_references_not_reserved():
    # The separator is followed by more ID text, not whitespace
    assert classify_content_line("KTD2.D1 supersedes the earlier ruling.") is None
    assert classify_content_line("- KTD2.D2 continues the chain") is None
    assert classify_content_line("Prose mentioning KTD3.D2 mid-sentence.") is None
    assert classify_content_line("KTD-3.D1 supersedes the earlier ruling.") is None
    # U3.D3: the ordered-marker strip does not reserve D-entry references
    assert classify_content_line(
        "1. KTD2.D1 supersedes the earlier ruling."
    ) is None


def test_classify_clean_prose():
    assert classify_content_line("Ordinary spec prose.") is None
    assert classify_content_line("Rationale: the offset breaks under load.") is None
    assert classify_content_line("- alpha option") is None
    assert classify_content_line("- KTD2 supersedes nothing here") is None
    # Numbered prose lists are not the reserved shape either (U3.D3)
    assert classify_content_line("1. alpha option") is None
    assert classify_content_line("2) beta option") is None


# ------------------------------------------------------------ parse_document


def test_parse_document_conforming_mix():
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "- R1. Thing\n\n"
        "#### Requirements.D1. Amendment\n"
        "**Decision:** Words.\n\n"
        "## Key Technical Decisions\n\n"
        "Intro prose.\n\n"
        "### KTD1. Alpha approach\n\n"
        "Spec one.\n\n"
        "#### KTD1.D1. Opaque token\n"
        "**Decision:** Opaque, signed.\n\n"
        "### KTD2. Beta approach\n\n"
        "Spec two.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1", "KTD2"]
    assert parse.ktds[0].spec == "Spec one."
    assert parse.ktds[1].spec == "Spec two."
    # Document-wide D-entry scan: the Requirements-local entry extracts too
    assert [d.id for d in parse.dentries] == ["Requirements.D1", "KTD1.D1"]
    assert parse.warnings == []
    assert parse.ktd_ids == {"KTD1", "KTD2"}
    assert parse.section is not None
    assert parse.section.heading_lineno == 10


def test_parse_document_ktd_ids_are_document_wide():
    # A KTD H3 outside the section never extracts, but its id still
    # satisfies dangling-parent checks
    content = (
        "## Elsewhere\n\n"
        "### KTD5. Title outside\n\n"
        "body\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "#### KTD5.D1. Decision\n"
        "**Decision:** Words.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert "KTD5" in parse.ktd_ids
    assert [d.id for d in parse.dentries] == ["KTD5.D1"]
    assert parse.warnings == []


def test_parse_document_warning_kinds_and_positions():
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "- KTD2: legacy\n\n"
        "### KTD3 [literal]. Marker\n\n"
        "### KTD4.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert parse.ktds[0].spec == "Spec."
    assert [(w.kind, w.lineno) for w in parse.warnings] == [
        (KIND_LEGACY_SHAPED, 7),
        (KIND_UNRECOGNIZED, 9),
        (KIND_MALFORMED_HEADING, 11),
    ]


def test_parse_document_duplicate_ktd_section_warns_once():
    # U3.D5: a second non-fenced Key Technical Decisions H2 still
    # terminates the first section, but it is reported once at its own
    # line — every KTD after the duplicate drops from extraction and
    # count, and silence would be the silent-zero mode
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. First\n\n"
        "Spec one.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD2. Second\n\n"
        "Spec two.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert [(w.kind, w.lineno) for w in parse.warnings] == [
        (KIND_DUPLICATE_SECTION, 7)
    ]
    # The duplicate still terminates the first section (existing behavior)
    assert parse.section is not None
    assert parse.section.end_lineno == 7


def test_parse_document_fenced_duplicate_section_is_content():
    # U3.D5: the duplicate check is non-fenced only — a fenced Key
    # Technical Decisions heading inside the section is spec content
    # (Requirements.D13/D15), never a duplicate warning
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. First\n\n"
        "```markdown\n"
        "## Key Technical Decisions\n"
        "```\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert parse.warnings == []


def test_parse_document_dangling_parent_reported_not_dropped():
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "#### KTD9.D1. Orphan\n"
        "**Decision:** Words.\n"
    )
    parse = parse_document(content)
    assert [d.id for d in parse.dentries] == ["KTD9.D1"]
    assert [(w.kind, w.lineno) for w in parse.warnings] == [
        (KIND_DANGLING_PARENT, 7)
    ]
    assert "no KTD9 heading" in parse.warnings[0].excerpt


def test_parse_document_superseded_status_from_body():
    # Blank lines between the D-entry heading and its Status line are
    # skipped while scanning for the first body content line
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD2. Entry\n\n"
        "Spec.\n\n"
        "#### ~~KTD2.D1.~~ Old ruling\n\n"
        "**Status:** superseded by KTD2.D2 (subject)\n\n"
        "#### KTD2.D2. New ruling\n"
        "**Decision:** Words.\n"
    )
    parse = parse_document(content)
    superseded, active = parse.dentries
    assert superseded.struck is True
    assert superseded.status == "superseded"
    assert superseded.superseded_by == "KTD2.D2"
    assert active.status == "active"
    assert active.superseded_by is None
    # The parent KTD's spec never includes D-entry bodies
    assert parse.ktds[0].spec == "Spec."


def test_parse_document_fence_after_legacy_line_keeps_fenced_spec():
    # Requirements.D13: a fence is a block boundary — it ends the
    # legacy-span exclusion, so the fenced body stays part of the
    # enclosing KTD's spec even when it directly follows a
    # legacy-shaped line with no blank line between
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Before legacy.\n\n"
        "- KTD5: legacy list entry\n"
        "```python\n"
        "x = 1\n"
        "```\n"
        "After fence.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert "```python\nx = 1\n```" in parse.ktds[0].spec
    assert "After fence." in parse.ktds[0].spec
    assert "legacy list entry" not in parse.ktds[0].spec
    kinds = [w.kind for w in parse.warnings]
    assert KIND_LEGACY_SHAPED in kinds


def test_parse_document_fenced_content_exempt():
    # Requirements.D13/D15: fenced lines are spec, never classified and
    # never section structure
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "```text\n"
        "- KTD5: example\n"
        "## Example\n"
        "```\n"
    )
    parse = parse_document(content)
    assert parse.warnings == []
    assert "- KTD5: example" in parse.ktds[0].spec
    assert parse.section is not None
    assert parse.section.text.endswith("```")


def test_parse_document_no_section_still_scans_dentries():
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "#### Requirements.D1. Amendment\n"
        "**Decision:** Words.\n"
    )
    parse = parse_document(content)
    assert parse.section is None
    assert parse.ktds == []
    assert [d.id for d in parse.dentries] == ["Requirements.D1"]
    assert parse.warnings == []
