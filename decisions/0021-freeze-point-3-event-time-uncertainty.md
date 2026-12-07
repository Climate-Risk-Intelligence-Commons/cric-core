# ADR-0021: Freeze Point 3 — partial-date instants and per-endpoint uncertainty for event and observation time

- **Status:** Accepted — **Architecture Freeze Point 3** amendment (ratified 2026-12-07 by Ashley Derrick, Core Maintainer). Reversal or change requires a migration ADR with Core Maintainer sign-off.
- **Approver:** Ashley Derrick (Core Maintainer). AD9–AD14 decided 2026-12-07; signed 2026-12-07.
- **Date:** 2026-12-07
- **Freeze Point?** Yes. Amends Freeze Point 3's shape (ADR-0012) and registry §7.
  Once accepted, reversal requires a migration ADR with Core Maintainer sign-off.

## Context

ADR-0016 found `event_time.uncertainty` necessary (`GLOF-Ontology.md:92`,
"earliest/latest possible time;") but left its shape open; TEO
(`knowledge/Temporal-and-Epistemic-Ontology.md`) `:92` gives it as an untyped leaf. ADR-0019 gives the `CRICObject`
`temporal` block as "registry §7 block, unchanged", so any change goes through §7
(ADR-0018).

TEO `:112-123` requires "exact timestamp;", "date only;", "month only;", "year only;",
"bounded interval;", "before;", "after;", "approximately;", "inferred interval;" and
"unknown."; `:125`: "Do not invent a precise timestamp to satisfy a schema." Event time
includes "duration of rainfall event;" (`:22`). "Cryosphere observations should
support:" (`Cryosphere-Ontology.md:420`) includes "temporal uncertainty;" (`:425`).

## Decision

**The contract is the new registry §7 text, quoted under "PRD amendment".** Who
decided each part:

**Approver decisions, 2026-12-07:**

- **AD9:** a year, year-month or date is a valid instant in `event_time`,
  `observation_time`, `valid_time` and every `uncertainty` bound.
- **AD10:** per-endpoint `uncertainty: {start: {…}, end: {…}}`; a present part has at
  least one bound.
- **AD11:** local timestamps (zone unknown) are a fifth form.
- **AD12:** `observation_time` carries the identical `uncertainty` block
  (`Cryosphere-Ontology.md:420`, `:425`).
- **AD13:** an optional boolean `instant` on `event_time` and `observation_time`.
  True: one moment, with no end. Otherwise a missing end is unknown, never "no end" and
  never instantaneous (Constitutional Rule 6, `CRIC-PRD-MASTER.md:20`).
- **AD14:** approximate flags record that the source called a value approximate
  (per value, CL); no bound is invented. An inferred
  interval is bounds plus a `ProvenanceRecord` describing the inference, which
  ADR-0019's AD7 already requires of any derived value (`0019:56`). D33 narrows (CI).

**Controller rulings** (stated in full in §7):

- **BB, BJ:** bounds are inclusive unless flagged exclusive, so "before 3 August 1994"
  keeps its threshold.
- **BC, BT:** conflicting dates are never one range or one object (Constitutional
  Rule 3, `CRIC-PRD-MASTER.md:17`; TEO `:161`, `:170`).
- **BD:** closure, nulls and empty parts.
- **BE, CA:** `system_time` holds strict zoned-timestamp strings, kept verbatim.
- **BF, BH, BP, BR, BS:** the §7 Order rule.
- **BI, BO:** the §7 grammar; optional seconds (TEO `:125`).
- **BK:** superseded by AD12 (D38 resolved).
- **BM:** an omitted `valid_time` endpoint is unknown; open-ended validity is D39.
- **BV:** `acquisition_time` must be admissible within `start`/`end`; see CF.
- **BW:** withdrawn; replaced by BZ.
- **BX:** `system_time.created_at` ≤ `updated_at`, a software invariant.
- **BZ:** zoneless values sharing an offset need one offset in −12:00 to +14:00.
  Narrowed by CG to per side; shown equivalent to pairwise checks by CJ.
- **CE:** an approximate value is never a hard limit.
- **CF:** with `instant: true`, `acquisition_time` is the same moment as `start`.
- **CG:** each side (§7, Order) shares one offset; sides are independent, because an
  unknown zone may change offset.
- **CH:** which temporal field a record inferred is outside the current contract; its
  `transformation` text names it. The lineage test lands with `CRICObject`.
- **CJ:** the round-6 local-start case (§7 Order) is rejected by BR's direct zoned
  check. The per-side model equals direct same-zone plus widened mixed checks, never
  stricter; the validator may be pairwise.
