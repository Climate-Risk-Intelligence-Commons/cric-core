"""Tests for `cric_core.temporal`: one test per ADR-0021 negative-test row.

See `decisions/0021-freeze-point-3-event-time-uncertainty.md` (negative-test
table) and registry §7. The two-Claim row is deferred to the `Claim` work
(ruling BY); the inferred-interval lineage half lands with `CRICObject` (CH).
"""

import pytest
from pydantic import ValidationError

from cric_core.temporal import Temporal


def ok(raw):
    return Temporal.model_validate(raw)


def bad(raw, match=None):
    with pytest.raises(ValidationError, match=match):
        Temporal.model_validate(raw)


ORDER = "§7 Order"
CF = r"acquisition_time \(CF\)"


def bad_order(raw):
    bad(raw, match=ORDER)


def bad_cf(raw):
    bad(raw, match=CF)


def test_year_only_event_is_kept_verbatim():
    assert ok({"event_time": {"start": "1994"}}).event_time.start == "1994"


def test_month_only_observation_is_kept_verbatim():
    assert (
        ok({"observation_time": {"start": "2002-08"}}).observation_time.start
        == "2002-08"
    )


def test_date_only_valid_time_is_kept_verbatim_with_from_alias():
    t = ok({"valid_time": {"from": "2002-08-14", "to": "2002-08-14"}})
    assert t.model_dump(by_alias=True, exclude_defaults=True)["valid_time"] == {
        "from": "2002-08-14",
        "to": "2002-08-14",
    }


def test_local_time_is_kept_verbatim():
    assert (
        ok({"event_time": {"start": "1994-08-03T10:30:00"}}).event_time.start
        == "1994-08-03T10:30:00"
    )


def test_acquisition_known_between_two_dates_is_separate_from_event_time():  # AD12, AD13
    t = ok(
        {
            "event_time": {"start": "2002-08-09"},
            "observation_time": {
                "instant": True,
                "uncertainty": {
                    "start": {"earliest": "2002-08-10", "latest": "2002-08-14"}
                },
            },
        }
    )
    assert t.event_time.start == "2002-08-09"
    assert t.observation_time.instant is True
    assert t.observation_time.uncertainty.start.earliest == "2002-08-10"


@pytest.mark.parametrize("block", ["event_time", "observation_time"])
def test_onset_only_instant_and_instant_with_an_end(block):  # AD13
    onset = ok({block: {"start": "1994-08-03"}})
    assert getattr(onset, block).instant is False and getattr(onset, block).end is None
    assert (
        getattr(ok({block: {"start": "1994-08-03", "instant": True}}), block).instant
        is True
    )
    bad({block: {"start": "1994-08-03", "instant": True, "end": "1994-08-04"}})
    bad(
        {
            block: {
                "start": "1994-08-03",
                "instant": True,
                "uncertainty": {"end": {"earliest": "1994-08-04"}},
            }
        }
    )


def test_about_august_1994_is_flagged_not_bounded():  # AD14, TEO :121
    t = ok({"event_time": {"start": "1994-08", "start_approximate": True}})
    assert t.event_time.start == "1994-08" and t.event_time.start_approximate is True
    assert t.event_time.uncertainty is None
    bad({"event_time": {"start_approximate": True}})


def test_inferred_interval_is_bounds_and_no_temporal_inference_field():  # AD14, TEO :122
    t = ok(
        {
            "event_time": {
                "uncertainty": {"start": {"earliest": "1994-07", "latest": "1994-08"}}
            }
        }
    )
    assert t.event_time.uncertainty.start.latest == "1994-08"
    bad(
        {
            "event_time": {
                "inferred": True,
                "uncertainty": {"start": {"earliest": "1994-07", "latest": "1994-08"}},
            }
        }
    )
    # The lineage half lands with the CRICObject slice (CH); see the note after this block.


def test_rainfall_with_uncertain_onset_and_end_is_lossless():
    u = {
        "start": {
            "earliest": "2024-07-01T10:00:00+05:45",
            "latest": "2024-07-01T11:00:00+05:45",
        },
        "end": {
            "earliest": "2024-07-01T14:00:00+05:45",
            "latest": "2024-07-01T15:00:00+05:45",
        },
    }
    t = ok({"event_time": {"uncertainty": u}})
    assert t.model_dump(exclude_defaults=True)["event_time"]["uncertainty"] == u


