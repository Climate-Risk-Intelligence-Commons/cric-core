# cric-core Remedy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace `cric-core`'s ceremony with an honest solo process, rule D10
(Freeze Point 2) and the Freeze Point 1 namespace change, then ship the first
working slice: OKF files for a Source, a GlacialLake, a lake-area Observation and
two ProvenanceRecords that validate, cross-resolve, round-trip, and match
exported JSON Schema.

**Architecture:** Five sequential PRs, each from its own worktree off
`origin/main`. Each PR merges before the next starts, and only the approver
merges. New code is three packages, `temporal`, `objects` and `okf`, plus a
`schema` exporter, all Pydantic v2, frozen, `extra="forbid"`. ProvenanceRecord
stays the existing standalone Freeze Point 4 model.

**Tech Stack:** Python 3.12, Pydantic `>=2.13.5,<3`, PyYAML (`safe_load` only),
jsonschema (tests only), pytest, ruff 0.16.6, mypy 2.3.1, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`

## Global Constraints

- Never commit to `main`. One worktree per PR under
  `/home/ashley/Eyekyam/.worktrees/cric-core/<branch>`, created off `origin/main`
  after the previous PR has merged. Open the PR with `gh pr create`. Never merge;
  the approver merges.
- Prefix every `python`, `pip`, `pytest` and `build` call with
  `env -u PYTHONHOME -u PYTHONPATH` (host quirk). Use the worktree's own `.venv`:
  `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`.
- Every test not deliberately removed or changed by a PR stays green. `ruff check .`
  and `mypy src` are clean before every commit.
- Whenever the test count, the set of modules or ADR statuses change,
  regenerate the README build status with
  `python scripts/generate_build_status.py` and commit it, or CI fails.
- ADR format: `# ADR-NNNN: <title>`, then `- **Status:**`, `- **Approver:**`,
  `- **Date:**`. A Freeze Point ADR's title contains `Freeze Point N —`.
  - Its Status starts as `Proposed — Architecture Freeze Point N candidate`.
  - It becomes `Accepted — Architecture Freeze Point N` only after the approver
    signs. The build-status generator counts only `Accepted` lines.
- Evidence in new records cites PRs, commits, ADRs and PRD `file:line` only.
  Never relay event IDs.
- New module docstrings: what the module does, plus links to its ADRs. No
  deliberation history and no D-number narratives.
- All new Pydantic models: `ConfigDict(frozen=True, extra="forbid")`. Sequences are
  `tuple[...]`, never `list[...]`.
- `unknown` is never converted to a negative or false value (Constitutional
  Rule 6).
