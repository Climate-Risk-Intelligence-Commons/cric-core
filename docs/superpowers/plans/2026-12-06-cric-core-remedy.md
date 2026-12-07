# cric-core Remedy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace `cric-core`'s ceremony with an honest solo process, rule D10
(Freeze Point 2) and the Freeze Point 1 namespace change, then ship the first
working slice: OKF files for a Source, a GlacialLake, a lake-area Observation and
two ProvenanceRecords that validate, cross-resolve, round-trip, and match
exported JSON Schema.

**Architecture:** Five sequential PRs, each from its own worktree off
`origin/main`. Each PR merges before the next starts, and only the approver
merges. New code is four packages, `temporal`, `type_registry`, `objects` and `okf`, plus a
`schema` exporter, all Pydantic v2, frozen, `extra="forbid"`. ProvenanceRecord
stays the existing standalone Freeze Point 4 model.

**Tech Stack:** Python 3.12, Pydantic `>=2.13.5,<3`, PyYAML (a SafeLoader subclass (no Python tags, aliases, merge or duplicate keys)),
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

**This is a Freeze Point PR.** It implements Freeze Point 2 (ADR-0019) and takes the
first step on D37 under Freeze Point 1 (ADR-0020, ADR-0004 decisions 5–6). Per
`AGENTS.md` §7 and §19 it needs a different-engine adversarial review, recorded in the
PR body, before the approver merges (Task 13, Step 7).

**Contracts this PR implements, which outrank this plan (`AGENTS.md` §3):** ADR-0019
(FP2: `CRICObject`, OKF frontmatter, decisions AD1–AD8, controller rulings P, R–AE),
ADR-0020 (FP1 amendment: rulings AG–AX), ADR-0021 (FP3 amendment, already implemented
as `cric_core.temporal`). The conflicts reconciled into Tasks 9–13 are tabulated in
`.superpowers/sdd/2026-12-06-cric-core-remedy/pr5-preflight-table.md`.

**OPEN items (pending controller ruling).** Each is implemented as the recommended
answer and labelled where it lands, so a different ruling changes one named test:

- **OPEN-1:** `verification.verified_at` is a `ZonedTimestamp` (Task 9).
- **OPEN-2:** `epistemic.confidence` requires `value` and `scale`; `method` is optional (Task 9).
- **OPEN-3:** relationship `confidence` stays in `[0, 1]` (Task 9).
- **OPEN-4:** an Observation's `observation_time` must assert something (Task 10).
- **OPEN-5:** `SourceObject` has no `publisher` (Task 10).
- **OPEN-6:** the D37 first step is a stored core type map plus per-class extension
  specs, with no experimental-type mechanism and no domain registration list; D37
  stays open (Task 10).
- **OPEN-7:** a Source may carry `parent_nodes` or records; no validator forbids it
  (Tasks 10–11).

### Task 9: Object blocks (`cric_core.objects.blocks`)

**Files:**
- Create: `src/cric_core/objects/__init__.py` (re-exports only)
- Create: `src/cric_core/objects/blocks.py`
- Test: `tests/objects/test_blocks.py`

