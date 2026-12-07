"""Tests for `cric_core.type_registry`: the stored core type map.

ADR-0004 decisions 5-6 and ADR-0020 decision 4 / 4a: a type segment resolves
through stored values, never by deriving snake_case from a class name.
"""

import pytest

from cric_core.identifiers import CricId
from cric_core.type_registry import (
    CORE_ID_SEGMENTS,
    CORE_TYPE_SPECS,
    TypeRegistryError,
    TypeSpec,
    check_id_for_type,
    extension_type,
    validate_type_specs,
)

ULID = "01HZY3K7Q8M2N4P6R8T0V2W4X8"

# ADR-0020 4a, written out by hand: the oracle the stored map must equal.
EXPECTED = {
    "Entity": "entity",
    "Event": "event",
    "Observation": "observation",
    "StateSnapshot": "state_snapshot",
    "Claim": "claim",
    "Evidence": "evidence",
    "Assessment": "assessment",
    "Source": "source",
    "Dataset": "dataset",
    "DatasetVersion": "dataset_version",
    "DataAsset": "data_asset",
    "Licence": "licence",
    "Workflow": "workflow",
    "TraversalProfile": "traversal_profile",
    "Agent": "agent",
    "AgentRun": "agent_run",
    "Toolset": "toolset",
    "Model": "model",
    "ModelRun": "model_run",
    "TrainingRun": "training_run",
    "EvaluationRun": "evaluation_run",
    "TrainingSample": "training_sample",
    "Label": "label",
    "FeatureSet": "feature_set",
    "Prediction": "prediction",
    "ContextSubgraph": "context_subgraph",
    "ContextPack": "context_pack",
    "ReviewRequest": "review_request",
    "ReviewDecision": "review_decision",
    "OntologyProposal": "ontology_proposal",
    "MigrationRecord": "migration_record",
    "ProvenanceRecord": "provenance_record",
    "QualityAssessment": "quality_assessment",
    "UncertaintyAssessment": "uncertainty_assessment",
}

GLACIAL_LAKE = ("GlacialLake", TypeSpec("glacial_lake", "cryosphere"))


def cid(namespace, segment):
    return CricId.parse(f"CRIC:{namespace}:{segment}:{ULID}")


def test_core_map_is_exactly_the_34_stored_pairs():
    assert len(EXPECTED) == 34
    assert {k: v.id_segment for k, v in CORE_TYPE_SPECS.items()} == EXPECTED
    assert dict(CORE_TYPE_SPECS) == {k: TypeSpec(v) for k, v in EXPECTED.items()}
    assert all(spec.namespace is None for spec in CORE_TYPE_SPECS.values())
    assert CORE_TYPE_SPECS["Source"].id_segment == "source"


def test_cricobject_and_roots_have_no_entry():
    # ADR-0020 4a: CRICObject and the five registry §3 roots get no entry.
    for name in (
        "CRICObject",
        "KnowledgeObject",
        "ResourceObject",
        "ComputationalObject",
        "GovernanceObject",
        "QualityObject",
    ):
        assert name not in CORE_TYPE_SPECS


def test_core_id_segments():
    assert frozenset(EXPECTED.values()) == CORE_ID_SEGMENTS


def test_core_map_is_read_only():
    with pytest.raises(TypeError):
        CORE_TYPE_SPECS["Glacier"] = TypeSpec("glacier")  # type: ignore[index]


def test_extension_type_returns_pair():
    assert extension_type("GlacialLake", "cryosphere", "glacial_lake") == GLACIAL_LAKE


def test_extension_type_rejects_core_name():
    with pytest.raises(TypeRegistryError, match="core type"):
        extension_type("Event", "flood", "flood_event")


def test_extension_type_rejects_reserved_core_segment():
    with pytest.raises(TypeRegistryError, match="reserved"):
        extension_type("FloodSource", "flood", "source")


