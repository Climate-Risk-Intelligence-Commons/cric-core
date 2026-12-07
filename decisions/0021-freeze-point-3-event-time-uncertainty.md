# ADR-0021: Freeze Point 3 — partial-date instants and per-endpoint event-time uncertainty

- **Status:** Proposed — Architecture Freeze Point 3 candidate
- **Approver:** Ashley Derrick (Core Maintainer). AD9 and AD10 were decided on
  2026-12-07; the ADR itself is not yet signed.
- **Date:** 2026-12-07
- **Freeze Point?** Yes. This amends Freeze Point 3's shape (ADR-0012) and registry §7.
  Once accepted, reversal requires a migration ADR with Core Maintainer sign-off.

## Context

ADR-0016 ruled that `event_time.uncertainty` is needed (`GLOF-Ontology.md:92`,
"earliest/latest possible time;") and left its shape open. ADR-0016 read it as a scalar
from TEO `:92`, where it is an untyped leaf. ("TEO" is
`knowledge/Temporal-and-Epistemic-Ontology.md`.) ADR-0019 gives the `CRICObject`
`temporal` block as "registry §7 block, unchanged", so any change to it goes through §7
(ADR-0018).

The round-0 candidate typed every bound as a timezone-aware timestamp. The
different-engine challenge rated it not ratifiable, on two blockers:

