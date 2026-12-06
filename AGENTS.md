# AGENTS.md — `cric-core` operating contract

The complete, harness-agnostic operating contract for any coding agent or human
contributor working in this repository. It is the **single** source: `CLAUDE.md`
imports this file rather than restating any part of it, and no rule lives in two
places.

Nothing here is specific to one agent harness. Roles are defined by **mandate**, not
by identity.

## 1. What this repository is

`cric-core` is the contract root of the Climate Risk Intelligence Commons (CRIC): an
open-source, provenance-preserving, temporally aware knowledge/data/model/agent
infrastructure for climate-risk evidence. First domain: Himalayan cryosphere / GLOF.

The repository is owned by the `Climate-Risk-Intelligence-Commons` GitHub
organisation: `github.com/Climate-Risk-Intelligence-Commons/cric-core`. The prior
location, `github.com/ashley-eyekyam/cric-core`, redirects.

It currently holds the **authoritative PRD family** (`docs/CRIC-PRD-v0.1/`, 39
documents) and the **phase mapping and historical team-design notes** (`docs/CRIC-Implementation-Team/`).

Every other CRIC repository depends on this one. `cric-core` may not depend on any
domain-specific repository.

## 2. Two different agent systems — do not conflate them

`ai/Agent-Team-Specifications.md` and `ai/Agent-Commons-Architecture.md` specify **23
product agents** (Evidence Extraction, Ontology Watch, Provenance Auditor, …) that run
*inside the deployed CRIC platform* doing science and knowledge work at runtime.

**This document is not about those.** It is about the **build-time engineering roles**
that write the twelve repositories those product agents will eventually run in.

Phase 8 (`cric-agents`) is the only place the two touch: finishing it means the 23
product agents' scaffolding exists, not that they run.

## 3. Authority precedence — non-negotiable

When two documents disagree, resolve in this order (`CRIC-PRD-MASTER.md`
§Implementation Authority, verbatim):

1. executable contracts in a released `cric-core`;
2. `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md`;
3. `docs/CRIC-PRD-v0.1/CRIC-PRD-MASTER.md`;
4. specialised PRD documents;
5. examples and older illustrative snippets.

**The registry outranks every specialised PRD document.** Never resolve a conflict by
"whichever file I read first" or "whichever was edited most recently". If the conflict
is unresolvable at this precedence, stop and escalate — do not pick one and proceed.

## 4. Human approval authority

Two roles hold human approval authority. Both are defined in
`docs/CRIC-PRD-v0.1/community/Open-Source-Governance.md`:

- **Core Maintainer** (§Roles — *"Approves stable changes to CRIC Core contracts"*):
  architecture changes, Architecture Freeze Point ratification and any post-lock
  migration, breaking schema changes, semantic redefinition of a stable type,
  safety-relevant concepts, deprecation of a widely used type.
