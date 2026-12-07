"""Tests for the canonical CRIC identifier type (Freeze Point 1).

Grammar: ``CRIC:<namespace>:<type>:<ulid>``. See ADR-0004 and ADR-0020.
"""

import dataclasses

import pytest

from cric_core.identifiers import CORE_NAMESPACES, CricId, InvalidCricId

VALID_ULID = "01M170K23J3NSDPPZTZQ546JAE"


def test_parses_valid_canonical_id():
    result = CricId.parse(f"CRIC:core:claim:{VALID_ULID}")

    assert result.namespace == "core"
    assert result.type == "claim"
    assert result.ulid == VALID_ULID


CORE = [
    "core",
    "knowledge",
    "data",
    "ingest",
    "models",
    "agents",
    "api",
    "ui",
    "docs",
    "review",
]


@pytest.mark.parametrize("ns", CORE)
def test_core_namespaces_parse_and_are_not_domain(ns):
    assert CricId.parse(f"CRIC:{ns}:claim:{VALID_ULID}").is_domain_namespace is False


@pytest.mark.parametrize("ns", ["cryosphere", "glof", "flood", "heat_stress"])
def test_any_wellformed_non_core_namespace_is_a_domain(ns):
    # ADR-0020: domain namespaces are open. `flood` is the negative test --
    # a domain core has never heard of parses with no change to core.
    assert CricId.parse(f"CRIC:{ns}:event:{VALID_ULID}").is_domain_namespace is True


@pytest.mark.parametrize("ns", ["Flood", "1flood", "flo-od", "flo od", "", "flöod"])
def test_malformed_namespace_is_rejected(ns):
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:{ns}:event:{VALID_ULID}")


def test_namespace_with_trailing_newline_is_rejected():
    # `$` matches before a trailing newline; the namespace check must not.
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:flood\n:event:{VALID_ULID}")


def test_type_with_trailing_newline_is_rejected():
    # Controller ruling AJ: `$` matches before a trailing newline.
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:flood:event\n:{VALID_ULID}")


def test_ulid_with_trailing_newline_is_rejected():
    # Controller ruling AJ: the last segment must not end in "\n".
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:flood:event:{VALID_ULID}\n")


def test_domain_namespace_source_id_is_a_domain_id():
    # Controller ruling AG: a type segment names a type globally, so
    # `source` here is the core Source type, in a domain namespace.
    result = CricId.parse(f"CRIC:flood:source:{VALID_ULID}")

    assert result.type == "source"
    assert result.is_domain_namespace is True


def test_same_non_core_segment_in_two_domains_is_two_ids():
    # Controller ruling AL: a non-core type segment resolves by the pair
    # (namespace, segment), so flood's and heat's `flood_extent` are two
    # distinct types. The parser accepts both; resolution is the registry's.
    flood = CricId.parse(f"CRIC:flood:flood_extent:{VALID_ULID}")
    heat = CricId.parse(f"CRIC:heat:flood_extent:{VALID_ULID}")

    assert flood.is_domain_namespace and heat.is_domain_namespace
    assert flood.type == heat.type
    assert flood != heat


def test_core_type_segment_under_a_domain_namespace_keeps_its_segment():
    # Controller rulings AL, AM: `event` is a reserved core segment, so
    # `CRIC:flood:event:...` is the core Event type in the flood namespace.
    result = CricId.parse(f"CRIC:flood:event:{VALID_ULID}")

    assert result.is_domain_namespace is True
    assert result.type == "event"


def test_domain_segment_in_use_blocks_a_later_core_segment():
    # Controller ruling AO, documented negative case: flood has minted
    # `hazard_index`, so a later core `HazardIndex` must pick another
    # segment. Governance enforces this (the migration ADR searches every
    # namespace); the parser cannot. This pins only the parse side.
    result = CricId.parse(f"CRIC:flood:hazard_index:{VALID_ULID}")

    assert result.is_domain_namespace is True
    assert result.type == "hazard_index"


def test_non_core_segment_in_a_core_namespace_is_core_owned():
    # Controller ruling AP: (knowledge, experimental_kind) resolves by the
    # pair and is owned by the core namespace's owner, the Core Maintainer.
    result = CricId.parse(f"CRIC:knowledge:experimental_kind:{VALID_ULID}")

    assert result.is_domain_namespace is False
    assert result.type == "experimental_kind"


def test_error_messages_do_not_print_anchored_patterns():
    for bad in (f"CRIC:Flood:event:{VALID_ULID}", f"CRIC:flood:Event:{VALID_ULID}"):
        with pytest.raises(InvalidCricId) as excinfo:
            CricId.parse(bad)
        assert "^" not in str(excinfo.value) and "$" not in str(excinfo.value)


def test_core_set_is_pinned_and_flood_is_a_domain():
    # Controller ruling AH: a minted ID's classification never changes, and
    # a stem in domain use can never join core. This pins the set; the real
    # guarantee is governance (a migration ADR that checks the namespace
    # registry first), not this test.
    assert "flood" not in CORE_NAMESPACES
    assert CricId.parse(f"CRIC:flood:event:{VALID_ULID}").is_domain_namespace is True
    assert len(CORE_NAMESPACES) == 10


