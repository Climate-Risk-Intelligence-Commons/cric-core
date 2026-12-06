# cric-core remedy: honest process, two rulings, first working slice

Date: 2026-12-06. Approver: Ashley Derrick (Core Maintainer).

## Intent

An independent review (2026-12-06) found `cric-core` is mostly process: about 480
executable lines of product code against about 60,000 words of process
documentation, no activity since 2026-09-26, and Phase 1's exit criterion
("canonical example OKF nodes validate") unreachable because the base object type
does not exist. It also found specific defects: domain names hard-coded into a
frozen ID format, decision evidence on a private key-gated relay, a
"harness-agnostic" contract that requires reading a Claude Code / Codex-specific
document, and a review model that describes independence the project does not have.

**The why, as decided:** the first goal is a **working end-to-end slice** that
shows the architecture holds. Everything else goes only as far as that slice needs,
plus the process honesty fixes that are cheap and stop the problems recurring.

## Goals

1. `AGENTS.md` describes how the project actually runs: one human approver, agents
   implementing with TDD, and a different engine reviewing Freeze Point and
   security changes.
2. D10 ruled, so `CRICObject` (Freeze Point 2) can be built.
3. Freeze Point 1 no longer hard-codes domain namespaces.
4. A working slice in `cric-core`: OKF files for a Source, a ProvenanceRecord, a
   `GlacialLake` and a dated lake-area Observation, all validating, with
   relationships between them and JSON Schema exported.

## Non-goals

- Creating `cric-cryosphere` or any second repository. The lake is a test-only
  extension.
- Freeze Point 8 (agent manifest schema), the ontology registry, the full
  validation framework (V1–V10), and spatial calculation rules from ADR-0015
  (the geodesic and projected-CRS requirements for areas and volumes).
- Rewriting historical ADRs, `LESSONS.md` or `OPEN_QUESTIONS.md` entries. They stay
  as the historical record and get a one-line pointer where superseded.
- Resolving open questions the slice doesn't touch (D13, D15, D19, D20, D23 beyond
  the numeric case, D25–D28, D31–D35).

## Anti-goals (would make this a failure even if it works)

- The remedy itself becomes another documentation-heavy round. The process PR is
  capped at about 2–3 days of agent time; the code PRs carry the weight.
- Any review step that claims independence the project doesn't have.
- Coercing `unknown` into a negative or false value anywhere in the slice
  (Constitutional Rule 6).
- New decisions citing anything outsiders cannot read.

## Constraints

- `main` is branch-protected: every change is a PR from a worktree branch.
- Pydantic remains the runtime schema authority (registry §1).
- `cric-core` may not depend on any domain repository.
- Every existing test not deliberately removed or changed by a PR stays green
  (PR 1 removes the citation-checker tests; PR 3 changes namespace tests). Python 3.12. `ruff` and `mypy` are
  pinned as they are.
- Changes to locked Freeze Points (1, 4, 5, 6, 7 ratified; 3 ratified) go through
  an ADR that names the approver and date and supersedes the prior one.

## Approaches considered

**Delivery shape (chosen: five sequential PRs).**

| Option | Trade-off | Verdict |
|---|---|---|
| Five PRs in critical-path order | Five review cycles, about 1.5–2 weeks of agent time; each PR small enough for a focused review | **Chosen** |
| Two PRs (all rulings, then all code) | Fewer cycles, but a mixed governance plus two-Freeze-Point docs PR, and a code PR of 1,500+ lines | Rejected |
| One remedy branch | Fastest, but a huge diff with three Freeze Point changes is unreviewable, which repeats the credibility problem | Rejected |
| Build the slice as a throwaway first, rule afterwards | Bakes unruled designs into code | Dropped early |

**Process cut (chosen: honest solo model)** over "minimum to unblock" (leaves the
ceremony in place for the slice) and "lighter roles, same shape" (keeps claiming
independence that is one session checking itself).

