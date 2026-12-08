# Decision Register

Index of all Architecture Decision Records for this repository. ADRs live in
`decisions/NNNN-slug.md` (see `decisions/0001-adr-location.md` for why, not
`docs/adr/`). One row per decision; status uses the project's standard ladder where
applicable, otherwise `Proposed` / `Accepted` / `Superseded`.

| ID | Title | Status | Approver | Date | Freeze Point? |
|---|---|---|---|---|---|
| [0001](../decisions/0001-adr-location.md) | ADRs live in `decisions/`, not `docs/adr/` | Accepted | Engineering Coordinator | 2026-08-29 | No |
| [0002](../decisions/0002-defer-github-organisation.md) | Defer creating the `climate-risk-intelligence-commons` GitHub organisation | **Superseded** by 0003 | Ashley | 2026-08-29 | No |
| [0003](../decisions/0003-create-github-organisation.md) | Create the `Climate-Risk-Intelligence-Commons` GitHub organisation and transfer `cric-core` into it | Accepted, transfer confirmed complete | Ashley | 2026-08-29 | No |
| [0004](../decisions/0004-freeze-point-1-identifier-format.md) | Freeze Point 1 — object identifier format, `CRIC:<namespace>:<type>:<ulid>` | **Accepted — locked** (decision 2 superseded and namespace production widened by 0020) | Ashley | 2026-08-29 | **Yes — Freeze Point 1 of 8** |
| [0005](../decisions/0005-fanout-default-with-stated-reason.md) | Parallelisation is the default; declining it needs a stated reason | **Superseded** by 0017 | Ashley | 2026-08-29 | No |
| [0006](../decisions/0006-dataasset-canonical-type.md) | `DataAsset` is the canonical ontology type; `Asset` is prose only | Accepted — propagation, not amendment | Engineering Coordinator | 2026-08-29 | No (mandatory input to Freeze Point 2) |
| [0007](../decisions/0007-freeze-points-6-7-knowledge-state-review-decision.md) | Freeze Points 6 + 7 — knowledge-state vocabulary and review decision schema, ratified as one unit | **Accepted — locked** | Ashley | 2026-09-03 | **Yes — Freeze Points 6 and 7 of 8** |
| [0008](../decisions/0008-ci-generated-build-status.md) | Build status is CI-generated, never hand-typed; no CI job without a subject | Accepted | Engineering Coordinator | 2026-09-03 | No |
| [0009](../decisions/0009-fp-requirement-verification.md) | Any requirement naming a Freeze Point resolves to exactly one of three verification states (shipped code / signed ADR / unratified proposal) | Accepted | Engineering Coordinator | 2026-09-04 | No |
| [0010](../decisions/0010-freeze-point-5-relationship-representation.md) | Freeze Point 5 — relationship representation: predicate vocabulary closed at 35, direction representation ratified | **Accepted — locked** | Ashley | 2026-09-05 | **Yes — Freeze Point 5 of 8** |
| [0011](../decisions/0011-freeze-point-4-provenance-model.md) | Freeze Point 4 — provenance model: promotion rule, `ProvenanceRecord` shape, conditional source-hash rule | **Accepted — locked** | Ashley | 2026-09-05 | **Yes — Freeze Point 4 of 8** |
| [0012](../decisions/0012-freeze-point-3-temporal-model.md) | Freeze Point 3 — temporal model: negative-value exclusion, scope precedence over Training-Data's narrower restatement | **Accepted — locked** | Ashley | 2026-09-05 | **Yes — Freeze Point 3 of 8** |
| [0013](../decisions/0013-fp4-interface-retrieved-at-vs-acquisition-time.md) | FP4 interface — `acquisition.retrieved_at` vs. `observation_time.acquisition_time`: distinct concepts, no required equality (D24) | Accepted | Engineering Coordinator | 2026-09-05 | No (closes a carve-out beneath Freeze Point 4) |
| [0014](../decisions/0014-fp4-provenancerecord-field-requiredness.md) | FP4 interface — `ProvenanceRecord` field requiredness, three tiers (D29) | Accepted | Engineering Coordinator | 2026-09-05 | No (closes a carve-out beneath Freeze Point 4) |
| [0015](../decisions/0015-spatial-closure-geometry-encoding-and-crs.md) | Spatial closure — geometry encoding by data shape, canonical CRS EPSG:4326 with per-asset override (D14, WP-37) | Accepted — signed by Ashley Derrick (Core Maintainer), 2026-12-06 | Ashley Derrick (Core Maintainer) | 2026-09-05 (signed 2026-12-06) | No |
| [0016](../decisions/0016-fp3-temporal-field-exclusions.md) | FP3 interface — `valid_time.open_ended` and `observation_time.precision` excluded, `event_time.uncertainty` concept cleared / shape open (D34) | Accepted | Engineering Coordinator | 2026-09-05 | No (closes an interface gap beneath Freeze Point 3) |
| [0017](../decisions/0017-review-model-and-optional-fanout.md) | Two-hat review model; fan-out is optional | Accepted | Ashley Derrick (Core Maintainer) | 2026-12-06 | No |
| [0018](../decisions/0018-prd-amendment-by-adr.md) | The PRD may be amended, by ADR | Accepted | Ashley Derrick (Core Maintainer) | 2026-12-06 | No |
| [0019](../decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md) | Freeze Point 2 — `CRICObject` base and OKF frontmatter; PRD amended (D10, D25) | **Accepted — locked** | Ashley Derrick (Core Maintainer), signed 2026-12-07 | 2026-12-07 | **Yes — Freeze Point 2 of 8** |
| [0020](../decisions/0020-freeze-point-1-domain-namespaces.md) | Freeze Point 1 amendment — core namespaces closed, domain namespaces open; minting gated on registration (D37) | **Accepted — locked** | Ashley Derrick (Core Maintainer), signed 2026-12-07 | 2026-12-07 | **Yes — Freeze Point 1 of 8 (amendment)** |
| [0021](../decisions/0021-freeze-point-3-event-time-uncertainty.md) | Freeze Point 3 amendment — partial-date instants; per-endpoint uncertainty for event and observation time (AD9–AD14) | **Accepted — locked** | Ashley Derrick (Core Maintainer), signed 2026-12-07 | 2026-12-07 | **Yes — Freeze Point 3 of 8 (amendment)** |