- it turned a source's "1994" into invented UTC timestamps, against TEO `:115-117`
  ("date only;", "month only;", "year only;") and `:125` ("Do not invent a precise
  timestamp to satisfy a schema.");
- a single pair of bounds loses the separate uncertainty of an event's start and its
  end. TEO `:22` lists "duration of rainfall event;"; `GLOF-Ontology.md:89-90` lists
  "event start;" and "event end;".

## Decision

The contract is the new registry §7 text quoted under "PRD amendment" below, so the
ADR and the registry state one contract. This section records who decided each part.

**AD9 (approver decision, 2026-12-07): partial dates everywhere.** Every instant may be
one of four forms: a year, a year-month, a date, or a timezone-aware timestamp. This
covers `event_time.start` and `end`, `observation_time.start`, `end` and
`acquisition_time`, `valid_time.from` and `to`, and the `uncertainty` bounds. Each
instant is stored exactly as the source gave it.

**Ruling BE (controller): `system_time` stays timezone-aware timestamps**, because
software writes it.

**AD10 (approver decision, 2026-12-07): per-endpoint uncertainty.** The block is
`uncertainty: {start: {earliest, latest}, end: {earliest, latest}}`. Each part is
optional, and a part that is present has at least one bound. An instantaneous event
uses `start` only.

**Ruling BB (controller): bounds are inclusive at their stated precision.** A partial
bound covers its whole period. So "before 3 August 1994" is `latest: "1994-08-02"`,
which is exact at day precision and invents nothing. A timestamp bound is an inclusive
instant. A strict threshold at timestamp precision cannot be told apart from an
inclusive one; this is a known limitation.

**Ruling BC (controller): contradictory dating is two `Claim`s, never one range**
(Constitutional Rule 3, `CRIC-PRD-MASTER.md:17`; TEO `:161`, `:170`). Each `Claim` has its
own temporal block.

- A `Claim` names the event as its `subject`
  (`Claims-Contradictions-and-Knowledge-Lifecycle.md:21`).
- The two Claims are linked by a relationship entry (ADR-0019, Decision 1) with the
  registered predicate `contradicts` (registry `:224`; Freeze Point 5, ADR-0010).

**Ruling BD (controller): the closed contract is stated in §7.**

- `uncertainty` has exactly the keys `start` and `end`.
- Each part has exactly the keys `earliest` and `latest`.
- A null value is the same as an omitted one.
- An empty part, or an empty `uncertainty` block, is rejected.

**Ruling BF (controller): ordering rejects only pairs that are definitely reversed.**

- A partial value spans its whole period. With no zone, it is read at the widest
  offsets, UTC+14 to UTC−12.
- A pair passes if the first value's first possible instant is not later than the
  second value's last possible instant.
- Partial values carry no zone, and timestamps must carry one. This is the minimal
  option, so a naive timestamp is rejected.

**Carried over from round 0.**

- `uncertainty` may be given without `start` or `end`, and is not required to contain
  them. This is a ruling: the PRD is silent.
- `event_time.precision` stays an unvalidated string until D33 is settled. It may
  describe the event as a whole; each instant's own form already carries its
  granularity.

**Object classes.** The rules cover `temporal` on every `CRICObject` subtype (ADR-0019,
Scope). They do not cover `ProvenanceRecord` (ADR-0019, Decision 2). `uncertainty`
exists on `event_time` only. Uncertainty for observation time or valid time is not
ruled. ADR-0016's two exclusions stand.

**TEO `:112-123` coverage.**

| TEO item | How the block carries it |
|---|---|
| "exact timestamp;" (`:114`) | a timestamp |
| "date only;", "month only;", "year only;" (`:115-117`) | partial instants |
| "bounded interval;" (`:118`) | `uncertainty` bounds |
| "before;" and "after;" (`:119-120`) | one bound each (ruling BB) |
| "approximately;" (`:121`) | not structural; free-text `precision`, pending D33 |
| "inferred interval;" (`:122`) | bounds only; that the interval was inferred is not carried here (D35) |
| "unknown." (`:123`) | the field is omitted |

TEO `:151`, `:154` and `:155` (confidence, textual notes, method) are not representable
in this block, and are left open.

### Negative tests (`AGENTS.md` §7)

| Case (PRD) | Representation | Outcome |
|---|---|---|
| Year-only event: "Suppose a GLOF occurred in 1994." (TEO `:61`) | `event_time.start: "1994"`, stored verbatim | valid |
| Month-only observation (TEO `:116`) | `observation_time.start: "2002-08"`, stored verbatim | valid |
| Date-only valid time: "a lake polygon valid for an acquisition date;" (TEO `:41`) | `valid_time: {from: "2002-08-14", to: "2002-08-14"}`, stored verbatim | valid |
| Rainfall that began between 10:00 and 11:00 and ended between 14:00 and 15:00 (TEO `:22`) | the registry's "both endpoints uncertain" example | valid; nothing is lost |
| Onset-only bound: "time of GLOF initiation;" (TEO `:21`) | `{start: {earliest: "1994-07", latest: "1994-08"}}` | valid |
| End-only bound | `{end: {earliest: "2024-07-01T14:00:00+05:45"}}` | valid |
| "before;" (TEO `:119`), "after;" (TEO `:120`) | `{start: {latest: "1994-08-02"}}`; `{start: {earliest: "1994-08-04"}}` | valid |
| Threshold equality (BB, BF) | `{earliest: "1994-08-03", latest: "1994-08-03"}`; two equal timestamps; `start` and `end` both `"1994-08-03"` | valid |
| Overlapping precisions (BF) | `start: "1994-08-03"`, `end: "1994-08-02T20:00:00Z"` (the date's first possible instant is `1994-08-02T10:00Z`) | valid |
| Definitely reversed (BF) | `start: "1994-08-04"`, `end: "1994-08-03"` | rejected |
| "unknown." (TEO `:123`) | `uncertainty` omitted, or `uncertainty: null` | valid |
| Closure (BD) | `{}`; `{start: {}}`; `{start: {earliest: null}}`; `{start: {earliest: "1994", note: "…"}}` | rejected |
| Zones (BF, BE) | `"1994-08-03T10:00:00"` (no zone) anywhere; `system_time.created_at: "1994"` | rejected |
| Conflicting dates: "Source A: event occurred 3 August" and "Source B: event occurred 4 August" (TEO `:166-167`) | Claim A has `event_time.start: "1994-08-03"`; Claim B has `"1994-08-04"`; both name the event as `subject`; A `contradicts` B (BC). The year is taken from context. | valid. A single range `{earliest: "1994-08-03", latest: "1994-08-04"}` is not a valid representation of this case. |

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

New R `:166-177`:

```yaml
  event_time:
    start:
    end:
    precision:
    uncertainty:
      start:
        earliest:
        latest:
      end:
        earliest:
        latest:
  observation_time:
```

Old R `:183` is now `:190`, with its text unchanged. New R `:192-215` is inserted after
it:

````markdown
Rules for this block (`decisions/0021-freeze-point-3-event-time-uncertainty.md`):

- **Instants.** Every instant in `event_time`, `observation_time` and `valid_time` (`start`, `end`, `acquisition_time`, `from`, `to` and the `uncertainty` bounds) is a string in one of four forms: a year (`"1994"`), a year-month (`"1994-08"`), a date (`"1994-08-03"`), or a timestamp `YYYY-MM-DDThh:mm[:ss[.fraction]]` followed by `Z` or `±hh:mm`. A value is stored exactly as the source gave it; no time zone or time of day is added. A year, year-month or date carries no zone. A timestamp without a zone is rejected. `system_time` values are always timestamps with a zone, because software writes them.
- **Periods.** A year, year-month or date covers its whole period. With no zone it is read at the widest offsets, UTC+14 for its first possible instant and UTC−12 for its last.
- **Order.** `start` ≤ `end`, `from` ≤ `to` and, within each `uncertainty` part, `earliest` ≤ `latest`. A pair is rejected only when it is definitely reversed: the check passes when the first value's first possible instant is not later than the second value's last possible instant.
- **`uncertainty`.** Its keys are exactly `start` and `end`. Each part bounds that endpoint of the event, and its keys are exactly `earliest` and `latest`. A null value is the same as an omitted one. A part that is present has at least one bound; an empty part or an empty `uncertainty` is rejected. An instantaneous event uses `start` only. `uncertainty` may be given without `event_time.start` or `end` and is not required to contain them.
- **Bounds are inclusive at their stated precision.** A partial bound covers its whole period: "before 3 August 1994" is `latest: "1994-08-02"`, and "after 3 August 1994" is `earliest: "1994-08-04"`. A timestamp bound is an inclusive instant.
- **`precision`** is free text and is not validated. It may describe the event as a whole; each instant's own form already carries its granularity.
- **Conflicting dates** from different sources are separate `Claim`s, each with its own temporal block. They are never merged into one range.

Examples:

```yaml
uncertainty:            # one bound: began before 3 August 1994
  start: {latest: "1994-08-02"}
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

- **A single `{earliest, latest}` pair (round 0).** Rejected under AD10: it loses the
  separate start and end uncertainty.
- **Timestamps only, with partial dates widened to UTC.** Rejected under AD9: this
  invents a zone and a time of day.
- **Exclusive or strict bounds.** Rejected under BB: at a partial precision, an
  inclusive bound one period earlier is exact.
- **A containment check against `start` and `end`.** Not adopted, because the PRD is
  silent.

## Consequences

- **Blast radius.** Freeze Point 3 gates phases 4, 5, 6, 9 and 10
  (`docs/CRIC-Implementation-Team/Domain-Phase-Mapping.md:76`).
- **The planned temporal module's interface is superseded.** It typed every instant as
  a plain `AwareDatetime` and rejected naive datetimes in every temporal block
  (`docs/superpowers/plans/2026-12-06-cric-core-remedy.md:58`, `:400-408`). The temporal
  module that implements this ADR must store instants as validated strings. It must
  also implement Decision AD10, the BB, BD and BF rules, and the tests above.
- **Known limitations.**
  - A time of day whose zone the source does not give can only be stored at date
    precision.
  - A month and day without a year has no form.
- **Migration.** No temporal code and no production data exist at `9484bd6`, so nothing
  needs migrating.
- ADR-0012's Status line records the amendment, which applies on ratification.
- ADR-0019 cites registry §7 as `:164-181`; it is now `:164-188`. That citation is not
  edited here.
- The README Freeze Point count is unchanged; FP3 is already counted via ADR-0012.

## Evidence

- `GLOF-Ontology.md:89-92`.
- TEO `:21-22`, `:41`, `:61`, `:92`, `:112-125`, `:151-155`, `:161-170`.
- `Claims-Contradictions-and-Knowledge-Lifecycle.md:21`.
- `CRIC-PRD-MASTER.md:17`.
- Registry `:164-215` (new) and `:224`.
- ADR-0010, ADR-0012, ADR-0016, ADR-0018, ADR-0019.
- `docs/OPEN_QUESTIONS.md` D33, D34 and D35.
- The different-engine challenge of round 0, recorded in the PR.
