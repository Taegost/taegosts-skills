"""Unit tests for scripts/locate-plan.py.

Two-tier suite per the test-debt plan (KTD3): the function tier imports the
module through the importlib bootstrap and tests `extract_keywords_from_branch`
and `find_plan_by_keywords` directly; the CLI tier drives the script as a
subprocess. The script anchors auto-discovery's `docs/plans` to ITS OWN repo
root (`Path(__file__).parent.parent / 'docs' / 'plans'`), not the cwd, so the
end-to-end discovery scenarios copy the script into a fabricated tmp repo
(`<tmp>/scripts/locate-plan.py` plus `<tmp>/docs/plans/...`, git-initialized
with one commit) and run the COPY with cwd inside the fixture. Explicit-path
scenarios use the real script path and never touch git.

Coverage:

Function tier (importlib bootstrap, no subprocess):

- keyword extraction: slash type prefixes stripped (feature/, fix/, test/,
  chore/, docs/), leading ticket number stripped, splits on `-` and `_`,
  lowercased, tokens <3 chars dropped, stop words dropped
- a hyphenated type prefix without the slash is NOT stripped
  (`fix-alpha-widget` keeps `fix` as a keyword — characterization)
- plan scoring: filename stem minus the `YYYY-MM-DD-NNN-` prefix, split on
  `-`/`_`, exact token membership; matches with or without the date prefix;
  no-match and empty-keywords return []

CLI tier (subprocess, tmp_path fixtures):

- --help prints the module docstring's usage, exit 0
- explicit existing file -> resolved absolute path + empty error, exit 0
- explicit missing file -> "File not found:" naming the file, exit 1
- explicit directory -> "Path is not a file:", exit 1
- auto-discovery (copied script in tmp repo): single match -> the plan path,
  exit 0; multiple matches -> `status: "ambiguous"` with a candidates list,
  exit 0; branch tokens matching no plan -> empty `path` AND empty `error`,
  exit 0
- detached HEAD -> "Could not determine current branch", exit 1

Docstring drift (issue #255): the script's docstring documents only the
`path`/`error` output keys, but the ambiguous payload actually carries
`path`/`status`/`candidates` (no `error`). The auto-discovery tests assert
the ACTUAL key sets, with comments citing the finding.

Import bootstrap mirrors tests/scripts/test_extract_ktds.py: the script's
filename is hyphenated (not a valid module name), so it is loaded directly
from its file location.
"""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

_SCRIPT = (
    Path(__file__).resolve().parent.parent.parent / "scripts" / "locate-plan.py"
)

_spec = importlib.util.spec_from_file_location("locate_plan", _SCRIPT)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

extract_keywords_from_branch = _mod.extract_keywords_from_branch
find_plan_by_keywords = _mod.find_plan_by_keywords


def run(*args):
    """Run locate-plan.py and return (stdout, stderr, returncode)."""
    result = subprocess.run(
        [sys.executable, str(_SCRIPT), *args],
        capture_output=True, text=True, check=False,
    )
    return result.stdout, result.stderr, result.returncode


def _make_tmp_repo(tmp_path, branch, plan_names):
    """Fabricate a minimal git repo whose tree hosts a copy of the script.

    The copy anchors auto-discovery to `<repo>/docs/plans` because the
    script resolves the plans dir from its own file location, not the cwd.
    """
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    plans_dir = repo / "docs" / "plans"
    plans_dir.mkdir(parents=True)
    shutil.copy2(_SCRIPT, repo / "scripts" / "locate-plan.py")
    for name in plan_names:
        (plans_dir / name).write_text("# Plan\n", encoding="utf-8")
    (repo / "README.md").write_text("fixture\n", encoding="utf-8")
    subprocess.run(
        ["git", "init", "-q", "-b", branch, str(repo)],
        capture_output=True, text=True, check=True,
    )
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.email", "test@example.com"],
        capture_output=True, text=True, check=True,
    )
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.name", "Test User"],
        capture_output=True, text=True, check=True,
    )
    subprocess.run(
        ["git", "-C", str(repo), "add", "."],
        capture_output=True, text=True, check=True,
    )
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-q", "-m", "fixture"],
        capture_output=True, text=True, check=True,
    )
    return repo


