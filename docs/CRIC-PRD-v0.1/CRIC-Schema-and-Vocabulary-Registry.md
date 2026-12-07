# CRIC Canonical Schema and Vocabulary Registry

## Status

Canonical integration registry for the CRIC PRD v0.1 specification family.

This document resolves naming choices that appeared in earlier drafting batches. Where an earlier document differs from this registry, this registry is authoritative for implementation until the relevant source document is revised.

## 1. Canonical Naming Rules

- Project name: **Climate Risk Intelligence Commons (CRIC)**.
- First domain implementation: **Cryosphere**, with **GLOF** as the first hazard workflow.
- Canonical knowledge format: **OKF Markdown**, consisting of Markdown plus YAML frontmatter.
- Runtime schema authority: **Pydantic**.
- Canonical knowledge is version-controlled OKF. Databases and indexes are materialisations.
- Significant historical knowledge is preserved. Supersession does not delete prior assertions.

## 2. Canonical Identifier Form

Canonical logical form:

```text
CRIC:<namespace>:<type>:<ulid>
```

Examples:

```text
CRIC:core:claim:01J...
CRIC:cryosphere:glacial_lake:01J...
CRIC:glof:event:01J...
```

Human-facing short IDs such as `CRIC-LAKE-001` may appear in examples and fixtures, but MUST NOT be treated as the canonical production identifier format.

## 3. Canonical Root Object Types

```text
CRICObject
├── KnowledgeObject
├── ResourceObject
├── ComputationalObject
├── GovernanceObject
└── QualityObject
```

Canonical core types include:

- Entity
- Event
- Observation
- StateSnapshot
- Claim
- Evidence
- Assessment
- Source
- Dataset
- DatasetVersion
- DataAsset
- Licence
- Workflow
- TraversalProfile
- Agent
- AgentRun
- Toolset
- Model
- ModelRun
- TrainingRun
- EvaluationRun
- TrainingSample
- Label
- FeatureSet
- Prediction
- ContextSubgraph
- ContextPack
- ReviewRequest
- ReviewDecision
- OntologyProposal
- MigrationRecord
- ProvenanceRecord
- QualityAssessment
- UncertaintyAssessment

`ProvenanceRecord` is a canonical core type but not a `CRICObject` descendant: it is a standalone lineage node (`decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`).

### Asset Resolution

Use **`DataAsset`** as the canonical ontology type. `Asset` may remain a generic prose term but SHOULD NOT be used as a competing schema type.

### Model Run Resolution

Use:

- `TrainingRun` for model training;
- `EvaluationRun` for evaluation;
- `ModelRun` only as the generic parent or non-training/non-evaluation execution record.

### Retrieval Artefact Resolution

`TraversalProfile`, `ContextSubgraph`, and `ContextPack` are canonical **ComputationalObject** types, introduced by the deterministic OKF multi-hop context-retrieval architecture. `TraversalProfile` defines the permitted traversal paths for a retrieval task and is analogous to `Workflow`. `ContextSubgraph` is the resolved node/edge subgraph the traversal engine returns, and `ContextPack` is the bounded, versioned context package built from it for LLM consumption; both are computed pipeline outputs, analogous to `Prediction`.

## 4. Knowledge State

Canonical workflow status vocabulary:

```text
candidate
accepted
disputed
superseded
rejected
withdrawn
archived
```

Recommended structure:

```yaml
knowledge_state:
  status: candidate
  origin: agent
  verification:
    method:
    verified_by:
    verified_at:
```

`scientific_confidence` or epistemic confidence MUST remain separate from workflow status.

## 5. Epistemic Status

Canonical epistemic vocabulary:

```text
observed
reported
derived
inferred
simulated
hypothesised
disputed
unknown
```

## 6. Negative-Case Vocabulary

Canonical training/evidence semantics:

```text
confirmed_negative
probable_negative
no_known_event
unknown
unobserved
not_applicable
```

`unknown`, `unobserved`, and `no_known_event` MUST NOT be automatically converted to negative training labels.

## 7. Multi-Temporal Model

Canonical temporal block:

