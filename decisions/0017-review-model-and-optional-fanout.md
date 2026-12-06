# ADR-0017: Two-hat review model; fan-out is optional

- **Status:** Accepted
- **Approver:** Ashley Derrick (Core Maintainer)
- **Date:** 2026-12-06
- **Freeze Point?** No
- **Supersedes:** ADR-0005

## Context

`AGENTS.md` defined five build-time roles and made fan-out the default, with a stated
reason required to go sequential (ADR-0005). The independent review of 2026-12-06,
summarised in `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`, found that the
separation those roles promised did not exist in practice. `gh pr list --state all` on
`Climate-Risk-Intelligence-Commons/cric-core` shows 58 PRs (#1-#58), every one authored
and merged by `ashley-eyekyam`: the repository has one contributor. Five roles, a
three-way ratification checkpoint and a default fan-out were ceremony without
independent parties behind them.

## Decision

1. **Two hats** (`AGENTS.md` §9): the **Implementer** (implements, carries the Build &
   Release brief, records ADRs) and the **Reviewer**. For Freeze Point and security PRs
   the Reviewer is a different engine in adversarial mode (§19) plus the approver; for
   everything else, the approver. Nobody reviews their own work.
2. **Fan-out is optional** (§18). The four admission tests stay, but nothing requires
   splitting a work package.
3. The retired role sections (§10, §11) are tombstoned, not renumbered.
4. This supersedes ADR-0005 in full.

## Alternatives

- **Keep five roles.** Rejected: no second party exists to hold them apart.
- **Keep fan-out as the default.** Rejected: it produced a stated-reason ritual on
  packages too small to split (a child too small to carry acceptance criteria is a
  step, not a package).
- **Drop independent review.** Rejected: a different engine in adversarial mode is the
  one check that carries information when one person authors and merges everything.

## Consequences

- Review of Freeze Point and security PRs needs a second engine, recorded in the PR.
- Routine PRs need only the approver; process overhead falls. For routine
  (non-Freeze-Point, non-security) PRs the review is the owner's own sign-off, not
  independent review.
- Records say what happened by citing PRs, commits, ADRs and PRD `file:line` (§21).
- Reversing this restores five roles and requires a new ADR.

## Evidence

- the independent review, summarised in `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`
  (findings).
- `gh pr list --state all`, 2026-12-06: 58 PRs, all authored and merged by
  `ashley-eyekyam`.
