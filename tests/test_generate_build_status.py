"""Tests for scripts/generate_build_status.py (ADR-0008, WP-33a).

`scripts/` is not an installed package (this repo's `tests/` has no
`__init__.py` and `pyproject.toml` only puts `src` on `pythonpath`), so this
file adds `scripts/` to `sys.path` itself before importing the module under
test.

Recursion note: `derive_test_count` shells out to run the *entire* suite
with no path filter (rule 1 of WP-33a / ADR-0008). If a test in this very
suite called it for real, it would spawn a nested `pytest -q` that
re-collects this same test file, which would call it again -- recursing
without termination. So every test below that exercises `main()` or
`generate_block()` stubs `derive_test_count` out with a fixed value via
monkeypatch. The real subprocess-parsing behaviour of `derive_test_count`
(including its two raise-loudly paths) is covered separately with a faked
`subprocess.run`, never a live nested pytest. This is a deliberate design
choice, not an oversight -- the real, unstubbed call is only ever exercised
by an actual standalone invocation of the script (a human running it, or
CI's "Build-status freshness check" step, both of which run *outside* any
pytest process).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import generate_build_status as gbs

FAKE_TEST_COUNT = 4242

FIXTURE_EMPTY_MARKERS = "<!-- BUILD-STATUS:START -->\n<!-- BUILD-STATUS:END -->\n"


def _stub_test_count(monkeypatch: pytest.MonkeyPatch, count: int = FAKE_TEST_COUNT) -> None:
    # derive_slice_state also shells out to pytest, so it is stubbed with the
    # test count: every caller of this helper runs main() or generate_block().
    monkeypatch.setattr(gbs, "derive_test_count", lambda repo_root: count)
    monkeypatch.setattr(gbs, "derive_slice_state", lambda repo_root: "met")


# --- Required case 1 -------------------------------------------------------
# `--check` exits 0 immediately after a real generation run, against a
# fixture that starts with just the two markers and nothing between them.


def test_check_is_noop_immediately_after_generation(tmp_path, monkeypatch):
    _stub_test_count(monkeypatch)
    monkeypatch.chdir(REPO_ROOT)
    readme = tmp_path / "README.md"
    readme.write_text(FIXTURE_EMPTY_MARKERS, encoding="utf-8")

    rc_generate = gbs.main(["--readme-path", str(readme)])
    assert rc_generate == 0

    rc_check = gbs.main(["--check", "--readme-path", str(readme)])
    assert rc_check == 0


# --- Required case 2 -------------------------------------------------------
# `--check` exits non-zero when the fixture's committed block is stale.


def test_check_fails_on_stale_committed_block(tmp_path, monkeypatch, capsys):
    _stub_test_count(monkeypatch)
    monkeypatch.chdir(REPO_ROOT)
    readme = tmp_path / "README.md"
    stale = (
        "<!-- BUILD-STATUS:START -->\n"
        "- **0 tests passing** (full suite, `pytest`, no path filter).\n"
        "<!-- BUILD-STATUS:END -->\n"
    )
    readme.write_text(stale, encoding="utf-8")

    rc = gbs.main(["--check", "--readme-path", str(readme)])

    assert rc == 1
    err = capsys.readouterr().err
    assert "0 tests passing" in err
    assert f"{FAKE_TEST_COUNT} tests passing" in err


# --- Required case 3 -------------------------------------------------------
# No flags: rewrites the block in place; content outside the markers is
# untouched.


def test_generate_rewrites_block_leaving_surroundings_untouched(tmp_path, monkeypatch):
    _stub_test_count(monkeypatch)
    monkeypatch.chdir(REPO_ROOT)
    readme = tmp_path / "README.md"
    before = "# My Project\n\nSome real intro content.\n\n"
    after = "\n\nSome real outro content that must survive byte-for-byte.\n"
    readme.write_text(before + FIXTURE_EMPTY_MARKERS + after, encoding="utf-8")

    rc = gbs.main(["--readme-path", str(readme)])

    assert rc == 0
    updated = readme.read_text(encoding="utf-8")
    assert updated.startswith(before)
    assert updated.endswith(after)
    assert f"{FAKE_TEST_COUNT} tests passing" in updated


# --- Required case 4 -------------------------------------------------------
# No flags, markers absent: fails loudly rather than inserting them.


def test_generate_fails_loudly_when_markers_absent(tmp_path, monkeypatch, capsys):
    _stub_test_count(monkeypatch)
    monkeypatch.chdir(REPO_ROOT)
    readme = tmp_path / "README.md"
    original = "# My Project\n\nNo markers anywhere in this file.\n"
    readme.write_text(original, encoding="utf-8")

    rc = gbs.main(["--readme-path", str(readme)])

    assert rc != 0
    assert readme.read_text(encoding="utf-8") == original
    assert capsys.readouterr().err.strip() != ""


# --- Required case 5 -------------------------------------------------------
# Every number in the generated output is immediately followed by its unit
# word -- checked with a regex over the actual generated text.


def test_every_number_is_immediately_followed_by_its_unit_noun(monkeypatch):
    _stub_test_count(monkeypatch, count=7)
    block = gbs.generate_block(REPO_ROOT)

    assert re.search(r"\b7 tests passing\b", block)
    assert re.search(r"\d+ of \d+ Architecture Freeze Points ratified\b", block)
    assert re.search(r"\d+ module", block)

    # Restrict the "no bare digit" check to the generated bullet lines (the
    # `{...}` acceptance-criterion values) -- the boilerplate comment above
    # them cites "decisions/0008" by design, which is a document reference,
    # not one of this contract's counted values.
    bullet_lines = [line for line in block.splitlines() if line.startswith("- ")]
    for line in bullet_lines:
        for match in re.finditer(r"\d+", line):
            tail = line[match.end() : match.end() + 1]
            assert tail == " ", (
                f"digit run {match.group()!r} not immediately followed by a unit word "
                f"in bullet line: {line!r}"
            )


# --- Required case 6 -------------------------------------------------------
# ratified_count / total_fp derivation against this repository's real
# decisions/ and Sequence.md files, no mocking.


def test_ratified_and_total_freeze_points_against_real_repo():
    """Real-repo integration check, deliberately rot-proof rather than pinned.

    An earlier version of this test asserted `ratified == {1, 6, 7}` -- a
    literal snapshot of `decisions/`'s state on the day WP-33a was written.
    It went red the moment ADR-0010/0011/0012 were signed (2026-09-05,
    Engineering Coordinator, PR #44 review) -- not because anything was
    wrong, but because the world had changed and the assertion hadn't.
    "A test that hardcodes live repository state is not testing the
    generator. It asserts that the world has not changed" -- and the CI
    freshness check (`--check` against README's committed block) is already
    the correct mechanism for "repo state moved but the derived output
    didn't follow" -- this test doesn't need to be a worse duplicate of it.

    So this asserts invariants that hold regardless of which Freeze Points
    happen to be signed today, and reserves behavioural correctness (does
    the parser require Accepted *and* the phrase, does it reject Proposed/
    Superseded, does the extraction regex work) for the synthetic fixtures
    above, which are fixture-bound and do not rot.
    """
    total_fp = gbs.derive_total_freeze_points(REPO_ROOT)
    ratified = gbs.derive_ratified_freeze_points(REPO_ROOT)

    # A genuine spec constant -- the Sequence document names exactly 8
    # Freeze Points and that count is not expected to change.
    assert total_fp == 8

    # Rot-proof invariants: true today, true after the next signature, true
    # after the one after that.
    assert ratified, "expected at least one ratified Freeze Point in this repo's history"
    assert ratified.issubset(set(range(1, 9))), (
        f"ratified Freeze Point numbers must be within 1..8, got {sorted(ratified)}"
    )
    assert len(ratified) <= total_fp


# --- Regression: a "Proposed" candidate must not count as ratified ---------
# Found in review of WP-34's PR #40 (Engineering Coordinator, 2026-09-05):
# decisions/0010-0012's actual Status lines read "Proposed -- Architecture
# Freeze Point candidate ..., not yet signed by Ashley" -- a pure substring
# match on "Architecture Freeze Point" would have counted all three as
# ratified before anyone signed anything. Reproduced here with synthetic
# fixtures rather than depending on those three files' exact wording staying
# unchanged.


def test_proposed_candidate_is_not_counted_as_ratified(tmp_path):
    decisions = tmp_path / "decisions"
    decisions.mkdir()
    (decisions / "0099-fake-candidate.md").write_text(
        "# ADR-0099: Freeze Point 5 -- Fake Candidate\n\n"
        "- **Status:** Proposed -- Architecture Freeze Point candidate (fifth "
        "of 8), ruled by the Engineering Coordinator, not yet signed by "
        "Ashley.\n",
        encoding="utf-8",
    )

    assert gbs.derive_ratified_freeze_points(tmp_path) == set()


def test_superseded_status_naming_a_freeze_point_is_not_counted(tmp_path):
    # A second non-Accepted status word, so the fix isn't just "reject the
    # literal string 'Proposed'" -- it must require Accepted specifically.
    decisions = tmp_path / "decisions"
    decisions.mkdir()
    (decisions / "0099-fake-superseded.md").write_text(
        "# ADR-0099: Freeze Point 5 -- Fake Superseded\n\n"
        "- **Status:** Superseded by ADR-0100 -- was an Architecture Freeze "
        "Point candidate.\n",
        encoding="utf-8",
    )

    assert gbs.derive_ratified_freeze_points(tmp_path) == set()


def test_accepted_status_naming_a_freeze_point_is_still_counted(tmp_path):
    # Positive control: the fix must not overcorrect into rejecting a
    # genuinely-ratified entry phrased exactly like ADR-0004/0007.
    decisions = tmp_path / "decisions"
    decisions.mkdir()
    (decisions / "0099-fake-ratified.md").write_text(
        "# ADR-0099: Freeze Point 5 -- Fake Ratified\n\n"
        "- **Status:** Accepted -- **Architecture Freeze Point** (fifth of 8 "
        "to lock; reversal requires explicit migration, not routine "
        "amendment)\n",
        encoding="utf-8",
    )

    assert gbs.derive_ratified_freeze_points(tmp_path) == {5}


# --- Required case 7 -------------------------------------------------------
# module_count / module_list against this repository's real
# src/cric_core/, derived independently in the test rather than hardcoded.


def test_modules_match_independently_derived_listing():
    expected = sorted(
        p.name
        for p in (REPO_ROOT / "src" / "cric_core").iterdir()
        if p.is_dir() and (p / "__init__.py").exists()
    )

    assert gbs.derive_modules(REPO_ROOT) == expected


# --- Extra coverage ---------------------------------------------------------
# derive_test_count's own parsing/raise-loudly behaviour, exercised against a
# faked subprocess.run so no nested real pytest is ever spawned.


def test_derive_test_count_parses_passed_count_from_stdout(monkeypatch):
    def fake_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout="...\n12 passed in 0.34s\n", stderr="")

    monkeypatch.setattr(gbs.subprocess, "run", fake_run)
    assert gbs.derive_test_count(REPO_ROOT) == 12


def test_derive_test_count_raises_on_nonzero_exit(monkeypatch):
    def fake_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="boom")

    monkeypatch.setattr(gbs.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match=r"\{test_count\}"):
        gbs.derive_test_count(REPO_ROOT)


def test_derive_test_count_raises_when_no_passed_summary(monkeypatch):
    def fake_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout="no summary line here\n", stderr="")

    monkeypatch.setattr(gbs.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match=r"\{test_count\}"):
        gbs.derive_test_count(REPO_ROOT)


def test_module_list_is_none_yet_when_no_modules(tmp_path):
    empty_src = tmp_path / "src" / "cric_core"
    empty_src.mkdir(parents=True)
    assert gbs.derive_modules(tmp_path) == []


def test_apply_block_leaves_content_outside_markers_untouched():
    content = "before\n" + FIXTURE_EMPTY_MARKERS + "after\n"
    result = gbs.apply_block(content, "<!-- BUILD-STATUS:START -->\nX\n<!-- BUILD-STATUS:END -->")
    assert result == "before\n<!-- BUILD-STATUS:START -->\nX\n<!-- BUILD-STATUS:END -->\nafter\n"


def test_find_markers_raises_when_absent():
    with pytest.raises(RuntimeError):
        gbs.extract_block("no markers here")


# --- slice_state: the first OKF slice validates end to end ------------------
# derive_slice_state runs only tests/slice/test_slice.py, so these fake its
# subprocess like the derive_test_count cases above.

SLICE_PASSED = (
    "....\n"
    "PASSED tests/slice/test_slice.py::test_a\n"
    "PASSED tests/slice/test_slice.py::test_b\n"
    "2 passed in 0.40s\n"
)


def _slice_repo(tmp_path: Path) -> Path:
    slice_dir = tmp_path / "tests" / "slice"
    slice_dir.mkdir(parents=True)
    (slice_dir / "test_slice.py").write_text("", encoding="utf-8")
    return tmp_path


def _fake_run(monkeypatch, returncode: int, stdout: str) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, returncode, stdout=stdout, stderr="")

    monkeypatch.setattr(gbs.subprocess, "run", fake_run)
    return calls


def test_slice_state_is_met_when_every_slice_test_passed(tmp_path, monkeypatch):
    calls = _fake_run(monkeypatch, 0, SLICE_PASSED)
    assert gbs.derive_slice_state(_slice_repo(tmp_path)) == "met"
    assert calls and calls[0][-1] == "tests/slice/test_slice.py"
    assert "-rA" in calls[0]


def test_slice_state_is_not_met_when_the_file_is_absent(tmp_path, monkeypatch):
    calls = _fake_run(monkeypatch, 0, SLICE_PASSED)
    assert gbs.derive_slice_state(tmp_path) == "not met"
    assert calls == []


def test_slice_state_is_not_met_when_a_slice_test_failed(tmp_path, monkeypatch):
    stdout = (
        "PASSED tests/slice/test_slice.py::test_a\n"
        "FAILED tests/slice/test_slice.py::test_b - AssertionError\n"
        "1 failed, 1 passed in 0.40s\n"
    )
    _fake_run(monkeypatch, 1, stdout)
    assert gbs.derive_slice_state(_slice_repo(tmp_path)) == "not met"


def test_slice_state_raises_when_no_slice_test_reported(tmp_path, monkeypatch):
    _fake_run(monkeypatch, 0, "1 passed in 0.01s\n")
    with pytest.raises(RuntimeError, match=r"\{slice_state\}"):
        gbs.derive_slice_state(_slice_repo(tmp_path))


def test_slice_state_raises_on_an_unexpected_exit_code(tmp_path, monkeypatch):
    # 2: interrupted or a collection error; 5: no tests collected.
    for code in (2, 5):
        _fake_run(monkeypatch, code, "")
        with pytest.raises(RuntimeError, match=r"\{slice_state\}"):
            gbs.derive_slice_state(_slice_repo(tmp_path / str(code)))


def test_slice_state_raises_on_exit_one_without_a_failed_test(tmp_path, monkeypatch):
    _fake_run(monkeypatch, 1, SLICE_PASSED)
    with pytest.raises(RuntimeError, match=r"\{slice_state\}"):
        gbs.derive_slice_state(_slice_repo(tmp_path))


def test_slice_state_raises_when_passed_lines_and_summary_disagree(tmp_path, monkeypatch):
    stdout = "PASSED tests/slice/test_slice.py::test_a\n2 passed in 0.40s\n"
    _fake_run(monkeypatch, 0, stdout)
    with pytest.raises(RuntimeError, match=r"\{slice_state\}"):
        gbs.derive_slice_state(_slice_repo(tmp_path))


def test_block_reports_the_slice_state_with_its_real_scope(monkeypatch):
    _stub_test_count(monkeypatch)
    monkeypatch.setattr(gbs, "derive_slice_state", lambda repo_root: "not met")
    block = gbs.generate_block(REPO_ROOT)
    assert (
        "- **First OKF slice (Source, Entity extension, Observation, 2 provenance "
        "records) validates end to end:** not met\n" in block
    )
    assert "exit criterion" not in block


# A skipped or xfailed slice test is not a pass: the summary must be nothing
# but "<N> passed". Shapes copied from a real `pytest -q -rA` run.


def test_slice_state_raises_when_a_slice_test_is_skipped(tmp_path, monkeypatch):
    stdout = (
        "PASSED tests/slice/test_slice.py::test_a\n"
        "SKIPPED [1] tests/slice/test_slice.py:12: unconditional skip\n"
        "1 passed, 1 skipped in 0.40s\n"
    )
    _fake_run(monkeypatch, 0, stdout)
    with pytest.raises(RuntimeError, match=r"\{slice_state\}.*reports skipped"):
        gbs.derive_slice_state(_slice_repo(tmp_path))


def test_slice_state_raises_when_a_slice_test_is_xfailed(tmp_path, monkeypatch):
    stdout = (
        "PASSED tests/slice/test_slice.py::test_a\n"
        "XFAIL tests/slice/test_slice.py::test_b\n"
        "1 passed, 1 xfailed in 0.40s\n"
    )
    _fake_run(monkeypatch, 0, stdout)
    with pytest.raises(RuntimeError, match=r"\{slice_state\}.*reports xfailed"):
        gbs.derive_slice_state(_slice_repo(tmp_path))


def test_slice_state_raises_on_xpassed_or_deselected(tmp_path, monkeypatch):
    for word in ("xpassed", "deselected"):
        stdout = f"PASSED tests/slice/test_slice.py::test_a\n1 passed, 1 {word} in 0.4s\n"
        _fake_run(monkeypatch, 0, stdout)
        with pytest.raises(RuntimeError, match=rf"\{{slice_state\}}.*reports {word}"):
            gbs.derive_slice_state(_slice_repo(tmp_path / word))


def test_slice_state_is_met_with_warnings(tmp_path, monkeypatch):
    # A warning is not a test outcome; every slice test still passed.
    stdout = SLICE_PASSED.replace("2 passed in", "2 passed, 1 warning in")
    _fake_run(monkeypatch, 0, stdout)
    assert gbs.derive_slice_state(_slice_repo(tmp_path)) == "met"


def test_slice_state_raises_without_a_summary_line(tmp_path, monkeypatch):
    stdout = "PASSED tests/slice/test_slice.py::test_a\n"
    _fake_run(monkeypatch, 0, stdout)
    with pytest.raises(RuntimeError, match=r"\{slice_state\}.*no '<N> passed"):
        gbs.derive_slice_state(_slice_repo(tmp_path))