- **CK:** zoneless values compare on the wall clock, even across sides; widening them
  would accept `start: "1994-08-04", end: "1994-08-03"`. See Limitations.
- **CL:** one approximate flag per value, including bounds, `from`, `to` and
  `acquisition_time`; each flagged value is excluded on its own.
- **CI:** D33 keeps two questions open, how approximate and the precision vocabulary;
  free-text `precision` is their interim home.
- **BN, BU, BY, CB:** the plan (`docs/superpowers/plans/2026-12-06-cric-core-remedy.md`)
  implements this ADR as `cric_core.temporal`; the two-Claim test waits for `Claim`.

**Object classes.** `temporal` on every `CRICObject` subtype (ADR-0019, Scope); not
`ProvenanceRecord` (ADR-0019, Decision 2).

**TEO coverage.** Exact timestamp (`:114`): zoned or local timestamp. Date, month and
year only (`:115-117`): partial instants. Bounded interval, before, after
(`:118-120`): bounds and exclusive flags. Approximately (`:121`): the approximate flags,
which never limit (CE); how approximate is D33. Inferred interval (`:122`): bounds plus a `ProvenanceRecord`
(AD14). Unknown (`:123`): omission.

### Negative tests (`AGENTS.md` §7)

| Case (PRD) | Representation | Outcome |
|---|---|---|
| Year-only event (TEO `:61`) | `event_time.start: "1994"` | valid, verbatim |
| Month-only observation (TEO `:116`) | `observation_time.start: "2002-08"` | valid, verbatim |
| Date-only valid time (TEO `:41`) | `valid_time: {from: "2002-08-14", to: "2002-08-14"}` | valid, verbatim |
| Local time (AD11) | `event_time.start: "1994-08-03T10:30:00"` | valid, verbatim |
| Acquisition between two dates (AD12, AD13; Cryosphere `:425`) | `observation_time: {instant: true, uncertainty: {start: {earliest: "2002-08-10", latest: "2002-08-14"}}}`, `event_time.start: "2002-08-09"` | valid; distinct dimensions |
| Onset only; instant; instant with an end (AD13) | `{start: "1994-08-03"}`; adding `instant: true`; adding also `end: "1994-08-04"` or `uncertainty.end` | valid, end unknown; valid, one moment; **rejected** |
| Approximately (TEO `:121`) | `{start: "1994-08", start_approximate: true}` / `{start_approximate: true}` with no `start` | valid, no bounds / **rejected** |
| Approximate never limits (CE) | the §7 `start_approximate` example; `start: "1994-09-02"` with `uncertainty.start: {latest: "1994-09-01", latest_approximate: true}` / each unflagged | valid / **rejected** |
| Exact and approximate bound (CL) | `uncertainty.start: {earliest: "1994-08-10", latest: "1994-08-20", latest_approximate: true}` with `start: "1994-08-25"` / `"1994-08-05"` | valid / **rejected** |
| Instant acquisition (CF) | `{instant: true, start: "2002-08-10T10:00:00Z", acquisition_time: "2002-08-20T10:00:00Z"}` / `{instant: true, start: "2002-08", acquisition_time: "2002-08-12"}`; each also with `uncertainty.start` | **rejected** / valid |
| Inferred interval (TEO `:122`; CH) | `uncertainty.start: {earliest: "1994-07", latest: "1994-08"}`; the object's `record_ids` names a `ProvenanceRecord` with its `object_id`, parents and a `transformation` naming the inference / an `inferred` key in the block | valid / **rejected** |
| Rainfall with uncertain onset and end (TEO `:22`) | the §7 "both endpoints uncertain" example | valid, lossless |
| Onset only (TEO `:21`); end only | `{start: {earliest: "1994-07", latest: "1994-08"}}`; `{end: {earliest: "2024-07-01T14:00:00+05:45"}}` | valid |
| Before (`:119`), after (`:120`) | `{start: {latest: "1994-08-03", latest_exclusive: true}}`; `{start: {earliest: "1994-08-03", earliest_exclusive: true}}` | valid |
| Equality (BJ) | `{earliest: "1994-08-03", latest: "1994-08-03"}`; the same at timestamp precision | valid |
| Empty part (BP) | equal bounds with either flag, at date or timestamp precision; exclusive `"1994-08-03"` to exclusive `"1994-08-04"` | **rejected** |
| Exclusive, non-empty (BP) | exclusive `"1994-08-03"` to exclusive `"1994-08-05"` (4 August remains) | valid |
| Strict vs inclusive; null flag (BJ) | `{latest: X}` / with `latest_exclusive: true`; `latest_exclusive: null` | distinct; equals `false` |
| Orphan flag (BD) | `{start: {latest: "1994-08-03", earliest_exclusive: true}}` | **rejected** |
| Adjacent dates (BH) | `start: "1994-08-03", end: "1994-08-04"` / reversed | valid / **rejected** |
| Mixed zoneless (BH) | `start: "1994-08-03T23:59:59"` / `"1994-08-04T00:00:00"`, with `end: "1994-08-03"` | valid / **rejected** |
| Offset extremes: `"1994-08-03"` spans `…02T10:00:00Z` to `…04T12:00:00Z` | `start: "1994-08-03"` with `end: "1994-08-02T10:00:00Z"` / `"…T09:59:59Z"`; `start: "1994-08-04T11:59:59Z"` / `"…T12:00:00Z"` with `end: "1994-08-03"` | valid / **rejected**; valid / **rejected** |
| Offsets per side (CG) | `start: "2024-07-01T10:00"` with both start bounds `"…T12:00Z"`, `end: "…T11:00"` with both end bounds `"…T15:00Z"` | valid |
| Local start, zoned end (CJ) | `start: "2024-07-01T10:00:00"`, both start bounds `"…T12:00:00Z"`, `end: "…T11:30:00Z"` / `"…T12:30:00Z"` | **rejected** (BR) / valid |
| Joint endpoints (BR) | `{start: {earliest: "2024-08-10"}, end: {latest: "2024-08-05"}}`, no nominal values / `{start: {earliest: "2024-08-01", latest: "2024-08-06"}, end: {latest: "2024-08-05"}}` | **rejected** / valid |
| Nominal vs bounds (BS) | `start: "1994-08-10"` with `{start: {latest: "1994-08-03"}}` / `start: "1994-08"` with `{start: {earliest: "1994-08-15"}}` | **rejected** / valid |
| Grammar (BI, BO) | `"1994-08-03T10:30"`, `"1994-08-03T10:30Z"` / the seven rejected values in §7 | valid / **rejected** |
| Acquisition outside the observation (BV) | `observation_time: {start: "2002-08-10", end: "2002-08-14", acquisition_time: "2002-08-20"}` / `acquisition_time: "2002-08-12"` | **rejected** / valid |
| System time order (BX) | `created_at: "2024-10-02T00:00:00Z", updated_at: "2024-10-01T00:00:00Z"` | **rejected** |
| System time strings (CA) | `created_at: 1704067200` / `"2024-01-01T00:00Z"` | **rejected** / valid, round-trips unchanged |
| Negative zero offset (BI) | `"1994-08-03T10:30-00:00"` | **rejected** |
| Zones (BE) | `system_time.created_at: "1994-08-03T10:30:00"` | **rejected** |
| Closure (BD) | `{}`; `{start: {}}`; `{start: {earliest: null}}`; an extra key `note` | **rejected** |
| Unknown (`:123`); unknown validity end (BM) | `uncertainty` omitted or null; `valid_time.to` omitted | valid; asserts nothing |
| Conflicting dates (TEO `:166-167`) | the two Claims below | valid; a merged range is **not** equivalent |

