"""Tests for `cric_core.objects.blocks` (Freeze Point 2, ADR-0019).

Covers ADR-0012 (negative-case values), ADR-0015 (CRS) and ADR-0021 (verbatim
zoned timestamps) as they bite in the object component blocks.
"""

import pytest
from pydantic import ValidationError

from cric_core.knowledge_state import KnowledgeStateStatus, Origin, VerificationMethod
from cric_core.objects.blocks import (
    Confidence,
    EpistemicBlock,
    EpistemicStatus,
    KnowledgeStateBlock,
    NegativeCaseValue,
    ObjectLicensing,
    ProvenancePointer,
    RelationshipEntry,
    SpatialBlock,
    Verification,
)
from cric_core.provenance import LicenceStatus

ID_A = "CRIC:glacier:lake:01M170K23J3NSDPPZTZQ546JAE"
ID_B = "CRIC:source:source:01M170K23J3NSDPPZTZQ546JAF"
SHA = "a" * 64


def rejects(model, **kwargs):
    with pytest.raises(ValidationError):
        model(**kwargs)


# --- valid ---------------------------------------------------------------


def test_confidence_with_scale_and_method():
    c = Confidence(value=4, scale="1_to_5_ordinal", method="expert_assessment")
    assert c.value == 4.0
    assert c.scale == "1_to_5_ordinal"


def test_knowledge_state_block_valid():
    b = KnowledgeStateBlock(
        status="accepted",
        origin="human",
        verification={
            "method": "human_review",
            "verified_by": "reviewer",
            "verified_at": "2024-10-01T00:00Z",
        },
    )
    assert b.status is KnowledgeStateStatus.ACCEPTED
    assert b.origin is Origin.HUMAN
    assert b.verification.method is VerificationMethod.HUMAN_REVIEW


def test_verified_at_kept_verbatim():
    assert (
        Verification(verified_at="2024-10-01T00:00Z").verified_at == "2024-10-01T00:00Z"
    )


def test_licensing_reference_only():
    assert (
        ObjectLicensing(licence="reference_only").licence
        is LicenceStatus.REFERENCE_ONLY
    )


def test_spatial_identity_set():
    s = SpatialBlock(
        geometry_ref="CRIC:glacier:lake:01M170K23J3NSDPPZTZQ546JAE#g",
        centroid=(86.9, 27.9),
        elevation_m=5000,
        basin_ids=["koshi"],
        administrative_units=["Solukhumbu"],
    )
    assert s.crs == "EPSG:4326"
    assert s.basin_ids == ("koshi",)


def test_spatial_inline_point():
    s = SpatialBlock(geometry={"type": "Point", "coordinates": [86.9, 27.9]})
    assert s.geometry["type"] == "Point"


def test_bbox_valid():
    assert SpatialBlock(bbox=(86.0, 27.0, 87.0, 28.0)).bbox == (86.0, 27.0, 87.0, 28.0)


def test_projected_crs_allows_large_coordinates():
    s = SpatialBlock(centroid=(500000.0, 3090000.0), crs="EPSG:32645")
    assert s.centroid == (500000.0, 3090000.0)


def test_relationship_entry_adr_example():
    r = RelationshipEntry.model_validate(
        {
            "predicate": "fed_by",
            "target": ID_A,
            "confidence": 0.9,
            "status": "accepted",
            "source_nodes": [ID_B],
            "valid_time": {"from": "2002-08-14"},
        }
    )
    dumped = r.model_dump(mode="json", by_alias=True)
    assert dumped["valid_time"]["from"] == "2002-08-14"
    assert "valid_from" not in dumped["valid_time"]


def test_provenance_pointer_valid():
    p = ProvenancePointer(
        record_ids=[ID_A], source_nodes=[ID_B], parent_nodes=[ID_A], content_sha256=SHA
    )
    assert p.content_sha256 == SHA


def test_unknown_stays_unknown():
    assert EpistemicBlock(status="unknown").status is EpistemicStatus.UNKNOWN


def test_epistemic_with_confidence_block():
    e = EpistemicBlock(
        status="observed", confidence={"value": 0.8, "scale": "probability"}
    )
    assert e.confidence.scale == "probability"


