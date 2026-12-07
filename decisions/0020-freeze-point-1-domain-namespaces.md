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

That rule puts every new domain through a core change, which the PRD and this
repository's contract argue against:

- `product/Product-Scope-and-Domain-Architecture.md:53-60` lists future domains
  (`Climate Risk → Hydrometeorology → Flood`, `Climate Risk → Heat → Heatwave`, …).
- `:65` "Nothing in `cric-core` should unnecessarily assume:", followed by `:67-69`
  "glacier; glacial lake; GLOF;".
- `:146-154` "`cric-core + cric-knowledge + another future domain`" "without installing
  cryosphere/GLOF packages."
- `AGENTS.md:24-25` "`cric-core` may not depend on any domain-specific repository."

No PRD passage states the namespace set. Registry §2 (`:18-34`) gives the four-part form
and examples in `core`, `cryosphere` and `glof` (`:29-31`); registry §12 lists repository
names, not namespaces. Other PRD examples use `core`, `glof` and `knowledge`
(`product/Repository-and-System-Architecture.md:283-285`;
`knowledge/OKF-Knowledge-Graph-Specification.md:60`, `:112`). The OKF spec's
`CRIC:claim:...` (`:463`) and `CRIC:...` (`:228`) are incomplete illustrations,
subordinate to the registry's four-part form; they define no namespace. The twelve-stem
closure exists only in ADR-0004 and the code.

