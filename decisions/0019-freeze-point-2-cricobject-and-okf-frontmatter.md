# ADR-0019: Freeze Point 2 — CRICObject base and OKF frontmatter

- **Status:** Proposed — Architecture Freeze Point 2 candidate
- **Approver:** Ashley Derrick (Core Maintainer) — pending signature
- **Date:** 2026-12-06
- **Freeze Point?** Yes — Freeze Point 2 of 8 (base OKF frontmatter). Closes D10 and D25.

## Context

Freeze Point 2's subject had three disagreeing declarations (`docs/OPEN_QUESTIONS.md`
D10): `CRICObject` (13 fields, `Core-Ontology-Specification.md:103-119` before this
ADR), the OKF Universal Frontmatter (16 top-level keys,
`OKF-Knowledge-Graph-Specification.md:50-131` before this ADR), and a 6-field `OKF-01`
list produced by planning tooling. The frontmatter also embedded a nine-field
`provenance` block that overlaps the standalone `ProvenanceRecord` (Freeze Point 4,
ADR-0011, which excluded this question on purpose). D25 asked whether `licensing` on
`CRICObject` and on `ProvenanceRecord` are the same field.

The Core Maintainer decided the approach on 2026-12-06
(`docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "PR 2: D10 ruling"):
a layered ruling; `ProvenanceRecord` stays standalone; non-Source objects must carry
lineage; inner block shapes are ruled by precedence (`AGENTS.md` §3), block by block.
After adversarial review, the approver decided further points on 2026-12-06 (AD1–AD7),
and the controller issued rulings P, R, S and T. This ADR records them; it does not
re-decide them.

## Decision

**1. `CRICObject` is the base type contract. Universal Frontmatter is its OKF file form.**

| Block | Fields | Precedence basis |
|---|---|---|
| `CRICObject` | `id, type, subtype, title, aliases, schema_version, ontology_version, knowledge_state, temporal, provenance, licensing, relationships, tags`, plus optional `spatial`, `epistemic` | Core Ontology `:106-120`. The registry names no field list. |
| `knowledge_state` | `status, origin, verification{method, verified_by, verified_at}` | **Registry §4** (`CRIC-Schema-and-Vocabulary-Registry.md:118-126`) outranks the OKF spec. Values: Freeze Point 6 (ADR-0007). |
| `temporal` | registry §7 block, unchanged | **Registry §7** (`:164-181`). Freeze Point 3 (ADR-0012, ADR-0016). Not re-ruled. |
| `provenance` | `record_ids, source_nodes, parent_nodes, content_sha256` | Approver's decision (Decision 3). The registry is silent. |
| `licensing` | `licence, licence_uri, attribution, redistribution, derivative_use, notes` | OKF spec. The registry is silent. |
| relationship entry | `predicate, target, confidence, status, source_nodes, valid_time` | OKF §Relationship Grammar (`:225-235`). Predicates: Freeze Point 5 (ADR-0010). `evidence` stays open (D19). |
| `spatial` (optional; every key optional) | `geometry` (inline GeoJSON object, ADR-0015), `geometry_ref, centroid, bbox, crs` (default `EPSG:4326`), `elevation_m, administrative_units, basin_ids` | OKF spec. ADR-0015 for the encoding and the CRS. Approver's decision AD4. |
| `epistemic` (optional) | `status`; optional `confidence{value, scale, method}`, `uncertainty`, `completeness` | **Registry §5** (`:134-143`) governs `status`. `confidence` follows `Temporal-and-Epistemic-Ontology.md:266-271` (AD6); `scale` is free text for now. The rest: OKF spec. No default: an absent block is not `unknown`. |
| OKF file | `CRICObject` files: the fields above plus `okf_version`. `ProvenanceRecord` files: the record's own fields plus `okf_version`. | `okf_version` is a file-format field. |

Where the registry speaks (`knowledge_state`, `epistemic.status`, `temporal`), it wins.
Elsewhere, the OKF spec governs, as amended below.

**Serialisation.** Subtype attributes (such as `Observation.uncertainty`) are serialised
as additional top-level frontmatter keys. A subtype may not redefine a base key.
Unknown keys are rejected.

**2. `ProvenanceRecord` is a canonical core type but not a `CRICObject` (AD1).** It does
not inherit the base fields. The registry §3 and the Core Ontology hierarchy are both
amended to say so (A1, A8).

**3. Lineage rule (AD2).** The `provenance` block is Freeze Point 4's embedded form of
lineage.

- Every `CRICObject` except `type: Source` must carry lineage: at least one of
  `record_ids`, `source_nodes` and `parent_nodes` is non-empty.
- A standalone `ProvenanceRecord` is required when ADR-0011 Decision 1's promotion
  conditions are met (`Core-Ontology-Specification.md:54-58`).
- Every id in `record_ids` must name an existing `ProvenanceRecord` whose `object_id`
  equals this object's `id` (`Evidence-Provenance-and-Trust.md:36`, `:62`).
- **AD7 (approver decision, 2026-12-06).** The embedded fields record only plain "derived from these nodes" lineage. As
  soon as there is any transformation, software or software version, agent run or
  review to record, the object must have a standalone `ProvenanceRecord`, which already
  carries those fields.
- **Parentage (controller ruling P).** This minimum is necessary, not sufficient. A
  derived object must name its actual parents, in `parent_nodes` or as the `parents` of
  its `ProvenanceRecord`. Basis: "Derived objects must list their parent objects."
  (`Evidence-Provenance-and-Trust.md:137`), and Constitutional Rule 2, "Every
  significant derived value must be traceable to source evidence."
  (`CRIC-PRD-MASTER.md:16`).
- **Record parents (ruling R).** The executable FP4 contract,
  `_validate_significant_requires_parents` (`src/cric_core/provenance/__init__.py:282-300`,
  ADR-0011 Decision 3), rejects any `ProvenanceRecord` for a non-Source object whose
  `parents` list is empty. Executable contracts outrank PRD text (`AGENTS.md` §3). So
  every record required here must name its parents, and a Source may be one of them: an
  Observation measured from a Source names that Source. FP2 does not change this.
- **Source URIs (ruling S).** The embedded form never carries URIs. An external URI is
  kept in one of two places:
  - on a Source object's `uris` attribute, with the object naming that Source in
    `source_nodes`; or
  - where no Source node exists, in a record's `source.uris`, with
    `integrity.content_sha256` required (ADR-0011 Decision 4; enforced by
    `_validate_conditional_source_hash`).

**Validation boundary (ruling T).** The following checks are structural, and the schema
enforces them:

- named ids exist;
- the required lists are non-empty;
- a record's `object_id` matches this object's `id`;
- a record for a non-Source object has non-empty `parents`.

Whether a named parent is the object's *actual* parent cannot be enforced by the
schema. That is a provenance-audit or human-review judgement.

**Freeze Point 4's shape is unchanged; AD7 narrows embedding from FP2's side.** AD7
forces a record whenever there is a transformation, software, agent run or review to
record, whether or not ADR-0011 Decision 1's field-versus-node conditions are met. None
of these changes:

- Decision 1's own conditions;
- Decision 3 ("significant");
- Decision 4 (the source hash);
- the record shape.

FP2 may rule this because ADR-0011 explicitly excluded the embedded shape from its
signature: "FP4 does not settle an FP2 question as a side effect of answering its own"
(`decisions/0011-freeze-point-4-provenance-model.md:55-61`).

**The Source exemption is FP2's own.** FP4 exempts a Source's *record* from needing
`parents`. FP2 exempts a Source *object* from needing any lineage at all, because
lineage starts there.

**4. D25 is answered (approver's decision, approved design 2026-12-06).**
`CRICObject.licensing` (six keys) is the object's current licence.
`ProvenanceRecord.licensing` (three keys) is the licence *at acquisition*.
`Evidence-Provenance-and-Trust.md` is amended to say so (A10).

**5. One version field name: `schema_version`.** The OKF spec's `cric_schema_version`
is renamed.

**6. The `OKF-01` list is discarded.** It is a tooling artefact, not a PRD declaration.

**7. Fields that leave the base, and where they go:**

| Removed | Where it goes now |
|---|---|
| `knowledge_state.accepted_at`, `rejected_at`, `superseded_at` | `temporal.system_time.superseded_at` (registry `:180`). Acceptance and rejection times can be recovered from `ReviewDecision` nodes (Freeze Point 7) or knowledge-state history where those exist; otherwise they are an open item. `verification.verified_at` is **not** an acceptance time. |
| `provenance.source_uris` | a Source object's `uris`, named in `source_nodes`. Where there is no Source node: a record's `source.uris`, with a hash (ruling S). |
| `transformations`, `software`, `software_version`, `agent_run_id`, `human_review_ids` | the required `ProvenanceRecord` (`transformation`, `agent`, `human_reviews`) (AD7) |

**Scope.** This applies to every `CRICObject` subtype across all five roots. It does not
apply to `ProvenanceRecord`.

**Record corrections are not representable yet (AD3).**
`Evidence-Provenance-and-Trust.md:114` links a corrected record with `supersedes`, but
the record has no relationship field. This gap belongs to Freeze Point 4, not FP2. It is
open as D36.

**Reversal** of this Freeze Point, once accepted, requires a formal migration and Core
Maintainer sign-off.

### Negative tests (`AGENTS.md` §7)

| Closed set | PRD-documented case | Representation / outcome |
|---|---|---|
| Base field set, serialisation | **An `unknown` lake classification.** `Cryosphere-Ontology.md:191` lists `unknown`. `:193`: "Classification must permit multiple claims if sources disagree." | A `GlacialLake` subtype key holds `unknown` as a classification value. It is not `epistemic.status`, so open D13 does not affect it. Disagreement becomes two `Claim`s about the same lake, e.g. `moraine_dammed` and `ice_dammed`, each with its own lineage. Both are valid (OKF `:425`). Nothing coerces `unknown` to a negative (registry `:158`). |
| Base field set, `epistemic` | **An Observation with measurement uncertainty.** OKF `:298-300` (the lake-area example) and `Cryosphere-Ontology.md:158`. | Subtype keys `method` and `uncertainty` (`Core-Ontology-Specification.md:175-185`). `epistemic.confidence.method` may be `measurement uncertainty` (`Temporal-and-Epistemic-Ontology.md:278`). |
| Base field set | **An Assessment's uncertainty.** "An assessment must identify: … uncertainty" (`Core-Ontology-Specification.md:260-266`). | `type: Assessment`, `subtype: SusceptibilityAssessment`, subtype key `uncertainty: "one susceptibility class either way; moraine geometry from a single DEM"`, plus `epistemic: {status: inferred, uncertainty: "one class either way"}`. A link to a separate `UncertaintyAssessment` has no registered predicate, so that linkage is open. |
| `epistemic.confidence` | **A confidence that is not a probability.** "Confidence should not be treated as a universal probability. Every confidence value should identify its meaning or method." (`Temporal-and-Epistemic-Ontology.md:260-262`; shape `:266-271`). | `confidence: {value: 4, scale: "1_to_5_ordinal", method: expert_assessment}`: **valid**. `scale` carries the meaning, so no probability is implied. |
| Lineage rule | **A Source with no record.** `Core-Ontology-Specification.md:285`. | `type: Source` with all three lineage lists empty: **valid**. |
| Lineage rule | **Embedded-only lineage.** An Observation citing one Source, not promoted. | `source_nodes: [<Source id>]`, `record_ids: []`: **valid**. |
| Lineage rule | **A pointer naming an unrelated record.** | `record_ids` names a record whose `object_id` ≠ this `id`: **rejected**. A non-Source object with all three lists empty: **rejected**. |
| Lineage rule (AD7) | **An Observation transformed by tool X v1.2.** It has a source node and a transformation. | A `ProvenanceRecord` with `parents: [<Source id>]`, `transformation.software: X` and `software_version: "1.2"`, named in `record_ids`: **valid**. The same Observation with embedded-only lineage (`source_nodes` only, no record): **rejected**. |
| Parentage (ruling P) | **A susceptibility assessment derived from a lake growth feature.** The chain is at `Evidence-Provenance-and-Trust.md:141-147`. | Supplying only `source_nodes: [<Source id>]`, with no parent in `parent_nodes` or in a record's `parents`: **rejected** by the rule. Under ruling T, enforcement for objects with no record is an audit check until "derived" can be detected. A record whose `parents` names the lake growth feature: **valid**. |
| Record parents (ruling R) | **A review-only record** for a non-Source object. | With `parents: []`: **rejected** by the existing validator. The same record with `parents: [<its Source id>]`: **valid**. |
| Source URIs (ruling S) | **A URI-only source.** A lake area observation whose parent is a lake polygon (`Evidence-Provenance-and-Trust.md:143-144`), with the scene fetched from an external URL that has no Source node (ADR-0011 `:51-53`). | A record with `source.uris: [<url>]`, `parents: [<lake polygon id>]` and `integrity.content_sha256: <hash>`: **valid**. The same record with no hash: **rejected**. A first-hop object with a URI and no parent node at all cannot satisfy ruling R: it needs a Source node. |
| Validation boundary (ruling T) | **An Assessment naming a real but unrelated parent.** | This **passes structural validation**. It is a documented limitation, not a passing test: actual parentage is a provenance-audit or human-review check. |
| `licensing` | **A copyrighted paper.** `Evidence-Provenance-and-Trust.md:241-263` stores "licence where known" (`:252`) and forbids redistributing the full PDF unless permitted. | A Source with `licensing.licence: reference_only` (`:267-280`) and `redistribution` stating not permitted. When the licence is unknown, `licence: unknown` is handled conservatively (`:280`). |
| `licensing` vs record licensing | **A licence that changed after acquisition.** *Constructed*: the PRD does not narrate a licence changing over time. This case exercises the approver's acquisition-time decision (Decision 4), using `:252` and `:280`. | The Source's `licensing.licence` is `open_redistribution` now. Its `ProvenanceRecord.licensing.licence` stays `restricted`, as at acquisition. Both hold, and neither overwrites the other. |
| Relationship entry | **A lake fed by a glacier.** `Cryosphere-Ontology.md:197`; `fed_by` is registered (registry `:211`). | `{predicate: fed_by, target: <Glacier id>, confidence: 0.9, status: accepted, source_nodes: [<Source id>], valid_time: {from: …}}`. Evidence beyond `source_nodes` is open (D19). |
| `spatial` | **`GlacialLake` identity attributes** (`Cryosphere-Ontology.md:166-177`). | `geometry_ref`, `centroid`, `elevation_m`, `basin_ids`, `administrative_units`. |

### Approver decisions recorded, 2026-12-06

| # | Decision |
|---|---|
| AD1 | Amend registry §3: `ProvenanceRecord` is a canonical core type, not a `CRICObject` descendant. |
| AD2 | The lineage rule in Decision 3 replaces "every non-Source object points to at least one record". |
| AD3 | Record corrections (`supersedes`) are an open FP4 item (D36). They are not FP2's. |
| AD4 | Keep every OKF `spatial` key and `epistemic.uncertainty`, all optional. |
| AD5 | **ADR-0015 is signed as is.** Its Status and Approver lines are updated. The `spatial.crs` default `EPSG:4326` and the inline `geometry` follow it. |
| AD6 | `epistemic.confidence` is an optional `{value, scale, method}` object. `scale` is free text for now. |
| AD7 | The embedded pointer is only for plain "derived from these nodes" lineage. Any transformation, software or software version, agent run or review requires a standalone `ProvenanceRecord`. FP4's shape is unchanged. |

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

**A4–A7.** O frontmatter blocks, quoted verbatim. Differences: the three `knowledge_state` timestamps become `verification`; `spatial` gains a comment and the `crs` default; `epistemic` gains a comment and `confidence` becomes an object (`confidence_method` goes); `provenance` drops `source_uris`, `transformations`, `software`, `software_version`, `agent_run_id` and `human_review_ids`, and gains `record_ids` (the id in the example is illustrative: this ADR mints no namespace or type segment for `ProvenanceRecord`).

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

**A8.** CO hierarchy. In old `:95-98`, the `QualityObject` branch read:

```text
└── QualityObject
    ├── ProvenanceRecord
    ├── QualityAssessment
    └── UncertaintyAssessment
```

New `:64-100`, complete:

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
│   ├── Asset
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

**A9.** CO `CRICObject`. Old `:103-119` ended at "- `tags`.". New `:122-127` adds:

> It may also carry two optional blocks:
>
> - `spatial`;
> - `epistemic`.
>
> `provenance` is the object's embedded lineage: `record_ids`, `source_nodes`,
> `parent_nodes` and `content_sha256`. Every `CRICObject` except one whose `type` is
> `Source` must carry lineage, meaning at least one of `record_ids`, `source_nodes` and
> `parent_nodes` is non-empty. A standalone `ProvenanceRecord` is required when the
> provenance meets the field-versus-node conditions in "Fields and Nodes Serve Different
> Purposes" above (Freeze Point 4, `decisions/0011-freeze-point-4-provenance-model.md`).
> Every id in `record_ids` must name an existing `ProvenanceRecord` whose `object_id` is
> this object's `id`. The embedded fields record only plain "derived from these nodes"
> lineage: as soon as there is any transformation, software or software version, agent
> run or review to record, the object must have a standalone `ProvenanceRecord`, which
> carries those fields. These rules are a minimum, not a substitute for parentage: a
> derived object must name its actual parents, in `parent_nodes` or as the `parents` of
> its `ProvenanceRecord` (`Evidence-Provenance-and-Trust.md`, Parentage). A `Source` may
> carry no lineage, because lineage starts there. The shape of each block is ruled in
> `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`; the OKF file form is
> the Universal Frontmatter in `OKF-Knowledge-Graph-Specification.md`.

CO old `:372` `Captures lineage.` → new `:380`:

> Captures lineage. Listed here for reference only: it is a standalone lineage node,
> not a `CRICObject` and not a `QualityObject` (see Root Types).

**A10.** E: a line is inserted after the reference structure (old `:97-101`, ending
`derivative_use:` and the closing fence). New `:103`:

> `licensing` here is the licence at acquisition: the terms under which this copy was
> acquired. The object's current licence is `CRICObject.licensing`
> (`decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`).

## Alternatives

- **`ProvenanceRecord` as a `CRICObject`.** Rejected by the approver. It would need
  provenance of its own, which is circular.
- **A record required on every non-Source object.** Rejected (AD2). That would change
  FP4's promotion rule.
- **Keep the nine-field embedded provenance.** Rejected: two copies of lineage that can
  drift apart.

## Consequences

- **Blast radius.** Freeze Point 2 gates phases 2, 4, 5, 6 and 9
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:75`). It also gates Phase 3,
  together with Freeze Point 4 (ADR-0011, Consequence 1).
