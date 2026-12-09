"""Unit tests for scripts/validate-ktd-format.py (the validation gate).

The validator enforces the plan-sections.md KTD heading contract through
the shared grammar module (scripts/lib/ktd_contract.py) — R11 of the KTD
contract plan, amended by U4.D1 (nil case, generalized stray-heading
rule, cross-fixture guard) and U4.D2 (prose anatomy joins the fixture
corpus). Coverage:

CLI-level (subprocess over tmp files, mirroring test_extract_ktds.py):

- nil cases: a conformant heading-form section passes; an absent Key
  Technical Decisions section validates clean with the note mirroring
  the extractor's no-section shape; an intro-only section validates
  clean (the extractor's empty-section warning is extractor policy)
- per-rule violations, each carrying its stable rule name, 1-based
  line, and class: malformed-ktd-heading (convertible), non-h2-ktd-
  section (structural), stray-heading for plain H3 / non-D-entry H4 /
  H5 (structural, KTD9's closed structure), dangling-dentry-parent
  (structural), duplicate-ktd-section for a second Key Technical
  Decisions H2 (structural, U3.D5), non-heading-form-ktd for list-form,
  bold, ordered (U3.D3), and marker-bearing entries (convertible)
- Requirements.D17 precedence: the dangling-parent check is document-
  wide and independent of section presence — a sectionless document
  carrying a `KTD<n>`-prefixed D-entry fails with dangling-dentry-
  parent (structural), so the no-section clean exit holds only when no
  other violation exists; a sectionless document with only a plan-wide
  D-entry stays clean with the note (Requirements.D5)
- 0-3 leading spaces are CommonMark heading whitespace (U3.D4): an
  indented KTD H3 validates clean and extracts; 4+ spaces stay content
- fenced content is never structure: a fenced `## Example` heading and
  a fenced `- KTD5: example` line inside a conforming KTD's spec pass
  (Requirements.D13/D15); a fenced `## Key Technical Decisions` before
  the real section is never discovered as the section heading (corpus:
  fenced-section-heading-before-real)
- a reserved-shape line after a valid KTD H3 fails as convertible
  (Requirements.D11); a line-initial `KTD<n>.D<m>` reference in a
  conforming paragraph passes (not reserved-shaped)
- combined/sequencing: the 2026-12-04-plan combined case (list-form
  KTD5 plus a KTD5.D1 H4 with no KTD5 H3) reports the convertible
  non-heading-form violation AND the structural dangling parent in one
  run — the validator reports both classes together; the convert-then-
  reevaluate sequencing itself is skill-side (Requirements.D12)
- a both-classes document reports every violation, sorted by line
- error shapes: missing document -> JSON error exit 1; missing argv ->
  usage on stderr exit 1; --help/-h per fleet standards (answered
  before argument validation, Usage on stdout, empty stderr)
- the plan document itself validates clean (skipped when absent)

Shared fixture corpus (U4.D1 — two-parser drift guard): a corpus of
fixture documents over which the extractor and the validator are
asserted to accept/reject identically. Two known asymmetries are
encoded, not smoothed over: (a) empty-section — the extractor warns,
the validator is clean; (b) a non-H2 section heading — the extractor
reports no-section (its contract), the validator flags
non-h2-ktd-section (a deliberate strict superset).

Prose-grammar lockstep (U4.D2): the KTD anatomy stated in
skills/ts-plan/references/plan-sections.md's "Key Technical Decisions
(KTDs)" section is read from disk (never hardcoded) — the suite asserts
the grammar module accepts what the prose shows and rejects its
counter-shapes, so a prose edit that breaks lockstep fails here.

Import bootstrap mirrors tests/scripts/test_extract_ktds.py: the
script's filename is hyphenated (not a valid module name), so it is
loaded directly from its file location.
"""

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_SCRIPT = _REPO_ROOT / "scripts" / "validate-ktd-format.py"
_EXTRACTOR = _REPO_ROOT / "scripts" / "extract-ktds.py"
_PLAN_DOC = _REPO_ROOT / "docs" / "plans" / "2026-12-07-001-fix-ktd-contract-plan.md"
_PROSE = _REPO_ROOT / "skills" / "ts-plan" / "references" / "plan-sections.md"

