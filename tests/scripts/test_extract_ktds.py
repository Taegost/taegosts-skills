"""Unit tests for scripts/extract-ktds.py (heading-contract rewrite).

The extractor recognizes only the plan-sections.md heading contract
(`### KTDn. Title` H3 entries inside the H2 Key Technical Decisions
section; D-entries as `#### <prefix>.D<m>. Title` H4s): no marker
parsing, no `type` field, no legacy formats (R7-R9 of the KTD contract
plan). Coverage:

Function-level (inline fixtures, no subprocess):

- find_ktd_section basics: H2-pinned discovery, H1/H2 termination,
  D-entry H4s staying inside the section
- KTD records carry exactly {id, title, spec, files}; spec is the whole
  body: multi-paragraph bodies, fenced-code-block bodies, and
  `Rationale:` prose included (no boundary keyword — KTD2 removed)
- D-entry bodies and files excluded from every KTD record — across
  paragraphs, and when the heading follows spec text with no blank line
- superseded struck-through D-entries parse with status/superseded_by
  and a pointer that resolves its replacement; non-KTD parents
  (Global.D1) extract and never dangle
- non-heading-form entries never extract: reserved-shape list/bold/
  ordered (U3.D3) entries warn (kind legacy-shaped, with line position)
  and never join the preceding spec — even directly after a valid KTD
  H3's body (AE2); the retired list format after a D-entry body warns
  instead of extracting (flipped premise); a non-D-entry H4 warns as
  unrecognized content instead of appending (flipped premise)
- marker-bearing, titleless, and non-KTD<n> ID headings warn
  (unrecognized-content / malformed-heading) and never extract
- spec bullet lists whose items do not begin with KTD<n> stay spec;
  line-initial and mid-prose KTD<n>.D<m> references are ordinary spec
- fenced content is spec, never structure: a fenced `- KTD5: example`
  line never warns (Requirements.D13); a fenced `## Example` heading
  never terminates the section (Requirements.D15)
- a blank-line bullet inside a D-entry body fabricates no KTD
- a dangling KTD-prefixed D-entry parent extracts with a warning —
  even in a sectionless document, where warn-not-drop still holds
  (Requirements.D17)
- a plan-wide D-entry H4 outside the section extracts (document-wide
  scan, R8)
- a duplicate Key Technical Decisions H2 warns (duplicate-ktd-section,
  U3.D5) and KTDs after the second heading stay out of ktds/count

CLI-level (subprocess over tmp files):

- --help/-h answered before argument validation, Usage on stdout, empty
  stderr (R10); missing argv -> usage on stderr, exit 1; file not found
  -> JSON error, exit 1
- empty section warns (kind empty-section) with count 0, exit 0 (AE1);
  no section keeps the note shape, exit 0
- count counts ktds[] only — dentries never counted; dentry records
  carry {id, parent, title, status, superseded_by} (KTD3.D1); warnings
  surface in the JSON array and on stderr
- the plan document itself extracts conforming: count 9, 45 dentries,
  zero warnings

Import bootstrap mirrors tests/scripts/test_update_indexes.py: the script's
filename is hyphenated (not a valid module name), so it is loaded directly
from its file location.
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

_SCRIPT = (
    Path(__file__).resolve().parent.parent.parent / "scripts" / "extract-ktds.py"
)

_spec = importlib.util.spec_from_file_location("extract_ktds", _SCRIPT)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

extract_ktds = _mod.extract_ktds
find_ktd_section = _mod.find_ktd_section
parse_document = _mod.parse_document

_PLAN_DOC = (
    Path(__file__).resolve().parent.parent.parent
    / "docs" / "plans" / "2026-12-07-001-fix-ktd-contract-plan.md"
)


def _section(body: str) -> str:
    return f"## Key Technical Decisions\n\n{body}"


def run_extractor(*args):
    """Run extract-ktds.py and return (stdout, stderr, returncode)."""
    result = subprocess.run(
        [sys.executable, str(_SCRIPT), *args],
        capture_output=True, text=True, check=False,
    )
    return result.stdout, result.stderr, result.returncode


# ---------------------------------------------------------- find_ktd_section


def test_find_ktd_section_returns_body_between_h2_and_next_h2():
    content = (
        "# Plan\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. First entry\n\n"
        "Spec.\n\n"
        "## Later Section\n\n"
        "Other content.\n"
    )
    section = find_ktd_section(content)
    assert section is not None
    assert "KTD1. First entry" in section
    assert "Spec." in section
    assert "Later Section" not in section
    assert "Other content" not in section


def test_find_ktd_section_keeps_dentry_h4_inside():
    # Level-4 headings do not terminate the section — only the KTD record
    # scan stops at them
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks.\n\n"
        "#### KTD1.D1. Opaque cursor token\n"
        "**Decision:** Opaque, signed.\n"
    )
    section = find_ktd_section(content)
    assert section is not None
    assert "KTD1.D1" in section
    assert "Opaque, signed." in section


def test_find_ktd_section_absent_returns_none():
    assert find_ktd_section("# Plan\n\n## Requirements\n\n- R1. Thing\n") is None


# ------------------------------------------------- heading-form KTD extraction


def test_ktd_record_shape_is_id_title_spec_files():
    # R7: no type field, no marker slot — exactly these four keys
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Use `src/a.py` for the codec.\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert set(ktds[0].keys()) == {"id", "title", "spec", "files"}
    assert ktds[0]["id"] == "KTD1"
    assert ktds[0]["title"] == "Alpha approach"
    assert ktds[0]["files"] == ["src/a.py"]


def test_multi_paragraph_body_is_whole_spec():
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "First paragraph of the spec.\n\n"
        "Second paragraph, still spec.\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert ktds[0]["spec"] == (
        "First paragraph of the spec.\n\nSecond paragraph, still spec."
    )


def test_fenced_code_block_body_is_spec():
    content = _section(
        "### KTD1. Codec rule\n\n"
        "Spec intro.\n\n"
        "```python\n"
        "print(\"hi\")\n"
        "```\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert "```python" in ktds[0]["spec"]
    assert 'print("hi")' in ktds[0]["spec"]
    # Both fence lines are part of the spec, not structure
    assert ktds[0]["spec"].count("```") == 2


def test_rationale_prose_is_spec_no_boundary_keyword():
    # KTD2 (removed): single lane — `Rationale:` is ordinary prose and
    # stays in the spec
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Decision text.\n\n"
        "Rationale: the offset breaks under load.\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert ktds[0]["spec"] == (
        "Decision text.\n\nRationale: the offset breaks under load."
    )


def test_plain_prose_between_ktds_appends_to_earlier_spec():
    # Whole-body spec: prose after a KTD H3's body keeps appending until
    # the next heading
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks.\n\n"
        "Further detail in `docs/offset.md`.\n\n"
        "### KTD2. Beta approach\n\n"
        "Stable ordering.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1", "KTD2"]
    assert "Further detail" in ktds[0]["spec"]
    assert "docs/offset.md" in ktds[0]["files"]
    assert ktds[1]["spec"] == "Stable ordering."


# --------------------------------------------- D-entry exclusion and extraction


def test_dentry_between_two_ktds_is_excluded():
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks under concurrent inserts.\n\n"
        "#### KTD1.D1. Opaque cursor token\n"
        "**Decision:** The cursor is an opaque, signed token.\n"
        "**Why:** Decodable cursors invite client-side parsing.\n"
        "**Source:** user, 2026-11-20 plan discussion\n\n"
        "### KTD2. Gamma fallback\n\n"
        "Retry with backoff `src/retry.py`.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1", "KTD2"]

    ktd1 = ktds[0]
    assert ktd1["spec"] == "Offset breaks under concurrent inserts."
    assert "Opaque cursor token" not in ktd1["spec"]
    assert "signed token" not in ktd1["spec"]
    assert ktd1["files"] == []

    ktd2 = ktds[1]
    assert ktd2["spec"] == "Retry with backoff `src/retry.py`."
    assert "cursor" not in ktd2["spec"].lower()
    assert ktd2["files"] == ["src/retry.py"]


def test_dentry_without_blank_line_truncates_ktd_spec():
    # KTD spec text and the D-entry heading share one paragraph
    content = _section(
        "### KTD1. Alpha approach\n"
        "Offset breaks under concurrent inserts.\n"
        "#### KTD1.D1. Opaque cursor token\n"
        "**Decision:** The cursor is an opaque, signed token.\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert ktds[0]["spec"] == "Offset breaks under concurrent inserts."
    assert "D1" not in ktds[0]["spec"]
    assert "signed token" not in ktds[0]["spec"]


def test_dentry_filenames_excluded_from_ktd_files():
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks.\n\n"
        "#### KTD1.D1. Token files\n"
        "**Decision:** Use the codec in `src/cursor.py` and `tests/test_cursor.py`.\n"
        "**Source:** user, 2026-11-20\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert ktds[0]["files"] == []
    assert "cursor.py" not in ktds[0]["spec"]


def test_dentry_body_across_paragraphs_fully_excluded():
    # Body fields separated by blank lines -> multiple paragraphs after
    # the D-entry heading; every one belongs to the decision log
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks.\n\n"
        "#### KTD1.D1. Opaque token\n"
        "**Decision:** Opaque, signed.\n\n"
        "**Why:** Parsing invites breakage.\n\n"
        "**Source:** user, 2026-11-20\n\n"
        "### KTD2. Beta approach\n\n"
        "Stable ordering.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1", "KTD2"]
    assert ktds[0]["spec"] == "Offset breaks."
    assert "Parsing invites" not in ktds[0]["spec"]
    assert ktds[1]["spec"] == "Stable ordering."


def test_superseded_strikethrough_dentry_extracts_with_resolving_pointer():
    # AE3 / KTD3.D1: struck-through heading plus `**Status:**` first body
    # line carrying the replacement pointer
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks under concurrent inserts.\n\n"
        "#### KTD1.D1. Opaque cursor token\n"
        "**Decision:** The cursor is an opaque, signed token.\n\n"
        "#### ~~KTD1.D1.~~ Opaque cursor token\n"
        "**Status:** superseded by KTD1.D2 (opaque cursor token)\n\n"
        "#### KTD1.D2. Replacement rule\n"
        "**Decision:** Retry with an idempotency key.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1"]
    spec = ktds[0]["spec"]
    assert spec == "Offset breaks under concurrent inserts."
    assert "superseded by" not in spec
    assert "~~" not in spec
    assert "idempotency key" not in spec

    dentries = parse_document(content).dentries
    assert [d.id for d in dentries] == ["KTD1.D1", "KTD1.D1", "KTD1.D2"]
    superseded = dentries[1]
    assert superseded.struck is True
    assert superseded.status == "superseded"
    assert superseded.superseded_by == "KTD1.D2"
    # The pointer resolves the replacement entry
    assert superseded.superseded_by in [d.id for d in dentries]
    active = dentries[0]
    assert active.status == "active"
    assert active.superseded_by is None


def test_non_ktd_parent_dentry_extracts_never_dangles():
    # R8 / Requirements.D5: plan-wide prefixes record as-is
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks.\n\n"
        "#### Global.D1. Plan-wide ruling\n"
        "**Decision:** Markerless contract everywhere.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert [d.id for d in parse.dentries] == ["Global.D1"]
    assert parse.dentries[0].parent == "Global"
    assert parse.warnings == []


# -------------------------------------------- no legacy parsing (R9, KTD7.D2)


def test_ae2_legacy_list_after_ktd_body_warns_and_stays_out_of_spec():
    # Requirements.D11 / AE2: a reserved-shape line after a valid KTD
    # H3's body warns with position and never joins the spec; count (the
    # ktds[] length) counts heading-form entries only
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD3. Real entry\n\n"
        "Spec prose for KTD3.\n\n"
        "- KTD5: legacy list entry\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD3"]
    assert ktds[0]["spec"] == "Spec prose for KTD3."
    assert "legacy list entry" not in ktds[0]["spec"]

    warnings = parse_document(content).warnings
    assert len(warnings) == 1
    assert warnings[0].kind == "legacy-shaped"
    assert warnings[0].lineno == 7
    assert warnings[0].excerpt == "- KTD5: legacy list entry"


def test_hyphenated_and_marker_slot_legacy_forms_warn_and_stay_out_of_spec():
    # U3.D2: retired hyphenated IDs and marker-slot content lines are
    # legacy-shaped — they warn and are never absorbed into the
    # preceding KTD's spec as ordinary prose
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD3. Real entry\n\n"
        "Spec prose.\n"
        "- KTD-3: hyphenated legacy entry\n"
        "**KTD4 [literal]. Marker-slot entry.** Tail.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD3"]
    assert ktds[0]["spec"] == "Spec prose."
    assert "hyphenated legacy entry" not in ktds[0]["spec"]
    assert "Marker-slot entry" not in ktds[0]["spec"]

    warnings = parse_document(content).warnings
    assert [w.kind for w in warnings] == ["legacy-shaped", "legacy-shaped"]
    assert warnings[0].lineno == 6
    assert warnings[1].lineno == 7


def test_ordered_legacy_list_after_ktd_body_warns_and_stays_out_of_spec():
    # U3.D3: an ordered-list marker joins the reserved-shape strip — a
    # numbered legacy entry after a valid KTD H3 warns with position and
    # never joins the spec as ordinary prose
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD3. Real entry\n\n"
        "Spec prose.\n"
        "1. KTD-3: Retry policy\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD3"]
    assert ktds[0]["spec"] == "Spec prose."
    assert "Retry policy" not in ktds[0]["spec"]

    warnings = parse_document(content).warnings
    assert [w.kind for w in warnings] == ["legacy-shaped"]
    assert warnings[0].lineno == 6
    assert warnings[0].excerpt == "1. KTD-3: Retry policy"


def test_duplicate_ktd_section_ktds_after_it_stay_out():
    # U3.D5: the second Key Technical Decisions H2 still terminates the
    # first section, so KTDs after it are absent from ktds/count — but
    # the duplicate is reported at its own line, never silent
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. First\n\n"
        "Spec one.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD2. Second\n\n"
        "Spec two.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1"]
    assert ktds[0]["spec"] == "Spec one."
    assert "Spec two." not in ktds[0]["spec"]

    warnings = parse_document(content).warnings
    assert [(w.kind, w.lineno) for w in warnings] == [
        ("duplicate-ktd-section", 7)
    ]


def test_legacy_bold_form_warns_even_directly_after_ktd_body():
    # The retired bold-paragraph form; position after a heading never
    # converts a legacy-shaped line into spec text (AE2)
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD3. Real entry\n\n"
        "Spec prose.\n"
        "**KTD4. Bold legacy form.** Rationale tail.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD3"]
    assert ktds[0]["spec"] == "Spec prose."
    warnings = parse_document(content).warnings
    assert [w.kind for w in warnings] == ["legacy-shaped"]
    assert warnings[0].lineno == 6


def test_list_ktd_after_completed_dentry_body_warns_not_extracts():
    # Flipped premise (U3 execution note): the retired list format that
    # begins its own paragraph after a D-entry body is unrecognized
    # content, never a new entry
    content = _section(
        "### KTD1. Decision one\n\n"
        "Spec one.\n\n"
        "#### KTD1.D1. Some decision\n\n"
        "**Why:** rationale text\n\n"
        "- KTD2: Decision two\n"
        "- KTD3: Decision three\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1"]
    assert ktds[0]["spec"] == "Spec one."
    warnings = parse_document(content).warnings
    assert [w.kind for w in warnings] == ["legacy-shaped", "legacy-shaped"]


def test_non_dentry_h4_warns_and_never_appends():
    # Flipped premise: H4 inside the section is reserved for D-entries —
    # any other H4 is unrecognized content, never spec
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Offset breaks.\n\n"
        "#### Notes on measurement\n"
        "Measured under load.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1"]
    assert ktds[0]["spec"] == "Offset breaks."
    assert "Notes on measurement" not in ktds[0]["spec"]
    assert "Measured under load." not in ktds[0]["spec"]
    warnings = parse_document(content).warnings
    assert [w.kind for w in warnings] == ["unrecognized-content"]


def test_marker_bearing_heading_not_extracted_warns_unrecognized():
    # Pre-removal authoring: the marker is inert text until a conversion
    # pass rewrites the entry (#135 evening ruling)
    content = _section(
        "### KTD3 [literal]. Title\n\n"
        "Body that must not extract.\n"
    )
    assert extract_ktds(content) == []
    warnings = parse_document(content).warnings
    assert [w.kind for w in warnings] == ["unrecognized-content"]


def test_malformed_headings_warn_not_silently_dropped():
    # Missing title and non-KTD<n> ID (the retired hyphenated form) are
    # malformed attempts: warned, never extracted
    content = _section(
        "### KTD4.\n\n"
        "Orphan body one.\n\n"
        "### KTD-1. Hyphenated title\n\n"
        "Orphan body two.\n"
    )
    assert extract_ktds(content) == []
    warnings = parse_document(content).warnings
    assert [w.kind for w in warnings] == ["malformed-heading", "malformed-heading"]


# ------------------------------------------------- spec lists, references, fences


def test_spec_bullet_list_without_ktd_items_is_spec():
    # A bullet list inside a spec extracts as part of the spec whenever
    # no item begins with the reserved KTD<n> shape (Requirements.D11)
    content = _section(
        "### KTD1. Options\n\n"
        "Spec intro.\n\n"
        "- alpha option\n"
        "- beta option\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert "- alpha option" in ktds[0]["spec"]
    assert "- beta option" in ktds[0]["spec"]
    assert parse_document(content).warnings == []


def test_dentry_reference_prose_is_spec_without_warning():
    # Line-initial and mid-prose KTD<n>.D<m> mentions are not the
    # reserved shape — ordinary spec, no warning
    content = _section(
        "### KTD2. Entry\n\n"
        "KTD2.D1 supersedes the earlier ruling.\n\n"
        "Later prose mentions KTD3.D2 mid-sentence.\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert "KTD2.D1 supersedes" in ktds[0]["spec"]
    assert "mid-sentence" in ktds[0]["spec"]
    assert parse_document(content).warnings == []


def test_fenced_legacy_shaped_line_is_spec_without_warning():
    # Requirements.D13: fenced lines are never classified
    content = _section(
        "### KTD1. Entry\n\n"
        "Spec intro.\n\n"
        "```text\n"
        "- KTD5: example\n"
        "```\n"
    )
    ktds = extract_ktds(content)
    assert len(ktds) == 1
    assert "- KTD5: example" in ktds[0]["spec"]
    assert parse_document(content).warnings == []


def test_fenced_h2_heading_does_not_terminate_section():
    # Requirements.D15: a fenced `## Example` heading never terminates
    # the section — the full spec and every later KTD still extract
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. First\n\n"
        "Intro spec.\n\n"
        "```markdown\n"
        "## Example\n"
        "fenced body\n"
        "```\n\n"
        "### KTD2. Second\n\n"
        "Second spec.\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1", "KTD2"]
    assert "## Example" in ktds[0]["spec"]
    assert "fenced body" in ktds[0]["spec"]
    assert ktds[1]["spec"] == "Second spec."
    assert parse_document(content).warnings == []


def test_blank_line_bullet_in_dentry_body_fabricates_no_ktd():
    # The PR 229 parked defect: a bullet starting "KTDn ..." after a
    # blank line inside a D-entry body is body continuation, not a new
    # KTD — and the following **Source:** line leaks into no spec
    content = _section(
        "### KTD1. Offset approach\n\n"
        "Broken under load.\n\n"
        "#### KTD1.D1. Some decision\n"
        "**Decision:** Use the opaque token.\n\n"
        "- KTD2 supersedes the offset approach entirely\n\n"
        "**Source:** user, 2026-11-20\n"
    )
    ktds = extract_ktds(content)
    assert [k["id"] for k in ktds] == ["KTD1"]
    assert ktds[0]["spec"] == "Broken under load."
    for ktd in ktds:
        assert "supersedes" not in ktd["spec"]
        assert "Source" not in ktd["spec"]
    assert parse_document(content).warnings == []


# ------------------------------------------------- dangling and plan-wide parents


def test_dangling_dentry_parent_extracts_with_warning():
    # U3.D1: reported, never dropped
    content = _section(
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "#### KTD5.D1. Orphan decision\n"
        "**Decision:** No KTD5 heading exists.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert [d.id for d in parse.dentries] == ["KTD5.D1"]
    kinds = [(w.kind, w.lineno) for w in parse.warnings]
    assert kinds == [("dangling-parent", 7)]
    assert "no KTD5 heading" in parse.warnings[0].excerpt


def test_sectionless_document_dangling_dentry_extracts_with_warning():
    # Requirements.D17: warn-not-drop holds with no section — the
    # document-wide D-entry scan (Requirements.D10) collects the entry
    # and the dangling parent warns even though the document has no Key
    # Technical Decisions section (the validator fails this shape with
    # dangling-dentry-parent, structural)
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "- R1. Thing\n\n"
        "#### KTD1.D1. Orphan decision\n"
        "**Decision:** No KTD1 heading exists.\n"
    )
    parse = parse_document(content)
    assert parse.section is None
    assert [d.id for d in parse.dentries] == ["KTD1.D1"]
    kinds = [(w.kind, w.lineno) for w in parse.warnings]
    assert kinds == [("dangling-parent", 7)]
    assert "no KTD1 heading" in parse.warnings[0].excerpt


def test_plan_wide_dentry_outside_section_extracts():
    # R8 / Requirements.D10: the D-entry scan is document-wide
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "- R1. Thing\n\n"
        "#### Global.D1. Ruling\n"
        "**Decision:** Markerless contract.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n"
    )
    parse = parse_document(content)
    assert [k.id for k in parse.ktds] == ["KTD1"]
    assert [d.id for d in parse.dentries] == ["Global.D1"]
    assert parse.dentries[0].parent == "Global"
    assert parse.warnings == []


def test_superseded_by_pointing_at_plan_wide_dentry_resolves():
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "#### Global.D2. Later ruling\n"
        "**Decision:** The final wording.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "#### ~~KTD1.D1.~~ Old ruling\n"
        "**Status:** superseded by Global.D2 (later ruling)\n"
    )
    parse = parse_document(content)
    superseded = [d for d in parse.dentries if d.struck][0]
    assert superseded.superseded_by == "Global.D2"
    assert superseded.superseded_by in [d.id for d in parse.dentries]
    assert parse.warnings == []


# --------------------------------------------------------------- CLI contract


def test_help_answered_before_argument_validation():
    # R10: help wins even when the argument list would otherwise fail
    # validation; warnings never fire during --help
    for args in (("--help",), ("-h",), ("--help", "/nonexistent/plan.md")):
        stdout, stderr, rc = run_extractor(*args)
        assert rc == 0
        assert "Usage" in stdout
        assert stderr == ""


def test_missing_argv_prints_usage_to_stderr_exit_1():
    stdout, stderr, rc = run_extractor()
    assert rc == 1
    assert "Usage" in stderr
    assert stdout == ""


def test_file_not_found_emits_json_error_exit_1():
    stdout, stderr, rc = run_extractor("/nonexistent/plan.md")
    assert rc == 1
    payload = json.loads(stdout)
    assert payload["error"].startswith("File not found:")
    assert payload["ktds"] == []


def test_empty_section_warns_with_count_zero_exit_0(tmp_path):
    # AE1: a section with only intro prose is a loud zero, not silence
    plan = tmp_path / "plan.md"
    plan.write_text(
        "## Key Technical Decisions\n\nOnly intro prose.\n", encoding="utf-8"
    )
    stdout, stderr, rc = run_extractor(str(plan))
    assert rc == 0
    payload = json.loads(stdout)
    assert payload["count"] == 0
    assert payload["ktds"] == []
    assert [w["kind"] for w in payload["warnings"]] == ["empty-section"]
    assert payload["warnings"][0]["line"] == 1
    assert set(payload["warnings"][0].keys()) == {"kind", "line", "excerpt"}
    assert "warning: empty-section at line 1" in stderr


def test_no_section_keeps_note_shape_exit_0(tmp_path):
    plan = tmp_path / "plan.md"
    plan.write_text(
        "# Plan\n\n## Requirements\n\n- R1. Thing\n", encoding="utf-8"
    )
    stdout, stderr, rc = run_extractor(str(plan))
    assert rc == 0
    payload = json.loads(stdout)
    assert payload["note"] == "No Key Technical Decisions section found"
    assert payload["count"] == 0
    assert payload["ktds"] == []
    assert payload["warnings"] == []
    assert stderr == ""


def test_count_counts_ktds_only_never_dentries(tmp_path):
    plan = tmp_path / "plan.md"
    plan.write_text(
        "## Key Technical Decisions\n\n"
        "### KTD1. First\n\n"
        "Spec one.\n\n"
        "#### KTD1.D1. Decision\n"
        "**Decision:** One.\n\n"
        "### KTD2. Second\n\n"
        "Spec two.\n\n"
        "#### KTD2.D1. Decision\n"
        "**Decision:** Two.\n\n"
        "#### Global.D1. Ruling\n"
        "**Decision:** Three.\n",
        encoding="utf-8",
    )
    stdout, stderr, rc = run_extractor(str(plan))
    assert rc == 0
    payload = json.loads(stdout)
    assert payload["count"] == 2
    assert len(payload["ktds"]) == 2
    assert len(payload["dentries"]) == 3
    assert stderr == ""


def test_dentry_record_and_warning_json_shapes(tmp_path):
    plan = tmp_path / "plan.md"
    plan.write_text(
        "## Key Technical Decisions\n\n"
        "### KTD1. First\n\n"
        "Spec one.\n\n"
        "#### ~~KTD1.D1.~~ Old ruling\n"
        "**Status:** superseded by KTD1.D2 (new ruling)\n\n"
        "#### KTD1.D2. New ruling\n"
        "**Decision:** Words.\n\n"
        "- KTD9: legacy line\n",
        encoding="utf-8",
    )
    stdout, stderr, rc = run_extractor(str(plan))
    assert rc == 0
    payload = json.loads(stdout)

    # KTD3.D1 record shape: {id, parent, title, status, superseded_by}
    dentry = payload["dentries"][0]
    assert set(dentry.keys()) == {
        "id", "parent", "title", "status", "superseded_by"
    }
    assert dentry["id"] == "KTD1.D1"
    assert dentry["parent"] == "KTD1"
    assert dentry["title"] == "Old ruling"
    assert dentry["status"] == "superseded"
    assert dentry["superseded_by"] == "KTD1.D2"
    assert dentry["superseded_by"] in [d["id"] for d in payload["dentries"]]

    # Warnings surface in the JSON array and on stderr
    legacy = [w for w in payload["warnings"] if w["kind"] == "legacy-shaped"]
    assert len(legacy) == 1
    assert legacy[0]["line"] == 13
    assert "warning: legacy-shaped at line 13" in stderr


def test_real_plan_document_extracts_conforming():
    # The plan's own KTD section is conforming: KTD1-KTD9 (KTD2 is the
    # removed-rule tombstone entry), 45 D-entries (35 authored + U4.D3
    # + U3.D2 + U3.D3 + U3.D4 + U3.D5 + U3.D6 + Requirements.D17 +
    # Requirements.D18 + U2.D5 + U2.D6, appended during execution per
    # the append-only ledger), zero warnings
    if not _PLAN_DOC.exists():
        pytest.skip(f"plan document absent: {_PLAN_DOC}")
    stdout, stderr, rc = run_extractor(str(_PLAN_DOC))
    assert rc == 0
    payload = json.loads(stdout)
    assert payload["count"] == 9
    assert [k["id"] for k in payload["ktds"]] == [
        f"KTD{i}" for i in range(1, 10)
    ]
    assert len(payload["dentries"]) == 45
    assert payload["warnings"] == []
    assert stderr == ""