```yaml
temporal:
  event_time:
    start:
    end:
    instant: false
    start_approximate: false
    end_approximate: false
    precision:
    uncertainty:
      start:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
      end:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
  observation_time:
    start:
    end:
    instant: false
    start_approximate: false
    end_approximate: false
    acquisition_time:
    acquisition_approximate: false
    uncertainty:
      start:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
      end:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
  valid_time:
    from:
    to:
    from_approximate: false
    to_approximate: false
  system_time:
    created_at:
    updated_at:
    superseded_at:
```

CRIC describes this as **multi-temporal**, with tri-temporal truth at its core: event/world time, valid time, and system/knowledge time, while observation/acquisition time remains explicitly represented.

Rules for this block (`decisions/0021-freeze-point-3-event-time-uncertainty.md`):

- **Instants.** `start`, `end`, `acquisition_time`, `from`, `to` and every `uncertainty` bound hold a string in one of five forms:
  - year: `YYYY`, 0001–9999, e.g. `"1994"`;
  - year-month: `YYYY-MM`, `MM` 01–12, e.g. `"1994-08"`;
  - date: `YYYY-MM-DD`, a valid proleptic Gregorian date (leap years included), e.g. `"1994-08-03"`;
  - local timestamp: `YYYY-MM-DDThh:mm[:ss[.f]]`, local time with the zone unknown, e.g. `"1994-08-03T10:30"` or `"1994-08-03T10:30:00"`;
  - zoned timestamp: `YYYY-MM-DDThh:mm[:ss[.f]]` followed by `Z` or `±hh:mm` (an RFC 3339 profile with optional seconds), e.g. `"1994-08-03T10:30Z"` or `"1994-08-03T10:30:00+05:45"`.
- **Grammar.** `hh` is 00–23, `mm` 00–59 and `ss` 00–59: no leap second and no `24:00`. Seconds are optional; a fraction `.f` is 1–9 digits and requires seconds. `T` and `Z` are uppercase. An offset lies within −12:00 to +14:00, and `-00:00` is rejected. There is no surrounding whitespace and no space separator. Examples of rejected values: `"1994-8"`, `"1994-08-3"`, `"1995-02-29"`, `"1994-08-03T24:00:00Z"`, `"1994-08-03T10:30:00+15:00"`, `"1994-08-03 10:30:00"`, `"1994-08-03T10:30.5"`.
- **No normalisation.** A value is stored as written: no zone, time of day or precision is added or removed. The first four forms carry no zone. `system_time` values are always zoned timestamps, because software writes them; they must be strings (a number is rejected) and are kept verbatim, so `"2024-01-01T00:00Z"` stays `"2024-01-01T00:00Z"`.
- **Periods.** A year, year-month or date stands for every instant in its period, and so does a timestamp without seconds, for its minute. A timestamp with seconds stands for one instant.
- **Order.** Checks reject only what definitely cannot hold. Each value flagged approximate supplies no hard limit and is left out of every check below on its own; only unflagged values constrain. Every check reduces to comparisons of two values. Two zoned timestamps are compared directly. Two zoneless values are compared directly on the wall clock, even across sides; so an interval reported in zoneless local time that spans a clock rollback can be falsely rejected, by up to the rollback (normally one hour), and recording the zone avoids this. A zoneless value compared with a zoned timestamp runs from its local start read at UTC+14 to its local end read at UTC−12. This pairwise test is exactly equivalent, never stricter and never looser, to the following: each dimension has two *sides* (the start side is `start` and `uncertainty.start`, plus `acquisition_time` when `instant` is true; the end side is `end` and `uncertainty.end`; for `valid_time` the sides are `from` and `to`; any other `acquisition_time` is a side of its own); the zoneless values of one side share one unknown fixed UTC offset within −12:00 to +14:00; offsets on different sides are independent for comparisons with zoned values, because an unknown zone may change offset; and one assignment of offsets must satisfy every check. An endpoint's *admissible* instants are those in its unflagged nominal value's period (if given) that also lie within its unflagged bounds (if given); an exclusive bound first removes its whole period, or its one instant. Within each of `event_time`, `observation_time` and `valid_time`:
  - an endpoint with no admissible instant is rejected: a part whose bounds leave no instant, or a nominal value whose period does not overlap its part's interval;
  - the dimension is rejected when every admissible start instant is later than every admissible end instant (for `valid_time`, `from` and `to`);
  - a present `observation_time.acquisition_time` is rejected, when `instant` is true, if it shares no instant with `start`'s admissible instants, since both name the same moment; otherwise, when every instant it can stand for is earlier than every admissible `start` instant or later than every admissible `end` instant. A single uncertain acquisition instant sets `instant: true` and `start` (with `uncertainty.start`), and either omits `acquisition_time` or sets it equal to `start`.

  So `start: "1994-08-04", end: "1994-08-03"` is rejected, and so are `{earliest: "1994-08-03", latest: "1994-08-03", latest_exclusive: true}`, `start: "1994-08-10"` with `uncertainty.start.latest: "1994-08-03"`, `uncertainty.start.earliest: "2024-08-10"` with `uncertainty.end.latest: "2024-08-05"`, `instant: true, start: "2002-08-10T10:00:00Z", acquisition_time: "2002-08-20T10:00:00Z"`, and `start: "2024-07-01T10:00:00"` with both start bounds `"2024-07-01T12:00:00Z"` and `end: "2024-07-01T11:30:00Z"` (the start bound 12:00Z is after the end). Accepted: `start: "1994-08"` with `uncertainty.start.earliest: "1994-08-15"`; `start: "1994-08", start_approximate: true, end: "1994-09-01"` with `uncertainty.start.earliest: "1994-09-01"` (rejected without the flag); and `start: "2024-07-01T10:00"` with both start bounds `"2024-07-01T12:00Z"` and `end: "2024-07-01T11:00"` with both end bounds `"2024-07-01T15:00Z"`, because the two sides may differ in offset. The dimensions are not checked against each other.