_LIB_DIR = str(_REPO_ROOT / "scripts" / "lib")
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

_spec = importlib.util.spec_from_file_location("validate_ktd_format", _SCRIPT)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

validate_document = _mod.validate_document

from ktd_contract import parse_ktd_heading  # noqa: E402


def _section(body: str) -> str:
    return f"## Key Technical Decisions\n\n{body}"


def run_validator(*args):
    """Run validate-ktd-format.py; return (stdout, stderr, returncode)."""
    result = subprocess.run(
        [sys.executable, str(_SCRIPT), *args],
        capture_output=True, text=True, check=False,
    )
    return result.stdout, result.stderr, result.returncode


def run_extractor(*args):
    """Run extract-ktds.py; return (stdout, stderr, returncode)."""
    result = subprocess.run(
        [sys.executable, str(_EXTRACTOR), *args],
        capture_output=True, text=True, check=False,
    )
    return result.stdout, result.stderr, result.returncode


def _validate(tmp_path, name: str, content: str) -> dict:
    """Write a fixture doc, run the validator CLI, return the payload."""
    doc = tmp_path / f"{name}.md"
    doc.write_text(content, encoding="utf-8")
    stdout, stderr, rc = run_validator(str(doc))
    payload = json.loads(stdout)
    payload["_rc"] = rc
    payload["_stderr"] = stderr
    return payload


def _rules(payload) -> list[tuple[str, int, str]]:
    return [(v["rule"], v["line"], v["class"]) for v in payload["violations"]]


# ------------------------------------------------------------------ nil cases


