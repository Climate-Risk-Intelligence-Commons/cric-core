# ADR-0021: Freeze Point 3 — partial-date instants and per-endpoint event-time uncertainty

- **Status:** Proposed — Architecture Freeze Point 3 candidate
- **Approver:** Ashley Derrick (Core Maintainer). AD9–AD11 were decided on 2026-12-07;
  this ADR is not yet signed.
- **Date:** 2026-12-07
- **Freeze Point?** Yes. This amends Freeze Point 3's shape (ADR-0012) and registry §7.
  Once accepted, reversal requires a migration ADR with Core Maintainer sign-off.

## Context

ADR-0016 found that `event_time.uncertainty` is needed (`GLOF-Ontology.md:92`,
"earliest/latest possible time;") but left its shape open. It read the field as a scalar
from TEO `:92`, where it is an untyped leaf (TEO is
`knowledge/Temporal-and-Epistemic-Ontology.md`). ADR-0019 gives the `CRICObject`
`temporal` block as "registry §7 block, unchanged", so any change to it goes through §7
(ADR-0018).

TEO `:112-123` requires "exact timestamp;", "date only;", "month only;", "year only;",
"bounded interval;", "before;", "after;", "approximately;", "inferred interval;" and
"unknown.". `:125` says: "Do not invent a precise timestamp to satisfy a schema." Event
time includes "duration of rainfall event;" (`:22`).

## Decision

**The contract is the new registry §7 text, quoted under "PRD amendment".** The ADR and
the registry therefore state it identically. This section records who decided each
part.

**Approver decisions, 2026-12-07:**

- **AD9: partial dates everywhere.** A year, a year-month or a date is a valid instant
  in `event_time`, `observation_time`, `valid_time` and the `uncertainty` bounds. No
  zone or time of day is invented.
- **AD10: per-endpoint uncertainty.** The block is `uncertainty: {start: {…}, end:
  {…}}`. Each part is optional, and a part that is present has at least one bound. An
  instantaneous event uses `start` only.
- **AD11: local timestamps.** A local timestamp (date and time, no offset, zone unknown)
  is a fifth form wherever AD9 applies. It is stored as reported, and it counts as
  zoneless for ordering.

**Controller rulings:**

- **BB: bounds are inclusive at their stated precision by default.** A partial bound
  covers its whole period. Amended by BJ.
- **BC: contradictory dating is two `Claim`s, never one range** (Constitutional Rule 3,
  `CRIC-PRD-MASTER.md:17`; TEO `:161`, `:170`). The Claims are linked by the registered
  predicate `contradicts` (registry `:236`; FP5, ADR-0010), carried in ADR-0019's
  relationship entry.
- **BD: the key closure, null handling and empty-part handling** are stated in §7.
- **BE: `system_time` stays zoned timestamps**, because software writes it.
- **BF: ordering rejects only pairs that are definitely reversed.** Corrected by BH.
- **BH: zoneless values compare directly.**
  - Two zoneless values share the object's local frame and are compared directly.
  - Widening to UTC+14 to UTC−12 applies only when a zoneless value is compared with a
    zoned timestamp.
  - This replaces round 1's rule, which let `start: "1994-08-04", end: "1994-08-03"`
    pass.
- **BI: the exact grammar** is the one in the §7 "Grammar" bullet.
- **BO: seconds are optional in both timestamp forms**, because requiring `:00`
  invents precision (TEO `:125`). A fraction requires seconds, and a timestamp without
  seconds covers its minute. Amends BI.
- **BJ: strict thresholds are kept.** Each part may carry `earliest_exclusive` and
  `latest_exclusive`, both defaulting to false. "Before 3 August 1994" keeps its
  threshold verbatim as `latest: "1994-08-03"` plus `latest_exclusive: true`. This
  replaces round 1's `"1994-08-02"` encoding. With BJ no value is normalised.
- **BP: ordering respects the exclusive flags.** A part whose bounds leave no instant
  (equal bounds with either flag set, or two exclusive bounds with nothing between them)
  is rejected. BH and BF are otherwise unchanged.
