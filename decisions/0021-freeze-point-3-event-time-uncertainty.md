# ADR-0021: Freeze Point 3 — event_time.uncertainty as earliest/latest interval

- **Status:** Proposed — Architecture Freeze Point 3 candidate
- **Approver:** Ashley Derrick (Core Maintainer), not yet signed
- **Date:** 2026-12-07
- **Freeze Point?** Yes — amends Freeze Point 3 (ADR-0012) by adding one field to
  registry §7. Reversal, once accepted, requires a migration ADR with Core Maintainer
  sign-off.

## Context

ADR-0016 ruled that `event_time.uncertainty` is needed but left its shape open
(`decisions/0016-fp3-temporal-field-exclusions.md`, Decision 3 and Consequence 3).
The need is `GLOF-Ontology.md:92`, under `## Temporal` (`:87`):
"earliest/latest possible time;". Registry §7 has no such field. ADR-0019 says the
`CRICObject` `temporal` block is "registry §7 block, unchanged", ruled by FP3. So the
field must enter through §7 (ADR-0018).

Related PRD text (`Temporal-and-Epistemic-Ontology.md`, "TEO"):

- `:112-123`, "CRIC must support:", which includes "bounded interval;", "before;",
  "after;" and "unknown.";
- `:125`, "Do not invent a precise timestamp to satisfy a schema.";
- `:149-155`, "Uncertainty may be represented by:", which includes "lower/upper
  bounds;" and "earliest/latest possible time;".

## Decision

**1. Shape.** `event_time.uncertainty` is an object with exactly two keys,
`earliest` and `latest`. No other keys are allowed.

**2. Interval rule.**

- Each bound is optional, but a present `uncertainty` block holds at least one.
  Omitting the block means no bounds are known.
- Each bound is a timezone-aware datetime. Any UTC offset is allowed; a naive datetime
  is rejected. **Ruling:** the PRD says nothing about time zones. Without one, a naive
  and an aware bound cannot be compared.
- When both bounds are present, `earliest ≤ latest`. Equal bounds are allowed.

**3. Relation to `start` and `end`.**

- `uncertainty` may be given without `start` or `end`. This follows TEO `:125`: an
  event known only within bounds must not be given an invented `start`.
- `uncertainty` is not required to contain `start` and `end`, and no check compares
  them. **Ruling:** the PRD says nothing about containment, so this takes the minimal
  option.

**4. `event_time.precision`** stays an optional, unvalidated string until D33 is settled
(`docs/OPEN_QUESTIONS.md`). This ADR does not close the precision vocabulary.

**5. Object classes.** The rule applies to `temporal.event_time` on every `CRICObject`
subtype, across all five roots (ADR-0019, Scope). It does not apply to
`ProvenanceRecord`, which is not a `CRICObject` (ADR-0019, Decision 2), or to
`observation_time`, `valid_time` or `system_time`. ADR-0016's exclusions of
`valid_time.open_ended` and `observation_time.precision` stand.

**6. Not representable here.** The other items in TEO `:149-155` ("confidence;",
"textual notes;", "method used to infer time.") are not part of this block. A
time-specific confidence, note or method is left open. The object-level
`epistemic.confidence` and `epistemic.uncertainty` (ADR-0019) are untouched.

### Negative tests (`AGENTS.md` §7)

| Closed set | PRD-documented case | Representation |
|---|---|---|
| `{earliest, latest}` | **Bounded:** a GLOF with only earliest/latest possible times (`GLOF-Ontology.md:92`) | `uncertainty: {earliest: <t1>, latest: <t2>}`, t1 ≤ t2, no `start` or `end`: **valid** |
| Year only | **"Suppose a GLOF occurred in 1994."** (TEO `:61`, `:72`) | `{earliest: 1994-01-01T00:00:00Z, latest: 1994-12-31T23:59:59Z}`, `precision: "year"`: **valid** |
| One bound | **"before;"** (TEO `:119`) | `{latest: <t>}`: **valid** |
| One bound | **"after;"** (TEO `:120`) | `{earliest: <t>}`: **valid** |
| Block absent | **"unknown."** (TEO `:123`) | `uncertainty` omitted: **valid**. An empty `{}`: **rejected** |
| Order | Inverted bounds | `earliest > latest`: **rejected** |
| Aware | A naive bound | **rejected** |
| Closed keys | **"textual notes;"** (TEO `:154`) | `{earliest: <t>, note: "…"}`: **rejected** (Decision 6) |

Requiring both bounds would make "before;" and "after;" unrepresentable unless a bound
were invented, which `:125` forbids. That is why both bounds are optional.

## PRD amendment (ADR-0018)

`R` is `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md`. Old line numbers are
taken from `9484bd6`.

Old R `:166-170`:

```yaml
  event_time:
    start:
    end:
    precision:
  observation_time:
```

New R `:166-173`:

```yaml
  event_time:
    start:
    end:
    precision:
    uncertainty:
      earliest:
      latest:
  observation_time:
```

Old R `:183` is now `:186`, with its text unchanged. A new paragraph is inserted at R
`:188`:

> `event_time.uncertainty` is the earliest and latest possible time of the event. Each
> bound is a timezone-aware datetime; at least one is given, and `earliest` is not later
> than `latest`. It may be given without `start` or `end` and is not required to contain
> them. `precision` remains free text until its vocabulary is ruled
> (`decisions/0021-freeze-point-3-event-time-uncertainty.md`).

## Alternatives

- **A scalar `uncertainty`** (TEO `:92`). Rejected: a scalar cannot hold two bounds, and
  ADR-0016 declined to inherit that shape.
- **Both bounds required.** Rejected: it makes "before;" and "after;" unrepresentable.
- **Require `earliest ≤ start ≤ end ≤ latest`.** Not adopted, because the PRD is silent.
  It can be added later by amendment if a documented case needs it.
- **Bounds as partial dates (year or month strings).** Rejected: a partial date mixes
  the bounds with precision, which is D33's open question.

## Consequences

- **Blast radius:** Freeze Point 3 gates phases 4, 5, 6, 9 and 10
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:76`).
- **Migration:** the change is additive and optional. No `cric_core.temporal` code
  exists at `9484bd6`, and there is no production data, so nothing needs migrating.
- Task 8 implements Decisions 1–5 and the negative tests.
- ADR-0019's citation of registry §7 as `:164-181` is now `:164-184`. It is not edited
  here.
- Once this ADR is accepted, the README count stays the same. Freeze Point 3 is already
  counted through ADR-0012, and `scripts/generate_build_status.py` counts each Freeze
  Point number once.

## Evidence

`GLOF-Ontology.md:87`, `:92`; TEO `:61`, `:72`, `:92`, `:112-125`, `:149-155`; registry
§7 (`:160-188`, new); ADR-0012, ADR-0016, ADR-0018, ADR-0019; `docs/OPEN_QUESTIONS.md`
D33, D34.
