# CRIC Build-Time Domain-to-Phase Mapping

*Refreshed 2026-12-08 against the PRD (`docs/CRIC-PRD-v0.1/`, 39 documents), ADR-0004
to ADR-0021, and `main` at `823dcff`.*

## Purpose and scope

This document answers three questions about each of the 14 implementation phases in
`CRIC-PRD-v0.1/CRIC-Repository-Dependency-and-Implementation-Sequence.md`:

- Which PRD sections govern the phase?
- Which Architecture Freeze Points gate it?
- What must a contributor have read before touching its code?

It is a **reading guide, not an authority.** Under `AGENTS.md` §3, executable
contracts in a released `cric-core`, the registry, the PRD master and the specialised
PRD documents all outrank it. A ratified ADR that amends the PRD (ADR-0018) also
outranks the PRD text it amends. Where this document disagrees with any of those,
they win, and this document is the one that is wrong.

It is written for whoever plans build-time work packages. That means human
contributors and coding agents working under the implementer and reviewer roles in
`AGENTS.md` §9. It is not written for the CRIC product itself. `AGENTS.md` §7 cites it
for a Freeze Point candidate's blast radius, meaning which downstream phases the
candidate gates.

**This is not a duplicate of `ai/Agent-Team-Specifications.md`.** That document
specifies CRIC's *product* agents, the 23 agents that run inside the deployed
platform. This document is about the build-time work that writes the code those
agents will run in. The two systems meet at Phase 8 (`cric-agents`), as `AGENTS.md`
§2 describes.

---

## How to use this with the Coding-Agent Work Package Rule

`CRIC-Repository-Dependency-and-Implementation-Sequence.md` §Coding-Agent Work Package
Rule defines the required shape of every task (`AGENTS.md` §6):

```yaml
work_package:
  repository:
  objective:
  authoritative_prd_sections: []
  upstream_contracts: []
  files_allowed_to_change: []
  tests_required: []
  acceptance_criteria: []
  prohibited_changes: []
  review_required:
```

The tables below exist to fill in `authoritative_prd_sections` and
`upstream_contracts` correctly for every phase, without re-deriving them from all 39
PRD documents each time. For `upstream_contracts`, cite the ratifying ADR and the
shipped `cric_core` module, not only the PRD section. Once a Freeze Point has shipped
code, that code is the top authority (`AGENTS.md` §3, rank 1).

---

## Cross-cutting reading, for every phase, before the phase-specific reading

`AGENTS.md` §5 lists the same five documents:

1. `CRIC-PRD-MASTER.md`: product thesis, the **13** Constitutional Product Rules, and Implementation Authority precedence.
2. `CRIC-Schema-and-Vocabulary-Registry.md`: canonical naming, identifier form, predicates and vocabularies. It is **authority rank 2**, above every specialised PRD document.
3. `engineering/Software-Architecture.md`: architectural layers, language choices, dependency direction and repository architecture.
4. `engineering/Security-and-Responsible-AI.md`: threat categories, tool permissions and prompt-injection handling. It applies to every repository.
5. `engineering/Testing-and-Quality-Assurance.md`: the test classes and quality gates that apply to whatever is produced.

---

## Architecture Freeze Points: what gates what

`CRIC-Repository-Dependency-and-Implementation-Sequence.md` §Architecture Freeze Points
names 8 contracts to freeze "before v0.1 coding accelerates". All 8 are produced in
**Phase 1** (`cric-core`), and every later phase consumes some subset of them. A later
phase is safe to start only once the Freeze Points it depends on are locked.

The **Ratified by** column records which ADRs exist. It is not a build-status claim:
`README.md` (CI-generated, ADR-0008) and `docs/PROJECT_FACTS.md` carry current status.
Under ADR-0009, a requirement that names a Freeze Point must resolve against shipped
code or a signed ADR. If it resolves against neither, it is an unratified proposal.