> Decision evidence before 2026-12 cites events on a private, key-gated relay
> and is not publicly readable. From ADR-0017 on, evidence is PRs, commits,
> ADRs and PRD lines.

**Consolidation note, 2026-09-03:** Ashley asked for "proper decisions" on licence,
README, contributing, code of conduct, security, governance, CI, branch protection and
decision records in one message (event `5e4d410b5988dbf69139e7b162262ef6bd4e38a4ce3a01a9c8d43949fd104b6b`).
Most of that set restates decisions already on this register — licence (D2, below),
branch protection (D3, below), the `decisions/` location convention (0001), and
today's community-health-file work (WP-19/WP-19a: `CODE_OF_CONDUCT.md`, `SECURITY.md`,
root `CONTRIBUTING.md`/`GOVERNANCE.md` pointers) — those are not re-recorded as new
ADRs. **ADR-0008 is the one genuinely new ruling from that pass**; see its own Context
for why the rest don't get their own entries here.

**Freeze Points 1–7 are ratified — seven of 8 locked, `{1,2,3,4,5,6,7}`** (FP2 by ADR-0019, 2026-12-07; FP1 amended by ADR-0020, 2026-12-07; FP3 amended by ADR-0021, 2026-12-07).
Two of the six (1 and 6+7) are now implemented as tested code, not just locked
grammar; ADR-0010/0011/0012 (Freeze Points 5, 4, 3) are ratified but have no shipped
code yet. WP-6 (build-order item 1, identifier types), against ADR-0004, merged (PR
#17, `main` at `fda79b1`): `src/cric_core/identifiers/`. The Implementation Engineer's WP-18 (build-order
item 2, knowledge-state models), against ADR-0007, merged (PR #29, `main` at
`f5d8a06`, 139 tests): `src/cric_core/knowledge_state/`. Freeze Point 4 (provenance
model) briefly looked coupled into ADR-0007's unit and was found not to be — it
ratified separately as ADR-0011. **Only Freeze Point 8 remains unratified.**
Each remaining ADR, when written, links its **Freeze Point?** column entry to the
specific freeze point (of the 8 listed in `docs/PROJECT_FACTS.md`), names Ashley as
approver (not the Engineering Coordinator or the Requirements Analyst), and its consequences section
states explicitly that reversal requires a formal migration, not routine amendment —
per the ratification checkpoint, now `AGENTS.md` §7 (ADR-0017); originally
`docs/CRIC-Implementation-Team/02-New-Role-Gap-Analysis.md` §2 (retired, see below), exercised first in
ADR-0004 and, for the first time under real adversarial pressure across five rounds,
in ADR-0007. **ADR-0009 (2026-09-04) is a process/quality-gate ruling, not a Freeze
Point** — same class as ADR-0008: it constrains what any artefact may
claim about a Freeze Point, ratified or not, rather than ratifying product schema
itself.

**Ratification for 0010/0011/0012, recorded as what it was:** Ashley's 2026-09-05
blanket approval — *"Please consider all my signatures and all of the decisions as
done. Go ahead"* (event `524472fa44b27d8f732d4033e444891120a5b7f155bef69e4ab21a19738482a3`,
13:38:43Z) — covers D18, D21 and D22 together as one signing act, not three separate
per-ADR assents. Full ratification chains, including this one, are in each ADR's own
Ratification chain section and in `docs/OPEN_QUESTIONS.md`'s D18/D21/D22 rows, not
restated here.

**Retired 2026-09-26 — `docs/CRIC-Implementation-Team/01-Existing-Agent-Fit-Assessment.md`.**
The document assessed which of four existing persistent agent identities fitted which
CRIC build-time role, and concluded that the four generalists plus one narrow brief
covered the 14-phase sequence. That conclusion survives and is now stated normatively
in `AGENTS.md` §9 (the five role mandates), §10 (the Build & Release brief) and §11
(the roles deliberately not created). Its *premise* does not: build-time roles are now
defined by **mandate** rather than by identity, so that any agent harness can hold one,
and an assessment of which named identities fit them no longer describes how this
project works. Retired rather than rewritten because nothing in it is unique once the
mandates are stated directly — see WP-43e. Last present at `ab3cbb7`; the reasoning
remains readable in git history. The three `docs/OPEN_QUESTIONS.md` rows that cited it
as where a question was raised (U1, U2 and the Memory & Knowledge Manager row) now cite
this entry instead.

**Retired 2026-12-08 — `docs/CRIC-Implementation-Team/02-New-Role-Gap-Analysis.md`.**
The companion role-gap analysis. ADR-0017 (2026-12-06) superseded it, and the document
already said so in its own header. Its one durable output, a named ratification
checkpoint for Freeze Points, is now `AGENTS.md` §7. Nothing in it was still used to
plan work. Last present at `823dcff`; the reasoning remains readable in git history.
ADR-0004, ADR-0007, ADR-0010 and `docs/PHASE-1-COMPLETION-PLAN.md` still cite it as it
stood when they were written. They are records and are left as written; this entry is
where those citations now resolve.