def test_conformant_heading_form_section_passes(tmp_path):
    content = _section(
        "### KTD1. Alpha approach\n\n"
        "Spec prose.\n\n"
        "#### KTD1.D1. Some decision\n"
        "**Decision:** Words.\n\n"
        "### KTD2. Beta approach\n\n"
        "More spec.\n"
    )
    payload = _validate(tmp_path, "conformant", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []
    assert payload["count"] == 0
    assert "note" not in payload
    assert payload["_stderr"] == ""


def test_absent_section_validates_clean_with_note(tmp_path):
    content = "# Plan\n\n## Requirements\n\n- R1. Thing\n"
    payload = _validate(tmp_path, "absent", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []
    assert payload["count"] == 0
    # U4.D1: the note mirrors the extractor's no-section shape — pinned
    # by running both tools over the same document
    assert payload["note"] == "No Key Technical Decisions section found"
    doc = tmp_path / "absent.md"
    epayload = json.loads(run_extractor(str(doc))[0])
    assert epayload["note"] == payload["note"]


def test_intro_only_section_validates_clean(tmp_path):
    # The extractor's empty-section warning is extractor policy, not a
    # violation — encoded as asymmetry (a) in the corpus below
    content = _section("Only intro prose here.\n")
    payload = _validate(tmp_path, "intro_only", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []
    assert payload["count"] == 0
    assert "note" not in payload


# ----------------------------------------------------------- per-rule checks


def test_malformed_heading_form_ktd_flagged_convertible(tmp_path):
    # Titleless `### KTD4.` and the retired hyphenated `### KTD-5. Title`
    content = _section(
        "### KTD4.\n\n"
        "Orphan body one.\n\n"
        "### KTD-5. Hyphenated title\n\n"
        "Orphan body two.\n"
    )
    payload = _validate(tmp_path, "malformed", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [
        ("malformed-ktd-heading", 3, "convertible"),
        ("malformed-ktd-heading", 7, "convertible"),
    ]


def test_non_h2_ktd_section_flagged_structural(tmp_path):
    for name, level in (("nonh2_h1", "#"), ("nonh2_h3", "###")):
        content = (
            f"{level} Key Technical Decisions\n\n"
            "### KTD1. Entry\n\n"
            "Spec.\n"
        )
        payload = _validate(tmp_path, name, content)
        assert payload["_rc"] == 1, name
        assert _rules(payload) == [("non-h2-ktd-section", 1, "structural")], name


def test_stray_headings_of_every_level_flagged_structural(tmp_path):
    # U4.D1: the stray-heading rule generalizes to KTD9's closed
    # structure — any heading inside the section that is not a KTD H3
    # or a D-entry H4: plain H3, non-D-entry H4, H5
    content = _section(
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "### Notes\n\n"
        "Measured text.\n\n"
        "#### Appendix\n\n"
        "Extra.\n\n"
        "##### Deep detail\n\n"
        "More.\n"
    )
    payload = _validate(tmp_path, "stray", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [
        ("stray-heading", 7, "structural"),
        ("stray-heading", 11, "structural"),
        ("stray-heading", 15, "structural"),
    ]


def test_dangling_dentry_parent_flagged_structural(tmp_path):
    content = _section(
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "#### KTD9.D1. Orphan decision\n"
        "**Decision:** No KTD9 heading exists.\n"
    )
    payload = _validate(tmp_path, "dangling", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [("dangling-dentry-parent", 7, "structural")]
    assert "no KTD9 heading" in payload["violations"][0]["message"]


def test_sectionless_document_with_ktd_dentry_fails_dangling(tmp_path):
    # Requirements.D17: the dangling-parent check is document-wide and
    # independent of section presence — a sectionless document carrying
    # a KTD<n>-prefixed D-entry H4 with no matching KTD H3 fails, so the
    # no-section clean exit holds only when no other violation exists
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "- R1. Thing\n\n"
        "#### KTD1.D1. Orphan decision\n"
        "**Decision:** No KTD1 heading exists.\n"
    )
    payload = _validate(tmp_path, "sectionless_dangling", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [("dangling-dentry-parent", 7, "structural")]


def test_sectionless_document_with_plan_wide_dentry_validates_clean(tmp_path):
    # Requirements.D17's negative case: a plan-wide D-entry prefix never
    # dangles (Requirements.D5), so a sectionless document with only a
    # plan-wide D-entry keeps the clean no-section note
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "- R1. Thing\n\n"
        "#### Global.D1. Ruling\n"
        "**Decision:** Words.\n"
    )
    payload = _validate(tmp_path, "sectionless_planwide", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []
    assert payload["count"] == 0
    assert payload["note"] == "No Key Technical Decisions section found"


def test_plan_wide_prefixes_never_dangle(tmp_path):
    # Requirements.D5: only KTD<n>-prefixed parents can dangle —
    # Global, Requirements, and Units prefixes record as-is
    content = (
        "# Plan\n\n"
        "## Requirements\n\n"
        "- R1. Thing\n\n"
        "#### Requirements.D3. Amendment\n"
        "**Decision:** Words.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "#### Global.D1. Ruling\n"
        "**Decision:** Words.\n\n"
        "#### Units.D1. Trace\n"
        "**Decision:** Words.\n"
    )
    payload = _validate(tmp_path, "planwide", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []
    assert payload["count"] == 0


def test_non_heading_form_ktd_content_flagged_convertible(tmp_path):
    # List-form, bold, and marker-bearing entries are all convertible
    # non-heading-form KTD content (the marker is inert text until a
    # conversion pass rewrites the entry)
    content = _section(
        "- KTD5: list-form entry\n\n"
        "**KTD2: bold form.** Rationale tail.\n\n"
        "### KTD3 [literal]. Title\n\n"
        "Body.\n"
    )
    payload = _validate(tmp_path, "nonheading", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [
        ("non-heading-form-ktd", 3, "convertible"),
        ("non-heading-form-ktd", 5, "convertible"),
        ("non-heading-form-ktd", 7, "convertible"),
    ]


def test_ordered_list_legacy_entry_flagged_convertible(tmp_path):
    # U3.D3: an ordered-list marker joins the reserved-shape strip — a
    # numbered legacy entry is convertible non-heading-form KTD content,
    # never prose absorbed into the enclosing spec
    content = _section("1. KTD-3: Retry policy\n")
    payload = _validate(tmp_path, "ordered_legacy", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [("non-heading-form-ktd", 3, "convertible")]


def test_ordered_bold_legacy_entry_flagged_convertible(tmp_path):
    # U3.D6: compound markers (ordered then bold) still reach the ID
    # token — convertible non-heading-form KTD content, never prose
    # absorbed into the enclosing spec
    content = _section("1. **KTD-3: Retry policy**\n")
    payload = _validate(tmp_path, "ordered_bold", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [("non-heading-form-ktd", 3, "convertible")]


def test_indented_ktd_heading_validates_clean_and_extracts(tmp_path):
    # U3.D4: a 2-space-indented KTD H3 is a CommonMark heading — the
    # validator is clean and the extractor pulls the entry; four leading
    # spaces stay an indented code block (content, not structure)
    content = _section(
        "  ### KTD5. Title\n\n"
        "Spec under the indented heading.\n\n"
        "    ### KTD6. Not a heading\n"
    )
    payload = _validate(tmp_path, "indented_ktd", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []

    doc = tmp_path / "indented_ktd.md"
    epayload = json.loads(run_extractor(str(doc))[0])
    assert [k["id"] for k in epayload["ktds"]] == ["KTD5"]
    assert epayload["warnings"] == []
    assert "    ### KTD6. Not a heading" in epayload["ktds"][0]["spec"]


def test_duplicate_ktd_section_flagged_structural(tmp_path):
    # U3.D5: a second Key Technical Decisions H2 silently terminates the
    # first section — KTDs after it drop from extraction, so the
    # duplicate is a structural violation at its own line
    content = (
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD2. After the duplicate\n\n"
        "Body.\n"
    )
    payload = _validate(tmp_path, "duplicate_section", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [("duplicate-ktd-section", 7, "structural")]


def test_reserved_shape_line_after_valid_ktd_flagged_convertible(tmp_path):
    # Requirements.D11 / AE2: position after a heading never converts a
    # legacy-shaped line into spec text — it fails validation as
    # convertible non-heading-form KTD content
    content = _section(
        "### KTD3. Real entry\n\n"
        "Spec prose for KTD3.\n\n"
        "- KTD5: legacy list entry\n"
    )
    payload = _validate(tmp_path, "reserved_after", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [("non-heading-form-ktd", 7, "convertible")]


def test_line_initial_dentry_reference_passes(tmp_path):
    # A `KTD<n>.D<m>` reference is not the reserved shape — the
    # separator is followed by more ID text, not whitespace
    content = _section(
        "### KTD2. Entry\n\n"
        "KTD2.D1 supersedes the earlier ruling.\n\n"
        "Later prose mentions KTD3.D2 mid-sentence.\n"
    )
    payload = _validate(tmp_path, "dentryref", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []


def test_fenced_heading_inside_spec_passes(tmp_path):
    # Requirements.D15: a fenced `## Example` heading is content, never
    # stray structure — and never terminates the section
    content = _section(
        "### KTD1. First\n\n"
        "Intro spec.\n\n"
        "```markdown\n"
        "## Example\n"
        "fenced body\n"
        "```\n\n"
        "### KTD2. Second\n\n"
        "Second spec.\n"
    )
    payload = _validate(tmp_path, "fenced_heading", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []


def test_fenced_reserved_shape_line_passes(tmp_path):
    # Requirements.D13: fenced lines are never classified — a fenced
    # `- KTD5: example` inside a conforming KTD's spec body is spec
    content = _section(
        "### KTD1. Entry\n\n"
        "Spec intro.\n\n"
        "```text\n"
        "- KTD5: example\n"
        "```\n"
    )
    payload = _validate(tmp_path, "fenced_reserved", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []


# ------------------------------------------------------- combined sequencing


def test_combined_case_reports_both_classes_in_one_run(tmp_path):
    # The 2026-12-04-plan combined case: a list-form KTD5 entry plus a
    # KTD5.D1 H4 heading with no KTD5 H3. The validator reports the
    # convertible non-heading-form violation AND the structural
    # dangling parent together — the convert-then-reevaluate sequencing
    # (Requirements.D12) is skill-side, not the validator's
    content = (
        "# Plan\n\n"
        "## Key Technical Decisions\n\n"
        "Intro prose for the section.\n\n"
        "- KTD5: Legacy entry body\n\n"
        "#### KTD5.D1. Later decision\n"
        "**Decision:** Something.\n"
    )
    payload = _validate(tmp_path, "combined", content)
    assert payload["_rc"] == 1
    assert _rules(payload) == [
        ("non-heading-form-ktd", 7, "convertible"),
        ("dangling-dentry-parent", 9, "structural"),
    ]
    classes = {v["class"] for v in payload["violations"]}
    assert classes == {"convertible", "structural"}


def test_both_classes_document_reports_every_violation_sorted_by_line(tmp_path):
    content = _section(
        "### KTD1. Real entry\n\n"
        "Spec prose for the real entry.\n\n"
        "- KTD7: legacy list entry\n\n"
        "### KTD4.\n\n"
        "Orphan body.\n\n"
        "### Notes\n\n"
        "Measured text.\n\n"
        "#### KTD9.D1. Orphan decision\n"
        "**Decision:** No KTD9 heading exists.\n"
    )
    payload = _validate(tmp_path, "bothclasses", content)
    assert payload["_rc"] == 1
    assert payload["count"] == 4
    assert _rules(payload) == [
        ("non-heading-form-ktd", 7, "convertible"),
        ("malformed-ktd-heading", 9, "convertible"),
        ("stray-heading", 13, "structural"),
        ("dangling-dentry-parent", 17, "structural"),
    ]
    lines = [v["line"] for v in payload["violations"]]
    assert lines == sorted(lines)


# ------------------------------------------------------------- error shapes


def test_help_answered_before_argument_validation():
    # Fleet standards: help wins even when the argument list would
    # otherwise fail validation; Usage on stdout, nothing on stderr
    for args in (("--help",), ("-h",), ("--help", "/nonexistent/plan.md")):
        stdout, stderr, rc = run_validator(*args)
        assert rc == 0
        assert "Usage" in stdout
        assert stderr == ""


def test_missing_argv_prints_usage_to_stderr_exit_1():
    stdout, stderr, rc = run_validator()
    assert rc == 1
    assert "Usage" in stderr
    assert stdout == ""


def test_missing_document_emits_json_error_exit_1():
    stdout, stderr, rc = run_validator("/nonexistent/plan.md")
    assert rc == 1
    payload = json.loads(stdout)
    assert payload["error"].startswith("File not found:")
    assert payload["violations"] == []


# --------------------------------------------------------- real-document run


def test_real_plan_document_validates_clean():
    if not _PLAN_DOC.exists():
        pytest.skip(f"plan document absent: {_PLAN_DOC}")
    stdout, stderr, rc = run_validator(str(_PLAN_DOC))
    assert rc == 0
    payload = json.loads(stdout)
    assert payload["violations"] == []
    assert payload["count"] == 0
    assert stderr == ""


# ------------------------------------- shared fixture corpus (U4.D1 drift guard)

# Warning kinds the two tools must agree on. The extractor's
# empty-section warning is deliberately absent: it is extractor policy
# (asymmetry (a)), not a contract judgment.
_CONTRACT_KINDS = {
    "legacy-shaped", "unrecognized-content", "malformed-heading",
    "dangling-parent", "duplicate-ktd-section",
}

# (name, expected validator exit code, document content). Every fixture
# is also an accept/reject pin for the validator itself.
_CORPUS = [
    ("conformant-section", 0, (
        "# Plan\n\n"
        "## Key Technical Decisions\n\n"
        "**Grouping:** first block\n\n"
        "### KTD1. Alpha approach\n\n"
        "Spec prose.\n\n"
        "#### KTD1.D1. Some decision\n"
        "**Decision:** Words.\n\n"
        "### KTD2. Beta approach\n\n"
        "More spec.\n"
    )),
    ("absent-section", 0, "# Plan\n\n## Requirements\n\n- R1. Thing\n"),
    ("intro-only-section", 0, "## Key Technical Decisions\n\nOnly intro prose.\n"),
    ("legacy-list-entry", 1, _section("- KTD5: legacy list entry\n")),
    ("legacy-bold-entry", 1, _section("**KTD2: bold form.** Rationale tail.\n")),
    ("hyphenated-legacy-list", 1, _section("- KTD-3: hyphenated list entry\n")),
    ("hyphenated-legacy-bold", 1, _section("**KTD-3:** hyphenated bold entry\n")),
    ("ordered-list-legacy", 1, _section("1. KTD-3: Retry policy\n")),
    ("ordered-bold-legacy", 1, _section("1. **KTD-3: Retry policy**\n")),
    ("indented-ktd-heading", 0, _section(
        "  ### KTD5. Title\n\n"
        "Spec under the indented heading.\n"
    )),
    ("marker-bearing-bold-content", 1, _section(
        "**KTD2 [literal]. Token format.** Tail.\n"
    )),
    ("marker-bearing-heading", 1, _section("### KTD3 [literal]. Title\n\nBody.\n")),
    ("titleless-heading", 1, _section("### KTD4.\n\nOrphan body.\n")),
    ("hyphenated-id-heading", 1, _section("### KTD-1. Retired form\n\nBody.\n")),
    ("stray-plain-h3", 1, _section("### KTD1. Entry\n\nSpec.\n\n### Notes\n\nText.\n")),
    ("stray-non-dentry-h4", 1, _section("### KTD1. Entry\n\nSpec.\n\n#### Appendix\n\nText.\n")),
    ("stray-h5", 1, _section("### KTD1. Entry\n\nSpec.\n\n##### Deep detail\n\nText.\n")),
    ("dangling-parent", 1, _section(
        "### KTD1. Entry\n\nSpec.\n\n"
        "#### KTD9.D1. Orphan decision\n"
        "**Decision:** No KTD9 heading exists.\n"
    )),
    ("plan-wide-prefixes", 0, (
        "# Plan\n\n"
        "## Requirements\n\n"
        "#### Requirements.D3. Amendment\n"
        "**Decision:** Words.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\nSpec.\n\n"
        "#### Global.D1. Ruling\n"
        "**Decision:** Words.\n\n"
        "#### Units.D1. Trace\n"
        "**Decision:** Words.\n"
    )),
    ("non-h2-h1-section", 1, "# Key Technical Decisions\n\n### KTD1. Entry\n\nSpec.\n"),
    ("non-h2-h3-section", 1, "### Key Technical Decisions\n\nIntro.\n"),
    ("duplicate-ktd-section", 1, (
        "## Key Technical Decisions\n\n"
        "### KTD1. Entry\n\n"
        "Spec.\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD2. After\n\n"
        "Body.\n"
    )),
    ("combined-convertible-and-structural", 1, (
        "# Plan\n\n"
        "## Key Technical Decisions\n\n"
        "Intro prose for the section.\n\n"
        "- KTD5: Legacy entry body\n\n"
        "#### KTD5.D1. Later decision\n"
        "**Decision:** Something.\n"
    )),
    ("fenced-exemptions", 0, _section(
        "### KTD1. Entry\n\n"
        "Spec intro.\n\n"
        "```markdown\n"
        "## Example\n"
        "- KTD5: example\n"
        "```\n"
    )),
    ("fenced-section-heading-before-real", 0, (
        "# Plan\n\n"
        "```markdown\n"
        "## Key Technical Decisions\n"
        "```\n\n"
        "## Key Technical Decisions\n\n"
        "### KTD1. Alpha approach\n\n"
        "Spec prose.\n\n"
        "#### KTD1.D1. Some decision\n"
        "**Decision:** Words.\n"
    )),
    ("reserved-after-valid-ktd", 1, _section(
        "### KTD3. Real entry\n\n"
        "Spec prose for KTD3.\n\n"
        "- KTD5: legacy list entry\n"
    )),
    ("dentry-reference-prose", 0, _section(
        "### KTD2. Entry\n\n"
        "KTD2.D1 supersedes the earlier ruling.\n\n"
        "Later prose mentions KTD3.D2 mid-sentence.\n"
    )),
]

# Asymmetry (b): fixtures whose only violation is the non-H2 section
# heading — the extractor's contract reports no-section there (it pins
# exact-H2 discovery), while the validator is deliberately a strict
# superset and flags the heading itself.
_NON_H2_ASYMMETRY = {"non-h2-h1-section", "non-h2-h3-section"}


def test_corpus_extractor_and_validator_agree(tmp_path):
    # U4.D1 two-parser drift guard: over one shared corpus, every
    # document the validator exits 0 on leaves the extractor with zero
    # contract warnings, and every document the validator exits 1 on
    # makes the extractor warn — except the encoded asymmetry (b).
    for name, expected_rc, content in _CORPUS:
        doc = tmp_path / f"{name}.md"
        doc.write_text(content, encoding="utf-8")

        vout, _, vrc = run_validator(str(doc))
        payload = json.loads(vout)
        assert vrc == expected_rc, f"{name}: validator exit {vrc}, want {expected_rc}"

        eout, _, erc = run_extractor(str(doc))
        assert erc == 0, f"{name}: extractor errored on a readable document"
        epayload = json.loads(eout)
        ekinds = {w["kind"] for w in epayload["warnings"]}

        if vrc == 0:
            assert not (ekinds & _CONTRACT_KINDS), (
                f"{name}: validator accepted but extractor warned {ekinds}"
            )
        elif name in _NON_H2_ASYMMETRY:
            assert epayload["warnings"] == [], (
                f"{name}: extractor warned beyond the encoded asymmetry"
            )
            assert "note" in epayload, f"{name}: extractor missed no-section note"
            assert {v["rule"] for v in payload["violations"]} == {
                "non-h2-ktd-section"
            }, f"{name}: asymmetry-b fixture grew other violations"
        else:
            assert ekinds & _CONTRACT_KINDS, (
                f"{name}: validator rejected but extractor stayed silent"
            )


def test_asymmetry_empty_section_extractor_warns_validator_clean(tmp_path):
    # Asymmetry (a), pinned not smoothed over: an intro-only section is
    # a loud zero for the extractor (kind empty-section) and clean for
    # the validator — the empty-section warning is extractor policy
    content = "## Key Technical Decisions\n\nOnly intro prose.\n"
    payload = _validate(tmp_path, "asym_a", content)
    assert payload["_rc"] == 0
    assert payload["violations"] == []

    doc = tmp_path / "asym_a.md"
    epayload = json.loads(run_extractor(str(doc))[0])
    assert [w["kind"] for w in epayload["warnings"]] == ["empty-section"]


def test_asymmetry_non_h2_section_extractor_no_section_validator_flags(tmp_path):
    # Asymmetry (b), pinned not smoothed over: the extractor's contract
    # pins exact-H2 discovery, so a non-H2 Key Technical Decisions
    # heading is no-section for it; the validator is deliberately a
    # strict superset and flags non-h2-ktd-section
    for name, level in (("asym_b_h1", "#"), ("asym_b_h3", "###")):
        content = f"{level} Key Technical Decisions\n\n### KTD1. Entry\n\nSpec.\n"
        payload = _validate(tmp_path, name, content)
        assert payload["_rc"] == 1, name
        assert _rules(payload) == [("non-h2-ktd-section", 1, "structural")], name

        doc = tmp_path / f"{name}.md"
        epayload = json.loads(run_extractor(str(doc))[0])
        assert epayload["note"] == "No Key Technical Decisions section found", name
        assert epayload["warnings"] == [], name


# ------------------------------------------- prose-grammar lockstep (U4.D2)


def _ktd_prose_section() -> str:
    """Read plan-sections.md and return its KTD contract section text.

    Located by its heading (never a hardcoded copy that would drift);
    bounded by the next same-level heading.
    """
    text = _PROSE.read_text(encoding="utf-8")
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == "### Key Technical Decisions (KTDs)":
            start = i
            break
    assert start is not None, "plan-sections.md lost the KTD contract section"
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith("### "):
            end = j
            break
    return "\n".join(lines[start:end])


def test_prose_contract_tokens_present():
    # A prose edit that breaks lockstep fails here: the literal contract
    # tokens the grammar implements must still be stated. Prose wraps
    # lines mid-sentence, so tokens are checked against a
    # whitespace-flattened copy; inline-code shapes never wrap.
    prose = _ktd_prose_section()
    flat = " ".join(prose.split())
    for token in (
        "`### KTDn. Title`",
        "`## Key Technical Decisions`",
        "`KTD-1`",                      # the retired hyphenated form
        "`#### <section>.D<sequence>.`",  # the D-entry H4 shape
        "`**Grouping:**`",              # bold inline group headers
        "No marker slot exists",
        "Any other heading inside the section is a validation failure",
    ):
        assert token in flat, f"plan-sections.md KTD section lost token: {token}"
    for item in (
        "Intro prose",
        "KTD H3 entries",
        "D-entry H4 blocks",
        "Bold inline group headers",
    ):
        assert item in flat, f"closed-structure list lost item: {item}"


def test_prose_stated_heading_shape_parses_and_validates():
    # The heading built exactly as the prose states parses via
    # parse_ktd_heading and validates clean inside the prose's own H2
    prose = _ktd_prose_section()
    h3_match = re.search(r"`(### KTDn\. Title)`", prose)
    assert h3_match, "prose no longer states the `### KTDn. Title` shape"
    h2_match = re.search(r"`(## Key Technical Decisions)`", prose)
    assert h2_match, "prose no longer states the H2 section heading"

    heading = h3_match.group(1).replace("KTDn", "KTD1")
    assert parse_ktd_heading(heading) == ("KTD1", "Title")

    content = (
        f"{h2_match.group(1)}\n\n"
        f"{heading}\n\n"
        "Spec built from the prose's own shapes.\n"
    )
    result = validate_document(content)
    assert result["violations"] == []
    assert result["count"] == 0
    assert "note" not in result


def test_prose_counter_shapes_rejected():
    # The grammar rejects the prose's counter-shapes: the retired
    # hyphenated ID, the (nonexistent) marker slot, a non-H2 section,
    # and a stray heading inside the section
    prose = _ktd_prose_section()
    retired = re.search(r"`(KTD-\d)`", prose)
    assert retired, "prose no longer names the retired hyphenated form"

    # Hyphenated ID (the prose's retired form) — convertible malformed
    result = validate_document(_section(f"### {retired.group(1)}. Title\n\nBody.\n"))
    assert [(v["rule"], v["class"]) for v in result["violations"]] == [
        ("malformed-ktd-heading", "convertible")
    ]

    # Marker slot — the prose states no marker slot exists, so a
    # marker-bearing heading is convertible non-heading-form content
    result = validate_document(_section("### KTD3 [literal]. Title\n\nBody.\n"))
    assert [(v["rule"], v["class"]) for v in result["violations"]] == [
        ("non-heading-form-ktd", "convertible")
    ]

    # Non-H2 section heading — structural
    result = validate_document("### Key Technical Decisions\n\nIntro.\n")
    assert [(v["rule"], v["class"]) for v in result["violations"]] == [
        ("non-h2-ktd-section", "structural")
    ]

    # Stray heading inside the section — structural (closed structure)
    result = validate_document(_section("### KTD1. Entry\n\nSpec.\n\n### Notes\n\nText.\n"))
    assert [(v["rule"], v["class"]) for v in result["violations"]] == [
        ("stray-heading", "structural")
    ]