The Claims are illustrative: `subject` is from the Claim reference model
(`Claims-Contradictions-and-Knowledge-Lifecycle.md:21`), pending the Claim subtype
contract; ids are placeholders. Each Claim names its own
Source as parent (ADR-0019, Decision 3, rules Z and V); `contradicts` is registered
(registry `:273`; FP5, ADR-0010) and carried in ADR-0019's relationship entry.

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

New R `:165-219`:

```yaml
temporal:
  event_time:
    start:
    end:
    instant: false
    start_approximate: false
    end_approximate: false
    precision:
    uncertainty:
      start:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
      end:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
  observation_time:
    start:
    end:
    instant: false
    start_approximate: false
    end_approximate: false
    acquisition_time:
    acquisition_approximate: false
    uncertainty:
      start:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
      end:
        earliest:
        latest:
        earliest_exclusive: false
        latest_exclusive: false
        earliest_approximate: false
        latest_approximate: false
  valid_time:
    from:
    to:
    from_approximate: false
    to_approximate: false
  system_time:
    created_at:
    updated_at:
    superseded_at:
```

Old R `:183` is now `:222`, text unchanged. New R `:224-264` is inserted after it:

````markdown
Rules for this block (`decisions/0021-freeze-point-3-event-time-uncertainty.md`):

