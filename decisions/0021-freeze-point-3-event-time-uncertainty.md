# ADR-0021: Freeze Point 3 — partial-date instants and per-endpoint uncertainty for event and observation time

- **Status:** Proposed — Architecture Freeze Point 3 candidate
- **Approver:** Ashley Derrick (Core Maintainer). AD9–AD12 decided 2026-12-07; this
  ADR is not yet signed.
- **Date:** 2026-12-07
- **Freeze Point?** Yes. Amends Freeze Point 3's shape (ADR-0012) and registry §7.
  Once accepted, reversal requires a migration ADR with Core Maintainer sign-off.

## Context

ADR-0016 found `event_time.uncertainty` necessary (`GLOF-Ontology.md:92`,
"earliest/latest possible time;") but left its shape open; it read the field as a scalar
from TEO `:92`, where it is an untyped leaf (TEO is
`knowledge/Temporal-and-Epistemic-Ontology.md`). ADR-0019 gives the `CRICObject`
`temporal` block as "registry §7 block, unchanged", so any change goes through §7
(ADR-0018).

TEO `:112-123` requires "exact timestamp;", "date only;", "month only;", "year only;",
"bounded interval;", "before;", "after;", "approximately;", "inferred interval;" and
"unknown."; `:125`: "Do not invent a precise timestamp to satisfy a schema." Event time
includes "duration of rainfall event;" (`:22`). "Cryosphere observations should
support:" (`Cryosphere-Ontology.md:420`) includes "temporal uncertainty;" (`:425`).

## Decision

**The contract is the new registry §7 text, quoted under "PRD amendment"**, so the ADR
and the registry state it identically. This section records who decided each part.

**Approver decisions, 2026-12-07:**

- **AD9: partial dates everywhere.** A year, year-month or date is a valid instant in
  `event_time`, `observation_time`, `valid_time` and every `uncertainty` bound.
- **AD10: per-endpoint uncertainty**, `uncertainty: {start: {…}, end: {…}}`. A present
  part has at least one bound. An instantaneous event uses `start` only.
- **AD11: local timestamps** (no offset, zone unknown) are a fifth form wherever AD9
  applies, stored as reported and zoneless for ordering.
- **AD12: `observation_time` carries the identical optional `uncertainty` block.** A
  single acquisition instant uses `start` only (`Cryosphere-Ontology.md:420`, `:425`).

**Controller rulings:**

- **BB:** bounds are inclusive at their stated precision by default; a partial bound
  covers its whole period. Amended by BJ.
- **BC:** contradictory dating is never one range (Constitutional Rule 3,
  `CRIC-PRD-MASTER.md:17`; TEO `:161`, `:170`). Widened by BT.
- **BD:** the key closure, null handling and empty-part handling are stated in §7.
- **BE:** `system_time` stays zoned timestamps, because software writes it.
- **BF:** ordering rejects only what definitely cannot hold. Refined by BH, BP, BR, BS.
- **BH:** two zoneless values share the object's local frame and compare directly;
  widening (UTC+14 to UTC−12) applies only against a zoned timestamp.
- **BI:** the exact grammar is the §7 "Grammar" bullet. **BO** makes seconds optional,
  because requiring `:00` invents precision (TEO `:125`); a fraction requires seconds,
  and a timestamp without seconds covers its minute.
- **BJ:** each part may carry `earliest_exclusive` and `latest_exclusive` (default
  false). "Before 3 August 1994" is `latest: "1994-08-03"` with `latest_exclusive:
  true`, so the threshold is kept verbatim and nothing is normalised.
- **BK:** superseded by AD12. Partial observation instants carry granularity; bounds
  carry uncertainty. D38 is resolved.
- **BM:** an omitted `valid_time` endpoint is unknown, not unbounded (Constitutional
  Rule 6, `CRIC-PRD-MASTER.md:20`). Known open-ended validity is D39; ADR-0016's
  `open_ended` exclusion stands.
- **BN:** the plan's temporal task is revised to this contract before implementation.
  Carried out by BU.