The Core Maintainer chose "closed core plus open domains" on 2026-12-06
(`docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "Approaches considered",
**Namespaces**). Rulings AG–AN are controller rulings from adversarial review. The code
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
  domain. `flood:flood_extent` and `heat:flood_extent` are two distinct types; two
  domains cannot collide.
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
migration ADR. A core type added later is reserved when registered.

Traced through ADR-0019: a Source is the only lineage root (`0019:53`), and FP4 exempts
only a Source's record from `parents` (`src/cric_core/provenance/__init__.py:282-300`,
testing `type == "source"`). Since `source` can only mean Source, that exemption is
correct for a domain-namespace Source and unavailable to any other concept. Until the
type registry (ADR-0004 decision 5) ships, these rules are enforced at review.

**5. Classification is immutable (controller ruling AH).** A minted ID's namespace
classification never changes. A stem already in use or registered as a domain can never
be added to core. Any change to the core set requires a Freeze Point 1 migration ADR that
checks the namespace registry first. The test pinning `CORE_NAMESPACES` documents this;
the guarantee is governance, not the test.

**6. Syntax is not authority (controller ruling AI, provisional).** Core stems are
reserved: only CRIC core repositories mint core-namespace IDs, and a domain repository
mints only under its own registered namespace. Authority over the core stems and the
namespace registry rests with the Core Maintainer. Enforcement is at registration and
review, not in the parser. Duplicate domain claims are resolved by that registry, not by
`cric-core`. **Flagged for the approver at sign-off:** AI is a provisional controller
ruling.

**7. Every segment is matched whole (controller ruling AJ).** Namespace, type and ULID
use `fullmatch`, so a trailing newline in any segment is rejected. This fixes a defect
that predates this ADR in the same parser.

**8. No migration.** No production IDs existed on 2026-12-06; nothing migrated.
Evidence: the organisation holds one repository, `cric-core` (`gh repo list`,
2026-12-07), which has no minting code (no ULID generator under `src/`); the vertical
slice is not built. Repositories outside the organisation could not be checked. Every
ID valid under ADR-0004 is still valid, except one with a newline-terminated type or
ULID segment (decision 7).

**Object classes.** These rules apply to the namespace segment of every canonical CRIC
identifier: every `CRICObject` `id` (ADR-0019) and any field that holds one. In code,
only `ProvenanceRecord` `id` and `object_id` (ADR-0011) are parsed, by `CricId.parse` at
`src/cric_core/provenance/__init__.py:277-288`. The relationships, knowledge-state and
review modules do not parse IDs and are not exercised. Short IDs (`CRIC-LAKE-001`,
registry `:34`) stay non-canonical; SDK module names
(`interfaces/API-and-SDK-Specification.md:114`) are not identifier namespaces.

**Reversal** of this ADR, once Accepted, requires a Freeze Point 1 migration ADR with
Core Maintainer sign-off.

## Negative tests

`tests/identifiers/test_identifier.py` and
`tests/provenance/test_significant_parents_rule.py`:

- **Core set.** `CRIC:core:claim:…` (registry `:29`) and `CRIC:knowledge:observation:…`
  (`product/Repository-and-System-Architecture.md:285`) parse as core. `CORE_NAMESPACES`
  is exactly the ten stems; `flood` is not among them (AH).
- **Domain pattern.** `CRIC:flood:event:…` parses as a domain ID with no core change
  (the Flood domain, `Product-Scope-and-Domain-Architecture.md:56`); so do the registry's
  `cryosphere` and `glof` examples (`:30-31`) and `heat_stress`.
- **Pattern still closes.** `Flood`, `1flood`, `flo-od`, `flo od`, `flöod`, an empty
  segment, and a trailing newline in the namespace, type or ULID are rejected.
- **Domain-scoped segments (AL).** `CRIC:flood:flood_extent:…` and
  `CRIC:heat:flood_extent:…` both parse as domain IDs and are distinct; resolving them
  to two types is the registry's job. `CRIC:flood:event:…` keeps the core segment.
- **Domain Source (AG).** `CRIC:flood:source:…` parses as a domain ID; a provenance record
  with that `object_id` and empty `parents` is accepted, and one for
  `CRIC:flood:claim:…` is rejected.
- **Domain minting under `core` (AI).** A domain repository mints
  `CRIC:core:claim:…`: the parser accepts it; governance rejects it at registration and
  review.

## Alternatives

- **Registry data file** listing every namespace, core and domain. Rejected: core stays
  a bottleneck for every new domain, against `Product-Scope-and-Domain-Architecture.md:146-154`.
- **One `domain` namespace** for all domains. Rejected: domain-owned segments resolve
  by (namespace, segment) (AL), so one shared namespace would make two domains'
  `flood_extent` types collide. (`event` is a reserved core segment and never a
  domain's own type.)
- **Keep ADR-0004 decision 2.** Rejected (Context). ADR-0004 considered and rejected the
  open set (`:92-96`).

## Consequences

- `src/cric_core/identifiers/__init__.py` exports `CORE_NAMESPACES` and
  `CricId.is_domain_namespace`; `CricId.parse` keeps its signature and now rejects
  newline-terminated segments.
- ADR-0004's Status says decision 2 is *to be* superseded, and its namespace production
  widened, on this ADR's ratification (controller ruling AN). The sign-off commit makes
  it unconditional.
- No PRD text is amended (ADR-0018 is not invoked): no PRD passage states the closed
  list. Registry §12 still names the twelve repositories correctly.
- Open dependency: the type and namespace registries are unbuilt; AG, AI, AL and AM are
  enforced at review until they exist.
- `docs/DECISION_REGISTER.md` gets the ADR-0020 row, and the ADR-0004 row is updated,
  at sign-off.
- **Blast radius:** all phases (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:74`,
  row 1). Two separate effects: the intended namespace grammar is widened; and a parser
  over-acceptance is corrected, so newline-terminated type and ULID segments are now
  rejected, a break only for inputs never valid under ADR-0004's grammar. Previously
  valid IDs keep their type meaning (AG, AM).

## Evidence

- ADR-0004, ADR-0011, ADR-0018, ADR-0019.
- `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md:18-34`, `:302-316`.
- `docs/CRIC-PRD-v0.1/CRIC-Repository-Dependency-and-Implementation-Sequence.md:77`, `:79`.
- `docs/CRIC-PRD-v0.1/product/Product-Scope-and-Domain-Architecture.md:53-60`, `:63-69`, `:146-154`.
- `docs/CRIC-PRD-v0.1/product/Repository-and-System-Architecture.md:283-285`.
- `docs/CRIC-PRD-v0.1/knowledge/OKF-Knowledge-Graph-Specification.md:60`, `:112`, `:228`, `:463`.
- `docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:74`; `AGENTS.md:24-25`, `:157-158`.
- `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "Approaches considered".