- **BK: `observation_time` has no `uncertainty` in this amendment.**
  - Its partial forms carry granularity only, not uncertainty.
  - Uncertainty in an acquisition instant (`Cryosphere-Ontology.md:425`, "temporal
    uncertainty;") is open as D38. Adding it later is an additive change.
- **BM: an omitted `valid_time` endpoint is unknown, not unbounded** (Constitutional
  Rule 6, `CRIC-PRD-MASTER.md:20`). Known open-ended validity is open as D39. ADR-0016's
  `open_ended` exclusion stands.

**Carried over from earlier rounds:**

- `uncertainty` need not contain `start` or `end`. This is a ruling, because the PRD is
  silent.
- `precision` stays an unvalidated string until D33 is settled.

**Object classes.** These rules apply to `temporal` on every `CRICObject` subtype
(ADR-0019, Scope). They do not apply to `ProvenanceRecord` (ADR-0019, Decision 2).

**TEO coverage.**

| TEO item | How it is carried |
|---|---|
| exact timestamp (`:114`) | zoned or local timestamp |
| date, month and year only (`:115-117`) | partial instants |
| bounded interval, before, after (`:118-120`) | bounds, with the exclusive flags for strict thresholds |
| approximately, inferred interval (`:121-122`) | **unresolved**, pending D33 (and D35); no negative test is claimed |
| unknown (`:123`) | omission |

### Negative tests (`AGENTS.md` §7)

| Case (PRD) | Representation | Outcome |
|---|---|---|
| Year-only event (TEO `:61`) | `event_time.start: "1994"` | valid, verbatim |
| Month-only observation (TEO `:116`) | `observation_time.start: "2002-08"` | valid, verbatim |
| Date-only valid time (TEO `:41`) | `valid_time: {from: "2002-08-14", to: "2002-08-14"}` | valid, verbatim |
| Local time, zone unknown (AD11) | `event_time.start: "1994-08-03T10:30:00"` | valid, verbatim |
| Rainfall with uncertain onset and end (TEO `:22`) | the §7 "both endpoints uncertain" example | valid, lossless |
| Onset only (TEO `:21`); end only | `{start: {earliest: "1994-07", latest: "1994-08"}}`; `{end: {earliest: "2024-07-01T14:00:00+05:45"}}` | valid |
| Before (`:119`), after (`:120`) | `{start: {latest: "1994-08-03", latest_exclusive: true}}`; `{start: {earliest: "1994-08-03", earliest_exclusive: true}}` | valid |
| Equality (BJ) | `{earliest: "1994-08-03", latest: "1994-08-03"}`; the same at timestamp precision | valid |
| Empty interval (BP) | equal bounds with either flag set, at date or at timestamp precision; `{earliest: "1994-08-03", earliest_exclusive: true, latest: "1994-08-04", latest_exclusive: true}` | **rejected** |
| Exclusive, non-empty (BP) | `{earliest: "1994-08-03", earliest_exclusive: true, latest: "1994-08-05", latest_exclusive: true}` (4 August remains) | valid |
| Strict vs inclusive (BJ) | `{latest: X}` and `{latest: X, latest_exclusive: true}` | distinct values |
| Null flag (BJ) | `latest_exclusive: null` | equals `false` |
| Adjacent dates (BH) | `start: "1994-08-03", end: "1994-08-04"` / reversed | valid / **rejected** |
| Mixed zoneless (BH) | `start: "1994-08-03T23:59:59", end: "1994-08-03"` / `start: "1994-08-04T00:00:00", end: "1994-08-03"` | valid / **rejected** |
| Offset extremes (BH): the instants of `"1994-08-03"` run from `1994-08-02T10:00:00Z` until `1994-08-04T12:00:00Z` | `start: "1994-08-03"` with `end: "1994-08-02T10:00:00Z"` / `"…T09:59:59Z"`; `start: "1994-08-04T11:59:59Z"` / `"…T12:00:00Z"` with `end: "1994-08-03"` | valid / **rejected**; valid / **rejected** |
| Grammar (BI, BO) | `"1994-08-03T10:30"`, `"1994-08-03T10:30Z"` / the seven rejected values in §7 | valid / **rejected** |
| Zones (BE) | `system_time.created_at: "1994-08-03T10:30:00"` | **rejected** |
| Closure (BD) | `{}`; `{start: {}}`; `{start: {earliest: null}}`; an extra key `note` | **rejected** |
| Unknown (`:123`); unknown validity end (BM) | `uncertainty` omitted or null; `valid_time.to` omitted | valid; asserts nothing |
| Conflicting dates (TEO `:166-167`) | the two Claims below | valid; a merged range is **not** an equivalent |

The Claims below are illustrative. `subject` comes from the Claim reference model
(`Claims-Contradictions-and-Knowledge-Lifecycle.md:21`). It is a dependency pending the
Claim subtype contract and is not executable today. Ids are placeholders.

```yaml
- type: Claim
  subject: <GLOF event id>
  claim_text: "The GLOF occurred on 3 August 1994."
  temporal: {event_time: {start: "1994-08-03"}}
  provenance: {source_nodes: [<Source A id>], parent_nodes: [<Source A id>]}
  relationships: [{predicate: contradicts, target: <Claim B id>, source_nodes: [<Source A id>]}]
- type: Claim
  subject: <GLOF event id>
  claim_text: "The GLOF occurred on 4 August 1994."
  temporal: {event_time: {start: "1994-08-04"}}
  provenance: {source_nodes: [<Source B id>], parent_nodes: [<Source B id>]}
```

Each Claim names its own Source as parent, which satisfies ADR-0019's lineage rule
(Decision 3, rules Z and V).

## PRD amendment (ADR-0018)

`R` is `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md`. Old line numbers are
from `9484bd6`.

Old R `:166-170`:

```yaml
  event_time:
    start:
    end:
    precision:
  observation_time:
```

New R `:166-181`:

```yaml
  event_time:
    start:
    end:
    precision:
    uncertainty:
      start:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
      end:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
  observation_time:
```

Old R `:183` is now `:194`, with its text unchanged. New R `:196-227` is inserted after
it:

````markdown
Rules for this block (`decisions/0021-freeze-point-3-event-time-uncertainty.md`):

- **Instants.** `start`, `end`, `acquisition_time`, `from`, `to` and every `uncertainty` bound hold a string in one of five forms:
  - year: `YYYY`, 0001–9999, e.g. `"1994"`;
  - year-month: `YYYY-MM`, `MM` 01–12, e.g. `"1994-08"`;
  - date: `YYYY-MM-DD`, a valid proleptic Gregorian date (leap years included), e.g. `"1994-08-03"`;
  - local timestamp: `YYYY-MM-DDThh:mm[:ss[.f]]`, local time with the zone unknown, e.g. `"1994-08-03T10:30"` or `"1994-08-03T10:30:00"`;
  - zoned timestamp: `YYYY-MM-DDThh:mm[:ss[.f]]` followed by `Z` or `±hh:mm` (an RFC 3339 profile with optional seconds), e.g. `"1994-08-03T10:30Z"` or `"1994-08-03T10:30:00+05:45"`.
- **Grammar.** `hh` is 00–23, `mm` 00–59 and `ss` 00–59: no leap second and no `24:00`. Seconds are optional; a fraction `.f` is 1–9 digits and requires seconds. `T` and `Z` are uppercase. An offset lies within −12:00 to +14:00, and `-00:00` is rejected. There is no surrounding whitespace and no space separator. Examples of rejected values: `"1994-8"`, `"1994-08-3"`, `"1995-02-29"`, `"1994-08-03T24:00:00Z"`, `"1994-08-03T10:30:00+15:00"`, `"1994-08-03 10:30:00"`, `"1994-08-03T10:30.5"`.
- **No normalisation.** A value is stored as written: no zone, time of day or precision is added or removed. The first four forms carry no zone. `system_time` values are always zoned timestamps, because software writes them.
- **Periods.** A year, year-month or date stands for every instant in its period, and so does a timestamp without seconds, for its minute. A timestamp with seconds stands for one instant.
- **Order.** `start` ≤ `end`, `from` ≤ `to` and, within each `uncertainty` part, `earliest` ≤ `latest`. A pair is rejected only when every instant the first value can stand for is later than every instant the second can stand for. Two zoneless values share the object's local frame and are compared directly. When a zoneless value is compared with a zoned timestamp, the zoneless value's instants run from its local start read at UTC+14 to its local end read at UTC−12. Within an `uncertainty` part, an exclusive bound first removes its whole period (or its one instant), and the part is rejected when no instant then remains between its bounds. For example, `{earliest: "1994-08-03", latest: "1994-08-03", latest_exclusive: true}` and `{earliest: "1994-08-03", earliest_exclusive: true, latest: "1994-08-04", latest_exclusive: true}` are rejected.
- **Omission.** An omitted instant asserts nothing. An omitted `valid_time.from` or `to` means that endpoint is unknown, not that validity is unbounded.
- **`uncertainty`** exists on `event_time` only. Its keys are exactly `start` and `end`. Each part bounds that endpoint of the event, and its keys are exactly `earliest`, `latest`, `earliest_exclusive` and `latest_exclusive`. The two flags are booleans that default to false. A null value is the same as an omitted one. A part that is present has at least one bound; an empty part or an empty `uncertainty` is rejected. An instantaneous event uses `start` only. `uncertainty` may be given without `event_time.start` or `end`, and is not required to contain them.
- **Bounds** are inclusive at their stated precision by default: a partial bound includes its whole period. An exclusive bound excludes its whole period, or its one instant if it is a timestamp with seconds. "Before 3 August 1994" is `latest: "1994-08-03"` with `latest_exclusive: true`.
- **`precision`** is free text and is not validated. It may describe the event as a whole; each instant's form already carries its own granularity.
- **Conflicting dates** from different sources are separate `Claim`s, each with its own temporal block. They are never merged into one range.

Examples:

```yaml
uncertainty:            # one bound: began before 3 August 1994
  start: {latest: "1994-08-03", latest_exclusive: true}
---
uncertainty:            # end only: ended at 14:00 or later
  end: {earliest: "2024-07-01T14:00:00+05:45"}
---
uncertainty:            # both endpoints uncertain
  start: {earliest: "2024-07-01T10:00:00+05:45", latest: "2024-07-01T11:00:00+05:45"}
  end: {earliest: "2024-07-01T14:00:00+05:45", latest: "2024-07-01T15:00:00+05:45"}
# no bounds known: omit `uncertainty`
```
````

## Alternatives

- **A single `{earliest, latest}` pair** (round 0). Rejected by AD10.
- **Timestamps only.** Rejected by AD9 and AD11, because it invents zones.
- **Encoding a strict bound as the previous period** (round 1). Rejected by BJ: it loses
  the original threshold.
- **A containment check against `start` and `end`.** Not adopted, because the PRD is
  silent.

## Consequences

- **Blast radius:** Freeze Point 3 gates phases 4, 5, 6, 9 and 10
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:76`). The planned temporal
  module's interface (`docs/superpowers/plans/2026-12-06-cric-core-remedy.md:58`,
  `:400-408`) types instants as `AwareDatetime`. That plan's Task 8 interface will be
  revised before implementation (ruling BN).
- **Limitation:** a month and day with no year has no form.
- **Migration:** no temporal code or production data exists at `9484bd6`, so nothing
  needs migrating.
- ADR-0012's Status line records the amendment, which takes effect on ratification.
- The README Freeze Point count is unchanged, because FP3 is already counted through
  ADR-0012.

## Evidence

- `GLOF-Ontology.md:92`.
- TEO `:21-22`, `:41`, `:61`, `:92`, `:112-125`, `:161`, `:166-167`, `:170`.
- `Cryosphere-Ontology.md:425`.
- `Claims-Contradictions-and-Knowledge-Lifecycle.md:21`.
- `CRIC-PRD-MASTER.md:17`, `:20`.
- Registry `:160-227` (new) and `:236`.
- ADR-0010, ADR-0012, ADR-0016, ADR-0018, ADR-0019.
- `docs/OPEN_QUESTIONS.md` D33, D35, D38 and D39.
- The different-engine challenges, rounds 0–2, recorded in the PR.
