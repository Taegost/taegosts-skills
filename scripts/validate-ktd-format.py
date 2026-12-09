#!/usr/bin/env python3
"""validate-ktd-format.py -- Validate a plan's Key Technical Decisions section.

Checks one plan document against the KTD heading contract and emits JSON
on stdout:

  "path":        the document path, exactly as given on the command line
  "violations":  the contract violations found, each
                 {rule, line, class, message} — rule is a stable rule
                 name, line is a 1-based line number, class is
                 "convertible" or "structural"
  "count":       the number of violations
  "note":        present only when the document has no Key Technical
                 Decisions section (mirrors extract-ktds.py's no-section
                 note; such documents validate clean unless another
                 violation exists — the dangling-parent check is
                 document-wide, Requirements.D17)

The KTD heading contract is owned by
skills/ts-plan/references/plan-sections.md (see the "Key Technical
Decisions (KTDs)" section): every KTD is an H3 heading `### KTDn. Title`
inside an H2 `## Key Technical Decisions` section, D-entries are H4
headings, and the section's internal structure is closed — any other
heading inside it is a violation. This script holds no format logic of
its own: every accept/reject judgment comes from the shared grammar
module (scripts/lib/ktd_contract.py), so the extractor and this
validator agree by construction. Fenced code blocks are spec content:
headings and reserved KTD-ID shapes inside fences are never treated as
structure or violations.

Violation rules and classes:
  non-heading-form-ktd     (convertible) - non-heading-form KTD content
                           inside the section
  malformed-ktd-heading    (convertible) - a heading-form KTD attempt
                           that fails the grammar (missing title,
                           non-KTD<n> ID)
  unrecognized-content     (convertible) - other non-contract content in
                           the section
  non-h2-ktd-section       (structural)  - a Key Technical Decisions
                           heading at a level other than 2
  stray-heading            (structural)  - a heading inside the section
                           that is not a KTD H3 or a D-entry H4
  dangling-dentry-parent   (structural)  - a KTD<n>-prefixed D-entry
                           parent with no matching KTD H3 anywhere in
                           the document (plan-wide prefixes such as
                           Global.D1 never dangle)
  duplicate-ktd-section    (structural)  - a second Key Technical
                           Decisions H2 after the first (the duplicate
                           still terminates the first section)

One run reports everything it finds, both classes together. The
convert-before-evaluating-structural sequencing lives in the calling
skill, not here: at wiring sites, convertible violations trigger the
conversion fallback (rewrite into heading form, revalidate), and only
structural violations remaining after conversion block.

Usage:
    python3 scripts/validate-ktd-format.py <plan-file>

Exit codes:
    0 - Document conforms (including no-section and intro-only cases,
        absent other violations — a sectionless document can still fail
        on a dangling D-entry parent, Requirements.D17)
    1 - Violations found, or error (missing argument, file not found,
        unreadable file)
"""

import json
import sys
from pathlib import Path

# Import bootstrap: this script runs standalone, so scripts/lib/ is not
# on sys.path. Mirrors how extract-ktds.py bootstraps the same import.
_LIB_DIR = str(Path(__file__).resolve().parent / "lib")
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

from ktd_contract import (
    KIND_DANGLING_PARENT,
    KIND_DUPLICATE_SECTION,
    KIND_LEGACY_SHAPED,
    KIND_MALFORMED_HEADING,
    KIND_UNRECOGNIZED,
    MARKER_BEARING_HEADING_PATTERN,
    iter_lines,
    parse_document,
    parse_heading,
)

CLASS_CONVERTIBLE = "convertible"
CLASS_STRUCTURAL = "structural"

RULE_NON_HEADING_FORM_KTD = "non-heading-form-ktd"
RULE_MALFORMED_KTD_HEADING = "malformed-ktd-heading"
RULE_UNRECOGNIZED_CONTENT = "unrecognized-content"
RULE_NON_H2_KTD_SECTION = "non-h2-ktd-section"
RULE_STRAY_HEADING = "stray-heading"
RULE_DANGLING_DENTRY_PARENT = "dangling-dentry-parent"
RULE_DUPLICATE_KTD_SECTION = "duplicate-ktd-section"

SECTION_TITLE = "Key Technical Decisions"


def _non_h2_section_violations(lines_by_no: dict) -> list[dict]:
    """Structural: a non-fenced ATX heading titled for the section at a
    level other than 2 — the section contract pins H2."""
    violations = []
    for lineno in sorted(lines_by_no):
        info = lines_by_no[lineno]
        if info.in_fence:
            continue
        heading = parse_heading(info.text)
        if (heading is not None and heading[0] != 2
                and heading[1] == SECTION_TITLE):
            violations.append({
                'rule': RULE_NON_H2_KTD_SECTION,
                'line': lineno,
                'class': CLASS_STRUCTURAL,
                'message': (f"'{SECTION_TITLE}' heading is H{heading[0]}, "
                            f"not the required H2"),
            })
    return violations