- **Instants.** `start`, `end`, `acquisition_time`, `from`, `to` and every `uncertainty` bound hold a string in one of five forms:
  - year: `YYYY`, 0001–9999, e.g. `"1994"`;
  - year-month: `YYYY-MM`, `MM` 01–12, e.g. `"1994-08"`;
  - date: `YYYY-MM-DD`, a valid proleptic Gregorian date (leap years included), e.g. `"1994-08-03"`;
  - local timestamp: `YYYY-MM-DDThh:mm[:ss[.f]]`, local time with the zone unknown, e.g. `"1994-08-03T10:30"` or `"1994-08-03T10:30:00"`;
  - zoned timestamp: `YYYY-MM-DDThh:mm[:ss[.f]]` followed by `Z` or `±hh:mm` (an RFC 3339 profile with optional seconds), e.g. `"1994-08-03T10:30Z"` or `"1994-08-03T10:30:00+05:45"`.
- **Grammar.** `hh` is 00–23, `mm` 00–59 and `ss` 00–59: no leap second and no `24:00`. Seconds are optional; a fraction `.f` is 1–9 digits and requires seconds. `T` and `Z` are uppercase. An offset lies within −12:00 to +14:00, and `-00:00` is rejected. There is no surrounding whitespace and no space separator. Examples of rejected values: `"1994-8"`, `"1994-08-3"`, `"1995-02-29"`, `"1994-08-03T24:00:00Z"`, `"1994-08-03T10:30:00+15:00"`, `"1994-08-03 10:30:00"`, `"1994-08-03T10:30.5"`.
- **No normalisation.** A value is stored as written: no zone, time of day or precision is added or removed. The first four forms carry no zone. `system_time` values are always zoned timestamps, because software writes them; they must be strings (a number is rejected) and are kept verbatim, so `"2024-01-01T00:00Z"` stays `"2024-01-01T00:00Z"`.
- **Periods.** A year, year-month or date stands for every instant in its period, and so does a timestamp without seconds, for its minute. A timestamp with seconds stands for one instant.
- **Order.** Checks reject only what definitely cannot hold. Each value flagged approximate supplies no hard limit and is left out of every check below on its own; only unflagged values constrain. Every check reduces to comparisons of two values. Two zoned timestamps are compared directly. Two zoneless values are compared directly on the wall clock, even across sides; so an interval reported in zoneless local time that spans a clock rollback can be falsely rejected, by up to the rollback (normally one hour), and recording the zone avoids this. A zoneless value compared with a zoned timestamp runs from its local start read at UTC+14 to its local end read at UTC−12. This pairwise test is exactly equivalent, never stricter and never looser, to the following: each dimension has two *sides* (the start side is `start` and `uncertainty.start`, plus `acquisition_time` when `instant` is true; the end side is `end` and `uncertainty.end`; for `valid_time` the sides are `from` and `to`; any other `acquisition_time` is a side of its own); the zoneless values of one side share one unknown fixed UTC offset within −12:00 to +14:00; offsets on different sides are independent for comparisons with zoned values, because an unknown zone may change offset; and one assignment of offsets must satisfy every check. An endpoint's *admissible* instants are those in its unflagged nominal value's period (if given) that also lie within its unflagged bounds (if given); an exclusive bound first removes its whole period, or its one instant. Within each of `event_time`, `observation_time` and `valid_time`:
  - an endpoint with no admissible instant is rejected: a part whose bounds leave no instant, or a nominal value whose period does not overlap its part's interval;
  - the dimension is rejected when every admissible start instant is later than every admissible end instant (for `valid_time`, `from` and `to`);
  - a present `observation_time.acquisition_time` is rejected, when `instant` is true, if it shares no instant with `start`'s admissible instants, since both name the same moment; otherwise, when every instant it can stand for is earlier than every admissible `start` instant or later than every admissible `end` instant. A single uncertain acquisition instant sets `instant: true` and `start` (with `uncertainty.start`), and either omits `acquisition_time` or sets it equal to `start`.

  So `start: "1994-08-04", end: "1994-08-03"` is rejected, and so are `{earliest: "1994-08-03", latest: "1994-08-03", latest_exclusive: true}`, `start: "1994-08-10"` with `uncertainty.start.latest: "1994-08-03"`, `uncertainty.start.earliest: "2024-08-10"` with `uncertainty.end.latest: "2024-08-05"`, `instant: true, start: "2002-08-10T10:00:00Z", acquisition_time: "2002-08-20T10:00:00Z"`, and `start: "2024-07-01T10:00:00"` with both start bounds `"2024-07-01T12:00:00Z"` and `end: "2024-07-01T11:30:00Z"` (the start bound 12:00Z is after the end). Accepted: `start: "1994-08"` with `uncertainty.start.earliest: "1994-08-15"`; `start: "1994-08", start_approximate: true, end: "1994-09-01"` with `uncertainty.start.earliest: "1994-09-01"` (rejected without the flag); and `start: "2024-07-01T10:00"` with both start bounds `"2024-07-01T12:00Z"` and `end: "2024-07-01T11:00"` with both end bounds `"2024-07-01T15:00Z"`, because the two sides may differ in offset. The dimensions are not checked against each other.
