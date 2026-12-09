#!/usr/bin/env python3
"""extract-ktds.py -- Extract Key Technical Decisions (KTDs) from a plan file.

Parses a plan document and emits JSON on stdout:

  "ktds":      the KTD entries found inside the document's Key Technical
               Decisions section, each {id, title, spec, files}
  "dentries":  decision-log entries (`#### <prefix>.D<n>.` H4 headings)
               scanned document-wide, each
               {id, parent, title, status, superseded_by}
  "warnings":  non-contract content found inside the section, each
               {kind, line, excerpt}; every warning is also written to
               stderr
  "count":     the number of "ktds" entries

The KTD heading contract is owned by
skills/ts-plan/references/plan-sections.md (see the "Key Technical
Decisions (KTDs)" section): every KTD is an H3 heading `### KTDn. Title`
inside an H2 `## Key Technical Decisions` section, and D-entries are H4
headings `#### <section>.D<sequence>. Title`. This script recognizes
only that heading contract: content inside the section that is not a
KTD heading, a D-entry heading, or intro/spec prose is reported as a
warning — never parsed, never extracted. Fenced code blocks are spec
content: headings and reserved KTD-ID shapes inside fences are never
treated as structure or warnings.

Usage:
    python3 scripts/extract-ktds.py <plan-file>

Exit codes:
    0 - Success (KTDs found, section empty, or no section present)
    1 - Error (file not found, unreadable)
"""

import json
import re
import sys
from pathlib import Path

# Import bootstrap: this script runs standalone, so scripts/lib/ is not
# on sys.path. Mirror how update-indexes.py bootstraps its lib/ import.
_LIB_DIR = str(Path(__file__).resolve().parent / "lib")
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

from ktd_contract import find_ktd_section, parse_document

# find_ktd_section is re-exported for import-based consumers of this
# script's public surface; its implementation lives in the shared
# grammar module.

# A backtick-wrapped filename with an extension, e.g. `src/retry.py`
FILE_REF_PATTERN = re.compile(r'`([^`]+\.[a-zA-Z0-9]+)`')


def extract_ktds(content: str) -> list[dict]:
    """Extract the ktds[] records from full plan-document content.

    Returns the JSON 'ktds' array: one {id, title, spec, files} record
    per conforming KTD H3 heading inside the Key Technical Decisions
    section, where spec is the whole body under the heading (reserved
    legacy-shaped spans and D-entry bodies excepted) and files are the
    backticked file-path references found in the heading line and spec.
    """
    parse = parse_document(content)
    ktds = []
    for record in parse.ktds:
        ktds.append({
            'id': record.id,
            'title': record.title,
            'spec': record.spec,
            'files': file_refs([record.heading_text, record.spec]),
        })
    return ktds


def file_refs(texts: list[str]) -> list[str]:
    """Collect backticked file-path references, order-preserving dedup."""
    seen: set[str] = set()
    refs: list[str] = []
    for text in texts:
        for ref in FILE_REF_PATTERN.findall(text):
            if ref not in seen:
                seen.add(ref)
                refs.append(ref)
    return refs


def main():
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__.strip())
        sys.exit(0)

    if len(sys.argv) < 2:
        print("Usage: python3 scripts/extract-ktds.py <plan-file>", file=sys.stderr)
        sys.exit(1)

    plan_path = Path(sys.argv[1])

    if not plan_path.exists():
        print(json.dumps({
            'error': f'File not found: {plan_path}',
            'ktds': []
        }))
        sys.exit(1)

    try:
        content = plan_path.read_text(encoding='utf-8')
    except Exception as e:
        print(json.dumps({
            'error': f'Failed to read file: {e}',
            'ktds': []
        }))
        sys.exit(1)

    parse = parse_document(content)

    ktds = extract_ktds(content)
    dentries = [{
        'id': d.id,
        'parent': d.parent,
        'title': d.title,
        'status': d.status,
        'superseded_by': d.superseded_by,
    } for d in parse.dentries]
    warnings = [{
        'kind': w.kind,
        'line': w.lineno,
        'excerpt': w.excerpt,
    } for w in parse.warnings]

    # AE1: a section that exists but yields zero KTD entries warns — on
    # stderr and in the warnings array — instead of passing silently.
    if parse.section is not None and not ktds:
        warnings.append({
            'kind': 'empty-section',
            'line': parse.section.heading_lineno,
            'excerpt': 'Key Technical Decisions section contains no KTD entries',
        })

    for warning in warnings:
        print(f"warning: {warning['kind']} at line {warning['line']}: "
              f"{warning['excerpt']}", file=sys.stderr)

    result = {
        'plan': str(plan_path),
        'ktds': ktds,
        'dentries': dentries,
        'warnings': warnings,
        'count': len(ktds),
    }
    if parse.section is None:
        # No KTD section found — return empty ktds with a note (not an
        # error). The document-wide D-entry scan still applies.
        result['note'] = 'No Key Technical Decisions section found'

    print(json.dumps(result, indent=2))
    sys.exit(0)


if __name__ == '__main__':
    main()
