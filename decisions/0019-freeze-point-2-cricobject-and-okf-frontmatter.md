# ADR-0019: Freeze Point 2 — CRICObject base and OKF frontmatter

- **Status:** Accepted — **Architecture Freeze Point 2** of 8 (ratified 2026-12-07 by Ashley Derrick, Core Maintainer). Reversal or change requires a migration ADR with Core Maintainer sign-off.
- **Approver:** Ashley Derrick (Core Maintainer), signed 2026-12-07
- **Date:** 2026-12-06
- **Freeze Point?** Yes — Freeze Point 2 of 8 (base OKF frontmatter). Closes D10 and D25.

## Context

Freeze Point 2's subject had three disagreeing declarations (D10): `CRICObject` (13
fields, `Core-Ontology-Specification.md:103-119`), the OKF Universal Frontmatter (16
keys, `OKF-Knowledge-Graph-Specification.md:50-131`; both pre-ADR lines) and a
tooling-made 6-field `OKF-01` list. The frontmatter's nine-field `provenance` block
overlaps the standalone `ProvenanceRecord` (Freeze Point 4, ADR-0011, which excluded
this question). D25 asked whether the two `licensing` fields are the same.

The Core Maintainer decided the approach on 2026-12-06
(`docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "PR 2: D10 ruling"):
a layered ruling; `ProvenanceRecord` stays standalone; non-Source objects carry lineage;
inner blocks are ruled by precedence (`AGENTS.md` §3). After adversarial review the
approver decided AD1–AD7 and the controller issued rulings P and R–AE (U replaces S),
labelled where they apply. The approver signed on 2026-12-07, confirming ruling Z as AD8. This ADR records them; it does not re-decide them.

## Decision

**1. `CRICObject` is the base type contract. Universal Frontmatter is its OKF file form.**

| Block | Fields | Precedence basis |
|---|---|---|
| `CRICObject` | `id, type, subtype, title, aliases, schema_version, ontology_version, knowledge_state, temporal, provenance, licensing, relationships, tags`, plus optional `spatial`, `epistemic` | Core Ontology `:106-120`; the registry names no field list. Where the registry speaks, it wins; elsewhere the OKF spec, as amended. |
| `knowledge_state` | `status, origin, verification{method, verified_by, verified_at}` | **Registry §4** (`CRIC-Schema-and-Vocabulary-Registry.md:118-126`) outranks the OKF spec. Values: Freeze Point 6 (ADR-0007). |
| `temporal` | registry §7 block, unchanged | **Registry §7** (`:164-181`). Freeze Point 3 (ADR-0012, ADR-0016). Not re-ruled. |
| `provenance` | `record_ids, source_nodes, parent_nodes, content_sha256` | Approver's decision (Decision 3). The registry is silent. |
| `licensing` | `licence, licence_uri, attribution, redistribution, derivative_use, notes` | OKF spec. The registry is silent. |
| relationship entry | `predicate, target, confidence, status, source_nodes, valid_time` | OKF §Relationship Grammar (`:225-235`). Predicates: Freeze Point 5 (ADR-0010). `evidence` stays open (D19). |
| `spatial` (optional; every key optional) | `geometry` (inline GeoJSON), `geometry_ref, centroid, bbox, crs` (default `EPSG:4326`), `elevation_m, administrative_units, basin_ids` | OKF spec; ADR-0015 (encoding, CRS); AD4. |
| `epistemic` (optional) | `status`; optional `confidence{value, scale, method}`, `uncertainty`, `completeness` | **Registry §5** (`:134-143`) governs `status`; `confidence`: `Temporal-and-Epistemic-Ontology.md:266-271` (AD6). The rest: OKF spec. An absent block is not `unknown`. |
| OKF file | A `CRICObject`'s or a `ProvenanceRecord`'s own fields, plus `okf_version` | A file-format field. |

**Serialisation.** Subtype attributes (e.g. `Observation.uncertainty`) are additional
top-level frontmatter keys. A subtype may not redefine a base key. Unknown keys are
rejected.

**2. `ProvenanceRecord` is a canonical core type but not a `CRICObject` (AD1).** It does
not inherit the base fields (registry §3, `:47` and the note at `:84`; amendments A1, A8).

**3. Lineage rule (AD2).** The `provenance` block is Freeze Point 4's embedded form of
lineage. `E` is `Evidence-Provenance-and-Trust.md`; `prov` is
`src/cric_core/provenance/__init__.py`.

| Rule | Content | Basis |
|---|---|---|
| Minimum | Every `CRICObject` except `type: Source` names a parent: `parent_nodes` or `record_ids` (whose record has `parents`) is non-empty. `source_nodes` alone never suffices. A Source is the only lineage root (FP4 exempts only a Source's record from `parents`). | AD2, amended by **AD8** (approver decision, 2026-12-07: controller ruling Z confirmed), with ruling Y; a consequence of P and V |
| Promotion | A standalone `ProvenanceRecord` is required when ADR-0011 Decision 1's conditions are met. | `Core-Ontology-Specification.md:54-58` |
| Record pointers | Every `record_ids` entry names an existing record whose `object_id` is this `id`. | E `:36`, `:62` |
| Plain derivation only | The embedded fields record only plain "derived from these nodes" lineage. Any transformation, software or software version, agent run or review requires a standalone `ProvenanceRecord`. | **AD7** (approver decision) |
| Sources and parents | `source_nodes` is the evidence consulted; `parent_nodes` is the objects this one was derived from. Every non-Source object is derived and names its actual parents, in `parent_nodes` or its record's `parents`. An object obtained directly from a Source or `DataAsset` names it in **both**, as an FP4 record does in `source.node_ids` and `parents`. | **Controller rulings P, V.** "Derived objects must list their parent objects." (E `:137`); Rule 2, "Every significant derived value must be traceable to source evidence." (`CRIC-PRD-MASTER.md:16`) |
| Record parents | `_validate_significant_requires_parents` (`prov:282-300`, ADR-0011 Decision 3) rejects a record for a non-Source object with empty `parents`. Executable contracts outrank PRD text (`AGENTS.md` §3), so every record here names its parents; a Source may be one. | **Controller ruling R.** |
| URIs | The embedded form never carries URIs. An external URI is kept (a) in a record's `source.uris`, the route fully defined today; or (b) on a `DataAsset` node that the object names in `source_nodes` (or a record in `source.node_ids`): the node ADR-0011 Decision 4 assumes, "dereferencing the `Asset`/`DataAsset` the node id points to" (`0011:48-53`). `DataAsset`'s own URI and hash keys are a subtype contract outside FP2's closed base, defined when `DataAsset` is implemented (AB). The hash condition is FP4's exactly: `integrity.content_sha256` is required iff `source.node_ids` is empty and `source.uris` is non-empty (`prov:308`). FP2 adds no hash rule. | **Controller rulings U, X, AB.** `Asset` "Core attributes:" include "- URI;" and "- hash;" (`Core-Ontology-Specification.md:303-306`); `DataAsset` is the canonical type (registry `:88`). |

**Validation boundary (controller rulings T, W, AA).** Structural checks split by where
they run; one object cannot see its chain. **Lineage edges** run from each object to its
`parent_nodes` and to the `parents` of every record it names in `record_ids`;
`source_nodes` are not lineage edges. `lineage_cycle` is any cycle over these edges.
`lineage_unrooted` is any path along them that ends at a non-Source node (a path stops at
the first Source): every branch, not just one, must root at a Source.

| Check | Where it runs | Failure |
|---|---|---|
| A non-Source object names a parent (Z); a non-Source object's record has `parents`; the FP4 hash condition | per object (schema, FP4 validators) | rejected |
| Every named id exists; a record's `object_id` equals the naming object's `id` | graph (planned `check_graph`, `docs/superpowers/plans/2026-12-06-cric-core-remedy.md:590-593`) | `dangling_reference`, `missing_record`, `record_object_mismatch` |
| No lineage cycle; every lineage path ends at a Source (a `DataAsset` is not a root) | graph | `lineage_cycle`, `lineage_unrooted` |
| A named parent is the object's *actual* parent | provenance audit or human review | not schema-enforceable |

**FP4's shape is unchanged; AD7 narrows embedding from FP2's side**, whether or not
ADR-0011 Decision 1's conditions are met; Decisions 1, 3, 4 and the record shape stand.
ADR-0011 excluded the embedded shape: "FP4
does not settle an FP2 question as a side effect of answering its own" (`0011:55-61`).

**4. D25 (approver's decision, approved design 2026-12-06).** `CRICObject.licensing`
(six keys) is the object's current licence; `ProvenanceRecord.licensing` (three keys) is
the licence *at acquisition* (A10).

**5. One version field name: `schema_version`.** The OKF spec's `cric_schema_version`
is renamed.

**6. The `OKF-01` list is discarded.** It is a tooling artefact, not a PRD declaration.

**7. Fields that leave the base, and where they go:**

| Removed | Where it goes now |
|---|---|
| `knowledge_state.accepted_at`, `rejected_at`, `superseded_at` | `temporal.system_time.superseded_at` (registry `:180`); acceptance and rejection times from `ReviewDecision` nodes (FP7) where they exist, else open. `verified_at` is **not** an acceptance time. |
| `provenance.source_uris` | the URI attribute of a `DataAsset` named in `source_nodes`; otherwise a record's `source.uris`, hashed under FP4's condition (rulings U, X). |
| `transformations`, `software`, `software_version`, `agent_run_id`, `human_review_ids` | the record's `transformation`, `agent`, `human_reviews` (AD7) |

**Scope.** Every `CRICObject` subtype across all five roots; not `ProvenanceRecord`.

**Record corrections (AD3).** E `:114` links a corrected record with `supersedes`, but
the record has no relationship field: a Freeze Point 4 item, open as D36.

**Reversal**, once accepted, requires a formal migration and Core Maintainer sign-off.

### Negative tests (`AGENTS.md` §7)

| Closed set | PRD-documented case | Representation / outcome |
|---|---|---|
| Base field set, serialisation | **An `unknown` lake classification** (`Cryosphere-Ontology.md:191`); "Classification must permit multiple claims if sources disagree." (`:193`) | A `GlacialLake` subtype key holds `unknown` (not `epistemic.status`). Disagreement: two valid `Claim`s (OKF `:425`). Never coerced to a negative (registry `:158`). |
| Base field set, `epistemic` | **Measurement uncertainty.** OKF `:298-300`; `Cryosphere-Ontology.md:158`. | Observation subtype keys `method`, `uncertainty` (`Core-Ontology-Specification.md:175-185`); `confidence.method: measurement uncertainty` (`Temporal-and-Epistemic-Ontology.md:278`). |
| Base field set | **An Assessment's uncertainty.** "An assessment must identify: … uncertainty" (`Core-Ontology-Specification.md:260-266`). | `subtype: SusceptibilityAssessment`, subtype key `uncertainty: "one class either way"`, plus `epistemic: {status: inferred, uncertainty: …}`. A link to an `UncertaintyAssessment` has no predicate (open). |
| `epistemic.confidence` | **A non-probability confidence.** "Confidence should not be treated as a universal probability." (`Temporal-and-Epistemic-Ontology.md:260`). | `{value: 4, scale: "1_to_5_ordinal", method: expert_assessment}`: **valid**; `scale` carries the meaning. |
| Minimum, record pointers | **A Source with no record** (`Core-Ontology-Specification.md:285`). | `type: Source`, all three lists empty: **valid**. A non-Source with all three empty: **rejected**. `record_ids` naming a record whose `object_id` ≠ this `id`: **rejected** (`record_object_mismatch`). |
| Sources and parents (V) | **Embedded-only lineage.** An Observation obtained directly from one Source. | `source_nodes` and `parent_nodes` both `[<Source id>]`, `record_ids: []`: **valid**. `source_nodes` only: **rejected** per object (rule Z). |
| AD7 | **An Observation transformed by tool X v1.2.** | A record with `source.node_ids` and `parents` both `[<Source id>]` and `transformation.software: X`, `software_version: "1.2"`: **valid**. Embedded-only: **rejected**. |
| Sources and parents (P) | **A susceptibility assessment derived from a lake growth feature** (E `:141-147`). | Only `source_nodes: [<Source id>]`: **rejected** per object (rule Z). Naming the wrong parent: audit (T). A record with the feature in `parents`: **valid**. |
| Record parents (R) | **A review-only record** for a non-Source object. | `parents: []`: **rejected** (`prov:282-300`). `parents: [<its Source id>]`: **valid**. |
| URIs (U, AB; illustrative) | **A satellite scene fetched from a URL** (`Asset` URI: `Core-Ontology-Specification.md:305`). | `{type: DataAsset, uri: <url>, hash: <sha256>, provenance: {source_nodes: [<Source id>], parent_nodes: [<Source id>]}}`, and an Observation with `source_nodes` and `parent_nodes` both `[<DataAsset id>]`: **valid**. The URL is on the `DataAsset` only. |
| URIs (U, X) | **A URI-only record.** A lake area observation whose parent is a lake polygon (E `:143-144`); the scene URL has no node (ADR-0011 `:51-53`). | Record with `source.uris: [<url>]`, `parents: [<lake polygon id>]`, `integrity.content_sha256`: **valid**. No hash: **rejected** (`prov:308`). |
| URIs (X) | **Mixed source.** A record with `source.node_ids: [<DataAsset id>]` and `source.uris: [<url>]`. | No `content_sha256`: **valid** (`source.node_ids` is non-empty, `prov:308`). |
| Graph (W, AA) | **A lineage cycle.** Two Observations naming each other in `parent_nodes`; or A's record has `parents: [B]` and B has `parent_nodes: [A]`. | Each object passes per-object validation; the graph check **rejects** both cases (`lineage_cycle`). |
| Graph (W) | **An unrooted chain.** An Assessment whose parent Claim (or `DataAsset`) has no further lineage. | **Rejected** (`lineage_unrooted`); the parentless node also fails rule Z. |
| Graph (AA) | **A mixed branch.** An Observation with `parent_nodes: [<Source id>, <Claim id>]`, the Claim parentless. | One branch roots at a Source, one does not: **rejected** (`lineage_unrooted`). |
| Boundary (T) | **An Assessment naming a real but unrelated parent.** | **Passes structural validation**: a documented limitation, not a passing test. |
| `licensing` | **A copyrighted paper** (E `:241-263`, "licence where known", `:252`). | A Source with `licence: reference_only` (`:267-280`), `redistribution` not permitted. Unknown: `licence: unknown`, conservative (`:280`). |
| `licensing` vs record licensing | **A licence changed after acquisition.** *Constructed* (not narrated by the PRD) from `:252`, `:280`, to exercise Decision 4. | The Source's `licensing.licence` is `open_redistribution`; its record's stays `restricted`. Both hold. |
| Relationship entry | **A lake fed by a glacier.** `Cryosphere-Ontology.md:197`; `fed_by` is registered (registry `:211`). | `{predicate: fed_by, target: <Glacier id>, confidence: 0.9, status: accepted, source_nodes: [<Source id>], valid_time: {from: …}}`. Evidence beyond `source_nodes` is open (D19). |
| `spatial` | **`GlacialLake` identity attributes** (`Cryosphere-Ontology.md:166-177`). | `geometry_ref`, `centroid`, `elevation_m`, `basin_ids`, `administrative_units`. |

The `DataAsset` example is illustrative: `uri` and `hash` stand in until its subtype
contract defines them (AB).

### Approver decisions recorded, 2026-12-06 and 2026-12-07

| # | Decision |
|---|---|
| AD1 | Registry §3: `ProvenanceRecord` is a core type, not a `CRICObject` descendant. |
| AD2 | Decision 3's lineage rule replaces "every non-Source object points to a record". |
| AD3 | Record corrections (`supersedes`) are an open FP4 item (D36), not FP2's. |
| AD4 | Keep every OKF `spatial` key and `epistemic.uncertainty`, all optional. |
| AD5 | **ADR-0015 is signed as is.** |
| AD6 | `epistemic.confidence` is an optional `{value, scale, method}`; `scale` is free text. |
| AD7 | Embedded lineage is plain derivation only; anything more needs a record. |
| AD8 | (2026-12-07) Controller ruling Z confirmed; it amends AD2: a non-Source object needs `parent_nodes` or `record_ids` non-empty; `source_nodes` alone is insufficient. |

Controller rulings P and R–AA are recorded in Decision 3; AB–AE where they apply. Ruling S (a Source object's
`uris`) is replaced by U: the PRD gives `Source` no URI attribute.

## PRD amendments (ADR-0018)

`R` = `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md`; `O` =
`…/knowledge/OKF-Knowledge-Graph-Specification.md`; `CO` =
`…/knowledge/Core-Ontology-Specification.md`; `E` =
`…/knowledge/Evidence-Provenance-and-Trust.md`. Old line numbers are from `a3a819a`.

**A1.** R: a line is inserted after old `:82` `- UncertaintyAssessment`. New `:84`:

> `ProvenanceRecord` is a canonical core type but not a `CRICObject` descendant: it is a
> standalone lineage node (`decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`).

**A2.** O old `:52` `Reference base structure:` → new `:52`:

> Reference base structure. Universal Frontmatter is the OKF file serialisation of a
> `CRICObject` (see `Core-Ontology-Specification.md`): the `CRICObject` fields plus the
> file-format field `okf_version`. `spatial` and `epistemic` are optional blocks. A
> `ProvenanceRecord` is not a `CRICObject`; its OKF file carries the record's own fields
> (`Evidence-Provenance-and-Trust.md`) plus `okf_version`. Ruled in
> `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`.

**A3.** O old `:57` `cric_schema_version: "0.1"` → new `:57` `schema_version: "0.1"`.

**A4–A7.** O frontmatter blocks, quoted verbatim. The `record_ids` example id is illustrative: this ADR mints no namespace or type segment for `ProvenanceRecord`.

A4, `knowledge_state` timestamps. Old O `:70-72`:

```yaml
  accepted_at:
  rejected_at:
  superseded_at:
```

New O `:70-73`:

```yaml
  verification:
    method:
    verified_by:
    verified_at:
```

A5, `spatial`. Old O `:91-99`:

```yaml
spatial:
  geometry:
  geometry_ref:
  centroid:
  bbox:
  crs:
  elevation_m:
  administrative_units: []
  basin_ids: []
```

New O `:92-100`:

```yaml
spatial:  # optional block; every key optional
  geometry:
  geometry_ref:
  centroid:
  bbox:
  crs: "EPSG:4326"
  elevation_m:
  administrative_units: []
  basin_ids: []
```

A6, `epistemic`. Old O `:101-106`:

```yaml
epistemic:
  status: observed
  confidence:
  confidence_method:
  uncertainty:
  completeness:
```

New O `:102-109`:

```yaml
epistemic:  # optional block; no default: an absent epistemic block is not `unknown`
  status: observed
  confidence:
    value:
    scale:
    method:
  uncertainty:
  completeness:
```

A7, `provenance`. Old O `:108-117`:

```yaml
provenance:
  source_nodes: []
  source_uris: []
  parent_nodes: []
  transformations: []
  software:
  software_version:
  agent_run_id:
  human_review_ids: []
  content_sha256:
```

New O `:111-115`:

```yaml
provenance:
  record_ids: ["CRIC:knowledge:provenance_record:..."]
  source_nodes: []
  parent_nodes: []
  content_sha256:
```

**A8.** CO hierarchy (`Asset` → `DataAsset`, controller ruling AC: registry `:88`, old `:86`,
"`Asset` … SHOULD NOT be used as a competing schema type"). Old `:78` read
`│   ├── Asset`; old `:95-98`, the `QualityObject` branch, read:

```text
└── QualityObject
    ├── ProvenanceRecord
    ├── QualityAssessment
    └── UncertaintyAssessment
```

New `:65-97` (inside the fence), complete; the note follows at `:100`:

```text
CRICObject
├── KnowledgeObject
│   ├── Entity
│   ├── Event
│   ├── Observation
│   ├── StateSnapshot
│   ├── Claim
│   ├── Evidence
│   └── Assessment
├── ResourceObject
│   ├── Source
│   ├── Dataset
│   ├── DatasetVersion
│   ├── DataAsset
│   └── Licence
├── ComputationalObject
│   ├── Workflow
│   ├── Agent
│   ├── AgentRun
│   ├── Toolset
│   ├── Model
│   ├── ModelRun
│   ├── TrainingSample
│   ├── Label
│   └── Prediction
├── GovernanceObject
│   ├── ReviewRequest
│   ├── ReviewDecision
│   ├── OntologyProposal
│   └── MigrationRecord
└── QualityObject
    ├── QualityAssessment
    └── UncertaintyAssessment
```

> `ProvenanceRecord` is not in this hierarchy. It is a standalone lineage node, not a
> `CRICObject`: it does not inherit the `CRICObject` fields, and its shape is ruled by
> Freeze Point 4 (`decisions/0011-freeze-point-4-provenance-model.md`). See
> `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`.

**A9.** CO `CRICObject`. Old `:103-119`, complete:

```markdown
# `CRICObject`

Every canonical CRIC object inherits:

- `id`;
- `type`;
- `subtype`;
- `title`;
- `aliases`;
- `schema_version`;
- `ontology_version`;
- `knowledge_state`;
- `temporal`;
- `provenance`;
- `licensing`;
- `relationships`;
- `tags`.
```

New `:104-127`, complete: `:104-120` are the old lines above, verbatim except `:106`
(controller ruling AD), old `Every canonical CRIC object inherits:` → new
``Every `CRICObject` inherits:``; then `:122-127`:

> It may also carry two optional blocks:
>
> - `spatial`;
> - `epistemic`.
>
> `provenance` is the object's embedded lineage: `record_ids`, `source_nodes`,
> `parent_nodes` and `content_sha256`. Every `CRICObject` except one whose `type` is
> `Source` must name at least one parent: `parent_nodes` is non-empty, or `record_ids`
> is non-empty (a record for a non-`Source` object always names `parents`).
> `source_nodes` records the evidence consulted and never suffices alone. A standalone
> `ProvenanceRecord` is required when the provenance meets the field-versus-node
> conditions in "Fields and Nodes Serve Different Purposes" above (Freeze Point 4,
> `decisions/0011-freeze-point-4-provenance-model.md`). Every id in `record_ids` must
> name an existing `ProvenanceRecord` whose `object_id` is this object's `id`. The
> embedded fields record only plain "derived from these nodes" lineage: as soon as there
> is any transformation, software or software version, agent run or review to record,
> the object must have a standalone `ProvenanceRecord`, which carries those fields.
> These rules check that a parent is named, not that it is the actual parent: every
> non-`Source` object is derived and must name its actual parents, in `parent_nodes` or
> as the `parents` of its `ProvenanceRecord` (`Evidence-Provenance-and-Trust.md`,
> Parentage). A `Source` may carry no lineage: it is the only place lineage starts. The
> shape of each block is ruled in
> `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`; the OKF file form
> is the Universal Frontmatter in `OKF-Knowledge-Graph-Specification.md`.

CO old `:372` `Captures lineage.` → new `:380`:

> Captures lineage. Listed here for reference only: it is a standalone lineage node,
> not a `CRICObject` and not a `QualityObject` (see Root Types).

**A10.** E: a line is inserted after the reference structure (old `:97-101`, ending
`derivative_use:` and the closing fence). New `:103`:

> `licensing` here is the licence at acquisition: the terms under which this copy was
> acquired. The object's current licence is `CRICObject.licensing`
> (`decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`).

## Alternatives

- **`ProvenanceRecord` as a `CRICObject`.** Rejected by the approver: it would need
  provenance of its own (circular).
- **A record on every non-Source object.** Rejected (AD2): it changes FP4's promotion rule.
- **Keep the nine-field embedded provenance.** Rejected: two drifting copies of lineage.

## Consequences

- **Blast radius.** Freeze Point 2 gates phases 2, 4, 5, 6 and 9
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:75`), and Phase 3 together
  with Freeze Point 4 (ADR-0011, Consequence 1).