def run_copied(repo, *args):
    """Run the repo's script COPY with cwd inside the fabricated repo."""
    result = subprocess.run(
        [sys.executable, str(repo / "scripts" / "locate-plan.py"), *args],
        capture_output=True, text=True, check=False, cwd=str(repo),
    )
    return result.stdout, result.stderr, result.returncode


# ------------------------------------------------- function tier: keyword extraction


def test_extract_keywords_strips_type_prefixes_and_ticket_number():
    # Slash-form type prefixes are stripped; a leading ticket number is
    # stripped after (or without) the prefix; tokens lowercase
    assert extract_keywords_from_branch("feature/widget-core") == ["widget", "core"]
    assert extract_keywords_from_branch("fix/123-alignment-drift") == [
        "alignment", "drift"
    ]
    assert extract_keywords_from_branch("chore/widget-core") == ["widget", "core"]
    assert extract_keywords_from_branch("docs/widget-core") == ["widget", "core"]


def test_extract_keywords_drops_stop_words():
    # `can` is a stop word and drops even though it is 3 chars
    assert extract_keywords_from_branch("test/can-wrap") == ["wrap"]


def test_extract_keywords_drops_tokens_shorter_than_three_chars():
    assert extract_keywords_from_branch("fix/ab-cd") == []
    assert extract_keywords_from_branch("feature/ab-widget") == ["widget"]


def test_extract_keywords_underscore_splits_like_hyphens():
    assert extract_keywords_from_branch("widget_core") == ["widget", "core"]
    assert extract_keywords_from_branch("docs/widget_core-extra") == [
        "widget", "core", "extra"
    ]


def test_extract_keywords_hyphenated_type_prefix_without_slash_is_kept():
    # Characterization: the strip regex requires the slash, so a hyphenated
    # branch keeps `fix` as an ordinary keyword
    assert extract_keywords_from_branch("fix-alpha-widget") == [
        "fix", "alpha", "widget"
    ]


# ------------------------------------------------- function tier: plan scoring


def test_find_plan_by_keywords_strips_date_sequence_prefix(tmp_path):
    # The stem's leading `YYYY-MM-DD-NNN-` prefix is stripped before the
    # token comparison, so the date digits never need to match
    plan = tmp_path / "2026-12-09-001-widget-core-plan.md"
    plan.write_text("# Plan\n", encoding="utf-8")
    assert find_plan_by_keywords(["widget", "core"], tmp_path) == [str(plan)]


def test_find_plan_by_keywords_matches_stem_without_date_prefix(tmp_path):
    plan = tmp_path / "widget-core-plan.md"
    plan.write_text("# Plan\n", encoding="utf-8")
    assert find_plan_by_keywords(["widget", "core"], tmp_path) == [str(plan)]


def test_find_plan_by_keywords_no_match_returns_empty(tmp_path):
    (tmp_path / "2026-12-09-001-unrelated-topic.md").write_text(
        "# Plan\n", encoding="utf-8"
    )
    assert find_plan_by_keywords(["widget", "core"], tmp_path) == []
    assert find_plan_by_keywords(["widget", "core"], tmp_path / "missing") == []


def test_find_plan_by_keywords_empty_keywords_returns_empty(tmp_path):
    (tmp_path / "2026-12-09-001-widget-core-plan.md").write_text(
        "# Plan\n", encoding="utf-8"
    )
    assert find_plan_by_keywords([], tmp_path) == []


# ---------------------------------------------------------------- CLI contract


def test_help_prints_usage_exit_zero():
    stdout, stderr, rc = run("--help")
    assert rc == 0
    assert "Usage:" in stdout
    assert stderr == ""


def test_explicit_path_existing_file_returns_resolved_path_exit_zero(tmp_path):
    plan = tmp_path / "some-plan.md"
    plan.write_text("# Plan\n", encoding="utf-8")
    stdout, stderr, rc = run(str(plan))
    assert rc == 0
    assert stderr == ""
    payload = json.loads(stdout)
    assert payload == {"path": str(plan.resolve()), "error": ""}
    assert Path(payload["path"]).is_absolute()