@pytest.mark.parametrize(
    ("namespace", "segment", "field"),
    [
        ("Cryosphere", "glacial_lake", "namespace"),
        ("1cryo", "glacial_lake", "namespace"),
        ("", "glacial_lake", "namespace"),
        ("cryosphere", "GlacialLake", "id_segment"),
        ("cryosphere", "glacial-lake", "id_segment"),
        ("cryosphere", "glacial_lake\n", "id_segment"),
    ],
)
def test_extension_type_rejects_bad_pattern(namespace, segment, field):
    with pytest.raises(TypeRegistryError, match=field):
        extension_type("GlacialLake", namespace, segment)


def test_type_registry_error_is_value_error():
    assert issubclass(TypeRegistryError, ValueError)


def test_check_core_type_in_any_namespace():
    check_id_for_type(cid("core", "source"), "Source", CORE_TYPE_SPECS)
    check_id_for_type(cid("flood", "source"), "Source", CORE_TYPE_SPECS)


def test_check_core_type_wrong_segment():
    with pytest.raises(TypeRegistryError, match="'claim'"):
        check_id_for_type(cid("core", "claim"), "Observation", CORE_TYPE_SPECS)


def test_check_extension_type():
    specs = {**CORE_TYPE_SPECS, GLACIAL_LAKE[0]: GLACIAL_LAKE[1]}
    check_id_for_type(cid("cryosphere", "glacial_lake"), "GlacialLake", specs)
    with pytest.raises(TypeRegistryError, match="namespace"):
        check_id_for_type(cid("glof", "glacial_lake"), "GlacialLake", specs)
    with pytest.raises(TypeRegistryError, match="'lake'"):
        check_id_for_type(cid("cryosphere", "lake"), "GlacialLake", specs)


def test_check_unknown_type_fails():
    with pytest.raises(TypeRegistryError, match="unknown type"):
        check_id_for_type(cid("core", "glacier"), "Glacier", CORE_TYPE_SPECS)


# --- validate_type_specs (whole-map check) --------------------------------


def test_validate_type_specs_freezes():
    specs = validate_type_specs({**CORE_TYPE_SPECS, GLACIAL_LAKE[0]: GLACIAL_LAKE[1]})
    assert specs[GLACIAL_LAKE[0]] == GLACIAL_LAKE[1]
    with pytest.raises(TypeError):
        specs["Pond"] = TypeSpec("pond", "cryosphere")  # type: ignore[index]


def test_validate_type_specs_missing_core_entry():
    specs = {k: v for k, v in CORE_TYPE_SPECS.items() if k != "Claim"}
    with pytest.raises(TypeRegistryError, match="core type 'Claim'"):
        validate_type_specs(specs)


def test_validate_type_specs_core_rebind():
    with pytest.raises(TypeRegistryError, match="core type 'Claim'"):
        validate_type_specs({**CORE_TYPE_SPECS, "Claim": TypeSpec("source")})


def test_validate_type_specs_non_core_without_namespace():
    with pytest.raises(TypeRegistryError, match="no namespace"):
        validate_type_specs({**CORE_TYPE_SPECS, "Glacier": TypeSpec("glacier")})


def test_validate_type_specs_core_segment():
    with pytest.raises(TypeRegistryError, match="reserved"):
        validate_type_specs({**CORE_TYPE_SPECS, "FloodThing": TypeSpec("event", "flood")})


def test_validate_type_specs_bad_pattern():
    with pytest.raises(TypeRegistryError, match="must match"):
        validate_type_specs({**CORE_TYPE_SPECS, "Lake": TypeSpec("Lake", "cryo")})


def test_validate_type_specs_duplicate_pair():
    with pytest.raises(TypeRegistryError, match="share namespace/segment"):
        validate_type_specs(
            {
                **CORE_TYPE_SPECS,
                **dict(
                    [
                        extension_type("Lake", "cryo", "lake"),
                        extension_type("Pond", "cryo", "lake"),
                    ]
                ),
            }
        )