- Tasks 9–10 implement Decisions 1–3 exactly.
- D10 and D25 are closed. D36 is opened (AD3).
- **Stale line citations.** PRD line citations in these files use pre-0019 line numbers,
  and they are not edited here:
  - `src/cric_core/relationships/__init__.py`;
  - `src/cric_core/knowledge_state/__init__.py`;
  - `src/cric_core/provenance/__init__.py` (E `:107` is now `:109`, and E `:265-275` is now
    `:267-277`);
  - `tests/relationships/test_direction_representation.py`;
  - `tests/provenance/test_immutability.py` (E `:107` is now `:109`);
  - `docs/OPEN_QUESTIONS.md`;
  - `docs/PROJECT_FACTS.md`.
- **Left open, not ruled:**
  - acceptance and rejection times where no review decision exists (Decision 7);
  - how a validator knows an object is "derived", which it needs in order to enforce the
    parentage requirement;
  - the predicate linking an `Assessment` to an `UncertaintyAssessment`;
  - nullability of individual inner keys;
  - a closed vocabulary for `confidence.scale`;
  - relationship-entry `confidence` stays a scalar (OKF `:229`), unlike
    `epistemic.confidence`;
  - `ProvenanceRecord` files carry no `schema_version`;
  - record corrections (D36).

## Evidence

- `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "PR 2: D10 ruling";
  the approver's decisions AD1–AD6, 2026-12-06.
- R `:47`, `:80`, `:84`, `:118-128`, `:134-143`, `:158`, `:164-181`, `:211`.
- `CRIC-PRD-MASTER.md:16`.
- CO `:54-58`, `:64-127`, `:175-185`, `:260-266`, `:285`, `:380`.
- O `:50-129`, `:225-235`, `:298-300`, `:425`.
- E `:36`, `:62`, `:97-103`, `:114`, `:137-147`, `:241-263`, `:267-280`.
- `Cryosphere-Ontology.md:158`, `:166-177`, `:191-197`.
- `Temporal-and-Epistemic-Ontology.md:260-271`, `:278`.
- ADR-0007, ADR-0010, ADR-0011, ADR-0012, ADR-0015, ADR-0016, ADR-0018.
