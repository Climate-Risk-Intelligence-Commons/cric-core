# ADR-0020: Freeze Point 1 — domain namespaces are open

- **Status:** Proposed — Architecture Freeze Point 1 candidate
- **Approver:** Ashley Derrick (Core Maintainer) — approach chosen 2026-12-06; not yet signed
- **Date:** 2026-12-06
- **Freeze Point?** Yes — reopens Freeze Point 1 (ID format). Supersedes ADR-0004
  decision 2 and widens ADR-0004's `namespace` production; every other part of
  ADR-0004 stands.

## Context

ADR-0004 decision 2 (`decisions/0004-freeze-point-1-identifier-format.md:51-53`) closed
the namespace segment to the twelve repository stems of registry §12
(`CRIC-Schema-and-Vocabulary-Registry.md:302-316`), and said "Extension requires amending
§12." Two of those stems, `cryosphere` and `glof`, are domain repositories
(`CRIC-Repository-Dependency-and-Implementation-Sequence.md:77`, "Phase 4:
`cric-cryosphere` and `cric-glof`"; `:79`, "Implement domain schemas and controlled
vocabularies.").

That rule puts every new domain through a core change, which the PRD and this
repository's contract argue against:

- `product/Product-Scope-and-Domain-Architecture.md:53-60` lists future domains
  (`Climate Risk → Hydrometeorology → Flood`, `Climate Risk → Heat → Heatwave`, …).
- `:65` "Nothing in `cric-core` should unnecessarily assume:", followed by `:67-69`
  "glacier; glacial lake; GLOF;".
- `:146-154` a user installs "`cric-core + cric-knowledge + another future domain`"
  "without installing cryosphere/GLOF packages."
- `AGENTS.md:24-25` "`cric-core` may not depend on any domain-specific repository."

No PRD passage states the namespace set. Registry §2 (`:18-34`) gives only the form and
three examples; registry §12 lists repository names, not namespaces. The twelve-stem
closure exists only in ADR-0004 and in `src/cric_core/identifiers/__init__.py`.

The Core Maintainer chose "closed core plus open domains" on 2026-12-06
(`docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "Approaches considered",
**Namespaces**).

## Decision

**1. Core namespaces are a closed set of ten.** `core, knowledge, data, ingest, models,
agents, api, ui, docs, review` — the registry §12 stems minus the two domain stems.
Exported as `CORE_NAMESPACES`. Only a Freeze Point 1 migration ADR changes it.

**2. Domain namespaces are open.** Any namespace not in `CORE_NAMESPACES` that matches
`^[a-z][a-z0-9_]*$` is a domain namespace (`CricId.is_domain_namespace`). Core does not
list domains. `cryosphere` and `glof` are now domain namespaces.

**3. The namespace grammar gains `_`.** ADR-0004 `:29` and its regex at `:34` become:

```
namespace = lower-alpha *( lower-alnum / "_" )
```

so `namespace` and `type` share one character class. Multi-word domains such as
`heat_stress` need it. Case, separators, the ULID and byte-exact comparison (ADR-0004
decisions 1, 3, 4) are unchanged; a namespace is never case-folded.

**4. Duplicate domain namespaces are not core's problem.** Two organisations choosing
the same domain stem is caught by a future organisation-level namespace registry, not by
`cric-core`.

**5. No migration.** No production IDs existed on 2026-12-06; nothing migrated. Every
ID valid under ADR-0004 is still valid: the old set is a subset of core plus the domain
pattern.

**Object classes.** Both closures apply to the namespace segment of every canonical
CRIC identifier: every `CRICObject` `id` (ADR-0019), `ProvenanceRecord` `id` and
`object_id` (ADR-0011; parsed by `CricId.parse` at `src/cric_core/provenance/__init__.py:277-288`),
and any other field that holds a canonical ID. Short
human-facing IDs (`CRIC-LAKE-001`, registry `:34`) remain non-canonical and do not parse.
SDK module names (`interfaces/API-and-SDK-Specification.md:114`, "Suggested namespaces")
are Python packages, not identifier namespaces; neither closure applies to them.

**Reversal** of this ADR, once Accepted, requires a Freeze Point 1 migration ADR with
Core Maintainer sign-off.

## Negative tests

Each closed set is shown representable against scenarios the PRD documents
(`tests/identifiers/test_identifier.py`):

- **Core set (ten).** The PRD's core examples `CRIC:core:claim:…` (registry `:29`) and
  `CRIC:knowledge:observation:…` (`product/Repository-and-System-Architecture.md:285`)
  parse with `is_domain_namespace is False`. `CORE_NAMESPACES` equals exactly the ten
  stems.
- **Domain pattern.** `CRIC:flood:event:…` parses, with `is_domain_namespace is True`,
  with no change to core: the Flood domain of `Product-Scope-and-Domain-Architecture.md:56`
  needs no core release. So do the registry's own `CRIC:cryosphere:glacial_lake:…` and
  `CRIC:glof:event:…` (`:30-31`), and a multi-word stem such as `heat_stress` (cf. the
Heat domain, `:59`).
- **Pattern still closes.** `Flood`, `1flood`, `flo-od`, `flo od`, an empty segment and
  a trailing newline are all rejected.

## Alternatives

- **Registry data file** listing every namespace, core and domain. Rejected: core stays
  a bottleneck for every new domain, against `Product-Scope-and-Domain-Architecture.md:146-154`.
- **One `domain` namespace** for all domains (`CRIC:domain:event:…`). Rejected: two
  domains' `event` types collide in a single namespace.
- **Keep ADR-0004 decision 2.** Rejected for the reasons in Context; ADR-0004 itself
  recorded the open set as the only real alternative (`:93-97`).

## Consequences

- `src/cric_core/identifiers/__init__.py` exports `CORE_NAMESPACES` and
  `CricId.is_domain_namespace`; `CricId.parse` keeps its signature.
- ADR-0004's Status records decision 2 as superseded by this ADR.
- No PRD text is amended (ADR-0018 is not invoked): no PRD passage states the closed
  list. Registry §12 still names the twelve repositories correctly.
- ADR-0019 is unaffected; it "mints no namespace or type segment"
  (`decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md:171`).
- **Blast radius:** all phases (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:74`,
  row 1). The change only widens what parses, so no consumer that held a valid ID breaks.
  Phase 4 (`cric-cryosphere`, `cric-glof`) and every later domain can mint IDs without a
  core change.

## Evidence

- ADR-0004, ADR-0011, ADR-0018, ADR-0019.
- `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md:18-34`, `:302-316`.
- `docs/CRIC-PRD-v0.1/CRIC-Repository-Dependency-and-Implementation-Sequence.md:77`, `:79`.
- `docs/CRIC-PRD-v0.1/product/Product-Scope-and-Domain-Architecture.md:53-60`, `:63-69`, `:146-154`.
- `docs/CRIC-PRD-v0.1/product/Repository-and-System-Architecture.md:283-285`.
- `docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:74`.
- `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, "Approaches considered".