def violations_from_parse(content: str, parse) -> list[dict]:
    """Map one parse_document() result (plus the non-H2 section check)
    to violation records.

    Line-level findings map from the grammar's warnings; the two
    structural checks the grammar does not warn about (non-H2 section
    headings, the closed-structure stray-heading rule) are composed
    from the grammar's own patterns and parsers — no format logic lives
    here.
    """
    violations: list[dict] = []
    lines_by_no = {info.lineno: info for info in iter_lines(content)}

    def add(rule: str, lineno: int, cls: str, message: str) -> None:
        violations.append({
            'rule': rule, 'line': lineno, 'class': cls, 'message': message,
        })

    violations.extend(_non_h2_section_violations(lines_by_no))

    for warning in parse.warnings:
        info = lines_by_no.get(warning.lineno)
        text = info.text if info is not None else warning.excerpt
        if warning.kind == KIND_LEGACY_SHAPED:
            add(RULE_NON_HEADING_FORM_KTD, warning.lineno,
                CLASS_CONVERTIBLE,
                f"Non-heading-form KTD content in the {SECTION_TITLE} "
                f"section: {warning.excerpt}")
        elif warning.kind == KIND_MALFORMED_HEADING:
            add(RULE_MALFORMED_KTD_HEADING, warning.lineno,
                CLASS_CONVERTIBLE,
                f"KTD heading does not match '### KTDn. Title': "
                f"{warning.excerpt}")
        elif warning.kind == KIND_DANGLING_PARENT:
            add(RULE_DANGLING_DENTRY_PARENT, warning.lineno,
                CLASS_STRUCTURAL,
                f"Dangling D-entry parent: {warning.excerpt}")
        elif warning.kind == KIND_DUPLICATE_SECTION:
            add(RULE_DUPLICATE_KTD_SECTION, warning.lineno,
                CLASS_STRUCTURAL,
                f"Duplicate {SECTION_TITLE} H2: KTDs after this heading "
                f"drop from extraction: {warning.excerpt}")
        elif warning.kind == KIND_UNRECOGNIZED:
            if MARKER_BEARING_HEADING_PATTERN.match(text):
                # A marker-bearing KTD heading is a non-heading-form
                # KTD entry the grammar reports as unrecognized content.
                add(RULE_NON_HEADING_FORM_KTD, warning.lineno,
                    CLASS_CONVERTIBLE,
                    f"Non-heading-form KTD content in the {SECTION_TITLE} "
                    f"section: {warning.excerpt}")
            elif parse_heading(text) is not None:
                # Any other heading inside the section violates the
                # closed structure (KTD H3 entries and D-entry H4
                # blocks only).
                add(RULE_STRAY_HEADING, warning.lineno, CLASS_STRUCTURAL,
                    f"Heading in the {SECTION_TITLE} section is not a "
                    f"KTD H3 or D-entry H4: {warning.excerpt}")
            else:
                add(RULE_UNRECOGNIZED_CONTENT, warning.lineno,
                    CLASS_CONVERTIBLE,
                    f"Unrecognized content in the {SECTION_TITLE} "
                    f"section: {warning.excerpt}")
        else:
            add(RULE_UNRECOGNIZED_CONTENT, warning.lineno,
                CLASS_CONVERTIBLE,
                f"Unrecognized content in the {SECTION_TITLE} "
                f"section: {warning.excerpt}")

    violations.sort(key=lambda v: (v['line'], v['rule']))
    return violations


def validate_document(content: str) -> dict:
    """Validate full plan-document content; return the JSON body (sans
    path) — violations, count, and the no-section note when applicable.

    A document with no Key Technical Decisions section validates clean;
    an intro-only section is clean too (the extractor's empty-section
    warning is extractor policy, not a violation).
    """
    parse = parse_document(content)
    violations = violations_from_parse(content, parse)
    result = {
        'violations': violations,
        'count': len(violations),
    }
    if parse.section is None:
        result['note'] = 'No Key Technical Decisions section found'
    return result


def main():
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__.strip())
        sys.exit(0)

    if len(sys.argv) < 2:
        print("Usage: python3 scripts/validate-ktd-format.py <plan-file>",
              file=sys.stderr)
        sys.exit(1)

    doc_path = Path(sys.argv[1])

    if not doc_path.exists():
        print(json.dumps({
            'error': f'File not found: {doc_path}',
            'violations': []
        }))
        sys.exit(1)

    try:
        content = doc_path.read_text(encoding='utf-8')
    except Exception as e:
        print(json.dumps({
            'error': f'Failed to read file: {e}',
            'violations': []
        }))
        sys.exit(1)

    result = {'path': str(doc_path)}
    result.update(validate_document(content))

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['count'] == 0 else 1)


if __name__ == '__main__':
    main()
