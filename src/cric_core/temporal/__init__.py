"""The registry §7 `temporal` block (Architecture Freeze Point 3).

Validates the four temporal dimensions (`event_time`, `observation_time`,
`valid_time`, `system_time`) as registry §7 states them after the ADR-0021
amendment: five instant forms kept verbatim, per-endpoint `uncertainty`,
`instant`, exclusive and approximate flags, and the Order rule, which rejects
only what definitely cannot hold.

The Order rule is checked pairwise (ruling CJ): every lower constraint against
every upper constraint, each pair holding for some UTC offset in -12:00 to
+14:00. Zoneless values compare on the wall clock with each other (CK).

See ``decisions/0012-freeze-point-3-temporal-model.md``,
``decisions/0016-fp3-temporal-field-exclusions.md`` and
``decisions/0021-freeze-point-3-event-time-uncertainty.md``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Annotated, Final, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StrictStr,
    model_validator,
)

_NS_PER_MINUTE: Final = 60 * 10**9
_NS_PER_DAY: Final = 24 * 60 * _NS_PER_MINUTE
_MIN_OFFSET: Final = -12 * 60 * _NS_PER_MINUTE
_MAX_OFFSET: Final = 14 * 60 * _NS_PER_MINUTE

# Registry §7 Instants and Grammar. ASCII digits only; matched whole.
_INSTANT = re.compile(
    r"(?P<y>[0-9]{4})"
    r"(?:-(?P<mo>[0-9]{2})"
    r"(?:-(?P<d>[0-9]{2})"
    r"(?:T(?P<h>[0-9]{2}):(?P<mi>[0-9]{2})"
    r"(?::(?P<s>[0-9]{2})(?:\.(?P<f>[0-9]{1,9}))?)?"
    r"(?P<z>Z|[+-][0-9]{2}:[0-9]{2})?)?)?)?"
)


@dataclass(frozen=True)
class _Instant:
    """A parsed value on a nanosecond wall-clock scale.

    It covers ``[lo, hi)`` for a period, or the one instant ``lo`` (``hi ==
    lo``) for a timestamp with seconds. ``offset`` is ``None`` when zoneless.
    """

    lo: int
    hi: int
    point: bool
    offset: int | None
    timestamp: bool


def _ordinal_ns(year: int, month: int, day: int) -> int:
    return date(year, month, day).toordinal() * _NS_PER_DAY


def _parse(value: str) -> _Instant:
    m = _INSTANT.fullmatch(value)
    if m is None:
        raise ValueError(f"not a registry §7 instant: {value!r}")
    year = int(m["y"])
    if year == 0:
        raise ValueError(f"year must be 0001-9999: {value!r}")
    if m["mo"] is None:
        end = date(year, 12, 31).toordinal() + 1
        return _Instant(_ordinal_ns(year, 1, 1), end * _NS_PER_DAY, False, None, False)
    month = int(m["mo"])
    if not 1 <= month <= 12:
        raise ValueError(f"month must be 01-12: {value!r}")
    if m["d"] is None:
        start = _ordinal_ns(year, month, 1)
        if month < 12:
            end = _ordinal_ns(year, month + 1, 1)
        else:
            end = (date(year, 12, 31).toordinal() + 1) * _NS_PER_DAY
        return _Instant(start, end, False, None, False)
    try:
        day_ns = _ordinal_ns(year, month, int(m["d"]))
    except ValueError as exc:
        raise ValueError(f"not a valid Gregorian date: {value!r}") from exc
    if m["h"] is None:
        return _Instant(day_ns, day_ns + _NS_PER_DAY, False, None, False)
    hour, minute = int(m["h"]), int(m["mi"])
    if hour > 23 or minute > 59:
        raise ValueError(f"hour must be 00-23 and minute 00-59: {value!r}")
    offset = _parse_offset(m["z"], value)
    lo = day_ns + (hour * 60 + minute) * _NS_PER_MINUTE
    if m["s"] is None:
        return _Instant(lo, lo + _NS_PER_MINUTE, False, offset, True)
    second = int(m["s"])
    if second > 59:
        raise ValueError(f"second must be 00-59: {value!r}")
    fraction = int((m["f"] or "").ljust(9, "0"))
    lo += second * 10**9 + fraction
    return _Instant(lo, lo, True, offset, True)


def _parse_offset(zone: str | None, value: str) -> int | None:
    if zone is None:
        return None
    if zone == "Z":
        return 0
    if zone == "-00:00":
        raise ValueError(f"offset -00:00 is rejected: {value!r}")
    hours, minutes = int(zone[1:3]), int(zone[4:6])
    if minutes > 59:
        raise ValueError(f"offset minutes must be 00-59: {value!r}")
    offset = (hours * 60 + minutes) * _NS_PER_MINUTE * (-1 if zone[0] == "-" else 1)
    if not _MIN_OFFSET <= offset <= _MAX_OFFSET:
        raise ValueError(f"offset must lie within -12:00 to +14:00: {value!r}")
    return offset


def _check_partial_time(value: str) -> str:
    _parse(value)
    return value


def _check_zoned_timestamp(value: str) -> str:
    parsed = _parse(value)
    if not parsed.timestamp or parsed.offset is None:
        raise ValueError(f"system_time requires a zoned timestamp: {value!r}")
    return value


def _null_is_false(value: object) -> object:
    return False if value is None else value


PartialTime = Annotated[StrictStr, AfterValidator(_check_partial_time)]
"""One of the five §7 instant forms, kept verbatim (ADR-0021 BI, BO)."""

ZonedTimestamp = Annotated[StrictStr, AfterValidator(_check_zoned_timestamp)]
"""A zoned timestamp, strict string, kept verbatim (ADR-0021 BE, CA)."""

Flag = Annotated[StrictBool, BeforeValidator(_null_is_false)]
"""A boolean flag; null reads as false (ADR-0021 BD, AD13, AD14)."""


# --- Order (ADR-0021 BF, BH, BP, BR, BS, BV, BZ, CE, CF, CG, CJ, CK) ---------


@dataclass(frozen=True)
class _Constraint:
    """A value used as a lower or an upper constraint (side set by position)."""

    value: str
    exclusive: bool = False


@dataclass(frozen=True)
class OffsetInterval:
    """UTC offsets (ns) for which a pair of constraints can both hold.

    ``None`` ends are unbounded; ``closed`` says whether finite ends are
    included. ``empty`` means no offset works.
    """

    lo: int | None = None
    hi: int | None = None
    closed: bool = True
    empty: bool = False

    def meets_offset_range(self) -> bool:
        """Whether some offset in -12:00 to +14:00 lies in this interval.

        `_offsets` sets at most one finite end, so each end is tested alone.
        """
        if self.empty:
            return False
        if self.lo is not None and not (
            self.lo <= _MAX_OFFSET if self.closed else self.lo < _MAX_OFFSET
        ):
            return False
        return self.hi is None or (
            self.hi >= _MIN_OFFSET if self.closed else self.hi > _MIN_OFFSET
        )


def _lower_edge(c: _Constraint) -> tuple[_Instant, int, bool]:
    """The instant x must be at or after (or strictly after, if True)."""
    v = _parse(c.value)
    if not c.exclusive:
        return v, v.lo, False
    return (v, v.lo, True) if v.point else (v, v.hi, False)


def _upper_edge(c: _Constraint) -> tuple[_Instant, int, bool]:
    """The instant x must be at or before (or strictly before, if True)."""
    v = _parse(c.value)
    if c.exclusive:
        return v, v.lo, True
    return (v, v.lo, False) if v.point else (v, v.hi, True)


def _offsets(lower: _Constraint, upper: _Constraint) -> OffsetInterval:
    """Offsets of the zoneless value at which some instant meets both constraints.

    Two zoned values, or two zoneless ones (wall clock, CK), do not depend on
    the offset, so the result is every offset or none. A zoneless value
    against a zoned one gives a half-line of its unknown offset ``o``.
    """
    lv, lo, lo_strict = _lower_edge(lower)
    uv, hi, hi_strict = _upper_edge(upper)
    closed = not (lo_strict or hi_strict)
    if (lv.offset is None) == (uv.offset is None):
        gap = (hi - (uv.offset or 0)) - (lo - (lv.offset or 0))
        return OffsetInterval(empty=not (gap > 0 or (gap == 0 and closed)))
    if lv.offset is None:
        # lo - o <= hi - uv.offset  <=>  o >= lo - (hi - uv.offset)
        assert uv.offset is not None
        return OffsetInterval(lo=lo - (hi - uv.offset), closed=closed)
    # lo - lv.offset <= hi - o  <=>  o <= hi - (lo - lv.offset)
    return OffsetInterval(hi=hi - (lo - lv.offset), closed=closed)


def _check_pairs(
    lowers: list[_Constraint], uppers: list[_Constraint], what: str
) -> None:
    for lower in lowers:
        for upper in uppers:
            if not _offsets(lower, upper).meets_offset_range():
                raise ValueError(
                    f"{what}: {lower.value!r} cannot precede {upper.value!r} (§7 Order)"
                )


def _nominal(value: str | None, approximate: bool) -> list[_Constraint]:
    return [] if value is None or approximate else [_Constraint(value)]


# --- Models -------------------------------------------------------------------


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class UncertaintyPart(_Frozen):
    """Bounds on one endpoint (ADR-0021 AD10, BB, BJ, CL)."""

    earliest: PartialTime | None = None
    latest: PartialTime | None = None
    earliest_exclusive: Flag = False
    latest_exclusive: Flag = False
    earliest_approximate: Flag = False
    latest_approximate: Flag = False

    @model_validator(mode="after")
    def _closure(self) -> Self:
        if self.earliest is None and self.latest is None:
            raise ValueError("an uncertainty part has at least one bound (BD)")
        if self.earliest is None and (
            self.earliest_exclusive or self.earliest_approximate
        ):
            raise ValueError("an earliest flag is set without `earliest` (BD, CL)")
        if self.latest is None and (self.latest_exclusive or self.latest_approximate):
            raise ValueError("a latest flag is set without `latest` (BD, CL)")
        return self

    def lowers(self) -> list[_Constraint]:
        if self.earliest is None or self.earliest_approximate:
            return []
        return [_Constraint(self.earliest, self.earliest_exclusive)]

    def uppers(self) -> list[_Constraint]:
        if self.latest is None or self.latest_approximate:
            return []
        return [_Constraint(self.latest, self.latest_exclusive)]


class Uncertainty(_Frozen):
    """Per-endpoint uncertainty (ADR-0021 AD10, AD12)."""

    start: UncertaintyPart | None = None
    end: UncertaintyPart | None = None

    @model_validator(mode="after")
    def _closure(self) -> Self:
        if self.start is None and self.end is None:
            raise ValueError("an uncertainty has at least one part (BD)")
        return self


class _Interval(_Frozen):
    """Shared shape and checks of `event_time` and `observation_time`."""

    start: PartialTime | None = None
    end: PartialTime | None = None
    instant: Flag = False
    start_approximate: Flag = False
    end_approximate: Flag = False
    uncertainty: Uncertainty | None = None

    def _start_side(self) -> tuple[list[_Constraint], list[_Constraint]]:
        lowers = _nominal(self.start, self.start_approximate)
        uppers = list(lowers)
        part = self.uncertainty.start if self.uncertainty else None
        if part is not None:
            lowers += part.lowers()
            uppers += part.uppers()
        return lowers, uppers

    def _end_side(self) -> tuple[list[_Constraint], list[_Constraint]]:
        lowers = _nominal(self.end, self.end_approximate)
        uppers = list(lowers)
        part = self.uncertainty.end if self.uncertainty else None
        if part is not None:
            lowers += part.lowers()
            uppers += part.uppers()
        return lowers, uppers

    def _check_interval(self, acquisition: list[_Constraint]) -> None:
        if self.start is None and self.start_approximate:
            raise ValueError("`start_approximate` is set without `start` (CL)")
        if self.end is None and self.end_approximate:
            raise ValueError("`end_approximate` is set without `end` (CL)")
        if self.instant and (
            self.end is not None or (self.uncertainty and self.uncertainty.end)
        ):
            raise ValueError("an instant has no `end` or `uncertainty.end` (AD13)")
        start_lo, start_hi = self._start_side()
        end_lo, end_hi = self._end_side()
        _check_pairs(start_lo, start_hi, "start")
        _check_pairs(end_lo, end_hi, "end")
        _check_pairs(start_lo, end_hi, "start/end")
        if self.instant:
            # CF: the acquisition is the same moment as `start`, both directions.
            _check_pairs(start_lo, acquisition, "acquisition_time (CF)")
            _check_pairs(acquisition, start_hi, "acquisition_time (CF)")
        else:
            _check_pairs(start_lo, acquisition, "acquisition_time (BV)")
            _check_pairs(acquisition, end_hi, "acquisition_time (BV)")


class EventTime(_Interval):
    """`temporal.event_time` (registry §7)."""

    precision: StrictStr | None = None

    @model_validator(mode="after")
    def _order(self) -> Self:
        self._check_interval([])
        return self


class ObservationTime(_Interval):
    """`temporal.observation_time` (registry §7)."""

    acquisition_time: PartialTime | None = None
    acquisition_approximate: Flag = False

    @model_validator(mode="after")
    def _order(self) -> Self:
        if self.acquisition_time is None and self.acquisition_approximate:
            raise ValueError(
                "`acquisition_approximate` is set without `acquisition_time` (CL)"
            )
        self._check_interval(
            _nominal(self.acquisition_time, self.acquisition_approximate)
        )
        return self


class ValidTime(_Frozen):
    """`temporal.valid_time` (registry §7). Keys are `from` and `to` only."""

    # Only the registry keys `from`/`to` are accepted or emitted (FP3 key closure).
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        validate_by_alias=True,
        validate_by_name=False,
        serialize_by_alias=True,
    )

    valid_from: PartialTime | None = Field(None, alias="from")
    to: PartialTime | None = None
    from_approximate: Flag = False
    to_approximate: Flag = False

    @model_validator(mode="after")
    def _order(self) -> Self:
        if self.valid_from is None and self.from_approximate:
            raise ValueError("`from_approximate` is set without `from` (CL)")
        if self.to is None and self.to_approximate:
            raise ValueError("`to_approximate` is set without `to` (CL)")
        _check_pairs(
            _nominal(self.valid_from, self.from_approximate),
            _nominal(self.to, self.to_approximate),
            "from/to",
        )
        return self


class SystemTime(_Frozen):
    """`temporal.system_time` (registry §7; ADR-0021 BE, BX, CA)."""

    created_at: ZonedTimestamp | None = None
    updated_at: ZonedTimestamp | None = None
    superseded_at: ZonedTimestamp | None = None

    @model_validator(mode="after")
    def _order(self) -> Self:
        if self.created_at is not None and self.updated_at is not None:
            _check_pairs(
                [_Constraint(self.created_at)],
                [_Constraint(self.updated_at)],
                "created_at/updated_at (BX)",
            )
        return self


class Temporal(_Frozen):
    """The registry §7 `temporal` block. Dimensions are not cross-checked."""

    event_time: EventTime | None = None
    observation_time: ObservationTime | None = None
    valid_time: ValidTime | None = None
    system_time: SystemTime | None = None


__all__ = [
    "EventTime",
    "ObservationTime",
    "OffsetInterval",
    "PartialTime",
    "SystemTime",
    "Temporal",
    "Uncertainty",
    "UncertaintyPart",
    "ValidTime",
    "ZonedTimestamp",
]