def test_parser_accepts_core_namespace_from_any_caller():
    # Controller ruling AI, negative scenario: a domain repository minting
    # under `core` is syntactically valid. The parser accepts it; refusing
    # it is the job of registration and review, not of this parser.
    result = CricId.parse(f"CRIC:core:claim:{VALID_ULID}")

    assert result.is_domain_namespace is False


def test_core_namespaces_constant_is_exactly_the_ten_stems():
    assert CORE_NAMESPACES == frozenset(CORE)


def test_parses_registry_worked_example_cryosphere_glacial_lake():
    # Registry §2 / §5 worked example, with the real ULID substituted for
    # the truncated "01J..." placeholder.
    result = CricId.parse(f"CRIC:cryosphere:glacial_lake:{VALID_ULID}")

    assert result.namespace == "cryosphere"
    assert result.type == "glacial_lake"


def test_parses_registry_worked_example_glof_event():
    # Registry §2 / §5 worked example, with the real ULID substituted for
    # the truncated "01J..." placeholder.
    result = CricId.parse(f"CRIC:glof:event:{VALID_ULID}")

    assert result.namespace == "glof"
    assert result.type == "event"


def test_round_trip_str_matches_original_input():
    # Proves serialization does not silently mutate anything (decision 3:
    # byte-exact, no normalisation on read).
    original = f"CRIC:cryosphere:glacial_lake:{VALID_ULID}"

    result = CricId.parse(original)

    assert str(result) == original


def test_lowercase_cric_literal_is_rejected():
    # Decision 3 (case): the literal "CRIC" prefix is fixed-case, no fold on read.
    with pytest.raises(InvalidCricId):
        CricId.parse(f"cric:core:claim:{VALID_ULID}")


def test_uppercase_namespace_is_rejected():
    # Decision 3 (byte-exact case): "Core" fails the lowercase namespace
    # pattern; it is not folded to the core namespace "core".
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:Core:claim:{VALID_ULID}")


def test_uppercase_type_is_rejected():
    # Decision 3 (case): type segment must be lowercase, no fold on read.
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:core:Claim:{VALID_ULID}")


def test_hyphen_in_type_is_rejected():
    # Decision 3 / charset: type is lower-alnum plus "_", not "-".
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:core:glacial-lake:{VALID_ULID}")


def test_short_ulid_is_rejected():
    # Decision 1 (ULID spec): canonical ULIDs are exactly 26 characters.
    with pytest.raises(InvalidCricId):
        CricId.parse("CRIC:core:claim:01ARZ3")


def test_lowercase_encoded_ulid_is_rejected():
    # Decision 3 (byte-exact, NO normalisation on read): a lowercase-encoded
    # ULID is a *different* string, not an equivalent one -- it must be
    # rejected outright, never silently uppercased and accepted.
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:core:claim:{VALID_ULID.lower()}")


def test_ulid_with_excluded_letter_o_is_rejected():
    # Decision 1 (Crockford Base32): the alphabet excludes I, L, O, U.
    # This fixture swaps in "O" (excluded) at a position in the valid ULID.
    bad_ulid = "O1M170K23J3NSDPPZTZQ546JAE"
    assert len(bad_ulid) == 26
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:core:claim:{bad_ulid}")


def test_short_human_facing_form_does_not_parse():
    # Registry §2: "CRIC-LAKE-001" style short IDs are explicitly NOT the
    # canonical form and must not parse as this grammar at all.
    with pytest.raises(InvalidCricId):
        CricId.parse("CRIC-LAKE-001")


def test_empty_namespace_segment_is_rejected():
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC::claim:{VALID_ULID}")


def test_empty_type_segment_is_rejected():
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:core::{VALID_ULID}")


def test_missing_type_segment_is_rejected():
    # Only 3 segments -- type is missing entirely.
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:core:{VALID_ULID}")


def test_extra_segment_is_rejected():
    # 5 segments -- one too many.
    with pytest.raises(InvalidCricId):
        CricId.parse(f"CRIC:core:claim:extra:{VALID_ULID}")


def test_equal_ids_from_identical_strings_are_equal_and_hash_equal():
    # Decision 3: comparison is byte-exact. Python's default string
    # equality already is -- no .lower()/.upper() normalisation anywhere
    # in the comparison path.
    a = CricId.parse(f"CRIC:core:claim:{VALID_ULID}")
    b = CricId.parse(f"CRIC:core:claim:{VALID_ULID}")

    assert a == b
    assert hash(a) == hash(b)


def test_cric_id_is_immutable():
    # Guardrail (the Requirements Analyst's addition): once minted, an ID's segments are
    # immutable. Nothing in this module implies segments can be rewritten.
    result = CricId.parse(f"CRIC:core:claim:{VALID_ULID}")

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.namespace = "glof"