# --- rejected ------------------------------------------------------------


@pytest.mark.parametrize("bad", ["false", "absent", "not detected"])
def test_epistemic_status_rejects_negative_words(bad):
    rejects(EpistemicBlock, status=bad)


def test_negative_case_false_rejected():
    with pytest.raises(ValueError):
        NegativeCaseValue("false")


def test_negative_case_members():
    assert {m.value for m in NegativeCaseValue} == {
        "confirmed_negative",
        "probable_negative",
        "no_known_event",
        "unknown",
        "unobserved",
        "not_applicable",
    }


@pytest.mark.parametrize("bad", [1.5, -0.1, True, "0.9", float("nan")])
def test_relationship_confidence_rejected(bad):
    rejects(RelationshipEntry, predicate="fed_by", target=ID_A, confidence=bad)


@pytest.mark.parametrize("bad", [True, "4", float("inf")])
def test_confidence_value_strict(bad):
    rejects(Confidence, value=bad, scale="s")


@pytest.mark.parametrize(
    "centroid", [(200.0, 10.0), (float("nan"), 10.0), (10.0, 91.0)]
)
def test_centroid_rejected(centroid):
    rejects(SpatialBlock, centroid=centroid)


def test_bbox_min_greater_than_max():
    rejects(SpatialBlock, bbox=(88.0, 27.0, 87.0, 28.0))
    rejects(SpatialBlock, bbox=(86.0, 29.0, 87.0, 28.0))


def test_crs_none_with_centroid():
    rejects(SpatialBlock, centroid=(86.9, 27.9), crs=None)


def test_geometry_requires_wgs84():
    rejects(
        SpatialBlock,
        geometry={"type": "Point", "coordinates": [500000, 3090000]},
        crs="EPSG:32645",
    )


def test_geometry_type_closed():
    rejects(SpatialBlock, geometry={"type": "Circle"})
    rejects(SpatialBlock, geometry={"coordinates": []})


def test_relationship_target_not_cric_id():
    rejects(RelationshipEntry, predicate="fed_by", target="CRIC-LAKE-001")


def test_relationship_source_node_not_cric_id():
    rejects(RelationshipEntry, predicate="fed_by", target=ID_A, source_nodes=["x"])


def test_relationship_valid_from_key_rejected():
    rejects(
        RelationshipEntry,
        predicate="fed_by",
        target=ID_A,
        valid_time={"valid_from": "2002-08-14"},
    )


def test_relationship_evidence_rejected():
    rejects(RelationshipEntry, predicate="fed_by", target=ID_A, evidence=[ID_B])


def test_uppercase_sha_rejected():
    rejects(ProvenancePointer, content_sha256="A" * 64)
    rejects(ProvenancePointer, content_sha256="a" * 63)


@pytest.mark.parametrize(
    "key",
    [
        "transformations",
        "software",
        "software_version",
        "agent_run_id",
        "human_review_ids",
        "source_uris",
    ],
)
def test_provenance_pointer_rejects_ad7_key(key):
    rejects(ProvenancePointer, **{key: []})


def test_provenance_pointer_bad_id():
    rejects(ProvenancePointer, record_ids=["nope"])


def test_epistemic_rejects_confidence_method_key():
    rejects(EpistemicBlock, status="observed", confidence_method="x")


def test_epistemic_rejects_bare_float_confidence():
    rejects(EpistemicBlock, status="observed", confidence=0.8)


def test_confidence_requires_scale():
    rejects(Confidence, value=0.8)
    rejects(Confidence, value=0.8, scale="")


def test_verified_at_without_zone():
    rejects(Verification, verified_at="2024-10-01T00:00:00")


def test_knowledge_state_block_extra_key():
    rejects(KnowledgeStateBlock, status="accepted", origin="human", knowlege_state="x")


def test_knowledge_state_block_rejects_accepted_at():
    rejects(
        KnowledgeStateBlock,
        status="accepted",
        origin="human",
        accepted_at="2024-10-01T00:00Z",
    )


def test_blocks_are_frozen():
    b = EpistemicBlock(status="unknown")
    with pytest.raises(ValidationError):
        b.status = EpistemicStatus.OBSERVED  # type: ignore[misc]