def test_explicit_path_missing_reports_error_exit_one(tmp_path):
    missing = tmp_path / "no-such-plan.md"
    stdout, stderr, rc = run(str(missing))
    assert rc == 1
    payload = json.loads(stdout)
    assert payload["path"] == ""
    assert payload["error"].startswith("File not found:")
    assert str(missing) in payload["error"]


def test_explicit_path_directory_reports_not_a_file_exit_one(tmp_path):
    stdout, stderr, rc = run(str(tmp_path))
    assert rc == 1
    payload = json.loads(stdout)
    assert payload["path"] == ""
    assert payload["error"].startswith("Path is not a file:")
    assert str(tmp_path) in payload["error"]


def test_autodiscovery_single_match_returns_plan_path_exit_zero(tmp_path):
    # Scenario 3: branch `fix-alpha-widget` keeps `fix` as a keyword (no
    # slash to strip), and the plan's stem carries it plus the other two
    repo = _make_tmp_repo(
        tmp_path,
        branch="fix-alpha-widget",
        plan_names=["2026-12-09-001-fix-alpha-widget-plan.md"],
    )
    expected = repo / "docs" / "plans" / "2026-12-09-001-fix-alpha-widget-plan.md"
    stdout, stderr, rc = run_copied(repo)
    assert rc == 0
    assert stderr == ""
    payload = json.loads(stdout)
    assert Path(payload["path"]) == expected
    assert payload["error"] == ""


def test_autodiscovery_ambiguous_returns_candidates_exit_zero(tmp_path):
    # Scenario 4: two plans share all three branch tokens -> ambiguous,
    # exit 0 (ambiguity is a status, not an error). Exact key set asserted:
    # the script docstring documents only `path`/`error`, so `status` and
    # `candidates` are undocumented drift (issue #255)
    repo = _make_tmp_repo(
        tmp_path,
        branch="fix-alpha-widget",
        plan_names=[
            "2026-12-09-001-fix-alpha-widget-plan.md",
            "2026-12-09-002-fix-alpha-widget-v2.md",
        ],
    )
    stdout, stderr, rc = run_copied(repo)
    assert rc == 0
    assert stderr == ""
    payload = json.loads(stdout)
    assert set(payload.keys()) == {"path", "status", "candidates"}
    assert payload["path"] == ""
    assert payload["status"] == "ambiguous"
    assert {Path(c).name for c in payload["candidates"]} == {
        "2026-12-09-001-fix-alpha-widget-plan.md",
        "2026-12-09-002-fix-alpha-widget-v2.md",
    }


def test_autodiscovery_no_match_returns_empty_path_and_error_exit_zero(tmp_path):
    # Scenario 5: branch tokens match no plan -> empty `path` AND empty
    # `error`, exit 0. Exact key set asserted: the payload really is just
    # `path`/`error` here — the docstring's undocumented `status`/
    # `candidates` keys appear only in the ambiguous payload (issue #255)
    repo = _make_tmp_repo(
        tmp_path,
        branch="fix-alpha-widget",
        plan_names=["2026-12-09-001-unrelated-topic.md"],
    )
    stdout, stderr, rc = run_copied(repo)
    assert rc == 0
    assert stderr == ""
    payload = json.loads(stdout)
    assert set(payload.keys()) == {"path", "error"}
    assert payload["path"] == ""
    assert payload["error"] == ""


def test_detached_head_reports_branch_error_exit_one(tmp_path):
    # Scenario 10: a repo on a detached HEAD cannot resolve a branch name,
    # so auto-discovery errors before touching the plans dir
    repo = _make_tmp_repo(
        tmp_path,
        branch="some-branch",
        plan_names=["2026-12-09-001-fix-alpha-widget-plan.md"],
    )
    subprocess.run(
        ["git", "-C", str(repo), "checkout", "-q", "--detach"],
        capture_output=True, text=True, check=True,
    )
    stdout, stderr, rc = run_copied(repo)
    assert rc == 1
    payload = json.loads(stdout)
    assert payload["path"] == ""
    assert "Could not determine current branch" in payload["error"]
    assert "detached HEAD" in payload["error"]