@pytest.mark.parametrize(
    "u",
    [
        {"start": {"earliest": "1994-07", "latest": "1994-08"}},  # onset only
        {"end": {"earliest": "2024-07-01T14:00:00+05:45"}},  # end only
        {"start": {"latest": "1994-08-03", "latest_exclusive": True}},  # before
        {"start": {"earliest": "1994-08-03", "earliest_exclusive": True}},  # after
        {"start": {"earliest": "1994-08-03", "latest": "1994-08-03"}},  # equality, date
        {
            "start": {"earliest": "1994-08-03T10:30Z", "latest": "1994-08-03T10:30Z"}
        },  # equality, timestamp
        {
            "start": {
                "earliest": "1994-08-03",
                "earliest_exclusive": True,
                "latest": "1994-08-05",
                "latest_exclusive": True,
            }
        },  # 4 August remains
    ],
)
def test_valid_uncertainty(u):
    ok({"event_time": {"uncertainty": u}})


@pytest.mark.parametrize(
    "u",
    [
        {
            "start": {
                "earliest": "1994-08-03",
                "latest": "1994-08-03",
                "latest_exclusive": True,
            }
        },
        {
            "start": {
                "earliest": "1994-08-03",
                "latest": "1994-08-03",
                "earliest_exclusive": True,
            }
        },
        {
            "start": {
                "earliest": "1994-08-03T10:30:00Z",
                "latest": "1994-08-03T10:30:00Z",
                "latest_exclusive": True,
            }
        },
        {
            "start": {
                "earliest": "1994-08-03",
                "earliest_exclusive": True,
                "latest": "1994-08-04",
                "latest_exclusive": True,
            }
        },
    ],
)
def test_empty_part_is_rejected(u):  # BP
    bad_order({"event_time": {"uncertainty": u}})


def test_strict_and_inclusive_bounds_are_distinct_and_null_flag_is_false():
    a = ok({"event_time": {"uncertainty": {"start": {"latest": "1994-08-03"}}}})
    b = ok(
        {
            "event_time": {
                "uncertainty": {
                    "start": {"latest": "1994-08-03", "latest_exclusive": True}
                }
            }
        }
    )
    c = ok(
        {
            "event_time": {
                "uncertainty": {
                    "start": {"latest": "1994-08-03", "latest_exclusive": None}
                }
            }
        }
    )
    assert a != b and a == c


def test_orphan_exclusive_flag_is_rejected():  # BD
    bad(
        {
            "event_time": {
                "uncertainty": {
                    "start": {"latest": "1994-08-03", "earliest_exclusive": True}
                }
            }
        }
    )


@pytest.mark.parametrize(
    "block,raw,valid",
    [
        ("event_time", {"start": "1994-08-03", "end": "1994-08-04"}, True),  # adjacent
        ("event_time", {"start": "1994-08-04", "end": "1994-08-03"}, False),
        (
            "event_time",
            {"start": "1994-08-03T23:59:59", "end": "1994-08-03"},
            True,
        ),  # mixed zoneless
        ("event_time", {"start": "1994-08-04T00:00:00", "end": "1994-08-03"}, False),
        (
            "event_time",
            {"start": "1994-08-03", "end": "1994-08-02T10:00:00Z"},
            True,
        ),  # offset extremes
        ("event_time", {"start": "1994-08-03", "end": "1994-08-02T09:59:59Z"}, False),
        ("event_time", {"start": "1994-08-04T11:59:59Z", "end": "1994-08-03"}, True),
        ("event_time", {"start": "1994-08-04T12:00:00Z", "end": "1994-08-03"}, False),
        ("observation_time", {"start": "1994-08-04", "end": "1994-08-03"}, False),
        ("valid_time", {"from": "1994-08-04", "to": "1994-08-03"}, False),
    ],
)
def test_ordering(block, raw, valid):  # BF, BH
    (ok if valid else bad_order)({block: raw})


def test_offsets_per_side():  # CG: start side about -02:00, end side about -04:00
    ok(
        {
            "event_time": {
                "start": "2024-07-01T10:00",
                "end": "2024-07-01T11:00",
                "uncertainty": {
                    "start": {
                        "earliest": "2024-07-01T12:00Z",
                        "latest": "2024-07-01T12:00Z",
                    },
                    "end": {
                        "earliest": "2024-07-01T15:00Z",
                        "latest": "2024-07-01T15:00Z",
                    },
                },
            }
        }
    )