- **`system_time`:** `created_at` ≤ `updated_at`, a software invariant.
- **`instant`** is a boolean on `event_time` and `observation_time`; omitted or null means false. True means the dimension is one moment: `end` and `uncertainty.end` are rejected, `start` with `uncertainty.start` gives that moment, and a present `acquisition_time` is that same moment.
- **Omission.** An omitted instant asserts nothing. Unless `instant` is true, an omitted `end` means the end is unknown: never that there is no end, and never that the dimension is instantaneous. An omitted `valid_time.from` or `to` means that endpoint is unknown, not that validity is unbounded.
- **`uncertainty`** has the same shape on `event_time` and `observation_time`, and exists on no other dimension. Its keys are exactly `start` and `end`. Each part bounds that endpoint (`start` or `end`) of its dimension, and its keys are exactly `earliest`, `latest`, `earliest_exclusive`, `latest_exclusive`, `earliest_approximate` and `latest_approximate`. The flags are booleans that default to false; a flag set to true without its bound is rejected. A null value is the same as an omitted one. A part that is present has at least one bound; an empty part or an empty `uncertainty` is rejected. An instantaneous event, or a single acquisition instant, sets `instant: true` and uses `start` only. `uncertainty` may be given without a nominal `start` or `end`; a nominal value given with it is the best estimate within its bounds.
- **Bounds** are inclusive at their stated precision by default: a partial bound includes its whole period. An exclusive bound excludes its whole period, or its one instant if it is a timestamp with seconds. "Before 3 August 1994" is `latest: "1994-08-03"` with `latest_exclusive: true`.
- **Approximate.** `start_approximate`, `end_approximate`, `acquisition_approximate`, `from_approximate`, `to_approximate`, and each part's `earliest_approximate` and `latest_approximate` are booleans; omitted or null means false. Each marks the one value it names as called approximate by the source. No bound is invented, and each flagged value is left out of every check on its own (Order), so an exact bound beside an approximate one still constrains. A flag set to true without its value is rejected. "About August 1994" is `start: "1994-08"` with `start_approximate: true`. How approximate is not represented. `system_time` carries no such flag.
- **Inferred intervals** are bounds plus a standalone `ProvenanceRecord` whose `transformation` describes the inference, as for any derived value (`decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`, AD7). No temporal field marks inference.
- **`precision`** is free text and is not validated. It may describe the event as a whole; each instant's form already carries its own granularity.
- **Conflicting dates** from different sources are separate `Claim`s, or separately contracted event-time assertion nodes (`knowledge/Temporal-and-Epistemic-Ontology.md`, Temporal Conflict), each with its own temporal block. They are never merged into one `uncertainty` range, and disagreement between sources is never stored inside one object.

