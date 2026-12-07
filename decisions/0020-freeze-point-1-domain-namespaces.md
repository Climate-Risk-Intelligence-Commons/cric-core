# ADR-0020: Freeze Point 1 — domain namespaces are open

- **Status:** Proposed — Architecture Freeze Point 1 candidate
- **Approver:** Ashley Derrick (Core Maintainer) — approach chosen 2026-12-06; not yet signed
- **Date:** 2026-12-06
- **Freeze Point?** Yes — reopens Freeze Point 1 (ID format). Supersedes ADR-0004
  decision 2 and widens ADR-0004's `namespace` production; every other part of
  ADR-0004 stands.

## Context

ADR-0004 decision 2 (`decisions/0004-freeze-point-1-identifier-format.md:50-52`) closed
the namespace segment to the twelve repository stems of registry §12
(`CRIC-Schema-and-Vocabulary-Registry.md:302-316`), and said "Extension requires amending
§12." Two of those stems are domain repositories
(`CRIC-Repository-Dependency-and-Implementation-Sequence.md:77`, "Phase 4:
`cric-cryosphere` and `cric-glof`"; `:79`, "Implement domain schemas and controlled
vocabularies.").

That rule puts every new domain through a core change, against
`product/Product-Scope-and-Domain-Architecture.md` (future domains such as Flood and
Heatwave, `:53-60`; "Nothing in `cric-core` should unnecessarily assume:" … "GLOF;",
`:65-69`; "another future domain" "without installing cryosphere/GLOF packages.",
`:146-154`) and `AGENTS.md:24-25`.

No PRD passage states the namespace set. Registry §2 (`:18-34`) gives the four-part form
with `core`, `cryosphere` and `glof` examples (`:29-31`); §12 lists repositories, not
namespaces. Other examples use `core`, `glof`, `knowledge`
(`product/Repository-and-System-Architecture.md:283-285`;
`knowledge/OKF-Knowledge-Graph-Specification.md:60`, `:112`). OKF `CRIC:claim:...`
(`:463`) and `CRIC:...` (`:228`) are incomplete illustrations, subordinate to the
four-part form.

The Core Maintainer chose "closed core plus open domains" on 2026-12-06
(`docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "Approaches considered",
**Namespaces**). Rulings AG–AP are controller rulings from adversarial review. The code
on this branch is the candidate implementation, pending the approver's signature.

## Decision

**1. Core namespaces are a closed set of ten.** `core, knowledge, data, ingest, models,
agents, api, ui, docs, review`: the registry §12 stems minus the two domain stems.
Exported as `CORE_NAMESPACES`.

**2. Domain namespaces are open.** Any namespace not in `CORE_NAMESPACES` that matches
`[a-z][a-z0-9_]*` is a domain namespace (`CricId.is_domain_namespace`). `cryosphere`
and `glof` are now domain namespaces.

**3. The namespace grammar gains `_`.** ADR-0004 `:28` and its regex at `:34` become
`namespace = lower-alpha *( lower-alnum / "_" )`, so `namespace` and `type` share one
character class (multi-word domains such as `heat_stress`). Case, separators, the ULID
and byte-exact comparison (ADR-0004 decisions 1, 3, 4) are unchanged.

**4. Syntax is separate from type resolution (controller rulings AG, AL).**
`CricId.parse` checks syntax only. What a type segment means resolves through ADR-0004's
type registry, which carries an explicit `id_segment` per type (decisions 5–6, `:61-75`).

- **Core-type segments are reserved and global.** Such a segment means that core type in
  every namespace, because domains may extend core types but never redefine them
  (`AGENTS.md:157-158`). So `CRIC:flood:source:…` is a Source, and an object whose
  `type` is a core type carries that type's segment in any namespace.
- **Every other segment resolves by the pair (namespace, segment)** and is owned by that
  namespace's owner: the domain, for a domain namespace; the Core Maintainer, for a
  core namespace (controller ruling AP). `flood:flood_extent` and `heat:flood_extent`
  are two distinct types; two domains cannot collide.
- A domain extends a core type such as Event by subtyping it (ADR-0019's `subtype`). It
  must not reuse a core segment for a different concept; a new concept gets a new,
  domain-owned segment.

**4a. Core `id_segment`s are ratified here (controller ruling AM).** The 34 types the
registry lists as "Canonical core types include:" (registry `:47-82`; Event `:50`, Source
`:56`) get the PascalCase name split at each capital, lowercased and joined by `_`.
ADR-0019 states no type-to-segment rule, so (ADR-0004 decision 6) these are stored values:
`entity, event, observation, state_snapshot, claim, evidence, assessment, source,
dataset, dataset_version, data_asset, licence, workflow, traversal_profile, agent,
agent_run, toolset, model, model_run, training_run, evaluation_run, training_sample,
label, feature_set, prediction, context_subgraph, context_pack, review_request,
review_decision, ontology_proposal, migration_record, provenance_record,
quality_assessment, uncertainty_assessment`. **Source's segment is `source`.** The
future type registry must preserve these; reassigning one needs a Freeze Point 1
migration ADR. Registry §3 introduces the list with "include", so it may be
non-exhaustive; a core type added later gets its segment reserved only through AO.
`CRICObject` and the five roots (registry `:38-45`) get no segment: they classify the
type tree, sit outside the list, and no PRD example mints one as a `type`; if one ever
is, AO applies.

**4b. A new core segment may not collide (controller ruling AO).** A new core type may
not take a segment that any domain already uses or has registered. The migration ADR that
adds a core type first checks every namespace; until the registry exists, that check is
a search of every repository in the organisation, recorded in that ADR. On a
collision, core picks a different segment: `CRIC:flood:hazard_index:…` is in use, so a
later core `HazardIndex` must not use `hazard_index`. This keeps ADR-0004's guardrail
intact (`:77`, "once an `id_segment` has been used in a minted ID, it is immutable"): a
minted segment never changes meaning by becoming a global core segment. Enforced by
governance, not the parser.

Traced through ADR-0019: a Source is the only lineage root (`0019:53`), and FP4 exempts
only a Source's record from `parents` (`src/cric_core/provenance/__init__.py:282-300`,
testing `type == "source"`). Since `source` can only mean Source, that exemption is
correct for a domain-namespace Source and unavailable to any other concept. Until the
type registry (ADR-0004 decision 5) ships, these rules are enforced at review.

**5. Classification is immutable (controller ruling AH).** A minted ID's namespace
classification never changes. A stem in use or registered as a domain never joins core;
changing the core set needs a Freeze Point 1 migration ADR that checks the namespace
registry first. A test pins `CORE_NAMESPACES`; the guarantee is governance.

**6. Syntax is not authority (controller ruling AI, provisional).** Core stems are
reserved: only CRIC core repositories mint core-namespace IDs, and a domain repository
mints only under its own registered namespace. The Core Maintainer holds authority over the core
stems and the namespace registry, which also resolves duplicate domain claims.
Enforced at registration and review, not in the parser. **Provisional: flagged for the
approver at sign-off.**

**7. Every segment is matched whole (controller ruling AJ).** All three segments use
`fullmatch`, so a trailing newline is rejected, fixing an older parser defect.

**8. No migration.** No production IDs existed on 2026-12-06; nothing migrated.
Evidence: the organisation holds one repository, `cric-core` (`gh repo list`,
2026-12-07), which has no minting code (no ULID generator under `src/`); the vertical
slice is not built. Repositories outside the organisation could not be checked. All
grammar-valid ADR-0004 IDs remain valid; the implementation stops accepting
newline-terminated inputs, which the grammar never allowed (decision 7).

**Object classes.** Every canonical CRIC identifier: every `CRICObject` `id` (ADR-0019)
and any field holding one. In code, only `ProvenanceRecord` `id` and `object_id`
(ADR-0011) are parsed (`src/cric_core/provenance/__init__.py:277-288`). The relationships, knowledge-state and
review modules do not parse IDs and are not exercised. Short IDs (`CRIC-LAKE-001`,
registry `:34`) stay non-canonical; SDK module names
(`interfaces/API-and-SDK-Specification.md:114`) are not identifier namespaces.

**Reversal**, once Accepted, needs a Freeze Point 1 migration ADR signed by the Core
Maintainer.

## Negative tests

`tests/identifiers/test_identifier.py` and
`tests/provenance/test_significant_parents_rule.py`:

- **Core set.** `CRIC:core:claim:…` (registry `:29`) and `CRIC:knowledge:observation:…`
  (`product/Repository-and-System-Architecture.md:285`) parse as core. `CORE_NAMESPACES`
  is exactly the ten stems; `flood` is not among them (AH).
- **Domain pattern.** `CRIC:flood:event:…` (Flood, `Product-Scope-and-Domain-Architecture.md:56`),
  the registry's `cryosphere` and `glof` examples (`:30-31`) and `heat_stress` parse as
  domain IDs with no core change.
- **Pattern still closes.** `Flood`, `1flood`, `flo-od`, `flo od`, `flöod`, an empty
  segment, and a trailing newline in the namespace, type or ULID are rejected.
- **Domain-scoped segments (AL).** `CRIC:flood:flood_extent:…` and
  `CRIC:heat:flood_extent:…` both parse as domain IDs and are distinct; resolving them
  to two types is the registry's job. `CRIC:flood:event:…` keeps the core segment.
- **Core namespace, non-core segment (AP).** `CRIC:knowledge:experimental_kind:…` parses
  as a core ID; its meaning is owned by core governance.
- **Core-segment collision (AO).** `CRIC:flood:hazard_index:…` parses as a domain ID;
  a later core `HazardIndex` must pick another segment. Governance rejects the
  collision; the parser cannot see it.
- **Domain Source (AG).** `CRIC:flood:source:…` parses as a domain ID; a provenance record
  with that `object_id` and empty `parents` is accepted, and one for
  `CRIC:flood:claim:…` is rejected.
- **Domain minting under `core` (AI).** The parser accepts a domain's
  `CRIC:core:claim:…`; governance rejects it.

## Alternatives

- **Registry data file** listing every namespace, core and domain. Rejected: core stays
  a bottleneck for every new domain, against `Product-Scope-and-Domain-Architecture.md:146-154`.
- **One `domain` namespace** for all domains. Rejected: segments resolve by (namespace,
  segment) (AL), so two domains' `flood_extent` types would collide. (`event` is a
  reserved core segment, never a domain's own.)
- **Keep ADR-0004 decision 2.** Rejected (Context); ADR-0004 considered and rejected the
  open set (`:92-96`).

## Consequences

- `src/cric_core/identifiers/__init__.py` exports `CORE_NAMESPACES` and
  `CricId.is_domain_namespace`; `CricId.parse` keeps its signature.
- ADR-0004's Status says decision 2 is *to be* superseded, and its namespace production
  widened, on this ADR's ratification (controller ruling AN). The sign-off commit makes
  it unconditional.
- No PRD text is amended (ADR-0018 is not invoked): no PRD passage states the closed
  list. Registry §12 still names the twelve repositories correctly.
- Open dependency: the type and namespace registries are unbuilt; AG and AI, and AL to
  AP, are enforced at review until they exist.
- `docs/DECISION_REGISTER.md` gets the ADR-0020 row, and the ADR-0004 row is updated,
  at sign-off.
- **Blast radius:** all phases (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:74`,
  row 1). Two separate effects: the intended namespace grammar is widened; and all
  grammar-valid ADR-0004 IDs remain valid, while the implementation stops accepting
  newline-terminated inputs, which the grammar never allowed. Previously valid IDs keep
  their type meaning (AG, AM, AO).

## Evidence

- ADR-0004, ADR-0011, ADR-0018, ADR-0019, and the remedy design spec.
- Every PRD and repository `file:line` cited above: the registry, the sequence,
  product-scope, repository-architecture and OKF specs, `Domain-Phase-Mapping.md:74`,
  and `AGENTS.md`.