@pytest.mark.parametrize(
    "end,valid", [("2024-07-01T11:30:00Z", False), ("2024-07-01T12:30:00Z", True)]
)
def test_local_start_with_zoned_bounds_against_zoned_end(
    end, valid
):  # CJ: BR's direct zoned check
    (ok if valid else bad_order)(
        {
            "event_time": {
                "start": "2024-07-01T10:00:00",
                "end": end,
                "uncertainty": {
                    "start": {
                        "earliest": "2024-07-01T12:00:00Z",
                        "latest": "2024-07-01T12:00:00Z",
                    }
                },
            }
        }
    )


@pytest.mark.parametrize("flag,valid", [(True, True), (False, False)])
def test_approximate_values_are_never_hard_limits(flag, valid):  # CE
    (ok if valid else bad_order)(
        {
            "event_time": {
                "start": "1994-08",
                "start_approximate": flag,
                "end": "1994-09-01",
                "uncertainty": {"start": {"earliest": "1994-09-01"}},
            }
        }
    )
    (ok if valid else bad_order)(
        {
            "event_time": {
                "start": "1994-09-02",  # bound at a month edge
                "uncertainty": {
                    "start": {"latest": "1994-09-01", "latest_approximate": flag}
                },
            }
        }
    )


@pytest.mark.parametrize("start,valid", [("1994-08-25", True), ("1994-08-05", False)])
def test_exact_bound_still_limits_beside_an_approximate_one(start, valid):  # CL
    (ok if valid else bad_order)(
        {
            "event_time": {
                "start": start,
                "uncertainty": {
                    "start": {
                        "earliest": "1994-08-10",
                        "latest": "1994-08-20",
                        "latest_approximate": True,
                    }
                },
            }
        }
    )


@pytest.mark.parametrize(
    "block,raw",
    [
        ("valid_time", {"from_approximate": True}),
        ("observation_time", {"acquisition_approximate": True}),
        (
            "event_time",
            {
                "uncertainty": {
                    "start": {"earliest": "1994-08-10", "latest_approximate": True}
                }
            },
        ),
    ],
)
def test_orphan_approximate_flag_is_rejected(block, raw):  # CL
    bad({block: raw})


@pytest.mark.parametrize(
    "ot,valid",
    [
        (
            {
                "start": "2002-08-10T10:00:00Z",
                "acquisition_time": "2002-08-20T10:00:00Z",
            },
            False,
        ),
        (
            {
                "uncertainty": {
                    "start": {
                        "earliest": "2002-08-10T10:00:00Z",
                        "latest": "2002-08-10T10:00:00Z",
                    }
                },
                "acquisition_time": "2002-08-20T10:00:00Z",
            },
            False,
        ),
        ({"start": "2002-08", "acquisition_time": "2002-08-12"}, True),
        (
            {
                "start": "2002-08",
                "uncertainty": {
                    "start": {"earliest": "2002-08-10", "latest": "2002-08-14"}
                },
                "acquisition_time": "2002-08-12",
            },
            True,
        ),
    ],
)
def test_instant_acquisition_is_the_same_moment(ot, valid):  # CF
    (ok if valid else bad_cf)({"observation_time": {"instant": True, **ot}})


@pytest.mark.parametrize(
    "et,valid",
    [
        (
            {
                "uncertainty": {
                    "start": {"earliest": "2024-08-10"},
                    "end": {"latest": "2024-08-05"},
                }
            },
            False,
        ),
        (
            {
                "uncertainty": {
                    "start": {"earliest": "2024-08-01", "latest": "2024-08-06"},
                    "end": {"latest": "2024-08-05"},
                }
            },
            True,
        ),
    ],
)
def test_joint_endpoints(et, valid):  # BR
    (ok if valid else bad_order)({"event_time": et})


@pytest.mark.parametrize(
    "et,valid",
    [
        (
            {"start": "1994-08-10", "uncertainty": {"start": {"latest": "1994-08-03"}}},
            False,
        ),
        (
            {"start": "1994-08", "uncertainty": {"start": {"earliest": "1994-08-15"}}},
            True,
        ),
    ],
)
def test_nominal_overlaps_its_bounds(et, valid):  # BS
    (ok if valid else bad_order)({"event_time": et})


@pytest.mark.parametrize("v", ["1994-08-03T10:30", "1994-08-03T10:30Z"])
def test_seconds_are_optional(v):  # BO
    assert ok({"event_time": {"start": v}}).event_time.start == v


