# ADR-0018: The PRD may be amended, by ADR

- **Status:** Accepted
- **Approver:** Ashley Derrick (Core Maintainer)
- **Date:** 2026-12-06
- **Freeze Point?** No

## Context

`AGENTS.md` §20 previously said nobody amends the authoritative PRD
(`docs/CRIC-PRD-v0.1/`) while implementing it. Implementation has since hit places where
the PRD contradicts itself or blocks a ruling, and the only recourse was a workaround
recorded elsewhere, leaving the contradiction standing in the source of authority
(§3 precedence cannot resolve two clauses of the same document).

## Decision

The PRD may be amended when it contradicts itself or blocks a ruling. An amendment is
**one PR containing both** an ADR and the PRD edit. The ADR **quotes the old text and
the new text**, with `file:line` for each, and names the approver. Amendments to
anything touching a Freeze Point (§7) additionally follow the Freeze Point review in
§9 and §19.

## Alternatives

- **PRD frozen, workarounds in ADRs.** Rejected: the PRD keeps saying the wrong thing
  and later readers follow it.
- **Edit the PRD with no record.** Rejected: loses why it changed and who approved it.
- **Separate PRs for ADR and edit.** Rejected: either can land alone, leaving the
  record and the text out of step.

## Consequences

- The PRD becomes a living document with an auditable change trail.
- Reviewers can diff old and new text from the ADR without digging in git history.
- `AGENTS.md` §20 points here.
- A PRD edit with no ADR in the same PR is out of process and should be rejected.

## Evidence

- the independent review of 2026-12-06, summarised in `docs/superpowers/specs/2026-12-06-cric-core-remedy-design.md`
  (and the ruling).
- `AGENTS.md` §3 (authority precedence) and §20.