- Commit messages end with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; PR bodies end with
  `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.

## Review Focus

1. **YAML type coercion on `Observation.value`.** `false`, `"1.23"`, `.nan` and
   `.inf` are all rejected; only a finite int or float is accepted. Pinned in
   Task 10.
2. **Temporal values are never given an invented zone** (ADR-0021). A zoneless
   timestamp is kept as local time with the zone unknown, not assumed UTC; only
   `system_time` must be zoned. Pinned in Task 8.
3. **Unsafe YAML tags** (`!!python/object/apply:os.system`) raise `OkfError` and
   never execute. Pinned in Task 11.
4. **Misspelt or unknown frontmatter keys** (for example `knowlege_state`) are
   rejected, never silently dropped. Pinned in Tasks 9 and 11.
5. **The same node ID in two loaded files** is reported as a `duplicate_id`
   problem, not resolved last-wins. Pinned in Task 11.

---

## PR 1: process rewrite (branch `docs/remedy-design`, worktree already exists)

### Task 1: Rewrite `AGENTS.md` to the honest solo model

**Files:**
- Modify: `AGENTS.md`
- Modify: `MAINTAINERS.md` (Human approval authority section)
- Modify: `CLAUDE.md` (the "Fan-out mechanism" section)
- Modify: `CONTRIBUTING.md`, `GOVERNANCE.md`, `README.md`, but only where they
  describe the five roles or the three-way checkpoint (`grep -n` first)

**Interfaces:** Produces section numbers that Tasks 2–3 cite: §7 Freeze Points,
§9 Roles, §18 Fan-out, §19 Second opinions, §21 Evidence and docstrings.

- [ ] **Step 1: Rewrite `AGENTS.md`**
  - **Keep verbatim:** §1, §2, §3, §8, §12–§15, §16, §17, §20.
  - **§4:** add one sentence that the Core Maintainer and Project Steward are
    currently the same person (see `MAINTAINERS.md`).
  - **§5:** keep the five PRD documents. Remove the requirement to read
    `docs/CRIC-Implementation-Team/*`.
  - **§6:** keep the work-package YAML. Drop "Requirements Analyst owns
    `authoritative_prd_sections`".
  - **§7:** ratification is now:
    1. The implementer writes the candidate with negative tests and the object
       classes it applies to.
    2. A *different engine* attacks it in adversarial mode.
    3. The approver signs.
    Keep the negative-test and scope rules.
  - **§9:** two hats.
    - **Implementer:** any agent; TDD by default; CI must pass; also carries the
      Build & Release brief.
    - **Reviewer:** for Freeze Point and security PRs, a different engine than
      the implementer, in adversarial mode, plus the approver. For everything
      else, the approver.
  - **Delete** §10 (fold it into the implementer) and §11.
  - **§18:** fan-out is optional; cite ADR-0017. Keep the four admission tests
    as conditions for when it is chosen, the vacuous-disjointness fix, and
    "verify the merged result".
  - **§19:** a second engine is required on Freeze Point and security PRs.
  - **Add §21, "Evidence and docstrings":**
    - New records cite PRs, commits, ADRs and PRD `file:line` only.
    - Module docstrings say what the module does and link ADRs.
    - Existing docstrings are trimmed when a PR next touches that module.
  - **Add a line to §20:** the PRD may be amended per ADR-0018.

- [ ] **Step 2: Update `MAINTAINERS.md`, `CLAUDE.md` and the role mentions**
  - `MAINTAINERS.md`: state plainly that both approval roles are currently held
    by one person, and replace the five-role list with the two hats.
  - `CLAUDE.md`: the fan-out section starts "When fan-out is chosen (optional,
    ADR-0017)". Nothing else changes.

- [ ] **Step 3: Verify**

Run: `wc -w AGENTS.md; grep -cE 'Requirements Analyst|Independent Verifier|Memory & Knowledge Manager|Engineering Coordinator|superpowers|Buzz' AGENTS.md MAINTAINERS.md CLAUDE.md CONTRIBUTING.md GOVERNANCE.md`
Expected: AGENTS.md ≤ 2,500 words; every grep count is `0`.

- [ ] **Step 4: Commit** `docs: AGENTS.md describes the honest solo process`

### Task 2: ADR-0017, ADR-0018 and the ADR template

**Files:**
- Create: `decisions/0017-review-model-and-optional-fanout.md`
- Create: `decisions/0018-prd-amendment-by-adr.md`
- Create: `decisions/TEMPLATE.md`
- Modify: `decisions/0005-fanout-default-with-stated-reason.md` (Status line only)
- Modify: `docs/DECISION_REGISTER.md` (add rows for 0017 and 0018)

**Interfaces:** Consumes the §-numbers from Task 1. Produces ADR numbers that
later PRs continue: 0019 (FP2), 0020 (FP1), 0021 (FP3).

- [ ] **Step 1: Write ADR-0017** (Status `Accepted`, Approver Ashley Derrick,
  2026-12-06, one page).
  - Decision: the two-hat review model, and fan-out is optional.
  - It supersedes ADR-0005.
  - Evidence: the 2026-12-06 independent review, and PR numbers #1–#58 all
    authored and merged by one account.
- [ ] **Step 2: Write ADR-0018** (Accepted).
  - The PRD may be amended when it contradicts itself or blocks a ruling.
  - The amendment is an ADR plus the PRD edit in the same PR, and the ADR quotes
    both the old and the new text.
- [ ] **Step 3: Write `decisions/TEMPLATE.md`**
  - Headings: Context, Decision, Alternatives, Consequences, Evidence.
  - Status line exactly `- **Status:** Proposed`, so the build-status generator
    ignores it.
- [ ] **Step 4: Update ADR-0005 and the register**
  - Change ADR-0005's Status line to `- **Status:** Superseded by ADR-0017`.
  - Add the register rows.
- [ ] **Step 5: Verify**

Run: `env -u PYTHONHOME -u PYTHONPATH .venv/bin/python scripts/generate_build_status.py --check`
Expected: exit 0, since the Freeze Point count is unchanged.

- [ ] **Step 6: Commit** `docs: ADR-0017 review model, ADR-0018 PRD amendment, ADR template`

### Task 3: Retire the relay and the harness-specific documents

**Files:**
- Delete: `scripts/check_event_citations.py`, `tests/test_check_event_citations.py`
- Delete: `docs/CRIC-Implementation-Team/00-Overview-and-Superpowers-Codex-Pathway.md`
- Modify: `docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:10-11` (drop the
  "Claude Code / Codex agents using the superpowers skill framework" audience)
  and `:85` (point to this design instead)
- Modify: `docs/CRIC-Implementation-Team/02-New-Role-Gap-Analysis.md:79`
  (note that the pathway document was retired by ADR-0017)
- Modify: `scripts/generate_build_status.py:27,30`, `docs/PROJECT_FACTS.md:259,298,306`,
  `decisions/0008-ci-generated-build-status.md:14`: change "`CLAUDE.md` §7" to
  "`AGENTS.md` §13", and "CLAUDE.md SS7" to "AGENTS.md SS13"
- Modify: `docs/DECISION_REGISTER.md` (add the relay note)
- Modify: `docs/PHASE-1-COMPLETION-PLAN.md` (one superseded line under the title)
- Modify: `README.md` (regenerated build-status block)
- Local only, not committed: `CLAUDE.local.md` (gitignored)

- [ ] **Step 1: Delete the three files and make the reference edits listed above**
- [ ] **Step 2: Add the register note**

  > Decision evidence before 2026-12 cites events on a private, key-gated relay
  > and is not publicly readable. From ADR-0017 on, evidence is PRs, commits,
  > ADRs and PRD lines.

- [ ] **Step 3: Mark the old plan superseded**

  First line under the title of `PHASE-1-COMPLETION-PLAN.md`:
  `**Superseded 2026-12-06 by docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md.**`

- [ ] **Step 4: Remove the Buzz section from `CLAUDE.local.md`**
- [ ] **Step 5: Verify**

Run: `grep -rnE 'check_event_citations|00-Overview-and-Superpowers|CLAUDE\.md.{0,3}(§|SS)7' --include='*.py' --include='*.md' --include='*.yml' . | grep -vE '^\./docs/(LESSONS|superpowers)/|^\./docs/LESSONS\.md'`
Expected: no output. `LESSONS.md` is historical and stays.

- [ ] **Step 6: Run the suite and regenerate the README**

Run: `env -u PYTHONHOME -u PYTHONPATH .venv/bin/pytest -q && env -u PYTHONHOME -u PYTHONPATH .venv/bin/python scripts/generate_build_status.py && env -u PYTHONHOME -u PYTHONPATH .venv/bin/ruff check . && env -u PYTHONHOME -u PYTHONPATH .venv/bin/mypy src`
Expected: all pass. The README test count drops by exactly the number of tests
in the deleted file (note both numbers in the PR body).

- [ ] **Step 7: Commit** `docs: retire relay citations and harness-specific pathway doc`

### Task 4: Housekeeping, then open PR 1

- [ ] **Step 1: List the stale worktrees and branches**

Run: `git worktree list; git branch --list 'wp-43*'`

- [ ] **Step 2: Ask the approver before deleting anything**

The WP-43 PRs were squash-merged, so `git branch -d` will refuse and `-D` is
needed. That is destructive, so ask first. On a yes, remove each worktree with
`git worktree remove <path>`, then delete its branch with `git branch -D <branch>`.
Leave remote branches alone unless the approver says otherwise.

- [ ] **Step 3: Push and open PR 1**

Push the branch and run `gh pr create --base main`. The title is
`docs: honest solo process, remedy design and plan`. The body:
- lists the deletions;
- gives the test count before and after;
- links the spec and this plan.

Stop and wait for the approver to merge.

---

## PR 2: D10 ruling, Freeze Point 2 (branch `docs/fp2-cricobject-ruling`)

### Task 5: ADR-0019 and the PRD amendments

**Files:**
- Create: `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`
- Modify: `docs/CRIC-PRD-v0.1/knowledge/OKF-Knowledge-Graph-Specification.md`
  (Universal Frontmatter block, around `:50-130`)
- Modify: `docs/CRIC-PRD-v0.1/knowledge/Core-Ontology-Specification.md` (the
  `CRICObject` section at `:103`, and the hierarchy note on where
  `ProvenanceRecord` sits)
- Modify: `docs/OPEN_QUESTIONS.md` (move D10 and D25 to Resolved)
- Modify: `docs/DECISION_REGISTER.md`

**Interfaces:** Produces the shapes that Tasks 9–10 implement exactly.

| Block | Fields |
|---|---|
| `CRICObject` | `id, type, subtype, title, aliases, schema_version, ontology_version, knowledge_state, temporal, provenance, licensing, relationships, tags` + optional `spatial`, `epistemic` |
| `knowledge_state` | `status, origin, verification{method, verified_by, verified_at}` |
| `provenance` (pointer) | `record_ids, source_nodes, parent_nodes, content_sha256` |
| `licensing` (object) | `licence, licence_uri, attribution, redistribution, derivative_use, notes` |
| relationship entry | `predicate, target, confidence, status, source_nodes, valid_time` |
| `spatial` | `centroid, bbox, crs` (default `EPSG:4326`), `geometry_ref` |
| `epistemic` | `status` (registry §5), `confidence`, `confidence_method`, `completeness` |
| OKF file | Universal Frontmatter = the CRICObject fields + `okf_version`; ProvenanceRecord files = the record's own fields + `okf_version` |

- [ ] **Step 1: Write ADR-0019**
  - Title: `# ADR-0019: Freeze Point 2 — CRICObject base and OKF frontmatter`.
  - Status: `Proposed — Architecture Freeze Point 2 candidate`.
  - Content:
    - every row of the table above;
    - ProvenanceRecord stays standalone (Freeze Point 4 untouched);
    - the pointer is required except on `type: Source`;
    - the GSD-generated `OKF-01` list is discarded;
    - the precedence basis for each block (registry wins where it speaks:
      `knowledge_state`, `epistemic.status`; the OKF spec otherwise).
  - One negative test per closed set, each a PRD-documented case shown
    representable:
    - an `unknown` lake classification;
    - a Source with no record;
    - an Observation with measurement uncertainty.
  - Scope: applies to every `CRICObject` subtype; not to ProvenanceRecord.
  - Ask the approver to sign or overrule ADR-0015 (spatial), and record the
    answer in this ADR.
- [ ] **Step 2: Amend the PRD in place**
  - Quote the old and new text in ADR-0019 (ADR-0018).
  - Rename `cric_schema_version` to `schema_version`.
  - `knowledge_state`: drop `accepted_at`, `rejected_at` and `superseded_at`;
    add `verification`.
  - Replace the nine-field embedded `provenance` with the four-field pointer.
  - Add a `spatial`/`epistemic` "optional" note in the Core Ontology.
  - Hierarchy note: ProvenanceRecord is a standalone lineage node, not a
    `CRICObject`.
- [ ] **Step 3: Adversarial review by a different engine**
  - Run the `codex` skill in challenge mode on the PR diff.
  - Brief: "Break this Freeze Point: find a PRD-documented object it can't
    represent, or a field whose scope is wrong."
  - Paste the findings and their dispositions into the PR body.
- [ ] **Step 4: Approver signs**
  - Status changes to `Accepted — Architecture Freeze Point 2`, with the date.
  - Regenerate the README build status: Freeze Points go from 6 to 7.
- [ ] **Step 5: Commit, push, `gh pr create`, and wait for the merge**

---

## PR 3: Freeze Point 1 namespaces (branch `feat/fp1-domain-namespaces`)

### Task 6: Closed core namespaces plus open domain namespaces

**Files:**
- Create: `decisions/0020-freeze-point-1-domain-namespaces.md`
- Modify: `src/cric_core/identifiers/__init__.py`
- Modify: `tests/identifiers/test_identifier.py:28-44,86-110`
- Modify: `decisions/0004-freeze-point-1-identifier-format.md` (Status line
  becomes `Accepted — Architecture Freeze Point 1 (decision 2 superseded by
  ADR-0020)`)

**Interfaces:** Produces:
- `CORE_NAMESPACES: Final[frozenset[str]]`
- `CricId.is_domain_namespace -> bool`
- `CricId.parse` (unchanged signature)

- [ ] **Step 1: Write the failing tests**

```python
CORE = ["core", "knowledge", "data", "ingest", "models", "agents", "api", "ui", "docs", "review"]

@pytest.mark.parametrize("ns", CORE)
def test_core_namespaces_parse_and_are_not_domain(ns):
    assert CricId.parse(f"CRIC:{ns}:claim:{VALID_ULID}").is_domain_namespace is False

@pytest.mark.parametrize("ns", ["cryosphere", "glof", "flood", "heat_stress"])
def test_any_wellformed_non_core_namespace_is_a_domain(ns):
    assert CricId.parse(f"CRIC:{ns}:event:{VALID_ULID}").is_domain_namespace is True

@pytest.mark.parametrize("ns", ["Flood", "1flood", "flo-od", "flo od", ""])
def test_malformed_namespace_is_rejected(ns):
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:{ns}:event:{VALID_ULID}")

def test_core_namespaces_constant_is_exactly_the_ten_stems():
    assert CORE_NAMESPACES == frozenset(CORE)
```

Delete `test_namespace_not_in_closed_set_is_rejected` and the "twelve closed
stems" test; both rulings are superseded.

- [ ] **Step 2: Run them and see them fail**

Run: `env -u PYTHONHOME -u PYTHONPATH .venv/bin/pytest tests/identifiers -v`
Expected: FAIL with `ImportError: CORE_NAMESPACES`.

- [ ] **Step 3: Implement**
  - Rename `_VALID_NAMESPACES` to the public `CORE_NAMESPACES` (10 stems).
  - The namespace check becomes "matches `^[a-z][a-z0-9_]*$`".
  - Add the `is_domain_namespace` property: `self.namespace not in CORE_NAMESPACES`.
  - Trim the module docstring to what the module does, plus links to ADR-0004
    and ADR-0020.

- [ ] **Step 4: Run the tests; they pass. Then run the full suite, ruff, mypy, and regenerate the README.**

- [ ] **Step 5: Write ADR-0020**
  - Title `# ADR-0020: Freeze Point 1 — domain namespaces are open`, Status
    `Proposed — Architecture Freeze Point 1 candidate`.
  - Content:
    - the 10 core namespaces;
    - the domain pattern;
    - duplicates are caught by a future org-level registry, not by core;
    - "no production IDs existed on 2026-12-06; nothing migrated".
  - Negative test: `CRIC:flood:event:…` parses with no change to core.

- [ ] **Step 6: Adversarial review and sign-off**
  - Run the `codex` challenge pass.
  - Once the approver signs, change the Status to `Accepted — Architecture
    Freeze Point 1`.
  - Commit, push, `gh pr create`, and wait.

---

## PR 4: temporal model, Freeze Point 3 (branch `feat/temporal-model`)

### Task 7: ADR-0021 and the registry §7 edit

**Files:**
- Create: `decisions/0021-freeze-point-3-event-time-uncertainty.md`
- Modify: `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md` §7
  (add per-endpoint `uncertainty: {start: {…}, end: {…}}` and `instant` under both
  `event_time` and `observation_time`, a per-value approximate flag, and the block's
  rules)

- [ ] **Step 1: Write ADR-0021**
  - Title: `# ADR-0021: Freeze Point 3 — partial-date instants and per-endpoint uncertainty for event and observation time`.
  - Content:
    - the evidence: `GLOF-Ontology.md` §Temporal, which lists "earliest/latest
      possible time", and TEO's "Partial and Uncertain Dates" list;
    - ADR-0016 left the shape open;
    - the old and new registry text, quoted (ADR-0018);
    - `event_time.precision` stays an unvalidated string pending D33.
  - Status starts as Proposed.
- [ ] **Step 2: Edit registry §7**
- [ ] **Step 3: Adversarial review and approver sign-off; Status becomes Accepted**
- [ ] **Step 4: Commit** `docs: ADR-0021 FP3 -- partial-date instants and per-endpoint event and observation uncertainty`

### Task 8: `cric_core.temporal`

Implements ADR-0021 (`decisions/0021-freeze-point-3-event-time-uncertainty.md`) and
the registry §7 rules it quotes. Where this task and the ADR differ, the ADR governs.

**Files:**
- Create: `src/cric_core/temporal/__init__.py`
- Test: `tests/temporal/test_temporal.py`

**Interfaces:** Produces (all models frozen, `extra="forbid"`):
- `PartialTime = Annotated[str, AfterValidator(_check_partial_time)]`: accepts exactly
  the five §7 forms (year, year-month, date, local timestamp, zoned timestamp) under the
  BI/BO grammar. The validated value is the original string, unchanged (no parsing into
  `datetime`, no normalisation).
- `ZonedTimestamp = Annotated[StrictStr, AfterValidator(_check_zoned_timestamp)]` (CA):
  only the zoned-timestamp form of the BI/BO grammar; strict `str` input, so a number
  is rejected; the validated value is the original string, so `"2024-01-01T00:00Z"`
  round-trips unchanged.
- `UncertaintyPart(earliest: PartialTime | None = None, latest: PartialTime | None = None, earliest_exclusive: bool = False, latest_exclusive: bool = False, earliest_approximate: bool = False, latest_approximate: bool = False)` (CL)
- `Uncertainty(start: UncertaintyPart | None = None, end: UncertaintyPart | None = None)`
- `EventTime(start: PartialTime | None = None, end: PartialTime | None = None, instant: bool = False, start_approximate: bool = False, end_approximate: bool = False, precision: str | None = None, uncertainty: Uncertainty | None = None)`
- `ObservationTime(start: PartialTime | None = None, end: PartialTime | None = None, instant: bool = False, start_approximate: bool = False, end_approximate: bool = False, acquisition_time: PartialTime | None = None, acquisition_approximate: bool = False, uncertainty: Uncertainty | None = None)`
- Every boolean flag reads `null` as `False` (BD, AD13, AD14).
- `ValidTime(valid_from: PartialTime | None = Field(None, alias="from"), to: PartialTime | None = None, from_approximate: bool = False, to_approximate: bool = False)`
  - `populate_by_name=True`; callers dump with `by_alias=True`.
- `SystemTime(created_at: ZonedTimestamp | None = None, updated_at: ZonedTimestamp | None = None, superseded_at: ZonedTimestamp | None = None)` (BE, CA)
- `Temporal(event_time: EventTime | None = None, observation_time: ObservationTime | None = None, valid_time: ValidTime | None = None, system_time: SystemTime | None = None)`

**Validators:**
1. **Grammar (BI, BO):** in `PartialTime`, as described above.
2. **Closure (BD):**
   - `extra="forbid"` everywhere;
   - an `UncertaintyPart` has at least one bound;
   - an exclusive or approximate flag set to `True` without its value or bound is
     rejected (BD, AD14, CL);
   - an `Uncertainty` has at least one part;
   - with `instant` true, `end` and `uncertainty.end` are rejected (AD13);
   - no temporal field marks inference: an inferred interval is bounds plus a
     `ProvenanceRecord` (AD14), so an `inferred` key is rejected by `extra="forbid"`.
3. **Ordering (BF, BH, BP, BR, BS, BV, BZ, CE, CF, CG, CJ, CK):** one helper,
   `_offsets(lower, upper) -> OffsetInterval`. It returns the UTC offsets for which
   some instant satisfies both constraints: an interval with open or closed ends,
   possibly empty.
   - Each constraint is a `PartialTime` plus a side and an exclusive flag.
   - A lower constraint admits instants at or after the value's first instant. If it is
     exclusive, it admits only instants after the value's whole period, or after its
     one instant.
   - An upper constraint is the mirror image.
   - A year, year-month, date or minute-precision timestamp covers its whole period.
   - Two zoned values, or two zoneless values compared on the wall clock (CK, even
     across sides), do not depend on the offset: the result is every offset or none.
   - A zoneless value against a zoned one reads the zoneless value at an unknown offset
     `o`; the pair holds for a half-line of `o`.

   Each value flagged approximate (`start_approximate`, `end_approximate`,
   `acquisition_approximate`, `from_approximate`, `to_approximate`, or a part's
   `earliest_approximate`/`latest_approximate`) contributes no constraint, on its own
   (CE, CL). For each endpoint, the lower constraints are the unflagged nominal value
   and the unflagged `earliest`, and the upper constraints are the unflagged nominal
   value and the unflagged `latest`. With `instant` true, a
   present `acquisition_time` is both a lower and an upper constraint of `start` (CF).

   Within each of `event_time`, `observation_time` and `valid_time`, reject if any
   pair's `_offsets` interval misses `[-12:00, +14:00]`. The pairs are:
   - every lower/upper pair of the same endpoint (BP, BS, CF);
   - every lower constraint of `start` against every upper constraint of `end` (BF,
     BR);
   - a non-instant `acquisition_time` as an upper constraint against `start`'s lower
     constraints, and as a lower constraint against `end`'s upper constraints (BV).

   This pairwise form is exactly equivalent to the §7 per-side shared-offset model,
   never stricter and never looser (CJ), so no per-side intersection is computed.

   For `valid_time`, `from` is the start and `to` is the end; it has no bounds. The
   dimensions are not checked against each other.
4. **`system_time` (BX, CA):** `created_at <= updated_at`, compared as instants; the
   stored values stay the original strings.

   These are `model_validator(mode="after")` checks.

- [ ] **Step 1: Write the failing tests**

One named test per ADR-0021 negative-test row.

```python
def ok(raw):
    return Temporal.model_validate(raw)

def bad(raw):
    with pytest.raises(ValidationError):
        Temporal.model_validate(raw)

def test_year_only_event_is_kept_verbatim():
    assert ok({"event_time": {"start": "1994"}}).event_time.start == "1994"

def test_month_only_observation_is_kept_verbatim():
    assert ok({"observation_time": {"start": "2002-08"}}).observation_time.start == "2002-08"

def test_date_only_valid_time_is_kept_verbatim_with_from_alias():
    t = ok({"valid_time": {"from": "2002-08-14", "to": "2002-08-14"}})
    assert t.model_dump(by_alias=True, exclude_none=True)["valid_time"] == {"from": "2002-08-14", "to": "2002-08-14"}

def test_local_time_is_kept_verbatim():
    assert ok({"event_time": {"start": "1994-08-03T10:30:00"}}).event_time.start == "1994-08-03T10:30:00"

def test_acquisition_known_between_two_dates_is_separate_from_event_time():  # AD12, AD13
    t = ok({"event_time": {"start": "2002-08-09"},
            "observation_time": {"instant": True,
                                 "uncertainty": {"start": {"earliest": "2002-08-10", "latest": "2002-08-14"}}}})
    assert t.event_time.start == "2002-08-09"
    assert t.observation_time.instant is True
    assert t.observation_time.uncertainty.start.earliest == "2002-08-10"

@pytest.mark.parametrize("block", ["event_time", "observation_time"])
def test_onset_only_instant_and_instant_with_an_end(block):  # AD13
    onset = ok({block: {"start": "1994-08-03"}})
    assert getattr(onset, block).instant is False and getattr(onset, block).end is None
    assert getattr(ok({block: {"start": "1994-08-03", "instant": True}}), block).instant is True
    bad({block: {"start": "1994-08-03", "instant": True, "end": "1994-08-04"}})
    bad({block: {"start": "1994-08-03", "instant": True,
                 "uncertainty": {"end": {"earliest": "1994-08-04"}}}})

def test_about_august_1994_is_flagged_not_bounded():  # AD14, TEO :121
    t = ok({"event_time": {"start": "1994-08", "start_approximate": True}})
    assert t.event_time.start == "1994-08" and t.event_time.start_approximate is True
    assert t.event_time.uncertainty is None
    bad({"event_time": {"start_approximate": True}})

def test_inferred_interval_is_bounds_and_no_temporal_inference_field():  # AD14, TEO :122
    t = ok({"event_time": {"uncertainty": {"start": {"earliest": "1994-07", "latest": "1994-08"}}}})
    assert t.event_time.uncertainty.start.latest == "1994-08"
    bad({"event_time": {"inferred": True,
                        "uncertainty": {"start": {"earliest": "1994-07", "latest": "1994-08"}}}})
    # The lineage half lands with the CRICObject slice (CH); see the note after this block.

def test_rainfall_with_uncertain_onset_and_end_is_lossless():
    u = {"start": {"earliest": "2024-07-01T10:00:00+05:45", "latest": "2024-07-01T11:00:00+05:45"},
         "end": {"earliest": "2024-07-01T14:00:00+05:45", "latest": "2024-07-01T15:00:00+05:45"}}
    t = ok({"event_time": {"uncertainty": u}})
    assert t.model_dump(exclude_defaults=True)["event_time"]["uncertainty"] == u

@pytest.mark.parametrize("u", [
    {"start": {"earliest": "1994-07", "latest": "1994-08"}},           # onset only
    {"end": {"earliest": "2024-07-01T14:00:00+05:45"}},               # end only
    {"start": {"latest": "1994-08-03", "latest_exclusive": True}},     # before
    {"start": {"earliest": "1994-08-03", "earliest_exclusive": True}}, # after
    {"start": {"earliest": "1994-08-03", "latest": "1994-08-03"}},     # equality, date
    {"start": {"earliest": "1994-08-03T10:30Z", "latest": "1994-08-03T10:30Z"}},  # equality, timestamp
    {"start": {"earliest": "1994-08-03", "earliest_exclusive": True,
               "latest": "1994-08-05", "latest_exclusive": True}},     # 4 August remains
])
def test_valid_uncertainty(u):
    ok({"event_time": {"uncertainty": u}})

@pytest.mark.parametrize("u", [
    {"start": {"earliest": "1994-08-03", "latest": "1994-08-03", "latest_exclusive": True}},
    {"start": {"earliest": "1994-08-03", "latest": "1994-08-03", "earliest_exclusive": True}},
    {"start": {"earliest": "1994-08-03T10:30:00Z", "latest": "1994-08-03T10:30:00Z", "latest_exclusive": True}},
    {"start": {"earliest": "1994-08-03", "earliest_exclusive": True,
               "latest": "1994-08-04", "latest_exclusive": True}},
])
def test_empty_part_is_rejected(u):  # BP
    bad({"event_time": {"uncertainty": u}})

def test_strict_and_inclusive_bounds_are_distinct_and_null_flag_is_false():
    a = ok({"event_time": {"uncertainty": {"start": {"latest": "1994-08-03"}}}})
    b = ok({"event_time": {"uncertainty": {"start": {"latest": "1994-08-03", "latest_exclusive": True}}}})
    c = ok({"event_time": {"uncertainty": {"start": {"latest": "1994-08-03", "latest_exclusive": None}}}})
    assert a != b and a == c

def test_orphan_exclusive_flag_is_rejected():  # BD
    bad({"event_time": {"uncertainty": {"start": {"latest": "1994-08-03", "earliest_exclusive": True}}}})

@pytest.mark.parametrize("block,raw,valid", [
    ("event_time", {"start": "1994-08-03", "end": "1994-08-04"}, True),            # adjacent
    ("event_time", {"start": "1994-08-04", "end": "1994-08-03"}, False),
    ("event_time", {"start": "1994-08-03T23:59:59", "end": "1994-08-03"}, True),   # mixed zoneless
    ("event_time", {"start": "1994-08-04T00:00:00", "end": "1994-08-03"}, False),
    ("event_time", {"start": "1994-08-03", "end": "1994-08-02T10:00:00Z"}, True),  # offset extremes
    ("event_time", {"start": "1994-08-03", "end": "1994-08-02T09:59:59Z"}, False),
    ("event_time", {"start": "1994-08-04T11:59:59Z", "end": "1994-08-03"}, True),
    ("event_time", {"start": "1994-08-04T12:00:00Z", "end": "1994-08-03"}, False),
    ("observation_time", {"start": "1994-08-04", "end": "1994-08-03"}, False),
    ("valid_time", {"from": "1994-08-04", "to": "1994-08-03"}, False),
])
def test_ordering(block, raw, valid):  # BF, BH
    (ok if valid else bad)({block: raw})

def test_offsets_per_side():  # CG: start side about -02:00, end side about -04:00
    ok({"event_time": {"start": "2024-07-01T10:00", "end": "2024-07-01T11:00",
        "uncertainty": {"start": {"earliest": "2024-07-01T12:00Z", "latest": "2024-07-01T12:00Z"},
                        "end": {"earliest": "2024-07-01T15:00Z", "latest": "2024-07-01T15:00Z"}}}})

@pytest.mark.parametrize("end,valid", [("2024-07-01T11:30:00Z", False), ("2024-07-01T12:30:00Z", True)])
def test_local_start_with_zoned_bounds_against_zoned_end(end, valid):  # CJ: BR's direct zoned check
    (ok if valid else bad)({"event_time": {"start": "2024-07-01T10:00:00", "end": end,
        "uncertainty": {"start": {"earliest": "2024-07-01T12:00:00Z", "latest": "2024-07-01T12:00:00Z"}}}})

@pytest.mark.parametrize("flag,valid", [(True, True), (False, False)])
def test_approximate_values_are_never_hard_limits(flag, valid):  # CE
    (ok if valid else bad)({"event_time": {"start": "1994-08", "start_approximate": flag,
        "end": "1994-09-01", "uncertainty": {"start": {"earliest": "1994-09-01"}}}})
    (ok if valid else bad)({"event_time": {"start": "1994-09-02",   # bound at a month edge
        "uncertainty": {"start": {"latest": "1994-09-01", "latest_approximate": flag}}}})

@pytest.mark.parametrize("start,valid", [("1994-08-25", True), ("1994-08-05", False)])
def test_exact_bound_still_limits_beside_an_approximate_one(start, valid):  # CL
    (ok if valid else bad)({"event_time": {"start": start, "uncertainty": {"start": {
        "earliest": "1994-08-10", "latest": "1994-08-20", "latest_approximate": True}}}})

@pytest.mark.parametrize("block,raw", [
    ("valid_time", {"from_approximate": True}),
    ("observation_time", {"acquisition_approximate": True}),
    ("event_time", {"uncertainty": {"start": {"earliest": "1994-08-10", "latest_approximate": True}}}),
])
def test_orphan_approximate_flag_is_rejected(block, raw):  # CL
    bad({block: raw})

@pytest.mark.parametrize("ot,valid", [
    ({"start": "2002-08-10T10:00:00Z", "acquisition_time": "2002-08-20T10:00:00Z"}, False),
    ({"uncertainty": {"start": {"earliest": "2002-08-10T10:00:00Z", "latest": "2002-08-10T10:00:00Z"}},
      "acquisition_time": "2002-08-20T10:00:00Z"}, False),
    ({"start": "2002-08", "acquisition_time": "2002-08-12"}, True),
    ({"start": "2002-08", "uncertainty": {"start": {"earliest": "2002-08-10", "latest": "2002-08-14"}},
      "acquisition_time": "2002-08-12"}, True),
])
def test_instant_acquisition_is_the_same_moment(ot, valid):  # CF
    (ok if valid else bad)({"observation_time": {"instant": True, **ot}})

@pytest.mark.parametrize("et,valid", [
    ({"uncertainty": {"start": {"earliest": "2024-08-10"}, "end": {"latest": "2024-08-05"}}}, False),
    ({"uncertainty": {"start": {"earliest": "2024-08-01", "latest": "2024-08-06"}, "end": {"latest": "2024-08-05"}}}, True),
])
def test_joint_endpoints(et, valid):  # BR
    (ok if valid else bad)({"event_time": et})

@pytest.mark.parametrize("et,valid", [
    ({"start": "1994-08-10", "uncertainty": {"start": {"latest": "1994-08-03"}}}, False),
    ({"start": "1994-08", "uncertainty": {"start": {"earliest": "1994-08-15"}}}, True),
])
def test_nominal_overlaps_its_bounds(et, valid):  # BS
    (ok if valid else bad)({"event_time": et})

@pytest.mark.parametrize("v", ["1994-08-03T10:30", "1994-08-03T10:30Z"])
def test_seconds_are_optional(v):  # BO
    assert ok({"event_time": {"start": v}}).event_time.start == v

@pytest.mark.parametrize("v", [
    "1994-8", "1994-08-3", "1995-02-29", "1994-08-03T24:00:00Z",
    "1994-08-03T10:30:00+15:00", "1994-08-03 10:30:00", "1994-08-03T10:30.5",
    "1994-08-03T10:30-00:00", "0000", " 1994",
])
def test_grammar_rejections(v):  # BI, BO
    bad({"event_time": {"start": v}})

@pytest.mark.parametrize("acq,valid", [("2002-08-20", False), ("2002-08-12", True)])
def test_acquisition_time_lies_within_the_observation(acq, valid):  # BV
    (ok if valid else bad)({"observation_time": {"start": "2002-08-10", "end": "2002-08-14", "acquisition_time": acq}})

def test_system_time_created_at_not_after_updated_at():  # BX
    bad({"system_time": {"created_at": "2024-10-02T00:00:00Z", "updated_at": "2024-10-01T00:00:00Z"}})

def test_system_time_must_be_zoned():  # BE
    bad({"system_time": {"created_at": "1994-08-03T10:30:00"}})

def test_system_time_is_a_verbatim_strict_string():  # CA
    bad({"system_time": {"created_at": 1704067200}})
    t = ok({"system_time": {"created_at": "2024-01-01T00:00Z"}})
    assert t.system_time.created_at == "2024-01-01T00:00Z"
    assert t.model_dump(exclude_none=True)["system_time"] == {"created_at": "2024-01-01T00:00Z"}

@pytest.mark.parametrize("u", [{}, {"start": {}}, {"start": {"earliest": None}},
                               {"start": {"earliest": "1994", "note": "x"}}])
def test_uncertainty_closure(u):  # BD
    bad({"event_time": {"uncertainty": u}})

def test_omission_asserts_nothing():  # TEO :123, BM
    ok({"event_time": {"uncertainty": None}})
    assert ok({"valid_time": {"from": "2002-08-14"}}).valid_time.to is None

@pytest.mark.parametrize("block,raw", [
    ("valid_time", {"open_ended": True}),        # ADR-0016 exclusion 1
    ("observation_time", {"precision": "day"}),  # ADR-0016 exclusion 2
])
def test_adr_0016_excluded_fields_are_rejected(block, raw):
    bad({block: raw})

def test_precision_is_an_unvalidated_string_pending_d33():
    assert ok({"event_time": {"precision": "season"}}).event_time.precision == "season"
```

The inferred-interval lineage is not fully a Task 8 test (ruling CH). Its integration
test lands with the CRICObject slice (PR 5, Task 13, in this plan). It covers the owning
object's `record_ids` pointing to a `ProvenanceRecord` whose `object_id` equals the
object's id, that record's `parents`, and a `transformation` naming the temporal
inference. Which temporal field the record inferred is outside the current contract;
the transformation text names it.

The conflicting-dates row (two Claims) is not a Task 8 test. `Claim` has no subtype
contract yet (see ADR-0021's two-Claim negative test, ruling BT); the test is deferred to PR 5's `Claim`
work (ruling BY).

- [ ] **Step 2: Run them and see them fail** (`ModuleNotFoundError: cric_core.temporal`)
- [ ] **Step 3: Implement the models and validators above**
  - The module docstring links ADR-0012, ADR-0016 and ADR-0021.
- [ ] **Step 4: Run the tests; they pass. Then run the full suite, ruff, mypy, and regenerate the README.**
- [ ] **Step 5: Commit, push, `gh pr create` (PR 4 = Tasks 7 and 8), and wait**

---

## PR 5: CRICObject and the slice (branch `feat/cricobject-slice`)

### Task 9: Object blocks (`cric_core.objects.blocks`)

**Files:**
- Create: `src/cric_core/objects/__init__.py` (re-exports only)
- Create: `src/cric_core/objects/blocks.py`
- Test: `tests/objects/test_blocks.py`

**Interfaces:** Consumes `KnowledgeStateStatus`, `Origin`, `VerificationMethod`
(`knowledge_state`), `LicenceStatus` (`provenance`), `RelationshipPredicate`
(`relationships`), `ValidTime` (Task 8) and `CricId` (Task 6). Produces:
- `EpistemicStatus(StrEnum)`: `observed, reported, derived, inferred, simulated, hypothesised, disputed, unknown`
- `NegativeCaseValue(StrEnum)`: `confirmed_negative, probable_negative, no_known_event, unknown, unobserved, not_applicable`
- `Verification(method: VerificationMethod | None = None, verified_by: str | None = None, verified_at: AwareDatetime | None = None)`
- `KnowledgeStateBlock(status: KnowledgeStateStatus, origin: Origin, verification: Verification | None = None)`
- `ObjectLicensing(licence: LicenceStatus, licence_uri: str | None = None, attribution: str | None = None, redistribution: str | None = None, derivative_use: str | None = None, notes: str | None = None)`
- `RelationshipEntry(predicate: RelationshipPredicate, target: str, confidence: float | None = None, status: KnowledgeStateStatus | None = None, source_nodes: tuple[str, ...] = (), valid_time: ValidTime | None = None)`
  - `target` and each `source_nodes` entry must parse as `CricId`;
  - `confidence` must be in `[0, 1]`.
- `SpatialBlock(centroid: tuple[float, float] | None = None, bbox: tuple[float, float, float, float] | None = None, crs: str = "EPSG:4326", geometry_ref: str | None = None)`
  - Order is lon, lat. When `crs == "EPSG:4326"`: lon in `[-180, 180]`,
    lat in `[-90, 90]`.
  - bbox is `(min_lon, min_lat, max_lon, max_lat)`, with min ≤ max.
- `EpistemicBlock(status: EpistemicStatus, confidence: float | None = None, confidence_method: str | None = None, completeness: str | None = None)`
- `ProvenancePointer(record_ids: tuple[str, ...] = (), source_nodes: tuple[str, ...] = (), parent_nodes: tuple[str, ...] = (), content_sha256: str | None = None)`
  - Every ID must parse as `CricId`;
  - `content_sha256` must match `^[0-9a-f]{64}$`.

- [ ] **Step 1: Write the failing tests**
  - **Valid:** one valid construction per block.
  - **Rejected:**
    - `EpistemicBlock(status="false")`, `"absent"` and `"not detected"`
      (ADR-0012);
    - `NegativeCaseValue("false")`;
    - `confidence=1.5`;
    - `centroid=(200.0, 10.0)`;
    - a bbox with min > max;
    - a `target` that isn't a CricId;
    - an uppercase hex `content_sha256`;
    - an extra key `knowlege_state` on `KnowledgeStateBlock` (Review Focus 4).
  - **`unknown` stays `unknown`:**
    `EpistemicBlock(status="unknown").status is EpistemicStatus.UNKNOWN`.
- [ ] **Step 2: Run them and see them fail**
- [ ] **Step 3: Implement the blocks.** The docstring links ADR-0019, ADR-0012 and ADR-0015.
- [ ] **Step 4: Run the tests; they pass. Then ruff and mypy.**
- [ ] **Step 5: Commit** `feat: CRICObject blocks (FP2)`

### Task 10: `CRICObject`, `Entity`, `SourceObject`, `Observation`

**Files:**
- Create: `src/cric_core/objects/base.py`
- Modify: `src/cric_core/objects/__init__.py` (re-exports)
- Test: `tests/objects/test_base.py`

**Interfaces:** Consumes Task 9 blocks and `Temporal` (Task 8). Produces:
- `type_segment(type_name: str) -> str`: PascalCase to snake_case, e.g.
  `"GlacialLake"` → `"glacial_lake"`, `"ProvenanceRecord"` → `"provenance_record"`.
- `CRICObject(BaseModel)`, with fields in this order:
  - `id: str`, `type: str`, `subtype: str | None = None`, `title: str`;
  - `aliases: tuple[str, ...] = ()`, `schema_version: str`, `ontology_version: str`;
  - `knowledge_state: KnowledgeStateBlock`, `temporal: Temporal = Temporal()`;
  - `provenance: ProvenancePointer`, `licensing: ObjectLicensing`;
  - `relationships: tuple[RelationshipEntry, ...] = ()`, `tags: tuple[str, ...] = ()`;
  - `spatial: SpatialBlock | None = None`, `epistemic: EpistemicBlock | None = None`.

  Validators:
  - `id` parses as `CricId`, and its type segment equals `type_segment(type)`;
  - `provenance.record_ids` is non-empty unless `type == "Source"`.
- `Entity(CRICObject)`: no new fields.
- `SourceObject(CRICObject)`: `type: Literal["Source"] = "Source"`,
  `uris: tuple[str, ...] = ()`, `publisher: str | None = None`.
- `ValueUncertainty(lower: float, upper: float)`, with lower ≤ upper.
- `Observation(CRICObject)`:
  - `type: Literal["Observation"] = "Observation"`, `subject_id: str`, `variable: str`;
  - `value: float` (finite; bool and str rejected), `unit: str` (non-empty);
  - `method: str | None = None`, `source: str`, `quality: str | None = None`;
  - `uncertainty: ValueUncertainty | None = None`.

  Validators:
  - `subject_id` and `source` parse as `CricId`;
  - `temporal.observation_time` is not `None`;
  - when `uncertainty` is set, lower ≤ value ≤ upper.

- [ ] **Step 1: Write the failing tests**
  - A helper `make_observation(**overrides) -> dict` builds a valid raw
    Observation:
    - id `CRIC:core:observation:01HZY3K7Q8M2N4P6R8T0V2W4X8`;
    - `record_ids` = (`CRIC:core:provenance_record:01HZY3K7Q8M2N4P6R8T0V2W4XA`,);
    - value 1.23, unit `"km2"`, uncertainty 1.18–1.28;
    - an `observation_time.acquisition_time`.
  - Assertions:
    - the valid observation validates;
    - `value` of `False`, `"1.23"`, `float("nan")` and `float("inf")` each raise
      `ValidationError` (Review Focus 1);
    - an uncertainty of 1.30–1.40 raises, because the value is outside the
      interval;
    - a missing `observation_time` raises;
    - id `CRIC:core:claim:…` with `type: Observation` raises (segment mismatch);
    - a non-Source object with empty `record_ids` raises;
    - a `SourceObject` with empty `record_ids` validates;
    - `type_segment("GlacialLake") == "glacial_lake"`.
- [ ] **Step 2: Run them and see them fail**
- [ ] **Step 3: Implement.**
  - Reject bool and str before float coercion with a `field_validator(mode="before")`.
  - Use `math.isfinite`.
- [ ] **Step 4: Run the tests; they pass. Then ruff and mypy.**
- [ ] **Step 5: Commit** `feat: CRICObject, Entity, SourceObject, Observation (FP2)`

### Task 11: OKF load/dump and the graph check (`cric_core.okf`)

**Files:**
- Modify: `pyproject.toml`
  - `dependencies` add `"pyyaml>=6.0.2,<7"`;
  - `dev` add `"types-PyYAML"` and `"jsonschema>=4.23,<5"`;
  - add a two-line comment, nothing longer.
- Create: `src/cric_core/okf/__init__.py`
- Test: `tests/okf/test_okf.py`

**Interfaces:** Consumes Task 10 classes and `ProvenanceRecord`. Produces:
- `OKF_VERSION: Final = "0.1"`
- `class OkfError(ValueError)`
- `Node = CRICObject | ProvenanceRecord`
- `class OkfDocument(NamedTuple): node: Node; body: str`
- `DEFAULT_TYPES: Mapping[str, type[CRICObject]] = {"Entity": Entity, "Source": SourceObject, "Observation": Observation}`
- `def loads(text: str, types: Mapping[str, type[CRICObject]] = DEFAULT_TYPES) -> OkfDocument`
- `def load_file(path: Path, types: Mapping[str, type[CRICObject]] = DEFAULT_TYPES) -> OkfDocument`
- `def dumps(doc: OkfDocument) -> str`
- `class GraphProblem(NamedTuple): node_id: str; kind: str; detail: str`
  - `kind` ∈ {`duplicate_id`, `missing_record`, `record_object_mismatch`,
    `dangling_reference`}.
- `def check_graph(docs: Iterable[OkfDocument]) -> list[GraphProblem]`

How it behaves:
- **`loads`:**
  - Accepts `\n` or `\r\n`.
  - The text must start with `---`; the frontmatter ends at the next line that
    is exactly `---`; the remainder (after one newline) is the body.
  - `yaml.safe_load` only. A `yaml.YAMLError` becomes an `OkfError`.
  - `okf_version` must equal `OKF_VERSION` and is popped.
  - `type == "ProvenanceRecord"` → `ProvenanceRecord`; otherwise `types[type]`.
    An unknown type gives an `OkfError` naming it.
  - Unknown top-level keys in a ProvenanceRecord file raise an `OkfError`. They
    are checked against `ProvenanceRecord.model_fields`, because the Freeze
    Point 4 model doesn't forbid extras and this round leaves it untouched.
  - A Pydantic `ValidationError` is wrapped in an `OkfError` that names the file
    or type.
  - If `node` is a `CRICObject` with `provenance.content_sha256` set, the
    SHA-256 of the body (UTF-8, `\r\n` normalised to `\n`) must match;
    otherwise `OkfError`.
- **`dumps`:** writes `---\n` + `yaml.safe_dump({"okf_version": OKF_VERSION, **node.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_defaults=False)}, sort_keys=False, allow_unicode=True)` + `---\n` + body.
- **`check_graph`:**
  - `duplicate_id` when one ID appears twice (Review Focus 5).
  - For each non-Source `CRICObject`:
    - each `provenance.record_ids` entry must be a loaded ProvenanceRecord whose
      `object_id` equals the object's `id` (`missing_record` /
      `record_object_mismatch`);
    - each relationship `target`, `Observation.subject_id` and
      `Observation.source` must be a loaded node (`dangling_reference`).
  - For each ProvenanceRecord: `parents` and `source.node_ids` must be loaded
    nodes (`dangling_reference`).
  - The result is sorted by `(node_id, kind)`.

- [ ] **Step 1: Write the failing tests** (use the Task 10 helper to build text via `dumps`)
  - Round trip: `loads(dumps(doc)) == doc` for an Observation and for a
    ProvenanceRecord.
  - CRLF input loads to the same node.
  - `"no frontmatter"` → `OkfError`.
  - `okf_version: "9.9"` → `OkfError`.
  - `type: Glacier` with default types → `OkfError` whose message contains
    `Glacier`.
  - A frontmatter containing `!!python/object/apply:os.system ["true"]` →
    `OkfError` (Review Focus 3).
  - An extra key `knowlege_state: {}` → `OkfError` (Review Focus 4).
  - A ProvenanceRecord file with an extra key `parent: []` → `OkfError`
    (Review Focus 4).
  - A body edited after hashing → `OkfError`.
  - `check_graph` returns exactly
    `[GraphProblem(<obs id>, "missing_record", ...)]` when the record file is
    omitted.
  - `check_graph` reports `duplicate_id` when the same doc appears twice.
  - `check_graph` reports `dangling_reference` for an unknown relationship
    target.
- [ ] **Step 2: Reinstall and see the tests fail**

  `.venv/bin/pip install -e ".[dev]"`, then run the tests and see them fail.
- [ ] **Step 3: Implement the module.** The docstring links ADR-0019.
- [ ] **Step 4: Run the tests; they pass. Then ruff and mypy.**
- [ ] **Step 5: Commit** `feat: OKF load/dump and graph check`

### Task 12: JSON Schema export and the CI drift check (`cric_core.schema`)

**Files:**
- Create: `src/cric_core/schema/__init__.py` and `src/cric_core/schema/__main__.py`
- Create: `schemas/*.schema.json` (generated, committed)
- Modify: `.github/workflows/ci.yml` (add a step after "Build-status freshness check")
- Test: `tests/schema/test_schema.py`

**Interfaces:** Produces:
- `EXPORTED: Final = (CRICObject, Entity, SourceObject, Observation, ProvenanceRecord)`
- `def export_schemas() -> dict[str, str]`
  - The filename is `f"{cls.__name__}.schema.json"`.
  - The value is
    `json.dumps(cls.model_json_schema(by_alias=True, mode="validation"), indent=2, sort_keys=True) + "\n"`.
- `def write_schemas(out_dir: Path) -> None`
- CLI: `python -m cric_core.schema [--check] [--out schemas]`. With `--check` it
  exits 1 and prints the drifted filenames if anything differs from disk.

- [ ] **Step 1: Write the failing tests**
  - `set(export_schemas()) == {"CRICObject.schema.json", "Entity.schema.json", "SourceObject.schema.json", "Observation.schema.json", "ProvenanceRecord.schema.json"}`.
  - Every schema is valid JSON Schema:
    `jsonschema.Draft202012Validator.check_schema(json.loads(s))`.
  - After `write_schemas(tmp_path)`, running `--check` against `tmp_path`
    exits 0; editing one file makes it exit 1.
- [ ] **Step 2: Run them and see them fail**
- [ ] **Step 3: Implement, then write the schemas**

  Run `python -m cric_core.schema` to write `schemas/`.
- [ ] **Step 4: Add the CI step**

  Add a step named `Schema freshness check` that runs
  `python -m cric_core.schema --check`.
- [ ] **Step 5: Run the tests; they pass. Then ruff and mypy.**
- [ ] **Step 6: Commit** `feat: JSON Schema export with CI drift check`

### Task 13: The slice: fixtures, end-to-end test, exit criterion

**Files:**
- Create: `tests/slice/__init__.py`
- Create: `tests/slice/glacial_lake.py`, a test-only extension:
  - `LakeClassification(StrEnum)`: `proglacial, supraglacial, moraine_dammed, ice_dammed, bedrock_dammed, landslide_dammed, composite, unclassified, unknown`;
  - `GlacialLake(Entity)`: `type: Literal["GlacialLake"] = "GlacialLake"`,
    `classification: tuple[LakeClassification, ...] = ()`;
  - `SLICE_TYPES = {**DEFAULT_TYPES, "GlacialLake": GlacialLake}`.
- Create: `tests/slice/fixtures/` with five `.md` files. All IDs share the ULID
  prefix `01HZY3K7Q8M2N4P6R8T0V2W4`:

| File | id | Points to |
|---|---|---|
| `source.md` | `CRIC:core:source:…X6` | none (Source exemption), `uris: ["https://example.org/scene/S2A-fixture"]` |
| `glacial-lake.md` | `CRIC:cryosphere:glacial_lake:…X7` | record `…X9`; relationship `observed_by` → source; `classification: [unknown]`; `spatial` centroid `[86.9, 27.9]`, bbox `[86.89, 27.89, 86.91, 27.91]` |
| `lake-area-observation.md` | `CRIC:core:observation:…X8` | record `…XA`; `subject_id` lake; `source` source; relationship `derived_from` → source; value 1.23 km2, uncertainty 1.18–1.28; `epistemic.status: observed`; `content_sha256` of its body |
| `lake-provenance.md` | `CRIC:core:provenance_record:…X9` | `object_id` lake, `parents` [source] |
| `observation-provenance.md` | `CRIC:core:provenance_record:…XA` | `object_id` observation, `parents` [source], `integrity.content_sha256` set (`source.uris` only) |

  - Lake and observation titles say "(fixture)".
  - Licence: `open_redistribution`.
  - Knowledge state: `candidate` / `deterministic_pipeline`.
- Create: `tests/slice/test_slice.py`, including the inferred-interval lineage integration test (ADR-0021 ruling CH; see Task 8)
- Modify: `README.md` (regenerated block, plus one line in the build status
  template, below)
- Modify: `scripts/generate_build_status.py`: add a line
  `- **Phase 1 exit criterion (canonical OKF nodes validate):** {slice_state}`,
  where `slice_state` is `met` if `tests/slice/test_slice.py` exists and
  passed, otherwise `not met`. Derive it from the same pytest run with
  `-rA`-style parsing, or a second targeted run; it must fail loudly, never
  default.
- Test: `tests/test_generate_build_status.py` (add a case for `slice_state`)

- [ ] **Step 1: Write the fixtures**

  Hash the observation body with
  `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1]).read().split('---\n',2)[2].encode()).hexdigest())" tests/slice/fixtures/lake-area-observation.md`.
- [ ] **Step 2: Write `test_slice.py`**

```python
FIX = Path(__file__).parent / "fixtures"

def load_all():
    return [load_file(p, SLICE_TYPES) for p in sorted(FIX.glob("*.md"))]

def test_all_five_fixtures_load_and_the_graph_is_clean():
    docs = load_all()
    assert len(docs) == 5
    assert check_graph(docs) == []

def test_every_fixture_round_trips():
    for doc in load_all():
        assert loads(dumps(doc), SLICE_TYPES) == doc

def test_every_fixture_matches_its_exported_json_schema():
    for p in sorted(FIX.glob("*.md")):
        raw = yaml.safe_load(p.read_text().split("---\n", 2)[1]); raw.pop("okf_version")
        cls = ProvenanceRecord if raw["type"] == "ProvenanceRecord" else SLICE_TYPES[raw["type"]]
        jsonschema.validate(json.loads(json.dumps(raw, default=str)), cls.model_json_schema(by_alias=True))

def test_unknown_classification_survives_round_trip():  # Rule 6
    lake = next(d for d in load_all() if d.node.type == "GlacialLake")
    assert loads(dumps(lake), SLICE_TYPES).node.classification == (LakeClassification.UNKNOWN,)
```

  Negative tests: each one mutates a copy of a fixture's text in memory and
  asserts the specific failure.
  - Observation `value: false` → `OkfError`.
  - `epistemic.status: absent` → `OkfError`.
  - Lake-provenance `parents: []` → `OkfError` (Freeze Point 4 significant rule).
  - Omitting `lake-provenance.md` → `check_graph` contains
    `(…X7, "missing_record")`.
  - The lake relationship target changed to an unloaded ID → `dangling_reference`.
  - Observation `record_ids: []` → `OkfError`.

- [ ] **Step 3: Run the slice tests**

  `env -u PYTHONHOME -u PYTHONPATH .venv/bin/pytest tests/slice -v`. They pass;
  fix fixtures, not assertions.
- [ ] **Step 4: Add `slice_state` to the generator**
  - Add the line to the generator, plus its test.
  - Regenerate the README. Expected block: 7 of 8 Freeze Points; modules
    `identifiers, knowledge_state, objects, okf, provenance, relationships,
    review, schema, temporal`; Phase 1 exit criterion `met`.
- [ ] **Step 5: Run everything**

  Full suite, ruff, mypy, `python -m cric_core.schema --check`,
  `scripts/generate_build_status.py --check` and `python -m build`. All pass.
- [ ] **Step 6: Commit** `feat: first working slice -- Phase 1 exit criterion met`
- [ ] **Step 7: Adversarial review, then open the PR**
  - Run the `codex` challenge pass on the whole PR 5 diff.
  - Brief: "Find an OKF input that loads but violates a Constitutional Rule
    (1, 2, 3, 6) or ADR-0019."
  - Put the findings and their dispositions in the PR body.
  - Push, `gh pr create`, and wait for the approver.