**D10 (chosen: layered)** over "superset" (provenance recorded twice, empty spatial
blocks on non-spatial objects) and "minimal 13 now" (the slice's observation can't
be represented without `epistemic` and `spatial`).

**Namespaces (chosen: closed core plus open domains)** over "registry data file"
(core stays a bottleneck for every new domain) and "single `domain` namespace"
(cross-domain type-name collisions).

## Decisions, as made

### PR 1: process rewrite (docs only)

- **`AGENTS.md` rewritten around the honest solo model.**
  - The approver is the Core Maintainer named in `MAINTAINERS.md`. The Core
    Maintainer / Project Steward split stays as written, since it maps to the
    PRD's governance, but `MAINTAINERS.md` says plainly that both are currently
    the same person.
  - Five roles become two hats: **implementer** (any agent, TDD by default, CI
    must pass) and **reviewer**, which for Freeze Point and security PRs must be a
    *different engine* in adversarial mode (Codex today, or any comparable
    engine). Everything else is reviewed by the approver.
  - §7's three-way checkpoint becomes: the implementer writes the candidate with
    negative tests and scope; a different engine attacks it; the approver signs.
  - The constitutional rules (§8), authority precedence (§3), safety (§17) and the
    branch policy (§15) stay.
- **New ADR superseding ADR-0005.** Fan-out is optional, never the default. The
  four admission tests remain as the *conditions* for parallel work when someone
  chooses it.
- **New ADR: the PRD may be amended** through an ADR plus the PRD edit in the same
  PR, when the PRD contradicts itself or blocks a ruling. This replaces "nobody
  amends while implementing".
- **One-page ADR template** (`decisions/TEMPLATE.md`): context, decision,
  alternatives, consequences, approver and date, evidence links (PRs, commits, PRD
  lines; no relay events).
- **Docstring convention:** a module docstring states what the module does and
  links its ADRs. No retelling of deliberation, D-numbers or rulings.
  Existing docstrings are trimmed in the PR that next touches each module, not in
  a sweep.
- **Relay retirement.** New records cite PRs, commits and ADRs only.
  `scripts/check_event_citations.py` and its test are removed. `CLAUDE.local.md`
  loses the Buzz section. Historical records keep their event IDs, with one note
  in `docs/DECISION_REGISTER.md` explaining that relay-cited evidence before
  2026-12 is not publicly readable.
- **Harness coupling removed.**
  - `docs/CRIC-Implementation-Team/00-Overview-and-Superpowers-Codex-Pathway.md`
    is deleted.
  - `Domain-Phase-Mapping.md` loses its "Claude Code / Codex agents using
    superpowers" audience line.
  - Stale "`CLAUDE.md` §7" references are fixed in
    `scripts/generate_build_status.py`, `docs/PROJECT_FACTS.md` and ADR-0008.
  - `CLAUDE.md` keeps only harness mechanics.
- **Housekeeping:** stale `wp-43*` worktrees and branches removed. Mark
  `docs/PHASE-1-COMPLETION-PLAN.md` as superseded by this design.

### PR 2: D10 ruling (docs only, Freeze Point 2)

- ADR: **`CRICObject` is the 13-field type contract** from
  `Core-Ontology-Specification.md`: `id, type, subtype, title, aliases,
  schema_version, ontology_version, knowledge_state, temporal, provenance,
  licensing, relationships, tags`.
- **Universal Frontmatter is the OKF file serialisation of a `CRICObject`.** It
  adds `okf_version` as a file-format field, not an object field.
- **`spatial` and `epistemic` become optional blocks on `CRICObject`.**
- **One field name: `schema_version`.** The PRD's `cric_schema_version` is amended
  to match.
- **The embedded `provenance` block becomes a pointer:**
  - `source_nodes`, `parent_nodes`, `content_sha256`, and the ID(s) of the
    standalone `ProvenanceRecord`(s).
  - The full lineage lives only in `ProvenanceRecord` (ADR-0011).
  - This also answers D25: `licensing` stays on `CRICObject`, and
    `ProvenanceRecord.licensing` records licence *at acquisition*.