- Tasks 9–10 implement Decisions 1–3, including `lineage_cycle` and `lineage_unrooted`,
  which the plan's `check_graph` kinds do not yet list. D10 and D25 close; D36 opens.
- **Stale PRD line citations** in `src/cric_core/`, `tests/`, `docs/OPEN_QUESTIONS.md`
  and `docs/PROJECT_FACTS.md` use pre-0019 numbers (E `:107` → `:109`, `:265-275` →
  `:267-277`); not edited here.
- **Left open, not ruled:** acceptance and rejection times where no review decision
  exists; the predicate linking an
  `Assessment` to an `UncertaintyAssessment`; nullability of inner keys; a closed
  vocabulary for `confidence.scale`; relationship-entry `confidence` stays a scalar (OKF
  `:229`); `ProvenanceRecord` files carry no `schema_version`; `DataAsset`'s key
  spellings and shapes for URI and hash (AB); record corrections (D36).

## Evidence

Every PRD citation is inline, with its line numbers. Other sources: the remedy design,
"PR 2: D10 ruling" (AD1–AD7, 2026-12-06); `src/cric_core/provenance/__init__.py:282-314`;
the remedy plan `:590-593`; ADR-0007, ADR-0010, ADR-0011 (`:48-61`), ADR-0012, ADR-0015,
ADR-0016, ADR-0018.