Examples:

```yaml
uncertainty:            # one bound: began before 3 August 1994
  start: {latest: "1994-08-03", latest_exclusive: true}
---
uncertainty:            # end only: ended at 14:00 or later
  end: {earliest: "2024-07-01T14:00:00+05:45"}
---
uncertainty:            # both endpoints uncertain
  start: {earliest: "2024-07-01T10:00:00+05:45", latest: "2024-07-01T11:00:00+05:45"}
  end: {earliest: "2024-07-01T14:00:00+05:45", latest: "2024-07-01T15:00:00+05:45"}
# no bounds known: omit `uncertainty`
```

## 8. Canonical Relationship Predicates

Core scientific/evidential predicates include:

```text
supports
supported_by
contradicts
refines
supersedes
superseded_by
corroborates
disputes
derived_from
consistent_with
inconsistent_with
```

Spatial/domain predicates may include:

```text
located_in
part_of
contains
depends_on
feeds
fed_by
drains_to
upstream_of
downstream_of
adjacent_to
intersects
overlaps
within
terminates_at
terminates_in
dammed_by
exposed_to
exposes
experienced
impacted
threatens
triggered_by
observed_by
```

Structural predicates may include:

```text
has_snapshot
```

### Deprecated Predicates

- `connected_to` — removed; vague/semantically-empty, named as an anti-pattern predicate (alongside `linked_to`, `related_with`, `associated_with`, `impacts`, `affects`, `near`) by the deterministic OKF multi-hop context-retrieval architecture's "Use a Controlled Relationship Ontology" section.
- `associated_with` — removed; same reason as `connected_to`.

`caused_by` was considered as a new predicate and rejected: redundant with the existing `triggered_by` at CRIC's current level of ontological granularity.

Predicates MUST be registered and versioned.

## 9. Evidence and Provenance Levels

Canonical conceptual lineage:

```text
L0 Source Evidence
L1 Normalised Data
L2 Knowledge
L3 Derived Features
L4 Model Output
L5 Interpretation
L6 Decision Intelligence
```

Every significant derived object MUST support backward traversal.

## 10. Canonical Review States

Repository queue/state vocabulary:

```text
inbox
assigned
in-review
approved
rejected
needs-more-evidence
disputed
escalated
archived
```

Canonical `ReviewDecision.decision` values:

```text
approve
reject
modify
needs_more_evidence
disputed
escalate
```

The queue folder name and decision value are deliberately different grammatical forms.

## 11. Autonomy Levels

```text
Level 0  Unrestricted deterministic computation
Level 1  Autonomous analytical generation
Level 2  Autonomous provisional knowledge
Level 3  Trusted scientific graph promotion
Level 4  Safety-significant interpretation
Level 5  Authoritative action by competent external institution
```

## 12. Canonical Repository Names

```text
cric-core
cric-knowledge
cric-data
cric-ingest
cric-cryosphere
cric-glof
cric-models
cric-agents
cric-api
cric-ui
cric-docs
cric-review
```

`cric-review` is canonical in the integrated architecture because HITL is a first-class workflow layer.

## 13. Agent Composition Contract

Canonical composition:

```text
Agent Definition
+ Instructions
+ Dependency Schema
+ Toolsets
+ Datasets
+ Workspace
+ Model Configuration
+ Structured Output Schema
+ Permissions
+ Evaluation Suite
```

No mandatory orchestration framework is part of the CRIC contract.

## 14. Canonical GLOF Analytical Decomposition

```text
Lake Evolution
→ Susceptibility
→ Trigger Conditions
→ Failure State / Mechanism
→ Flood Propagation
→ Exposure
→ Vulnerability
→ Consequence
→ Decision-Support Interpretation
```

## 15. Canonical Data Formats

Preferred where appropriate:

- Markdown + YAML for OKF knowledge;
- JSON / JSON Schema for machine contracts;
- GeoJSON for small interoperable geometry;
- GeoParquet for analytical vector data;
- COG for large rasters;
- STAC for EO cataloguing and asset references.

## 16. Precedence Rule

For implementation disputes:

1. this Canonical Registry;
2. CRIC-PRD-MASTER;
3. specialised PRD document;
4. older examples or illustrative snippets.

A future schema repository release supersedes this prose registry once executable contracts are published.