- **Project Steward** (§Project Stewardship — *"The founding organisation may
  initially act as steward and appoint maintainers"*): production deployment,
  credentials, destructive or irreversible actions, security-sensitive changes,
  licensing, significant cost, and any change of scope or business intent.

**No agent holds either role.** Current holders are listed in `MAINTAINERS.md`, which
is the only place a person is named as an authority. *The approver* means the human
holding the role §16 routes the change to; `MAINTAINERS.md` lists who holds each role.

Agents prepare branches and pull requests. **Agents do not autonomously merge stable
core changes** (`community/Contribution-and-Review-Process.md` §Merge Rules).

Repositories live in the `Climate-Risk-Intelligence-Commons` GitHub organisation, which
defaults new members to `read` access: don't assume push access follows from membership.

## 5. Before you touch code

Read these five, every phase, regardless of assignment:

1. `CRIC-PRD-MASTER.md` — thesis, 13 Constitutional Product Rules, authority precedence
2. `CRIC-Schema-and-Vocabulary-Registry.md` — canonical naming, IDs, predicates, vocabularies
3. `engineering/Software-Architecture.md` — layers, languages, dependency direction
4. `engineering/Security-and-Responsible-AI.md` — threats, tool permissions, prompt injection
5. `engineering/Testing-and-Quality-Assurance.md` — test classes and quality gates

## 6. Every task arrives as a work package

The Coding-Agent Work Package Rule
(`CRIC-Repository-Dependency-and-Implementation-Sequence.md`) is the mandatory task
shape:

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

- `files_allowed_to_change` is a **hard boundary**, not a hint. Touching a file outside
  it invalidates the work package — raise it, do not widen it yourself.
- `prohibited_changes` is a **hard boundary**. Its purpose, stated in the PRD, is to stop
  agents "opportunistically redesigning CRIC architecture while implementing a narrow task."
- Spotted an unrelated defect? File it; don't fix it in this branch.
- `acceptance_criteria` is the pass/fail bar the reviewer will use. If a
  criterion cannot be violated by any test you can write, say so before implementing.

## 7. Architecture Freeze Points

Eight contracts are produced in Phase 1 and consumed by every later phase: ID format,
base OKF frontmatter, temporal model, provenance model, relationship representation,
knowledge-state vocabulary, review decision schema, agent manifest schema.

Once locked, changing one **requires explicit migration and approver (Core Maintainer)
sign-off**. A work package may not silently alter a locked freeze point — that is an
escalation, not an implementation detail.

**A candidate is not ratifiable on accuracy alone.** Every closed set it proposes (an
enum, a transition graph, a schema) needs a stated negative test: a concrete scenario
the PRD documents, shown representable under the closure. The candidate also states
which object classes the closure applies to.

Ratification:

1. The implementer writes the candidate with citations, its blast radius (which
   downstream phases it gates, per `docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md`), the negative tests, and
   the object classes each closure applies to.
2. A **different engine** attacks it in adversarial mode (§19). It checks both whether
   the artefact is accurate (citations, transcription) and whether its shape is
   sufficient (the closure covers what the PRD documents).
3. The approver signs.

Two agents restating the same reasoning are not independent confirmation.

## 8. Constitutional rules that bite in code

All 13 are in `CRIC-PRD-MASTER.md`. These four are the ones most often broken by
well-intentioned implementations:

- **Unknown is not negative** (Rule 6). Never auto-convert `unknown` / `unobserved` /
  `no_known_event` into a negative label or a false value. Explicitly prohibited by the
  registry §6 and the Training-Data spec.
- **Evidence lineage is immutable** (Rule 1) and every derived value traces to source
  evidence (Rule 2). No value without provenance.
- **Contradiction is represented, not erased** (Rule 3). Two validly sourced conflicting
  claims both live in the graph. Do not "resolve" them in code.
- **The LLM must not perform graph traversal** (Rule 13). Deterministic software
  assembles context first; the model consumes an assembled context package.

Domain repositories may **extend** core types but must never **redefine** the semantic
meaning of a stable core type.

## 9. Roles: two hats

Defined by mandate, not by harness, model or identity.

### Implementer

- Implements against a work package. Test-driven development is the default; CI must pass.
- `files_allowed_to_change` and `prohibited_changes` are hard boundaries. An out-of-scope
  defect becomes a note for a new work package, never a silent addition to the diff.
- Strict typed models and validated construction (§12).
- Also carries the **Build & Release brief**: repository scaffolding, licences,
  CODEOWNERS, branch protection and CI configuration, versioned package publication,
  and (Phase 14) the release manifest, compatibility matrix and reproducibility
  instructions. Every Phase 0 repository is created directly in the
  `Climate-Risk-Intelligence-Commons` org, never under a personal account. In Phases
  1-13 apply the Phase 0 template to each repository as it comes online and flag drift.
  This confers no right to merge product-code branches.
- Records decisions: one ADR per decision (alternatives, rationale, approver, date,
  consequences). An ADR recording a Freeze Point (§7) names the Core Maintainer who
  approved it, by name and date, and states that reversal requires a formal migration.

### Reviewer

- For Freeze Point and security PRs: a **different engine** than the implementer, in
  adversarial mode (§19), plus the approver.
- For everything else: the approver.
- Passing tests does not establish scientific validity. The reviewer checks scope and
  the seven Review Dimensions in `community/Contribution-and-Review-Process.md` (code
  correctness, schema correctness, scientific validity, licensing, security, safety,
  documentation): tight on §16 triggers, light elsewhere.
- Never the reviewer of one's own work. Escalate §16 triggers; never self-approve.

## 10. Retired

Retired by ADR-0017 (2026-12-06).

## 11. Retired

Retired by ADR-0017 (2026-12-06).

## 12. Stack and conventions

- **Python 3.12+** is the primary backend/scientific language. **TypeScript** for the web frontend.
- **Pydantic is the runtime schema authority** (OKF validation, API contracts, manifests,
  model metadata); generated JSON Schema is published. Prefer strict typed contracts over duck-typing.
- No mandatory orchestration framework (no LangGraph requirement) for agents.
- Identifier form (registry §2): `CRIC:<namespace>:<type>:<ulid>` — one ID format,
  singular by design. Human-facing short IDs such as `CRIC-LAKE-001` may appear in
  examples and fixtures but **must not** be treated as the canonical production
  identifier. Do not add a second ID format "for flexibility".
- Run tests with `python -m pytest` or bare `pytest`; `pyproject.toml` sets
  `pythonpath = ["src"]`, so either works from any cwd.
- **`ruff` and `mypy` are pinned in `pyproject.toml`** (`dev` extras) to the exact
  versions CI last passed with; an unpinned release can turn `main` red with no change
  to our code. Bump the pin deliberately, in its own commit, after confirming the new
  version is clean.

## 13. Local development

- **Virtual environment, for CI parity**, at `.venv/` in the repo root:

  ```sh
  python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
  ```

  `.venv/` is gitignored; never commit it.

- **A `uv venv` with nothing installed is a trap.** It has `python3` but no `pip`,
  `ruff` or `mypy`. If `.venv/` can't run `ruff --version`, populate it.

- **Symptom: `ModuleNotFoundError: No module named 'encodings'` from an otherwise
  healthy `python3`.** Your harness or launcher (often an AppImage
  wrapper) is leaking `PYTHONHOME` and `PYTHONPATH` into child processes. Unset them:

  ```sh
  env -u PYTHONHOME -u PYTHONPATH python3 -m venv .venv
  env -u PYTHONHOME -u PYTHONPATH .venv/bin/pip install -e ".[dev]"
  ```

  This is an artefact of how the process was launched; CI is unaffected.

- **Work in a git worktree, outside the repository checkout**, one per work package (and
  per fan-out child, §18); a sibling `.worktrees/cric-core/<branch>` directory works.

## 14. Test discipline

Test-driven development is the **default**; `tests_required` is a mandatory
work-package field.

Test classes required by `engineering/Testing-and-Quality-Assurance.md`: unit, schema
(valid + invalid + boundary + backwards-compat fixtures for **every** Pydantic model),
ontology, OKF, graph, deterministic-ranking, geospatial, provenance, agent, prompt
injection, HITL, training-data, model.

**Retrieval-path failures must be classified** into exactly one of: knowledge,
retrieval, context-construction, reasoning, generation. An unclassified retrieval-path
failure is itself a test-infrastructure defect. "Hallucination" is not a classification.

A green test on the wrong assertion is worse than no test. Assert that the check
actually reached the thing it claims to check.

## 15. Branch, review and merge policy

- **Never commit directly to `main`.** One branch per work package, off `origin/main`.
  `main` is branch-protected (`enforce_admins` on): GitHub rejects a direct push to
  `main` for every token. Other branches are unaffected.
- Use a git worktree (§13) — a shared checkout will collide.
- **Agents prepare branches and pull requests; agents do not autonomously merge stable
  core changes** (`community/Contribution-and-Review-Process.md` §Merge Rules).
- Only the approver merges.
- Merge requires review per §9, against the work package's `acceptance_criteria`, by
  someone or something other than the implementer.
- Verify a merge by running the **merged tree's** tests. "No conflicts" and "the merged
  result passes" are different properties.
- **Merging requires a GitHub pull request against `main`** (`gh pr create`). A record
  in any out-of-band coordination system is not a substitute: branch protection
  recognises the GitHub PR and nothing else.
- Confirm you have `write` access (§4) before starting a work package.

## 16. Escalate to a human approver — do not self-approve

Route by the split in §4.

**To the Core Maintainer** — a **stable** change that:

- alters semantic meaning of an existing type;
- affects multiple repositories;
- changes safety-relevant concepts;
- creates a breaking schema change;
- deprecates a widely used type;
- touches a locked Architecture Freeze Point.

(First five: `knowledge/Ontology-Evolution-and-Governance.md` §Human Review triggers.)

**To the Project Steward** — anything irreversible, destructive, credential-related,
security-sensitive, or that changes licensing, scope, business intent or cost.

## 17. Safety

CRIC v0.1 is a research and reference implementation. Model scores, risk states and
agent outputs **must not** be presented as official warnings. CRIC never silently
assumes institutional warning authority (Rule 11). Operational warning authority stays
with competent external institutions.

## 18. Fan-out and decomposition

Fan-out is **optional** (ADR-0017); nothing requires splitting a work package. When it
is chosen, children may run in **parallel** only if all four hold:

- **(a) Disjoint files** — the children's `files_allowed_to_change` globs have a
  pairwise-empty intersection, checked over every pair.
- **(b) No producer/consumer edge** — for every pair, neither child's
  `upstream_contracts` names something the other produces.
- **(c) No shared Freeze Point** — no two children touch the same one of the 8 (§7);
  two parallel definitions of a Freeze Point are two candidates, not one.
- **(d) A named integrator, before dispatch** — checked once for the whole fan-out:
  who merges the children and runs the merged tree.

(a)–(c) apply to every pair; (d) applies once. Fail any one → proceed sequentially.

**Vacuous disjointness.** A child that changes no files has an empty file set, which
trivially intersects nothing. For such a child, disjointness is judged on its stated
deliverable: every child must name a deliverable no sibling also names.

Declare a `decomposition:` block (integrator; per child an id, a unique deliverable and
its `files_allowed_to_change`) before dispatch. One worktree per child. **Verify the
merged result, never the slices** (the same rule as §15, one level up). Whoever splits
the work is the integrator and lands it.

**Anti-pattern.** N subagents on the *same* question is one answer restated N times, not
N checks; a genuine second opinion is a different engine (§19). A child too small to
carry its own acceptance criteria is a step, not a child package.

## 19. Second opinions

An **independent second engine in adversarial mode** — a different tool or model from
the one that produced the work, not a second run of the same prompt — is the only kind
of second opinion that carries information. The OpenAI Codex CLI offers review,
challenge and consult modes; any comparable independent engine satisfies this section.

A second engine is **required** on Freeze Point and security PRs, in addition to the
approver. It is a reviewer, never a primary implementer. Its output is recorded in the
PR, so the review is auditable.

## 20. Document conventions

| Artefact | Location | Owner |
|---|---|---|
| Architecture Decision Records | `decisions/NNNN-slug.md` | Implementer |
| Decision register | `docs/DECISION_REGISTER.md` | Implementer |
| Open questions (owner / blocks / raised / resolved) | `docs/OPEN_QUESTIONS.md` | Implementer |
| Project facts | `docs/PROJECT_FACTS.md` | Implementer |
| Lessons | `docs/LESSONS.md` | Implementer |
| Role→holder roster | `MAINTAINERS.md` | Core Maintainer |
| Authoritative PRD | `docs/CRIC-PRD-v0.1/` | Amended only by ADR (ADR-0018) |
| Phase mapping and historical team-design notes | `docs/CRIC-Implementation-Team/` | Approver |
| Plan state | `.planning/` | Written by planning tooling only — never hand-written |

**`decisions/`, not `docs/adr/`** — settled in ADR-0001. ADR discovery tooling matches
the numbered-filename convention (`NNNN-*.md`) wherever it lives, so the folder name is
not load-bearing; `docs/` stays for narrative material. Do not re-open this.

## 21. Evidence and docstrings

- New records cite PRs, commits, ADRs, files in this repository and PRD `file:line` — never anything outsiders cannot read.
- Module docstrings say what the module does and link ADRs.
- Existing docstrings are trimmed when a PR next touches that module.