- **BP:** a part whose bounds leave no instant, after the exclusive flags, is rejected.
- **BR:** within one dimension, endpoint constraints that cannot all hold are rejected:
  some admissible start instant must be ≤ some admissible end instant. Disagreement
  between sources is never stored inside one object (BT).
- **BS:** a nominal endpoint is the best estimate within its own bounds; its period
  must overlap their interval. This replaces round 0's "no containment" ruling.
- **BT:** conflicting dates are separate `Claim`s or separately contracted event-time
  assertion nodes (TEO `:170`), never one `uncertainty` range. The two Claims below are
  one demonstrated path.
- **BV:** a present `acquisition_time` must be admissible within the observation's
  `start`/`end`. A single uncertain acquisition sets `start` and `uncertainty.start`,
  and omits `acquisition_time` or sets it equal to `start`.
- **BW:** pairwise checks are accepted (§7, Order).
- **BX:** `system_time.created_at` ≤ `updated_at`, a software invariant.
- **BY:** the plan's stale lines are aligned with this ADR; the two-Claim test is
  deferred to PR 5's `Claim` work.
- **BU:** the plan's Task 8 now implements this contract
  (`docs/superpowers/plans/2026-12-06-cric-core-remedy.md`, "Task 8:
  `cric_core.temporal`").

`precision` stays an unvalidated string until D33 is settled.

**Object classes.** `temporal` on every `CRICObject` subtype (ADR-0019, Scope); not
`ProvenanceRecord` (ADR-0019, Decision 2).

**TEO coverage.** Exact timestamp (`:114`): zoned or local timestamp. Date, month and
year only (`:115-117`): partial instants. Bounded interval, before, after
(`:118-120`): bounds and exclusive flags. Unknown (`:123`): omission. Approximately and
inferred interval (`:121-122`): **unresolved**, pending D33 and D35; no negative test is
claimed.

### Negative tests (`AGENTS.md` §7)

| Case (PRD) | Representation | Outcome |
|---|---|---|
| Year-only event (TEO `:61`) | `event_time.start: "1994"` | valid, verbatim |
| Month-only observation (TEO `:116`) | `observation_time.start: "2002-08"` | valid, verbatim |
| Date-only valid time (TEO `:41`) | `valid_time: {from: "2002-08-14", to: "2002-08-14"}` | valid, verbatim |
| Local time (AD11) | `event_time.start: "1994-08-03T10:30:00"` | valid, verbatim |
| Acquisition known only between two dates; the phenomenon has its own time (AD12; Cryosphere `:425`) | `event_time: {start: "2002-08-09"}`, `observation_time: {uncertainty: {start: {earliest: "2002-08-10", latest: "2002-08-14"}}}` | valid; the dimensions stay distinct |
| Rainfall with uncertain onset and end (TEO `:22`) | the §7 "both endpoints uncertain" example | valid, lossless |
| Onset only (TEO `:21`); end only | `{start: {earliest: "1994-07", latest: "1994-08"}}`; `{end: {earliest: "2024-07-01T14:00:00+05:45"}}` | valid |
| Before (`:119`), after (`:120`) | `{start: {latest: "1994-08-03", latest_exclusive: true}}`; `{start: {earliest: "1994-08-03", earliest_exclusive: true}}` | valid |
| Equality (BJ) | `{earliest: "1994-08-03", latest: "1994-08-03"}`; the same at timestamp precision | valid |
| Empty part (BP) | equal bounds with either flag, at date or timestamp precision; exclusive `"1994-08-03"` to exclusive `"1994-08-04"` | **rejected** |
| Exclusive, non-empty (BP) | exclusive `"1994-08-03"` to exclusive `"1994-08-05"` (4 August remains) | valid |
| Strict vs inclusive; null flag (BJ) | `{latest: X}` vs `{latest: X, latest_exclusive: true}`; `latest_exclusive: null` | distinct; equals `false` |
| Orphan flag (BD) | `{start: {latest: "1994-08-03", earliest_exclusive: true}}` | **rejected** |
| Adjacent dates (BH) | `start: "1994-08-03", end: "1994-08-04"` / reversed | valid / **rejected** |
| Mixed zoneless (BH) | `start: "1994-08-03T23:59:59"` / `"1994-08-04T00:00:00"`, with `end: "1994-08-03"` | valid / **rejected** |
| Offset extremes (BH): `"1994-08-03"` spans `1994-08-02T10:00:00Z` until `1994-08-04T12:00:00Z` | `start: "1994-08-03"` with `end: "1994-08-02T10:00:00Z"` / `"…T09:59:59Z"`; `start: "1994-08-04T11:59:59Z"` / `"…T12:00:00Z"` with `end: "1994-08-03"` | valid / **rejected**; valid / **rejected** |
| Joint endpoints (BR) | `{start: {earliest: "2024-08-10"}, end: {latest: "2024-08-05"}}`, no nominal values / `{start: {earliest: "2024-08-01", latest: "2024-08-06"}, end: {latest: "2024-08-05"}}` | **rejected** / valid |
| Nominal vs bounds (BS) | `start: "1994-08-10"` with `{start: {latest: "1994-08-03"}}` / `start: "1994-08"` with `{start: {earliest: "1994-08-15"}}` | **rejected** / valid |
| Grammar (BI, BO) | `"1994-08-03T10:30"`, `"1994-08-03T10:30Z"` / the seven rejected values in §7 | valid / **rejected** |
| Acquisition outside the observation (BV) | `observation_time: {start: "2002-08-10", end: "2002-08-14", acquisition_time: "2002-08-20"}` / `acquisition_time: "2002-08-12"` | **rejected** / valid |
| System time order (BX) | `created_at: "2024-10-02T00:00:00Z", updated_at: "2024-10-01T00:00:00Z"` | **rejected** |
| Negative zero offset (BI) | `"1994-08-03T10:30-00:00"` | **rejected** |
| Zones (BE) | `system_time.created_at: "1994-08-03T10:30:00"` | **rejected** |
| Closure (BD) | `{}`; `{start: {}}`; `{start: {earliest: null}}`; an extra key `note` | **rejected** |
| Unknown (`:123`); unknown validity end (BM) | `uncertainty` omitted or null; `valid_time.to` omitted | valid; asserts nothing |
| Conflicting dates (TEO `:166-167`) | the two Claims below | valid; a merged range is **not** equivalent |

The Claims are illustrative. `subject` is from the Claim reference model
(`Claims-Contradictions-and-Knowledge-Lifecycle.md:21`), a dependency pending the Claim
subtype contract, not executable today. Ids are placeholders. Each Claim names its own
Source as parent (ADR-0019, Decision 3, rules Z and V); `contradicts` is registered
(registry `:253`; FP5, ADR-0010) and carried in ADR-0019's relationship entry.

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

## PRD amendment (ADR-0018)

`R` is `docs/CRIC-PRD-v0.1/CRIC-Schema-and-Vocabulary-Registry.md`; old lines are from
`9484bd6`. Old R `:165-180`:

```yaml
temporal:
  event_time:
    start:
    end:
    precision:
  observation_time:
    start:
    end:
    acquisition_time:
  valid_time:
    from:
    to:
  system_time:
    created_at:
    updated_at:
    superseded_at:
```

New R `:165-202`:

```yaml
temporal:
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
    start:
    end:
    acquisition_time:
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
  valid_time:
    from:
    to:
  system_time:
    created_at:
    updated_at:
    superseded_at:
```

Old R `:183` is now `:205`, text unchanged. New R `:207-244` is inserted after it:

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
- **Order.** Checks reject only what definitely cannot hold. Two zoneless values share the object's local frame and are compared directly. When a zoneless value meets a zoned timestamp, the zoneless value's instants run from its local start read at UTC+14 to its local end read at UTC−12. Each check compares two values at a time; with mixed zones this can only accept more, and never rejects a valid record. An endpoint's *admissible* instants are those in its nominal value's period (if given) that also lie within its `uncertainty` part (if given); an exclusive bound first removes its whole period, or its one instant. Within each of `event_time`, `observation_time` and `valid_time`:
  - an endpoint with no admissible instant is rejected: a part whose bounds leave no instant, or a nominal value whose period does not overlap its part's interval;
  - the dimension is rejected when every admissible start instant is later than every admissible end instant (for `valid_time`, `from` and `to`);
  - a present `observation_time.acquisition_time` is rejected when every instant it can stand for is earlier than every admissible `start` instant or later than every admissible `end` instant. A single uncertain acquisition instant sets `start` (with `uncertainty.start`) and either omits `acquisition_time` or sets it equal to `start`.

  So `start: "1994-08-04", end: "1994-08-03"` is rejected, and so are `{earliest: "1994-08-03", latest: "1994-08-03", latest_exclusive: true}`, `start: "1994-08-10"` with `uncertainty.start.latest: "1994-08-03"`, and `uncertainty.start.earliest: "2024-08-10"` with `uncertainty.end.latest: "2024-08-05"`. `start: "1994-08"` with `uncertainty.start.earliest: "1994-08-15"` is accepted. The dimensions are not checked against each other.
- **`system_time`:** `created_at` ≤ `updated_at`, a software invariant.
- **Omission.** An omitted instant asserts nothing. An omitted `valid_time.from` or `to` means that endpoint is unknown, not that validity is unbounded.
- **`uncertainty`** has the same shape on `event_time` and `observation_time`, and exists on no other dimension. Its keys are exactly `start` and `end`. Each part bounds that endpoint (`start` or `end`) of its dimension, and its keys are exactly `earliest`, `latest`, `earliest_exclusive` and `latest_exclusive`. The two flags are booleans that default to false; a flag set to true without its bound is rejected. A null value is the same as an omitted one. A part that is present has at least one bound; an empty part or an empty `uncertainty` is rejected. An instantaneous event, or a single acquisition instant, uses `start` only. `uncertainty` may be given without a nominal `start` or `end`; a nominal value given with it is the best estimate within its bounds.
- **Bounds** are inclusive at their stated precision by default: a partial bound includes its whole period. An exclusive bound excludes its whole period, or its one instant if it is a timestamp with seconds. "Before 3 August 1994" is `latest: "1994-08-03"` with `latest_exclusive: true`.
- **`precision`** is free text and is not validated. It may describe the event as a whole; each instant's form already carries its own granularity.
- **Conflicting dates** from different sources are separate `Claim`s, or separately contracted event-time assertion nodes (`knowledge/Temporal-and-Epistemic-Ontology.md`, Temporal Conflict), each with its own temporal block. They are never merged into one `uncertainty` range, and disagreement between sources is never stored inside one object.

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

- **A single `{earliest, latest}` pair** (round 0): rejected by AD10.
- **Timestamps only:** rejected by AD9 and AD11; it invents zones.
- **A strict bound encoded as the previous period** (round 1): rejected by BJ; it loses
  the threshold.
- **Nominal values unconstrained by their bounds** (rounds 0–2): rejected by BS.

## Consequences

- **Blast radius:** Freeze Point 3 gates phases 4, 5, 6, 9 and 10
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:76`). The planned temporal
  module's interface is replaced (BU).
- **Limitation:** a month and day with no year has no form.
- **Migration:** no temporal code or production data exists at `9484bd6`.
- ADR-0012's Status line records the amendment, effective on ratification. The README
  Freeze Point count is unchanged; FP3 is already counted through ADR-0012.

## Evidence

`GLOF-Ontology.md:92`; TEO `:21-22`, `:41`, `:61`, `:92`, `:112-125`, `:161`,
`:166-167`, `:170`; `Cryosphere-Ontology.md:420`, `:425`;
`Claims-Contradictions-and-Knowledge-Lifecycle.md:21`; `CRIC-PRD-MASTER.md:17`, `:20`;
registry `:160-244` (new), `:253`; ADR-0010, ADR-0012, ADR-0016, ADR-0018, ADR-0019;
`docs/OPEN_QUESTIONS.md` D33, D35, D38, D39; the plan's Task 8; the different-engine
challenges, rounds 0–3, recorded in the PR.