| # | Freeze point | Primary spec | Ratified by (ADRs) | Shipped in `cric_core` | Phases that cannot safely start before it locks |
|---|---|---|---|---|---|
| 1 | ID format | Registry §2 (identifier form), with the `id_segment` of each type in `knowledge/Core-Ontology-Specification.md`. Whether registry §3 must stay in lockstep with the ontology is open (`docs/OPEN_QUESTIONS.md` D32). | ADR-0004; amended by ADR-0020 (core namespaces closed, domain namespaces open, minting gated on registration). | `identifiers`, `type_registry` (a first step toward D37 only) | All of them. Every node, edge and predicate reference depends on it. |
| 2 | Base OKF frontmatter | `knowledge/OKF-Knowledge-Graph-Specification.md` (Universal Frontmatter, Node Categories); registry §1 and §3 | ADR-0019, which also amends the PRD (D10, D25) | `objects`, `okf`, `schema` | 2, 4, 5, 6, 9 |
| 3 | Temporal model | `knowledge/Temporal-and-Epistemic-Ontology.md`; registry §7 (Multi-Temporal Model), §5 (Epistemic Status) and §6 (Negative-Case Vocabulary) | ADR-0012, with interface scope in ADR-0016; amended by ADR-0021 (partial dates, per-endpoint uncertainty) | `temporal` | 4, 5, 6, 9, 10 |
| 4 | Provenance model | `knowledge/Evidence-Provenance-and-Trust.md`; registry §9 (Evidence and Provenance Levels). Registry §9 states backward traversal as MUST; the specialised document says "should". The registry's wording governs. | ADR-0011, with interface rulings in ADR-0013 and ADR-0014 | `provenance` | 3, 5, 6, 9, 10 |
| 5 | Relationship representation | `knowledge/OKF-Knowledge-Graph-Specification.md` §Relationship Grammar; registry §8, which is the sole authority for the predicate list | ADR-0010 (vocabulary closed at 35, `out_edges`/`in_edges` direction) | `relationships` | 2, 4, 6, 9 |
| 6 | Knowledge-state vocabulary | Registry §4; `knowledge/Claims-Contradictions-and-Knowledge-Lifecycle.md` | ADR-0007 (ratified with FP7 as one unit) | `knowledge_state` | 4, 6, 7, 9, 13 |
| 7 | Review decision schema | `ai/Responsible-Autonomy-and-HITL.md`; registry §10 (Canonical Review States) | ADR-0007 | `review` | 7, 8, 13 |
| 8 | Agent manifest schema | `ai/Agent-Commons-Architecture.md` §Agent Manifest; registry §13 (Agent Composition Contract) | **None yet.** This is the one Freeze Point still unratified. | none | 8 |

Related ADRs that do not ratify a Freeze Point but bind work that consumes one:

- ADR-0006: `DataAsset` is the canonical type, and `Asset` is prose only.
- ADR-0015: spatial closure. Geometry encoding is chosen by data shape, and the canonical CRS is EPSG:4326.

**Known drift between the PRD text and the ratified contracts.** None of these changes
the table; they warn against reading the PRD text alone.

- `knowledge/OKF-Knowledge-Graph-Specification.md`'s Node Categories list still says `Asset`, not `DataAsset`. ADR-0006 and registry §3 Asset Resolution govern.
- For FP1, FP2 and FP3, the amending ADRs (0019, 0020 and 0021) post-date and override parts of the PRD text cited in the Primary spec column. Read the ADR first.

---

## Phase 1 (`cric-core`): where each build-order item lives

The PRD build order (`CRIC-Repository-Dependency-and-Implementation-Sequence.md`
§Phase 1) is listed below, mapped to the contract and module each item lands in.

The table says **where** each item lives, not whether it is done. For status, see the
README build-status block and `docs/PROJECT_FACTS.md`.

| # | Build-order item | Contract | Module / artefact |
|---|---|---|---|
| 1 | Identifier types | FP1: ADR-0004, ADR-0020 | `cric_core.identifiers` |
| 2 | Knowledge-state models | FP6: ADR-0007 | `cric_core.knowledge_state` |
| 3 | Temporal models | FP3: ADR-0012, 0016, 0021 | `cric_core.temporal` |
| 4 | Spatial models | ADR-0015 | `cric_core.objects` (spatial block) |
| 5 | Provenance | FP4: ADR-0011, 0013, 0014 | `cric_core.provenance` |
| 6 | Base object hierarchy | FP2: ADR-0019 | `cric_core.objects` (Entity, Source and Observation so far; Claim, DataAsset and the remaining core types are not built yet) |
| 7 | Relationship model | FP5: ADR-0010 | `cric_core.relationships` |
| 8 | Ontology registry | ADR-0004 decision 5; open question D37 | `cric_core.type_registry` is a first step only. The authoritative registry is D37's to design. |
| 9 | Review contracts | FP7: ADR-0007 | `cric_core.review` |
| 10 | Validation framework | FP2: ADR-0019 | `cric_core.okf` (load, dump, `check_graph`) |
| 11 | JSON Schema export | ADR-0019 | `cric_core.schema`, `schemas/` |

