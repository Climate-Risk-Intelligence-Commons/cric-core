# ADR-0019: Freeze Point 2 — CRICObject base and OKF frontmatter

- **Status:** Proposed — Architecture Freeze Point 2 candidate
- **Approver:** Ashley Derrick (Core Maintainer) — pending signature
- **Date:** 2026-12-06
- **Freeze Point?** Yes — Freeze Point 2 of 8 (base OKF frontmatter). Closes D10 and D25.

## Context

Freeze Point 2's subject had three disagreeing declarations (`docs/OPEN_QUESTIONS.md`
D10):

- `CRICObject`, 13 fields: `Core-Ontology-Specification.md:104-120` (before this ADR,
  `:103-119`);
- the OKF Universal Frontmatter, 16 top-level keys:
  `OKF-Knowledge-Graph-Specification.md:50-131` (before this ADR);
- a 6-field `OKF-01` list produced by planning tooling, with one invented field
  (`source_type`) and two real fields renamed or moved (D10).

The frontmatter also embedded a nine-field `provenance` block that overlaps the
standalone `ProvenanceRecord` ratified as Freeze Point 4 (ADR-0011, which excluded this
question on purpose). D25 asked whether `licensing` on `CRICObject` and on
`ProvenanceRecord` are the same field.

The Core Maintainer decided the approach on 2026-12-06
(`docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "PR 2: D10 ruling"):

1. a layered ruling;
2. `ProvenanceRecord` stays standalone;
3. the provenance pointer is required on every `CRICObject` except `type: Source`;
4. inner block shapes are ruled by precedence (`AGENTS.md` §3), block by block.

This ADR writes those decisions up. It does not re-decide them.

## Decision

**1. `CRICObject` is the base type contract. Universal Frontmatter is its OKF file form.**

| Block | Fields | Precedence basis |
|---|---|---|
| `CRICObject` | `id, type, subtype, title, aliases, schema_version, ontology_version, knowledge_state, temporal, provenance, licensing, relationships, tags`, plus optional `spatial`, `epistemic` | Core Ontology `:106-120` (the type contract). The registry names no field list. |
| `knowledge_state` | `status, origin, verification{method, verified_by, verified_at}` | **Registry §4** (`CRIC-Schema-and-Vocabulary-Registry.md:116-124`) outranks the OKF spec. Values are Freeze Point 6 (ADR-0007), matching `src/cric_core/knowledge_state/`. |
| `temporal` | registry §7 block, unchanged | **Registry §7** (`:162-179`). Freeze Point 3 (ADR-0012, ADR-0016). Not re-ruled here. |
| `provenance` (pointer) | `record_ids, source_nodes, parent_nodes, content_sha256` | Approver's decision. Full lineage lives only in `ProvenanceRecord` (ADR-0011). The registry is silent. |
| `licensing` (object) | `licence, licence_uri, attribution, redistribution, derivative_use, notes` | OKF spec. The registry is silent. |
| relationship entry | `predicate, target, confidence, status, source_nodes, valid_time` | OKF §Relationship Grammar (`:218-228`). Predicates are Freeze Point 5 (ADR-0010, registry §8). `evidence` stays open under D19. |
| `spatial` (optional) | `centroid, bbox, crs` (default `EPSG:4326`), `geometry_ref` | OKF spec, narrowed. The registry is silent. Minimal typed block, with no calculation rules. |
| `epistemic` (optional) | `status`, `confidence`, `confidence_method`, `completeness` | **Registry §5** (`:132-141`) governs `status`. The other keys come from the OKF spec and are optional. |
| OKF file | `CRICObject` files: the fields above plus `okf_version`. `ProvenanceRecord` files: the record's own fields plus `okf_version`. | `okf_version` is a file-format field, not an object field. |

Where the registry speaks (`knowledge_state`, `epistemic.status`, `temporal`), it wins.
Elsewhere, the OKF spec governs, as amended below.

**2. `ProvenanceRecord` stays standalone. It is not a `CRICObject`.** Freeze Point 4 is
untouched. The Core Ontology hierarchy no longer places it under `QualityObject`.

Registry §3 lists `ProvenanceRecord` among "Canonical core types" (`:47`, `:80`), but
it does not place any core type under a particular root. So this amendment does not
contradict the registry.

**3. The pointer must name at least one `ProvenanceRecord`, except on `type: Source`,
which may name none.** Lineage starts at a Source, which mirrors Freeze Point 4's
Source exemption (ADR-0011; `src/cric_core/provenance/`).

`source_nodes`, `parent_nodes` and `content_sha256` are traversal and integrity
summaries. The record is the lineage of record.

**4. D25 is answered.** These are two distinct fields:

- `CRICObject.licensing` (six keys) is the object's licence;
- `ProvenanceRecord.licensing` (three keys, `Evidence-Provenance-and-Trust.md:97-100`)
  is the licence *at acquisition*.

**5. One version field name: `schema_version`.** The OKF spec's `cric_schema_version`
is renamed.

**6. The `OKF-01` list is discarded.** It is a tooling artefact, not a PRD declaration.

**7. Fields that leave the base, and where they go:**

| Removed | Where it goes now |
|---|---|
| `knowledge_state.accepted_at`, `rejected_at`, `superseded_at` | `verification.verified_at`; `temporal.system_time.superseded_at` (registry `:178`); `ReviewDecision` nodes (Freeze Point 7) |
| `provenance.source_uris`, `transformations`, `software`, `software_version`, `agent_run_id`, `human_review_ids` | `ProvenanceRecord` (`source.uris`, `transformation`, `agent`, `human_reviews`) |
| `spatial.geometry` (inline) | `spatial.geometry_ref` |
| `spatial.elevation_m`, `administrative_units`, `basin_ids` | domain subtype attributes, as `GlacialLake` already lists them (`Cryosphere-Ontology.md:166-177`), or `located_in` relationships |
| `epistemic.uncertainty` | `Observation.uncertainty` (`Core-Ontology-Specification.md:185`) or an `UncertaintyAssessment` node (`:386-388`) |

**Scope.** This applies to every `CRICObject` subtype across all five roots. It does not
apply to `ProvenanceRecord`. Domain repositories may add fields to subtypes. They may not
add, remove or redefine base fields.

**Reversal** of this Freeze Point, once accepted, requires a formal migration and Core
Maintainer sign-off. Routine amendment is not enough.

### Negative tests (`AGENTS.md` §7)

Each closed set is checked against a case the PRD documents.

| Closed set | PRD-documented case | How it is represented |
|---|---|---|
| `epistemic.status` (registry §5), `knowledge_state` shape | **An `unknown` lake classification.** `Cryosphere-Ontology.md:191` lists `unknown`; `:193` says "Classification must permit multiple claims if sources disagree." | A `Claim` with `epistemic.status: unknown` (registry `:140`) and `knowledge_state.status: accepted`. These are separate axes (registry `:126`). Nothing coerces `unknown` to a negative (registry `:156`). Dropping `accepted_at` loses nothing: `verification.verified_at` records when it was accepted. |
| Pointer requiredness | **A Source with no record.** "A Source node may exist even when the underlying protected source document cannot be redistributed." (`Core-Ontology-Specification.md:285`) | `type: Source` with `provenance.record_ids: []` is valid. `licensing.redistribution` records the restriction. |
| Base field set | **An Observation with measurement uncertainty.** "Lake area was measured as 1.42 km² from Sentinel-2 on a specific date" (`OKF-Knowledge-Graph-Specification.md:291`) must become a node "because the measurement has independent provenance, time, method and uncertainty" (`:293`). | Observation's own attributes `method` and `uncertainty` (`Core-Ontology-Specification.md:175-185`; "Every observation must state method and uncertainty where available", `Cryosphere-Ontology.md:158`). `epistemic.confidence_method` may name `measurement uncertainty` (`Temporal-and-Epistemic-Ontology.md:278`). A pointer to its ProvenanceRecord is required. |
| `spatial` | **A `GlacialLake`'s identity attributes:** geometry reference, centroid, elevation, basin, country (`Cryosphere-Ontology.md:166-177`). | `geometry_ref` and `centroid` are in the base. The rest are `GlacialLake` attributes. |

### Approver decision needed: ADR-0015 (spatial)

ADR-0015 was ruled under blanket approval and never signed by the approver. This ADR
adopts its canonical CRS (`EPSG:4326`) as the `spatial.crs` default. It also removes
inline `spatial.geometry`, which ADR-0015 Decision 1 cites (old OKF `:92-93`) as
support for its inline-versus-referenced split.

**Question to the approver:** do you sign ADR-0015 as it stands, sign it with Decision
1's inline-geometry support withdrawn, or overrule it (and if so, what is the
`spatial.crs` default)?

**Answer:**

## PRD amendments (ADR-0018)

`OKF` = `docs/CRIC-PRD-v0.1/knowledge/OKF-Knowledge-Graph-Specification.md`;
`CO` = `docs/CRIC-PRD-v0.1/knowledge/Core-Ontology-Specification.md`.

**A1.** OKF old `:52`: `Reference base structure:` → new `:52`:

> Reference base structure. Universal Frontmatter is the OKF file serialisation of a
> `CRICObject` (see `Core-Ontology-Specification.md`): the `CRICObject` fields plus the
> file-format field `okf_version`. `spatial` and `epistemic` are optional blocks. A
> `ProvenanceRecord` is not a `CRICObject`; its OKF file carries the record's own fields
> (`Evidence-Provenance-and-Trust.md`) plus `okf_version`. Ruled in
> `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`.

**A2.** OKF old `:57` `cric_schema_version: "0.1"` → new `:57` `schema_version: "0.1"`.

**A3–A6.** The frontmatter blocks, old → new:

```yaml
# old OKF :70-72                # new OKF :70-73
  accepted_at:                    verification:
  rejected_at:                      method:
  superseded_at:                    verified_by:
                                    verified_at:
# old OKF :91-99                # new OKF :92-96
spatial:                        spatial:
  geometry:                       centroid:
  geometry_ref:                   bbox:
  centroid:                       crs: "EPSG:4326"
  bbox:                           geometry_ref:
  crs:
  elevation_m:
  administrative_units: []
  basin_ids: []
# old OKF :101-106              # new OKF :98-102
epistemic:                      epistemic:
  status: observed                status: observed
  confidence:                     confidence:
  confidence_method:              confidence_method:
  uncertainty:                    completeness:
  completeness:
# old OKF :108-117              # new OKF :104-108
provenance:                     provenance:
  source_nodes: []                record_ids: []
  source_uris: []                 source_nodes: []
  parent_nodes: []                parent_nodes: []
  transformations: []             content_sha256:
  software:
  software_version:
  agent_run_id:
  human_review_ids: []
  content_sha256:
```

**A7.** The CO hierarchy. Old `:95-98`:

```text
└── QualityObject
    ├── ProvenanceRecord
    ├── QualityAssessment
    └── UncertaintyAssessment
```

New `:95-100`. The `├── ProvenanceRecord` line is removed, and a note is added after
the tree:

> `ProvenanceRecord` is not in this hierarchy. It is a standalone lineage node, not a
> `CRICObject`: it does not inherit the `CRICObject` fields, and its shape is ruled by
> Freeze Point 4 (`decisions/0011-freeze-point-4-provenance-model.md`). See
> `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`.

**A8.** The CO `CRICObject` section. Old `:103-119` ended at "`tags`." New `:122-127`
adds:

> It may also carry two optional blocks:
>
> - `spatial`;
> - `epistemic`.
>
> `provenance` is a pointer to one or more standalone `ProvenanceRecord`s, which hold
> the full lineage. It must name at least one `ProvenanceRecord` on every `CRICObject`
> except one whose `type` is `Source`, which may name none because lineage starts there.
> The shape of each block is ruled in
> `decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`; the OKF file form is
> the Universal Frontmatter in `OKF-Knowledge-Graph-Specification.md`.

**A9.** CO old `:372` `Captures lineage.` → new `:380`:

> Captures lineage. Listed here for reference only: it is a standalone lineage node,
> not a `CRICObject` and not a `QualityObject` (see Root Types).

## Alternatives

- **Universal Frontmatter as the contract (16 keys).** Rejected. The Core Ontology
  defines the type, and the frontmatter is its serialisation. Its embedded provenance
  duplicates Freeze Point 4.
- **`ProvenanceRecord` as a `CRICObject`.** Rejected by the approver. A record would
  then need a provenance pointer of its own, which is circular, and Freeze Point 4
  would have to be reopened.
- **Keep the nine-field embedded provenance.** Rejected. It would hold two copies of
  the lineage that can drift apart.
- **Pointer optional everywhere.** Rejected by the approver. It would allow objects
  with no lineage, against Constitutional Rule 2 ("Every significant derived value must
  be traceable to source evidence", `CRIC-PRD-MASTER.md:16`).
- **OKF `knowledge_state` timestamps.** Rejected. Registry §4 outranks the OKF spec.

## Consequences

- **Blast radius.** Freeze Point 2 gates phases 2, 4, 5, 6 and 9
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:75`). It also gates Phase 3,
  which needs Freeze Points 4 and 2 together (ADR-0011, Consequence 1).