- **ProvenanceRecord stays standalone, not a `CRICObject`** (approver's decision).
  Freeze Point 4 is untouched. OKF has two file kinds: `CRICObject` files
  (Universal Frontmatter) and ProvenanceRecord files (the record's own fields
  plus `okf_version`). The Core Ontology hierarchy note is amended so the PRD no
  longer places ProvenanceRecord under `CRICObject`.
- **The pointer is required on every `CRICObject` except a Source** (approver's
  decision). It must name at least one existing ProvenanceRecord. A Source may
  have none, because it is where lineage starts (this mirrors Freeze Point 4's
  Source exemption).
- **Inner block shapes are ruled by precedence, block by block** (approver's
  decision). The ADR applies `AGENTS.md` §3 mechanically:
  - `knowledge_state`: the registry §4 shape (`status`, `origin`,
    `verification{method, verified_by, verified_at}`), matching the shipped
    module. The OKF spec's `accepted_at`/`rejected_at`/`superseded_at` are
    amended out.
  - Object-level `licensing`: the OKF spec's six keys. `ProvenanceRecord`'s three
    keys stay, as licence *at acquisition*.
  - Relationship entries: the OKF shape (`predicate, target, confidence, status,
    source_nodes, valid_time`). `evidence` stays open under D19; predicates come
    from Freeze Point 5.
  - `spatial`: a minimal typed block (`centroid`, `bbox`, `crs` defaulting to
    EPSG:4326, `geometry_ref`) with no calculation rules. The ADR asks the
    approver to sign or overrule ADR-0015 explicitly.
  - `epistemic`: `status` from registry §5; `confidence`, `confidence_method` and
    `completeness` are optional.
- **The GSD-generated 6-field `OKF-01` list is discarded** as a tooling artefact,
  not a PRD declaration.
- **PRD amendments in the same PR:**
  - `OKF-Knowledge-Graph-Specification.md` Universal Frontmatter is updated to
    match.
  - The Core Ontology notes the optional blocks.
- Adversarial review by a different engine; approver signs; D10 is closed in
  `OPEN_QUESTIONS.md`.

### PR 3: Freeze Point 1 namespace migration (docs + code)

- ADR superseding ADR-0004's decision 2 only:
  - The 10 non-domain stems (`core, knowledge, data, ingest, models, agents, api,
    ui, docs, review`) stay a closed set.
  - Any other namespace matching `^[a-z][a-z0-9_]*$` is valid and means a domain
    namespace.
  - Duplicate or misspelt domain namespaces are caught by a future org-level
    registry check, not by core.
- Code: `identifiers` gains a `is_domain_namespace` property (or equivalent).
  Tests cover:
  - a new domain such as `flood` is accepted;
  - core stems are still recognised;
  - malformed namespaces (uppercase, digits first, colon) are still rejected.
- Migration note: no production IDs exist, so there is nothing to migrate. The ADR
  says so explicitly, with the date.
- Adversarial review by a different engine; approver signs.

### PR 4: temporal model (short ADR + registry edit + code, Freeze Point 3)

- Short ADR plus a registry §7 amendment adding `event_time.uncertainty` as an
  earliest/latest interval (`GLOF-Ontology.md` §Temporal documents the need;
  ADR-0016 left the shape open). Different-engine adversarial review; approver
  signs.

- **`cric_core.temporal`:** Pydantic models for the four registry §7 blocks
  (`event_time`, `observation_time`, `valid_time`, `system_time`), with the field
  exclusions from ADR-0016 applied:
  - no `valid_time.open_ended`;
  - no `observation_time.precision`;
  - `event_time.uncertainty` as an earliest/latest interval, not a scalar.
- **Precision (D33 is ruled negative, so it can't be closed):** `event_time.precision`
  is an optional plain string, documented as unvalidated until D33 is settled.
- `event_time.precision` stays unvalidated, including for `false`, `absent` and
  `not detected`. ADR-0012's exclusion is enforced in PR 5 on `epistemic.status`
  and the negative-case vocabulary, where it actually applies.

### PR 5: CRICObject and the slice (code)

- **`cric_core.objects`:**
  - `CRICObject` as ruled in PR 2, with optional `spatial` and `epistemic` blocks.
  - Base `Entity` and `Observation` as core subtypes.
  - A core `SourceObject` type. The rename is Python-only: in files it is
    `type: Source`, with the ID segment `source`, so ProvenanceRecord's existing
    Source exemption keeps working. Exported schemas are keyed by Python class
    name, so there is no clash with the nested `provenance.Source`.
- **`Observation`:** `subject_id`, `variable`, `value`, `unit`, `method`,
  `observation_time`, `source`, `quality`, `uncertainty`. For this slice `value`
  is numeric with a required `unit`; non-numeric values stay open under D23.
  Measurement uncertainty lives in `Observation.uncertainty`; `epistemic` carries
  confidence in the claim, not the measurement.
- **`content_sha256` in the provenance pointer covers the markdown body only**
  (not the frontmatter), so a round-trip leaves it unchanged; the loader verifies
  it.
- **`cric_core.okf`:** load and dump OKF markdown files (YAML frontmatter plus
  body) to and from `CRICObject` subclasses. Also checks that every relationship
  target ID in a set of loaded files resolves.
- **`cric_core.schema`:** JSON Schema export for every public model, written to
  `schemas/` and checked for drift in CI (the same pattern as the build-status
  check).
- **Slice fixtures (`tests/slice/`):**
  - A `GlacialLake(Entity)` test-only extension using a domain namespace (for
    example `CRIC:cryosphere:glacial_lake:<ulid>`), with lake classification
    including `unknown`, and a `spatial` block (centroid and bbox in EPSG:4326).
  - One `SourceObject`, **two** ProvenanceRecords (one for the lake, one for the
    Observation, each with the Source as parent), and one `Observation` (lake area
    in km² on a dated observation, with uncertainty and `epistemic.status:
    observed`).
  - Relationships between them using the ratified predicates.
- **The slice test:** loads all five files, validates them, resolves every
  cross-reference, round-trips them unchanged, and validates them against the
  exported JSON Schema. **Phase 1's exit criterion is met when this test passes in
  CI.**
- **Negative slice tests:**
  - a lake-area value of `false` is rejected;
  - an `unknown` classification stays `unknown` after a round-trip;
  - a provenance record with no parents on a non-Source object is rejected;
  - a broken cross-reference is reported;
  - a non-Source object with no provenance pointer is rejected, and so is a
    pointer to a missing record;
  - an `epistemic.status` of `false`, `absent` or `not detected` is rejected
    (ADR-0012).

## Left to the builder

- Exact module and file names inside the boundaries above.
- Test organisation, and how fixtures are written.
- The choice of YAML library: PyYAML `safe_load` only, never `load`, added as a
  runtime dependency with a major-version cap like Pydantic. **My call**; it can
  be changed.
- Whether JSON Schema files are committed or generated in CI (the drift check works
  either way). **My call:** committed, so downstream repos can consume them without
  installing Python.
- How the README build-status block reports the slice (for example, "Phase 1 exit
  criterion: met").

## Calls I made (for review)

- Observation `value` is numeric-only for this slice.
- The core `Source` object is named `SourceObject` to avoid the clash with
  `provenance.Source`.
- The precision field is an unvalidated string pending D33.
- PyYAML `safe_load` is added as a runtime dependency.
- JSON Schemas are committed under `schemas/`.
- Historical relay citations stay as-is with one register note, not rewritten.
- Test constraint read as "every test not deliberately removed or changed stays
  green".
- `Observation.uncertainty` carries measurement uncertainty; `content_sha256`
  hashes the body only and is verified on load.
- ADR-0012's exclusion is enforced on epistemic and negative-case vocabularies,
  not temporal fields.
- PR 4 carries a short ADR plus a registry §7 edit for `event_time.uncertainty`.