- **`system_time`:** `created_at` ≤ `updated_at`, a software invariant.
- **`instant`** is a boolean on `event_time` and `observation_time`; omitted or null means false. True means the dimension is one moment: `end` and `uncertainty.end` are rejected, `start` with `uncertainty.start` gives that moment, and a present `acquisition_time` is that same moment.
- **Omission.** An omitted instant asserts nothing. Unless `instant` is true, an omitted `end` means the end is unknown: never that there is no end, and never that the dimension is instantaneous. An omitted `valid_time.from` or `to` means that endpoint is unknown, not that validity is unbounded.
- **`uncertainty`** has the same shape on `event_time` and `observation_time`, and exists on no other dimension. Its keys are exactly `start` and `end`. Each part bounds that endpoint (`start` or `end`) of its dimension, and its keys are exactly `earliest`, `latest`, `earliest_exclusive`, `latest_exclusive`, `earliest_approximate` and `latest_approximate`. The flags are booleans that default to false; a flag set to true without its bound is rejected. A null value is the same as an omitted one. A part that is present has at least one bound; an empty part or an empty `uncertainty` is rejected. An instantaneous event, or a single acquisition instant, sets `instant: true` and uses `start` only. `uncertainty` may be given without a nominal `start` or `end`; a nominal value given with it is the best estimate within its bounds.
- **Bounds** are inclusive at their stated precision by default: a partial bound includes its whole period. An exclusive bound excludes its whole period, or its one instant if it is a timestamp with seconds. "Before 3 August 1994" is `latest: "1994-08-03"` with `latest_exclusive: true`.
- **Approximate.** `start_approximate`, `end_approximate`, `acquisition_approximate`, `from_approximate`, `to_approximate`, and each part's `earliest_approximate` and `latest_approximate` are booleans; omitted or null means false. Each marks the one value it names as called approximate by the source. No bound is invented, and each flagged value is left out of every check on its own (Order), so an exact bound beside an approximate one still constrains. A flag set to true without its value is rejected. "About August 1994" is `start: "1994-08"` with `start_approximate: true`. How approximate is not represented. `system_time` carries no such flag.
- **Inferred intervals** are bounds plus a standalone `ProvenanceRecord` whose `transformation` describes the inference, as for any derived value (`decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md`, AD7). No temporal field marks inference.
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

Rejected: a single `{earliest, latest}` pair (AD10); timestamps only, which invent
zones (AD9, AD11); a strict bound encoded as the previous period (BJ); nominal values
unconstrained by their bounds (BS); one offset per dimension (CG); a missing end read
as instantaneous (AD13).

## Consequences

- **Blast radius:** Freeze Point 3 gates phases 4, 5, 6, 9 and 10
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:76`).
- **Limitations:** a month and day with no year has no form. Because zoneless values
  compare on the wall clock (CK), a zoneless interval spanning a clock rollback can be
  falsely rejected by up to the rollback, normally an hour; recording the zone avoids
  this.
- **Migration:** no temporal code or production data exists at `9484bd6`.
- ADR-0012's Status line records the amendment, effective on ratification; the README
  count is unchanged.

## Evidence

`GLOF-Ontology.md:92`; TEO `:21-22`, `:41`, `:61`, `:92`, `:112-125`, `:161`,
`:166-167`, `:170`; `Cryosphere-Ontology.md:420`, `:425`;
`Claims-Contradictions-and-Knowledge-Lifecycle.md:21`; `CRIC-PRD-MASTER.md:17`, `:20`;
registry `:160-264` (new), `:273`; ADR-0010, ADR-0012, ADR-0016, ADR-0018, ADR-0019
(`:56`, AD7); `docs/OPEN_QUESTIONS.md` D33, D38, D39; the plan; the
different-engine challenges, rounds 0–5, recorded in the PR.