- Tasks 9–10 implement the table in Decision 1 exactly.
- D10 and D25 are closed in `docs/OPEN_QUESTIONS.md`.
- **Left open (flagged, not ruled):**
  - nullability of individual inner keys;
  - whether `epistemic.confidence` should carry a `scale`
    (`Temporal-and-Epistemic-Ontology.md:266-271` shows a `{value, scale, method}`
    example);
  - whether a pointer's records must name this object as their `object_id`.

## Evidence

- `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "PR 2: D10 ruling"
  (the approver's decisions).
- `CRIC-PRD-MASTER.md:16`.
- Registry `:47`, `:80`, `:116-126`, `:132-141`, `:156`, `:162-179`.
- `Core-Ontology-Specification.md:95-127`, `:175-185`, `:285`, `:380`, `:386-388`.
- `OKF-Knowledge-Graph-Specification.md:50-122`, `:218-228`, `:291-293`.
- `Evidence-Provenance-and-Trust.md:97-100`.
- `Cryosphere-Ontology.md:158`, `:166-177`, `:191-193`.
- `Temporal-and-Epistemic-Ontology.md:262`, `:266-271`, `:278`.
- ADR-0007, ADR-0010, ADR-0011, ADR-0012, ADR-0015, ADR-0016, ADR-0018.
- `src/cric_core/knowledge_state/__init__.py`, `src/cric_core/provenance/__init__.py`.