@pytest.mark.parametrize(
    "v",
    [
        "1994-8",
        "1994-08-3",
        "1995-02-29",
        "1994-08-03T24:00:00Z",
        "1994-08-03T10:30:00+15:00",
        "1994-08-03 10:30:00",
        "1994-08-03T10:30.5",
        "1994-08-03T10:30-00:00",
        "0000",
        " 1994",
        "1994-08-03T10:30:00+14:01",
        "1994-08-03T10:30:00-12:01",
        "1994-13",
        "1994\n",
    ],
)
def test_grammar_rejections(v):  # BI, BO
    bad({"event_time": {"start": v}})


@pytest.mark.parametrize("acq,valid", [("2002-08-20", False), ("2002-08-12", True)])
def test_acquisition_time_lies_within_the_observation(acq, valid):  # BV
    (ok if valid else bad_order)(
        {
            "observation_time": {
                "start": "2002-08-10",
                "end": "2002-08-14",
                "acquisition_time": acq,
            }
        }
    )


def test_system_time_created_at_not_after_updated_at():  # BX
    bad_order(
        {
            "system_time": {
                "created_at": "2024-10-02T00:00:00Z",
                "updated_at": "2024-10-01T00:00:00Z",
            }
        }
    )


def test_system_time_must_be_zoned():  # BE
    bad({"system_time": {"created_at": "1994-08-03T10:30:00"}})


def test_system_time_is_a_verbatim_strict_string():  # CA
    bad({"system_time": {"created_at": 1704067200}})
    t = ok({"system_time": {"created_at": "2024-01-01T00:00Z"}})
    assert t.system_time.created_at == "2024-01-01T00:00Z"
    assert t.model_dump(exclude_none=True)["system_time"] == {
        "created_at": "2024-01-01T00:00Z"
    }


@pytest.mark.parametrize(
    "u",
    [
        {},
        {"start": {}},
        {"start": {"earliest": None}},
        {"start": {"earliest": "1994", "note": "x"}},
    ],
)
def test_uncertainty_closure(u):  # BD
    bad({"event_time": {"uncertainty": u}})


def test_omission_asserts_nothing():  # TEO :123, BM
    ok({"event_time": {"uncertainty": None}})
    assert ok({"valid_time": {"from": "2002-08-14"}}).valid_time.to is None


@pytest.mark.parametrize(
    "block,raw",
    [
        ("valid_time", {"open_ended": True}),  # ADR-0016 exclusion 1
        ("observation_time", {"precision": "day"}),  # ADR-0016 exclusion 2
    ],
)
def test_adr_0016_excluded_fields_are_rejected(block, raw):
    bad({block: raw})


def test_precision_is_an_unvalidated_string_pending_d33():
    assert ok({"event_time": {"precision": "season"}}).event_time.precision == "season"


@pytest.mark.parametrize(
    "v",
    [
        "0001",
        "9999-12",
        "9999-12-31T23:59:59.999999999+14:00",
        "1996-02-29",
        "1994-08-03T10:30:00-12:00",
        "1994-08-03T10:30:00+00:00",
    ],
)
def test_grammar_boundaries_are_accepted_verbatim(v):  # BI, BO: edges of the ranges
    assert ok({"event_time": {"start": v}}).event_time.start == v


def test_valid_time_accepts_and_emits_only_registry_keys():  # FP3 key closure
    bad({"valid_time": {"valid_from": "2002-08-14"}})
    t = ok({"valid_time": {"from": "2002-08-14"}})
    assert t.model_dump(exclude_defaults=True)["valid_time"] == {"from": "2002-08-14"}
    assert "valid_from" not in t.model_dump()["valid_time"]


def test_precision_is_a_strict_string():
    bad({"event_time": {"precision": 7}})


def test_system_time_minute_value_covers_its_minute():  # BX, §7 Periods
    t = ok(
        {
            "system_time": {
                "created_at": "2024-10-01T10:30:30Z",
                "updated_at": "2024-10-01T10:30Z",
            }
        }
    )
    assert t.system_time.updated_at == "2024-10-01T10:30Z"


def test_superseded_at_has_no_order_check():  # §7 states none
    ok(
        {
            "system_time": {
                "created_at": "2024-10-02T00:00:00Z",
                "updated_at": "2024-10-03T00:00:00Z",
                "superseded_at": "2024-10-01T00:00:00Z",
            }
        }
    )


@pytest.mark.parametrize("acq", ["2002-08-09T10:00:00Z", "2002-08-11T10:00:00Z"])
def test_instant_acquisition_is_rejected_before_and_after_start(acq):  # CF
    bad_cf(
        {
            "observation_time": {
                "instant": True,
                "start": "2002-08-10T10:00:00Z",
                "acquisition_time": acq,
            }
        }
    )