**Phase 1 exit criterion:** "canonical example OKF nodes validate". This is a hard gate.
Nothing outside Phase 0 and Phase 1 should be dispatched until it is met. The
Repository Dependency document's Critical Path (`Core schemas → OKF parser → domain
schemas → …`) confirms that.

The README's "First OKF slice … validates end to end" line covers three of the core
types. It does not claim the exit criterion. ADR-0008 says phase state comes from
`decisions/` and `PROJECT_FACTS`, not from a test.

---

## Phase-by-phase specialisation table

| Phase | Repo(s) | Authoritative PRD section(s) | Supporting sections | Freeze-point dependencies | Can run parallel with | Where mistakes happen |
|---|---|---|---|---|---|---|
| **0**: Organisation and Contracts | all (scaffolding) | `CRIC-Repository-Dependency-and-Implementation-Sequence.md` §Phase 0 | `community/Open-Source-Governance.md`; `engineering/Security-and-Responsible-AI.md` §Git Security | none | n/a; must complete first | Skipping CODEOWNERS or branch protection because it "can be added later". That setup gates Phase 7's review-integrity requirements. |
| **1**: `cric-core` | `cric-core` | `knowledge/Core-Ontology-Specification.md`, `knowledge/OKF-Knowledge-Graph-Specification.md`, `knowledge/Temporal-and-Epistemic-Ontology.md`, `knowledge/Evidence-Provenance-and-Trust.md`, `CRIC-Schema-and-Vocabulary-Registry.md`, plus the Freeze Point ADRs above | `knowledge/Claims-Contradictions-and-Knowledge-Lifecycle.md`; `ai/Responsible-Autonomy-and-HITL.md` (review contracts); `ai/Agent-Commons-Architecture.md` (agent manifest schema) | produces all 8; blocked on none | nothing meaningful; everything else depends on it | Building a Freeze Point from one document only. The 8 Freeze Points are spread across five PRD files and the ADRs, and disagreements resolve through `AGENTS.md` §3, not through whichever file was read first. Also: amending a locked Freeze Point inside an implementation work package (`AGENTS.md` §7, §16). |
| **2**: `cric-knowledge` | `cric-knowledge` | `knowledge/OKF-Knowledge-Graph-Specification.md` | `product/Repository-and-System-Architecture.md` §`cric-knowledge` | 2, 5 | 3, 4 (once Phase 1 exits) | Storing both directions of a relationship explicitly in frontmatter. ADR-0010 ratifies direction as `out_edges`/`in_edges` traversal indices, derived from one declared predicate. Paired predicate names are for authoring convenience only, never two facts to keep in sync. Also: building a second OKF parser instead of consuming `cric_core.okf`. |
| **3**: `cric-data` | `cric-data` | `data/Data-Commons-Architecture.md` | `data/Ingestion-and-Licensing.md` (licence vocabulary only, not pipelines yet) | 4 | 2, 4 | Treating `Asset` as the schema type instead of `DataAsset` (ADR-0006; registry §3 Asset Resolution). |
| **4**: `cric-cryosphere` + `cric-glof` | `cric-cryosphere`, `cric-glof` | `domains/Cryosphere-Ontology.md`, `domains/GLOF-Ontology.md`, `domains/StateSnapshot-and-Event-Cube-Specification.md` | `knowledge/Core-Ontology-Specification.md` §Climate Risk Extension Types (Hazard, Trigger and Cascade are extended, never redefined); ADR-0020 (domain namespaces) | 2, 3, 5, 6 | 2, 3 | Redefining a core type instead of extending it (`AGENTS.md` §8). Also: minting production IDs in a domain namespace before it is registered. ADR-0020 gates minting on registration, and the registry design is open question D37. `Cryosphere-Ontology.md` still uses the deprecated predicates `associated_with` and `connected_to` (ADR-0010). |
| **5**: `cric-ingest` | `cric-ingest` | `data/Ingestion-and-Licensing.md` | `data/Data-Quality-and-Validation.md`; `ai/Agent-Team-Specifications.md` agents 1–7, Scout through Contradiction. This is the first phase where product-agent specs and build-time work meet directly. | 2, 3, 4 | none (needs Phase 3 and 4 output) | Non-idempotent ingestion. `data/Ingestion-and-Licensing.md` §Idempotency is a named requirement. Also: confusing `acquisition.retrieved_at` with `observation_time.acquisition_time` (ADR-0013). |
| **6**: Graph Materialisation and Retrieval | `cric-core`/`cric-api` (initially) | `interfaces/Search-and-Graph-Interfaces.md`, `engineering/Deterministic-Retrieval-Engine-Specification.md` | `knowledge/OKF-Knowledge-Graph-Specification.md` §Relationship Grammar | 2, 5, 6 | 7, 8 (once Phase 1 exits) | Letting the LLM traverse the graph. Rule 13 requires deterministic software to assemble the context package first. Also: retrieval-path failures left unclassified (`AGENTS.md` §14). |
| **7**: `cric-review` | `cric-review` | `ai/Responsible-Autonomy-and-HITL.md` | `community/Volunteer-HITL-Workflow.md` | 6, 7 | 6, 8 | Keeping review state ephemeral or in memory instead of as "review as repository state" (`ai/Responsible-Autonomy-and-HITL.md`). Phase 14's pause/resume end-to-end test (R-022) fails silently if this is wrong. |
| **8**: `cric-agents` | `cric-agents` | `ai/Agent-Commons-Architecture.md` | `ai/Agent-Team-Specifications.md`. Build only the v0.1 minimum set: Evidence Extraction, Entity Resolution, Ontology Watch, Provenance Auditor and Human Review Router. | 8 (**unratified**: ratify FP8 first) | 6, 7 | Starting before FP8 is ratified. Conflating this build-time work with the product agents it produces (`AGENTS.md` §2). Giving early agents merge permission, which `ai/Agent-Commons-Architecture.md` §Agent Permissions withholds. |
| **9**: Event Cube Pipeline | integration, no new repo | `domains/StateSnapshot-and-Event-Cube-Specification.md` | everything from Phases 4, 5, 6 and 8 | 2, 3, 5, 6 | none; sequential by nature | Building positive Event Cubes only. The exit criterion requires "first positive Event Cube **and** first negative cube". |
| **10**: `cric-models` | `cric-models` | `ai/Model-Commons-and-ML-Specification.md`, `data/Training-Data-and-Benchmark-Specification.md` | `knowledge/Temporal-and-Epistemic-Ontology.md` §Unknown Versus Negative | 3, 4 | none (needs Phase 9 output) | Auto-converting `unknown`, `unobserved` or `no_known_event` into negative labels. Rule 6 and registry §6 prohibit it. |
| **11**: `cric-api` | `cric-api` | `interfaces/API-and-SDK-Specification.md` | `engineering/Software-Architecture.md` §Backend API | none new (consumes Phases 1 and 6) | 12 | Letting the API become a second source of truth. `product/Repository-and-System-Architecture.md` says `cric-api` "must not become the source of truth". |
| **12**: `cric-ui` | `cric-ui` | `interfaces/Human-Applications-and-UI.md` | `engineering/Software-Architecture.md` §Frontend | none new (consumes Phase 11) | 11 | Rendering candidate or agent-generated knowledge without visual distinction from accepted knowledge (R-039). Presenting scores as official warnings (Rule 11, `AGENTS.md` §17). |
| **13**: Reference Dataset Expansion | `cric-data`, `cric-cryosphere`/`cric-glof` (content, not new code) | `data/Data-Quality-and-Validation.md` | `knowledge/Ontology-Evolution-and-Governance.md`. Gap detection runs *during* expansion, not after. | 6, 7 | n/a; depends on Phases 4–10 working | Scaling data volume before quality-gate automation exists, which builds a backlog no human review queue can clear. |
| **14**: Coordinated v0.1 Release | all | `engineering/Deployment-Versioning-and-Releases.md`, `CRIC-PRD-MASTER.md` §v0.1 Definition of Done | `engineering/Testing-and-Quality-Assurance.md` §Quality Gates | all | n/a; final gate | Treating the 10-point Definition of Done as a checklist to satisfy item by item. It is one reproducible chain that an external researcher can walk end to end. |

---

## Parallel workstreams

`CRIC-Repository-Dependency-and-Implementation-Sequence.md` §Parallel Workstreams says
that after Phase 1 these can progress substantially in parallel:

- Knowledge Commons (2)
- Data Commons (3)
- Cryosphere ontology (4)
- Agent runtime (8, once FP8 is ratified)
- review protocol (7)
- documentation

Fan-out is optional (ADR-0017). When it is chosen, each child must pass `AGENTS.md`
§18's admission tests, and a named integrator merges the children and runs the
merged tree's tests.

Phases 9, 13 and 14 are integration or gate phases by construction. Each one needs an
integrator who pulls together the output of several upstream phases, not one more
parallel child.

---

## History

- **Predicate and direction calls.** The predicate-conflict and reverse-adjacency calls that once gated Phases 2 and 6 are now settled:
  - ADR-0010 closes the predicate vocabulary at 35;
  - `connected_to` and `associated_with` are deprecated, and `caused_by` is rejected;
  - `exposes`, `supported_by`, `threatens`, `depends_on` and `has_snapshot` are in the registry §8 list;
  - direction is derived from one declared predicate.
- **Rule 13.** It is now in `CRIC-PRD-MASTER.md` §Constitutional Product Rules: the LLM must not perform graph traversal.
- **Superseded companions.** The two earlier role-design documents were superseded by ADR-0017, which defines the roles in `AGENTS.md` §9. The first was `01-Existing-Agent-Fit-Assessment.md`; the second, `02-New-Role-Gap-Analysis.md`, was removed 2026-12-08. Both remain readable in git history.