**Interfaces:** Consumes `KnowledgeStateStatus`, `Origin`, `VerificationMethod`
(`cric_core.knowledge_state`), `LicenceStatus` (`cric_core.provenance`),
`RelationshipPredicate` (`cric_core.relationships`), `ValidTime` and `ZonedTimestamp`
(`cric_core.temporal`) and `CricId` (`cric_core.identifiers`). Every model is
`ConfigDict(frozen=True, extra="forbid")`. Produces:
- `FiniteFloat`: `Annotated[float, ...]`. A `BeforeValidator` rejects `bool` and
  `str` before float coercion (Pydantic's lax `float` turns `true` into `1.0`), and an
  `AfterValidator` requires `math.isfinite`. Used for every number in this module and
  in `Observation`.
- `EpistemicStatus(StrEnum)`: `observed, reported, derived, inferred, simulated, hypothesised, disputed, unknown` (registry §5)
- `NegativeCaseValue(StrEnum)`: `confirmed_negative, probable_negative, no_known_event, unknown, unobserved, not_applicable` (registry §6)
- `Verification(method: VerificationMethod | None = None, verified_by: str | None = None, verified_at: ZonedTimestamp | None = None)`
  - **OPEN-1:** `verified_at` is a verbatim zoned-timestamp string, like `system_time`
    (ADR-0021 BE, CA), not an `AwareDatetime`.
- `KnowledgeStateBlock(status: KnowledgeStateStatus, origin: Origin, verification: Verification | None = None)` (registry §4; ADR-0019 `:31`)
- `ObjectLicensing(licence: LicenceStatus, licence_uri: str | None = None, attribution: str | None = None, redistribution: str | None = None, derivative_use: str | None = None, notes: str | None = None)` (ADR-0019 `:34`, Decision 4)
- `RelationshipEntry(predicate: RelationshipPredicate, target: str, confidence: FiniteFloat | None = None, status: KnowledgeStateStatus | None = None, source_nodes: tuple[str, ...] = (), valid_time: ValidTime | None = None)` (ADR-0019 `:35`)
  - `target` and each `source_nodes` entry must parse as `CricId`;
  - **OPEN-3:** `confidence` must be in `[0, 1]`;
  - `valid_time` is `cric_core.temporal.ValidTime`, which accepts and emits only
    the key `from` (never `valid_from`);
  - there is no `evidence` key (D19 open), so one is rejected.
- `SpatialBlock` (ADR-0019 `:36`, AD4; ADR-0015). Every key is optional:
  - `geometry: dict[str, JsonValue] | None = None`: inline GeoJSON geometry. Its
    `type` must be one of `Point, MultiPoint, LineString, MultiLineString, Polygon,
    MultiPolygon, GeometryCollection`. Deeper GeoJSON validation is out of scope.
    This dict is the one mutable container in the module, a documented gap like
    FP4's `Transformation.parameters`.
  - `geometry_ref: str | None = None`
  - `centroid: tuple[FiniteFloat, FiniteFloat] | None = None`, order lon, lat.
  - `bbox: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat] | None = None`:
    `(min_lon, min_lat, max_lon, max_lat)`, min ≤ max.
  - `crs: str = "EPSG:4326"`; `None` is rejected by type, so a geometry or centroid
    can never have an empty CRS (ADR-0015 Consequence 5).
  - `elevation_m: FiniteFloat | None = None`
  - `administrative_units: tuple[str, ...] = ()`, `basin_ids: tuple[str, ...] = ()`
    (free strings: not parsed as `CricId`).
  - When `crs == "EPSG:4326"`: lon in `[-180, 180]`, lat in `[-90, 90]`.
  - `geometry` set requires `crs == "EPSG:4326"` (GeoJSON mandates WGS84, ADR-0015
    Decision 2).
- `Confidence(value: FiniteFloat, scale: str, method: str | None = None)` (AD6)
  - **OPEN-2:** `value` and `scale` are required and `scale` is non-empty: `scale`
    carries the meaning (ADR-0019 `:111`). `scale` is free text (AD6).
- `EpistemicBlock(status: EpistemicStatus, confidence: Confidence | None = None, uncertainty: str | None = None, completeness: str | None = None)` (registry §5; ADR-0019 `:37`)
  - There is no `confidence_method` key; it is rejected.
- `ProvenancePointer(record_ids: tuple[str, ...] = (), source_nodes: tuple[str, ...] = (), parent_nodes: tuple[str, ...] = (), content_sha256: str | None = None)` (ADR-0019 Decision 3)
  - Every ID must parse as `CricId`;
  - `content_sha256` must match `^[0-9a-f]{64}$`.
  - **AD7 at object level.** These four keys are the whole embedded form, so it can
    record only plain "derived from these nodes" lineage. `extra="forbid"` rejects
    every key ADR-0019 Decision 7 moved to the record: `transformations`, `software`,
    `software_version`, `agent_run_id`, `human_review_ids` and `source_uris`. That is
    the whole per-object enforcement of AD7. Whether an object that *was* transformed
    also has a record is not schema-checkable (ruling T): review checks it.

- [ ] **Step 1: Write the failing tests**
  - **Valid:** one valid construction per block, plus:
    - `Confidence(value=4, scale="1_to_5_ordinal", method="expert_assessment")`
      (ADR-0019 `:111`);
    - a `SpatialBlock` with `geometry_ref`, `centroid`, `elevation_m`, `basin_ids`
      and `administrative_units` (the GlacialLake identity set, ADR-0019 `:127`);
    - a `SpatialBlock` with `geometry={"type": "Point", "coordinates": [86.9, 27.9]}`;
    - `RelationshipEntry` `{predicate: fed_by, target: <id>, confidence: 0.9,
      status: accepted, source_nodes: [<id>], valid_time: {from: "2002-08-14"}}`
      validates (ADR-0019 `:126`), and its `model_dump(mode="json", by_alias=True)`
      has `valid_time == {"from": "2002-08-14", ...}`;
    - `ObjectLicensing(licence="reference_only")` (ADR-0019 `:124`).
  - **Rejected:**
    - `EpistemicBlock(status="false")`, `"absent"` and `"not detected"`
      (ADR-0012);
    - `NegativeCaseValue("false")`;
    - relationship `confidence=1.5` (OPEN-3), `confidence=True` and
      `confidence="0.9"`;
    - `centroid=(200.0, 10.0)` and `centroid=(float("nan"), 10.0)`;
    - a bbox with min > max;
    - `crs=None` with a centroid (ADR-0015 Consequence 5);
    - `geometry={"type": "Point", "coordinates": [500000, 3090000]}` with
      `crs="EPSG:32645"` (ADR-0015 Decision 2);
    - `geometry={"type": "Circle"}`;
    - a `target` that isn't a CricId;
    - relationship `valid_time={"valid_from": "2002-08-14"}`;
    - a relationship `evidence` key;
    - an uppercase hex `content_sha256`;
    - each AD7 key on `ProvenancePointer`, one test per key: `transformations`,
      `software`, `software_version`, `agent_run_id`, `human_review_ids`,
      `source_uris`;
    - `EpistemicBlock(status="observed", confidence_method="x")` and
      `confidence=0.8` (a bare float, not the block);
    - `Confidence(value=0.8)` without `scale`, and `scale=""` (OPEN-2);
    - `Verification(verified_at="2024-10-01T00:00:00")`, which has no zone (OPEN-1);
    - an extra key `knowlege_state` on `KnowledgeStateBlock` (Review Focus 4);
    - `KnowledgeStateBlock` with `accepted_at` (ADR-0019 Decision 7).
  - **Kept verbatim:** `Verification(verified_at="2024-10-01T00:00Z").verified_at == "2024-10-01T00:00Z"`.
  - **`unknown` stays `unknown`:**
    `EpistemicBlock(status="unknown").status is EpistemicStatus.UNKNOWN`.
- [ ] **Step 2: Run them and see them fail**
- [ ] **Step 3: Implement the blocks.** The docstring links ADR-0019, ADR-0012, ADR-0015 and ADR-0021.
- [ ] **Step 4: Run the tests; they pass. Then ruff and mypy.**
- [ ] **Step 5: Commit** `feat: CRICObject blocks (FP2)`

### Task 10: The type map, `CRICObject`, `Entity`, `SourceObject`, `Observation`

**Files:**
- Create: `src/cric_core/type_registry/__init__.py`
- Create: `src/cric_core/objects/base.py`
- Modify: `src/cric_core/objects/__init__.py` (re-exports)
- Test: `tests/type_registry/test_type_registry.py`
- Test: `tests/objects/test_base.py`

**The type map (D37 first step; OPEN-6).** ADR-0004 decision 6 makes a derived
PascalCase→snake_case segment non-authoritative; ADR-0020 decision 4 resolves a type
segment through a stored registry carrying an explicit `id_segment` per type, and 4a
ratifies the 34 core segments as stored values. There is no `type_segment()`
function. `cric_core.type_registry` produces:
- `class TypeSpec(NamedTuple): id_segment: str; namespace: str | None = None`
  - `namespace is None` marks a core type: its segment is reserved and means that
    type in every namespace (ADR-0020 decision 4).
  - A non-core type carries its owning namespace; its segment resolves by the pair
    (namespace, segment) (ruling AL).
- `CORE_TYPE_SPECS: Final[Mapping[str, TypeSpec]]`: a `MappingProxyType` written out
  literally in the source, one line per type, never computed. Exactly the 34 types of
  registry §3 with ADR-0020 4a's segments: `Entity: entity`, `Event: event`,
  `Observation: observation`, `StateSnapshot: state_snapshot`, `Claim: claim`,
  `Evidence: evidence`, `Assessment: assessment`, `Source: source`,
  `Dataset: dataset`, `DatasetVersion: dataset_version`, `DataAsset: data_asset`,
  `Licence: licence`, `Workflow: workflow`, `TraversalProfile: traversal_profile`,
  `Agent: agent`, `AgentRun: agent_run`, `Toolset: toolset`, `Model: model`,
  `ModelRun: model_run`, `TrainingRun: training_run`,
  `EvaluationRun: evaluation_run`, `TrainingSample: training_sample`,
  `Label: label`, `FeatureSet: feature_set`, `Prediction: prediction`,
  `ContextSubgraph: context_subgraph`, `ContextPack: context_pack`,
  `ReviewRequest: review_request`, `ReviewDecision: review_decision`,
  `OntologyProposal: ontology_proposal`, `MigrationRecord: migration_record`,
  `ProvenanceRecord: provenance_record`, `QualityAssessment: quality_assessment`,
  `UncertaintyAssessment: uncertainty_assessment`. `CRICObject` and the five roots
  get no entry (ADR-0020 4a).
- `CORE_ID_SEGMENTS: Final[frozenset[str]]`: the 34 segments.
- `class TypeRegistryError(ValueError)`
- `def extension_type(type_name: str, namespace: str, id_segment: str) -> tuple[str, TypeSpec]`
  - Rejects a `type_name` in `CORE_TYPE_SPECS` (a domain may not redefine a core
    type);
  - rejects an `id_segment` in `CORE_ID_SEGMENTS` (core segments are reserved
    globally, ADR-0020 decision 4);
  - rejects a `namespace` or `id_segment` not matching `[a-z][a-z0-9_]*`.
  - Registration here is in-code and per class. It is not ADR-0020's registration
    list (decision 6), which D37 still owes; it mints nothing.
- `def check_id_for_type(cric_id: CricId, type_name: str, specs: Mapping[str, TypeSpec]) -> None`
  - raises `TypeRegistryError` if `type_name` is not in `specs` (unknown types fail,
    ADR-0004 decision 5; there is no experimental-type allowance);
  - for a core spec: `cric_id.type` must equal its `id_segment`, in any namespace;
  - for a non-core spec: `cric_id.namespace` and `cric_id.type` must equal the
    spec's namespace and segment.

**Objects.** Consumes Task 9 blocks, `cric_core.temporal.Temporal` and the type map.
Produces:
- `CRICObject(BaseModel)`, `ConfigDict(frozen=True, extra="forbid")`, with fields in
  this order (ADR-0019 `:30`):
  - `id: str`, `type: str`, `subtype: str | None = None`, `title: str`;
  - `aliases: tuple[str, ...] = ()`, `schema_version: str`, `ontology_version: str`;
  - `knowledge_state: KnowledgeStateBlock`, `temporal: Temporal = Temporal()`;
  - `provenance: ProvenancePointer`, `licensing: ObjectLicensing`;
  - `relationships: tuple[RelationshipEntry, ...] = ()`, `tags: tuple[str, ...] = ()`;
  - `spatial: SpatialBlock | None = None`, `epistemic: EpistemicBlock | None = None`.
    No default `epistemic`: an absent block is not `unknown` (ADR-0019 `:37`).
  - `TYPE_SPECS: ClassVar[Mapping[str, TypeSpec]] = CORE_TYPE_SPECS` (not a field).

  Validators:
  - `type != "ProvenanceRecord"`: a record is not a `CRICObject` (AD1);
  - `id` parses as `CricId`, and `check_id_for_type(id, type, type(self).TYPE_SPECS)`
    passes;
  - **lineage minimum (AD8, rule Z):** unless `type == "Source"`,
    `provenance.parent_nodes` or `provenance.record_ids` is non-empty;
    `source_nodes` alone never suffices. A record named in `record_ids` always has
    `parents`, by FP4's validator (`provenance/__init__.py:282-300`), so either
    branch names a parent.
  - Which nodes those IDs name, and whether the chain roots at a Source, is the
    graph's job (Task 11); one object cannot see its chain.
- `Entity(CRICObject)`: no new fields.
- `SourceObject(CRICObject)`: `type: Literal["Source"] = "Source"`. No other field:
  no `uris` (ruling U replaced S: the PRD gives `Source` no URI attribute) and
  **OPEN-5:** no `publisher` (no PRD attribute; a record carries
  `source.provider`). **OPEN-7:** a Source may carry `parent_nodes` and
  `record_ids`; nothing forbids it, since a lineage path stops at the first Source.
- `ValueUncertainty(lower: FiniteFloat, upper: FiniteFloat)`, with lower ≤ upper.
- `Observation(CRICObject)` (Core-Ontology `:171-185`):
  - `type: Literal["Observation"] = "Observation"`, `subject_id: str`, `variable: str`;
  - `value: FiniteFloat` (bool and str rejected), `unit: str` (non-empty);
  - `method: str | None = None`, `source: str`, `quality: str | None = None`;
  - `uncertainty: ValueUncertainty | None = None` (measurement uncertainty, a
    subtype key, ADR-0019 `:109`).
  - The core attribute `observation_time` is `temporal.observation_time`, not a
    subtype key: a subtype may not redefine a base key (ADR-0019 `:40-42`).

  Validators:
  - `subject_id` and `source` parse as `CricId`;
  - **OPEN-4:** `temporal.observation_time` is not `None` and sets at least one of
    `start`, `end`, `acquisition_time`, `uncertainty`. `observation_time: {}`
    asserts nothing (ADR-0021, Omission) and is rejected. An otherwise undated
    observation can still state `uncertainty.start.latest` from its source's date;
  - when `uncertainty` is set, lower ≤ value ≤ upper.

- [ ] **Step 1: Write the failing tests**
  - **Type map** (`tests/type_registry/test_type_registry.py`):
    - `dict(CORE_TYPE_SPECS)` equals a literal dict of the 34 pairs written out in
      the test (ADR-0020 4a), every `namespace` is `None`, and
      `CORE_TYPE_SPECS["Source"].id_segment == "source"`;
    - `CORE_TYPE_SPECS` is read-only (assignment raises `TypeError`);
    - `extension_type("GlacialLake", "cryosphere", "glacial_lake")` returns
      `("GlacialLake", TypeSpec("glacial_lake", "cryosphere"))`;
    - `extension_type("Event", "flood", "flood_event")` raises (core name);
    - `extension_type("FloodSource", "flood", "source")` raises (reserved core
      segment);
    - `check_id_for_type` accepts `CRIC:flood:source:…` for `Source` (ruling AG),
      rejects `CRIC:glof:glacial_lake:…` for the cryosphere `GlacialLake`, and
      rejects an unknown type name.
  - **Objects:** a helper `make_observation(**overrides) -> dict` builds a valid raw
    Observation:
    - id `CRIC:core:observation:01HZY3K7Q8M2N4P6R8T0V2W4X8`;
    - `record_ids` = (`CRIC:core:provenance_record:01HZY3K7Q8M2N4P6R8T0V2W4XA`,);
    - `source_nodes` = (`CRIC:core:source:01HZY3K7Q8M2N4P6R8T0V2W4X6`,);
    - value 1.23, unit `"km2"`, uncertainty 1.18–1.28;
    - `temporal.observation_time.acquisition_time: "2024-09-14T05:10:00Z"`.
  - Assertions:
    - the valid observation validates;
    - `value` of `False`, `"1.23"`, `float("nan")` and `float("inf")` each raise
      `ValidationError` (Review Focus 1);
    - an uncertainty of 1.30–1.40 raises, because the value is outside the
      interval;
    - a missing `observation_time` raises; `observation_time: {}` raises (OPEN-4);
    - `observation_time: {instant: true, uncertainty: {start: {earliest:
      "2024-09-10", latest: "2024-09-14"}}}`, with no `start`, validates (ADR-0021
      AD12, AD13);
    - id `CRIC:core:claim:…` with `type: Observation` raises (segment mismatch);
    - `type: "ProvenanceRecord"` on a `CRICObject` raises (AD1);
    - `type: "Glacier"` on an `Entity` raises (unknown type, ADR-0004 decision 5);
    - **lineage minimum (AD8; ADR-0019 negative tests `:112-113`):**
      - a non-Source object with all three lists empty raises;
      - `source_nodes` = [Source], `parent_nodes` = [], `record_ids` = [] raises;
      - embedded-only lineage, `source_nodes` and `parent_nodes` both [Source] and
        `record_ids` = [], validates;
      - `record_ids` alone validates;
    - a `SourceObject` with all three lists empty validates;
    - a `SourceObject` with `uris` raises; one with `publisher` raises (OPEN-5);
    - `SourceObject` with id `CRIC:flood:source:…` validates (ruling AG);
    - `cric_schema_version` in place of `schema_version` raises (ADR-0019
      Decision 5);
    - an object built without `epistemic` has `epistemic is None`, not
      `EpistemicStatus.UNKNOWN` (ADR-0019 `:37`).
- [ ] **Step 2: Run them and see them fail**
- [ ] **Step 3: Implement.**
  - The `type_registry` docstring links ADR-0004 (decisions 5–6) and ADR-0020, and
    says D37 stays open.
  - Reject bool and str before float coercion through `FiniteFloat` (Task 9).
- [ ] **Step 4: Run the tests; they pass. Then ruff and mypy.**
- [ ] **Step 5: Commit** `feat: stored core type map, CRICObject, Entity, SourceObject, Observation (FP2)`

### Task 11: OKF load/dump and the graph check (`cric_core.okf`)

**Files:**
- Modify: `pyproject.toml`
  - `dependencies` add `"pyyaml>=6.0.2,<7"`;
  - `dev` add `"types-PyYAML"` and `"jsonschema>=4.23,<5"`;
  - add a two-line comment, nothing longer.
- Create: `src/cric_core/okf/__init__.py`
- Test: `tests/okf/test_okf.py`

**Interfaces:** Consumes Task 10 classes, `CORE_TYPE_SPECS` and `ProvenanceRecord`.
Produces:
- `OKF_VERSION: Final = "0.1"`
- `class OkfError(ValueError)`
- `Node = CRICObject | ProvenanceRecord`
- `class OkfDocument(NamedTuple): node: Node; body: str`
- `DEFAULT_TYPES: Mapping[str, type[CRICObject]] = {"Entity": Entity, "Source": SourceObject, "Observation": Observation}`
  - No `DataAsset` entry: its URI and hash keys are a subtype contract outside FP2
    (ruling AB).
- `def loads(text: str, types: Mapping[str, type[CRICObject]] = DEFAULT_TYPES) -> OkfDocument`
- `def load_file(path: Path, types: Mapping[str, type[CRICObject]] = DEFAULT_TYPES) -> OkfDocument`
- `def dumps(doc: OkfDocument) -> str`
- `class GraphProblem(NamedTuple): node_id: str; kind: str; detail: str`
  - `kind` ∈ {`duplicate_id`, `missing_record`, `record_object_mismatch`,
    `dangling_reference`, `lineage_cycle`, `lineage_unrooted`}.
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
  - A ProvenanceRecord whose `id` type segment is not
    `CORE_TYPE_SPECS["ProvenanceRecord"].id_segment` (`provenance_record`) raises an
    `OkfError`: core segments are reserved (ADR-0020 decision 4). This check is in
    `okf`; the FP4 model is untouched.
  - A Pydantic `ValidationError` is wrapped in an `OkfError` that names the file
    or type.
  - YAML values are never coerced. An unquoted `2002-08-14` loads as a `date` and
    `1994` as an `int`; the temporal fields are strict strings (ADR-0021, No
    normalisation), so both fail as `OkfError`. OKF files quote every temporal
    value.
  - If `node` is a `CRICObject` with `provenance.content_sha256` set, the
    SHA-256 of the body (UTF-8, `\r\n` normalised to `\n`) must match;
    otherwise `OkfError`.
- **`dumps`:** writes `---\n` + `yaml.safe_dump({"okf_version": OKF_VERSION, **node.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_defaults=False)}, sort_keys=False, allow_unicode=True)` + `---\n` + body.
  `safe_dump` quotes any string that would otherwise load as another type, so
  temporal strings round-trip.
- **`check_graph`** (ADR-0019 Decision 3, Validation boundary; rulings T, W, AA):
  - `duplicate_id` when one ID appears twice (Review Focus 5). Later checks use the
    first occurrence.
  - For **every** `CRICObject`, Source included:
    - each `provenance.record_ids` entry must be a loaded ProvenanceRecord
      (`missing_record`, including when the ID is loaded but is not a record) whose
      `object_id` equals the object's `id` (`record_object_mismatch`);
    - each `provenance.parent_nodes` and `provenance.source_nodes` entry, each
      relationship `target` and each relationship `source_nodes` entry, and
      `Observation.subject_id` and `Observation.source`, must be a loaded node
      (`dangling_reference`).
  - For each ProvenanceRecord: `parents` and `source.node_ids` must be loaded
    nodes (`dangling_reference`). A record's own `parents` is already non-empty for
    a non-Source `object_id` (FP4 validator, ruling R).
  - **Lineage edges.** A `CRICObject`'s lineage edges run to each of its
    `parent_nodes` and to each `parents` entry of every loaded record it names in
    `record_ids`, matched or not. `source_nodes` are not lineage edges. A
    ProvenanceRecord has no lineage edges of its own. A path stops at the first
    Source, so a Source's own lineage references are checked for dangling IDs but
    never followed: they form neither a cycle nor an unrooted path (OPEN-7). Edges are followed only to
    loaded nodes; an edge to an unloaded ID is already a `dangling_reference`, and a
    `record_ids` entry that is not a loaded record is a `missing_record`. Either
    makes the object's lineage *unresolved*.
  - `lineage_cycle`: one problem for each node that lies on a cycle of lineage
    edges, including a self-edge.
  - `lineage_unrooted`: a path stops at the first Source (`type == "Source"`). A
    *dead end* is a loaded node that is not a Source and has no outgoing lineage
    edge, unless its lineage is unresolved: for example a ProvenanceRecord named as
    a parent, or an object whose only record's `object_id` names a Source, so the
    record has no parents. One problem is reported for each non-Source
    `CRICObject` from which a dead end is reachable, the dead end itself included.
    So every branch must root at a Source, not just one (ruling AA). A `DataAsset`
    is not a root.
  - The result is sorted by `(node_id, kind)`.

- [ ] **Step 1: Write the failing tests** (use the Task 10 helper to build text via `dumps`)
  - A helper `small_graph() -> list[OkfDocument]` builds a clean graph: a Source
    `S` (`CRIC:core:source:…`, empty lineage); an Entity `E`
    (`CRIC:core:entity:…`, `source_nodes` and `parent_nodes` both `[S]`); the
    Task 10 Observation `O` with `subject_id = E`, `source = S`, `record_ids = [R]`;
    and a record `R` with `object_id = O`, `parents = [S]`, `source.node_ids = [S]`.
    `check_graph(small_graph()) == []`.
  - Round trip: `loads(dumps(doc)) == doc` for an Observation and for a
    ProvenanceRecord.
  - CRLF input loads to the same node.
  - `"no frontmatter"` → `OkfError`.
  - `okf_version: "9.9"` → `OkfError`.
  - `type: Glacier` with default types → `OkfError` whose message contains
    `Glacier`.
  - `type: DataAsset` with default types → `OkfError` whose message contains
    `DataAsset` (ruling AB).
  - A ProvenanceRecord with id `CRIC:core:claim:…` → `OkfError` (reserved segment).
  - A frontmatter containing `!!python/object/apply:os.system ["true"]` →
    `OkfError` (Review Focus 3).
  - An extra key `knowlege_state: {}` → `OkfError` (Review Focus 4).
  - A ProvenanceRecord file with an extra key `parent: []` → `OkfError`
    (Review Focus 4).
  - Unquoted `acquisition_time: 2024-09-14` and `event_time: {start: 1994}` →
    `OkfError` (never coerced, ADR-0021).
  - A body edited after hashing → `OkfError`.
  - `check_graph` returns exactly
    `[GraphProblem(<O id>, "missing_record", ...)]` when `R` is omitted from
    `small_graph()`. The unresolved lineage is not also reported as unrooted.
  - `R` with `object_id = E` → exactly `[(O, "record_object_mismatch")]`.
  - `check_graph` reports `duplicate_id` when the same doc appears twice.
  - `check_graph` reports `dangling_reference` for an unknown relationship
    target, an unknown `parent_nodes` entry, an unknown `source_nodes` entry, and an
    unknown relationship `source_nodes` entry, including on the Source `S`.
  - **Lineage (ADR-0019 negative tests `:120-122`):**
    - two Entities `A`, `B`, loaded alone, with `parent_nodes` `[B]` and `[A]` → exactly
      `lineage_cycle` on `A` and on `B`, with no `lineage_unrooted`;
    - `A` with `record_ids = [RA]` where `RA.parents = [B]`, and `B` with
      `parent_nodes = [A]` → `lineage_cycle` on both;
    - mixed branch: `O` with `parent_nodes = [S, R]` (a ProvenanceRecord named as a
      parent) → `(O, "lineage_unrooted")`;
    - `E` with `parent_nodes = [O]` and `O` rooted through `R` → `[]` (a two-step
      chain to a Source is rooted);
    - `S` with `parent_nodes = [E]` → no `lineage_unrooted` and no
      `lineage_cycle` for `S`, since a path stops at the first Source (OPEN-7).
- [ ] **Step 2: Reinstall and see the tests fail**

  `.venv/bin/pip install -e ".[dev]"`, then run the tests and see them fail.
- [ ] **Step 3: Implement the module.** The docstring links ADR-0019 and ADR-0020.
- [ ] **Step 4: Run the tests; they pass. Then ruff and mypy.**
- [ ] **Step 5: Commit** `feat: OKF load/dump and graph check, with lineage checks`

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

The export cannot carry the type map (a `ClassVar`) or the lineage rule (a
validator); those stay Python-only. Per-object Pydantic validation and
`check_graph` are the authority, and the schema is a structural subset.

- [ ] **Step 1: Write the failing tests**
  - `set(export_schemas()) == {"CRICObject.schema.json", "Entity.schema.json", "SourceObject.schema.json", "Observation.schema.json", "ProvenanceRecord.schema.json"}`.
  - Every schema is valid JSON Schema:
    `jsonschema.Draft202012Validator.check_schema(json.loads(s))`.
  - The exported `CRICObject` schema's relationship `valid_time` has a `from`
    property and no `valid_from`; `epistemic.confidence` is an object with `value`
    and `scale` required; `SourceObject` has no `uris` property.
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

**Test fixtures are not minting (ADR-0020 decision 6, ruling AW).** The
`CRIC:cryosphere:glacial_lake:…` IDs below live only in `tests/` and are allowed.
`cryosphere` is not a registered domain namespace, and until D37 is met no repository
mints IDs with a non-core segment outside tests.

**Files:**
- Create: `tests/slice/__init__.py`
- Create: `tests/slice/glacial_lake.py`, a test-only extension:
  - `LakeClassification(StrEnum)`: `proglacial, supraglacial, moraine_dammed, ice_dammed, bedrock_dammed, landslide_dammed, composite, unclassified, unknown`;
  - `GlacialLake(Entity)`: `type: Literal["GlacialLake"] = "GlacialLake"`,
    `classification: tuple[LakeClassification, ...] = ()`;
  - `GlacialLake.TYPE_SPECS = MappingProxyType({**CORE_TYPE_SPECS, **dict([extension_type("GlacialLake", "cryosphere", "glacial_lake")])})`,
    a `ClassVar`. This is how the test-only extension registers its segment: on its
    own class, explicitly, never derived from the class name, and never in the core
    map;
  - `SLICE_TYPES = {**DEFAULT_TYPES, "GlacialLake": GlacialLake}`.
- Create: `tests/slice/fixtures/` with five `.md` files. All IDs share the ULID
  prefix `01HZY3K7Q8M2N4P6R8T0V2W4`. Every temporal value and timestamp is a quoted
  string in an ADR-0021 form.

| File | id | Points to |
|---|---|---|
| `source.md` | `CRIC:core:source:…X6` | none: `provenance` lists all empty (Source exemption). No `uris` key. |
| `glacial-lake.md` | `CRIC:cryosphere:glacial_lake:…X7` | `record_ids: [ …X9 ]`, `source_nodes: [source]`; relationship `observed_by` → source; `classification: [unknown]`; `spatial` centroid `[86.9, 27.9]`, bbox `[86.89, 27.89, 86.91, 27.91]`, `elevation_m: 5010.0` |
| `lake-area-observation.md` | `CRIC:core:observation:…X8` | `record_ids: [ …XA ]`, `source_nodes: [source]`; `subject_id` lake; `source` source; relationship `derived_from` → source; value 1.23 km2, uncertainty 1.18–1.28; `temporal.observation_time.acquisition_time: "2024-09-14T05:10:00Z"`; `epistemic.status: observed`; `content_sha256` of its body |
| `lake-provenance.md` | `CRIC:core:provenance_record:…X9` | `object_id` lake, `parents: [source]`, `source.node_ids: [source]`, `acquisition.retrieved_at: "2024-10-01T00:00:00Z"` |
| `observation-provenance.md` | `CRIC:core:provenance_record:…XA` | `object_id` observation, `parents: [source]`, `source.node_ids: [source]` and `source.uris: ["https://example.org/scene/S2A-fixture"]` (the scene URI lives here, ruling U), `integrity.content_sha256` set, `acquisition.retrieved_at: "2024-10-01T00:00:00Z"` |

  - Lake and observation titles say "(fixture)".
  - Licence: `open_redistribution`.
  - Knowledge state: `candidate` / `deterministic_pipeline`.
  - Both records name the Source in both `source.node_ids` and `parents`, because
    each object is obtained directly from it (ruling V).
- Create: `tests/slice/test_slice.py`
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

def test_temporal_values_are_kept_verbatim():  # ADR-0021, No normalisation
    obs = next(d for d in load_all() if d.node.type == "Observation")
    assert obs.node.temporal.observation_time.acquisition_time == "2024-09-14T05:10:00Z"
```

  Negative tests: each one mutates a copy of a fixture's text in memory and
  asserts the specific failure.
  - Observation `value: false` → `OkfError`.
  - `epistemic.status: absent` → `OkfError`.
  - Lake-provenance `parents: []` → `OkfError` (Freeze Point 4 significant rule).
  - Observation-provenance with `source.node_ids` removed and
    `integrity.content_sha256` removed → `OkfError` (FP4 hash rule, `prov:308`).
  - Omitting `lake-provenance.md` → `check_graph` contains
    `(…X7, "missing_record")`.
  - The lake relationship target changed to an unloaded ID → `dangling_reference`.
  - Observation `record_ids: []` with `parent_nodes` empty → `OkfError` (rule Z,
    AD8).
  - Observation `record_ids: []` with `parent_nodes: [source]` → loads, and
    `check_graph` is clean when `observation-provenance.md` is omitted
    (embedded-only lineage, ruling V).
  - Source with a `uris` key → `OkfError` (ruling U).
  - The lake with id `CRIC:glof:glacial_lake:…X7` → `OkfError` (wrong namespace for
    the registered segment).
  - Unquoted `acquisition_time: 2024-09-14T05:10:00Z` → `OkfError`.

  **The inferred-interval lineage test (ADR-0021 ruling CH, `0021:103`).** Built in
  memory from the fixtures:
  - the Observation with `temporal.observation_time` replaced by
    `{uncertainty: {start: {earliest: "2024-07", latest: "2024-08"}}}` (the body,
    and so its hash, is unchanged);
  - its record with `transformation: {step_id: "infer observation_time.start
    bounds from the scene-gap interval", deterministic: true}`.
  - Assert both load and `check_graph` over the five documents is `[]`.
  - Adding `inferred: true` to `uncertainty.start` → `OkfError`: no temporal field
    marks inference.

- [ ] **Step 3: Run the slice tests**

  `env -u PYTHONHOME -u PYTHONPATH .venv/bin/pytest tests/slice -v`. They pass;
  fix fixtures, not assertions.
- [ ] **Step 4: Add `slice_state` to the generator**
  - Add the line to the generator, plus its test.
  - Regenerate the README. Expected block: 7 of 8 Freeze Points; modules
    `identifiers, knowledge_state, objects, okf, provenance, relationships,
    review, schema, temporal, type_registry`; Phase 1 exit criterion `met`.
- [ ] **Step 5: Run everything**

  Full suite, ruff, mypy, `python -m cric_core.schema --check`,
  `scripts/generate_build_status.py --check` and `python -m build`. All pass.
- [ ] **Step 6: Commit** `feat: first working slice -- Phase 1 exit criterion met`
- [ ] **Step 7: Second-engine review (Freeze Point PR), then open the PR**
  - This PR implements Freeze Point 2 and takes the first D37 step under Freeze
    Point 1, so `AGENTS.md` §19 requires a different engine in adversarial mode,
    plus the approver.
  - Run the `codex` challenge pass on the whole PR 5 diff.
  - Brief: "Find an OKF input that loads but violates a Constitutional Rule
    (1, 2, 3, 6), ADR-0019 (lineage rule Z, AD7, the graph checks), ADR-0020
    (reserved core segments, the type map) or ADR-0021."
  - Put the findings and their dispositions in the PR body, together with the
    OPEN-1 to OPEN-7 list and the controller's rulings on them.
  - Push, `gh pr create`, and wait for the approver.
