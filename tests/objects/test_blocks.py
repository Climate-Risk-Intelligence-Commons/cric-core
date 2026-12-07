"""Tests for `cric_core.objects.blocks` (Freeze Point 2, ADR-0019).

Covers registry §6 (negative-case values), ADR-0015 (CRS) and ADR-0021 (verbatim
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


def rejects(model, loc, msg=None, **kwargs):
    """Assert construction fails with an error at `loc` (and containing `msg`)."""
    with pytest.raises(ValidationError) as exc:
        model(**kwargs)
    errors = exc.value.errors()
    hits = [e for e in errors if e["loc"][: len(loc)] == tuple(loc)]
    assert hits, f"no error at {tuple(loc)}: {errors}"
    if msg is not None:
        assert any(msg in e["msg"] or msg == e["type"] for e in hits), errors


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


def test_bbox_crossing_antimeridian_accepted():
    assert SpatialBlock(bbox=(170.0, -10.0, -170.0, 10.0)).bbox == (
        170.0,
        -10.0,
        -170.0,
        10.0,
    )


# --- rejected ------------------------------------------------------------

EXTRA = "extra_forbidden"


@pytest.mark.parametrize("bad", ["false", "absent", "not detected"])
def test_epistemic_status_rejects_negative_words(bad):
    rejects(EpistemicBlock, ("status",), "enum", status=bad)


def test_negative_case_false_rejected():
    with pytest.raises(ValueError, match="not a valid NegativeCaseValue"):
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


@pytest.mark.parametrize("bad", [1.5, -0.1])
def test_relationship_confidence_out_of_range(bad):
    rejects(
        RelationshipEntry,
        (),
        "must be in [0, 1]",
        predicate="fed_by",
        target=ID_A,
        confidence=bad,
    )


@pytest.mark.parametrize("bad", [True, "0.9"])
def test_relationship_confidence_not_a_number(bad):
    rejects(
        RelationshipEntry,
        ("confidence",),
        "not a bool or str",
        predicate="fed_by",
        target=ID_A,
        confidence=bad,
    )


def test_relationship_confidence_nan():
    rejects(
        RelationshipEntry,
        ("confidence",),
        "must be finite",
        predicate="fed_by",
        target=ID_A,
        confidence=float("nan"),
    )


@pytest.mark.parametrize(
    ("bad", "msg"),
    [(True, "not a bool or str"), ("4", "not a bool or str"), (float("inf"), "finite")],
)
def test_confidence_value_strict(bad, msg):
    rejects(Confidence, ("value",), msg, value=bad, scale="s")


@pytest.mark.parametrize(
    ("centroid", "msg"),
    [
        ((200.0, 10.0), "longitude"),
        ((10.0, 91.0), "latitude"),
    ],
)
def test_centroid_out_of_range(centroid, msg):
    rejects(SpatialBlock, (), msg, centroid=centroid)


def test_centroid_nan():
    rejects(
        SpatialBlock, ("centroid", 0), "must be finite", centroid=(float("nan"), 10.0)
    )


@pytest.mark.parametrize("bbox", [(86.0, 29.0, 87.0, 28.0)])
def test_bbox_min_lat_greater_than_max_lat(bbox):
    rejects(SpatialBlock, (), "min_lat <= max_lat", bbox=bbox)


@pytest.mark.parametrize(
    ("bbox", "msg"),
    [
        ((-181.0, 27.0, 87.0, 28.0), "longitude"),
        ((86.0, 27.0, 181.0, 28.0), "longitude"),
        ((86.0, -91.0, 87.0, 28.0), "latitude"),
        ((86.0, 27.0, 87.0, 91.0), "latitude"),
    ],
)
def test_bbox_out_of_range(bbox, msg):
    rejects(SpatialBlock, (), msg, bbox=bbox)


def test_crs_none_with_centroid():
    rejects(SpatialBlock, ("crs",), "string_type", centroid=(86.9, 27.9), crs=None)


def test_crs_empty():
    rejects(SpatialBlock, ("crs",), "string_too_short", crs="")


def test_geometry_requires_wgs84():
    rejects(
        SpatialBlock,
        (),
        "requires crs EPSG:4326",
        geometry={"type": "Point", "coordinates": [500000, 3090000]},
        crs="EPSG:32645",
    )


def test_geometry_type_closed():
    rejects(SpatialBlock, (), "geometry.type", geometry={"type": "Circle"})
    rejects(SpatialBlock, (), "geometry.type", geometry={"coordinates": []})


def test_relationship_target_not_cric_id():
    rejects(
        RelationshipEntry,
        ("target",),
        "colon-separated",
        predicate="fed_by",
        target="CRIC-LAKE-001",
    )


def test_relationship_source_node_not_cric_id():
    rejects(
        RelationshipEntry,
        ("source_nodes", 0),
        "colon-separated",
        predicate="fed_by",
        target=ID_A,
        source_nodes=["x"],
    )


def test_relationship_valid_from_key_rejected():
    rejects(
        RelationshipEntry,
        ("valid_time", "valid_from"),
        EXTRA,
        predicate="fed_by",
        target=ID_A,
        valid_time={"valid_from": "2002-08-14"},
    )


def test_relationship_evidence_rejected():
    rejects(
        RelationshipEntry,
        ("evidence",),
        EXTRA,
        predicate="fed_by",
        target=ID_A,
        evidence=[ID_B],
    )


def test_uppercase_sha_rejected():
    rejects(
        ProvenancePointer, ("content_sha256",), "lowercase hex", content_sha256="A" * 64
    )
    rejects(
        ProvenancePointer, ("content_sha256",), "lowercase hex", content_sha256="a" * 63
    )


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
    rejects(ProvenancePointer, (key,), EXTRA, **{key: []})


def test_provenance_pointer_bad_id():
    rejects(
        ProvenancePointer, ("record_ids", 0), "colon-separated", record_ids=["nope"]
    )


def test_epistemic_rejects_confidence_method_key():
    rejects(
        EpistemicBlock,
        ("confidence_method",),
        EXTRA,
        status="observed",
        confidence_method="x",
    )


def test_epistemic_rejects_bare_float_confidence():
    rejects(
        EpistemicBlock, ("confidence",), "model_type", status="observed", confidence=0.8
    )


def test_confidence_requires_scale():
    rejects(Confidence, ("scale",), "missing", value=0.8)


def test_confidence_scale_non_empty():
    rejects(Confidence, ("scale",), "string_too_short", value=0.8, scale="")


def test_verified_at_without_zone():
    rejects(
        Verification,
        ("verified_at",),
        "requires a zoned timestamp",
        verified_at="2024-10-01T00:00:00",
    )


def test_knowledge_state_block_extra_key():
    rejects(
        KnowledgeStateBlock,
        ("knowlege_state",),
        EXTRA,
        status="accepted",
        origin="human",
        knowlege_state="x",
    )


def test_knowledge_state_block_rejects_accepted_at():
    rejects(
        KnowledgeStateBlock,
        ("accepted_at",),
        EXTRA,
        status="accepted",
        origin="human",
        accepted_at="2024-10-01T00:00Z",
    )


def test_blocks_are_frozen():
    b = EpistemicBlock(status="unknown")
    with pytest.raises(ValidationError, match="frozen_instance"):
        b.status = EpistemicStatus.OBSERVED  # type: ignore[misc]


# --- RFC 7946 geometry (DI) ----------------------------------------------

_RING = [[86.0, 27.0], [87.0, 27.0], [87.0, 28.0], [86.0, 27.0]]
_VALID_GEOMETRIES = {
    "Point": {"type": "Point", "coordinates": [86.9, 27.9, 5010]},
    "MultiPoint": {"type": "MultiPoint", "coordinates": [[86.9, 27.9], [-180, -90]]},
    "LineString": {"type": "LineString", "coordinates": [[86.9, 27.9], [87, 28]]},
    "MultiLineString": {
        "type": "MultiLineString",
        "coordinates": [[[86.9, 27.9], [87, 28]], [[180, 90], [-180, -90]]],
    },
    "Polygon": {"type": "Polygon", "coordinates": [_RING]},
    "MultiPolygon": {"type": "MultiPolygon", "coordinates": [[_RING], [_RING, _RING]]},
    "GeometryCollection": {
        "type": "GeometryCollection",
        "geometries": [
            {"type": "Point", "coordinates": [86.9, 27.9]},
            {
                "type": "GeometryCollection",
                "geometries": [{"type": "Polygon", "coordinates": [_RING]}],
            },
        ],
    },
}


@pytest.mark.parametrize("kind", sorted(_VALID_GEOMETRIES))
def test_valid_geometry_of_each_type(kind):
    s = SpatialBlock(geometry=_VALID_GEOMETRIES[kind])
    assert s.geometry["type"] == kind


@pytest.mark.parametrize(
    ("geometry", "msg"),
    [
        ({"type": "Point", "coordinates": [999, 999]}, "longitude must be in [-180, 180]"),
        ({"type": "Point", "coordinates": [86.9, 91]}, "latitude must be in [-90, 90]"),
        ({"type": "Point"}, "a Point needs `coordinates`"),
        ({"type": "Point", "coordinates": [float("nan"), 1.0]}, "must be finite"),
        ({"type": "Point", "coordinates": [float("inf"), 1.0]}, "must be finite"),
        ({"type": "Point", "coordinates": [True, 1.0]}, "must be a number, not True"),
        ({"type": "Point", "coordinates": ["86.9", 1.0]}, "must be a number, not '86.9'"),
        ({"type": "Point", "coordinates": [86.9]}, "array of 2 or 3 numbers"),
        ({"type": "Point", "coordinates": [1, 2, 3, 4]}, "array of 2 or 3 numbers"),
        ({"type": "LineString", "coordinates": [[86.9, 27.9]]}, "at least 2 positions"),
        (
            {"type": "Polygon", "coordinates": [_RING[:3] + [[86.5, 27.5]]]},
            "a linear ring must be closed",
        ),
        ({"type": "Polygon", "coordinates": [_RING[1:]]}, "at least 4 positions"),
        ({"type": "MultiPolygon", "coordinates": [[[[1, 2], [3, 4]]]]}, "at least 4"),
        ({"type": "GeometryCollection"}, "needs `geometries`"),
        ({"type": "Circle", "coordinates": [1, 2]}, "geometry.type must be one of"),
        ({"type": "Point", "coordinates": [1, 2], "geometries": []}, "has no `geometries`"),
    ],
)
def test_invalid_geometry_is_rejected(geometry, msg):
    rejects(SpatialBlock, (), msg, geometry=geometry)


def test_invalid_position_inside_a_nested_collection_is_rejected():
    nested = {
        "type": "GeometryCollection",
        "geometries": [
            {
                "type": "GeometryCollection",
                "geometries": [{"type": "Point", "coordinates": [200, 0]}],
            }
        ],
    }
    rejects(
        SpatialBlock,
        (),
        "geometry.geometries[0].geometries[0].coordinates: longitude",
        geometry=nested,
    )


# --- float hint for YAML 1.1 exponents -----------------------------------


@pytest.mark.parametrize("text", ["1e-3", "1.0e3", "-2E5"])
def test_exponent_string_hints_at_the_yaml_float_form(text):
    rejects(Confidence, ("value",), "write floats with a dot, e.g. 1.0e-3", value=text, scale="p")


def test_plain_string_number_gets_no_exponent_hint():
    with pytest.raises(ValidationError) as exc:
        Confidence(value="0.9", scale="p")
    assert "1.0e-3" not in str(exc.value)
    assert "must be a number, not a bool or str" in str(exc.value)


# --- GeoJSON members and malformed types (Codex r2 N3, N4; re-review R2) ---

_PT = {"type": "Point", "coordinates": [0, 0]}


@pytest.mark.parametrize(
    "bbox", [[-1, -1, 1, 1], [-1, -1, 0, 1, 1, 10], [170, -10, -170, 10]]
)
def test_valid_bbox_member(bbox):
    assert SpatialBlock(geometry={**_PT, "bbox": bbox}).geometry["bbox"] == bbox


@pytest.mark.parametrize(
    ("bbox", "msg"),
    [
        ([999], "a bbox is an array of 4 or 6 numbers"),  # Codex r2 N3
        ([0, 0, 1], "a bbox is an array of 4 or 6 numbers"),
        ("0,0,1,1", "a bbox is an array of 4 or 6 numbers"),
        ([0, 0, True, 1], "a bbox value must be a number, not True"),
        ([0, 0, "1", 1], "a bbox value must be a number, not '1'"),
        ([-200, 0, 1, 1], "geometry.bbox: longitude must be in [-180, 180]"),
        ([0, 0, 1, 95], "geometry.bbox: latitude must be in [-90, 90]"),
        ([0, 0, 0, 200, 1, 0], "geometry.bbox: longitude"),  # 3D: east is [3]
        ([0, 10, 1, -10], "a bbox must satisfy south <= north"),
    ],
)
def test_invalid_bbox_member_is_rejected(bbox, msg):
    rejects(SpatialBlock, (), msg, geometry={**_PT, "bbox": bbox})


def test_invalid_bbox_member_inside_a_collection_is_rejected():
    geometry = {
        "type": "GeometryCollection",
        "geometries": [{**_PT, "bbox": [999]}],
    }
    rejects(SpatialBlock, (), "geometry.geometries[0].bbox: a bbox is", geometry=geometry)


def test_finite_foreign_members_are_allowed():
    geometry = {**_PT, "name": "x", "meta": {"weights": [0.5, 1], "ok": None}}
    assert SpatialBlock(geometry=geometry).geometry["meta"]["ok"] is None


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_foreign_member_is_rejected(bad):
    rejects(
        SpatialBlock,
        (),
        "geometry.meta.deep[1]: every number in a geometry must be finite",
        geometry={**_PT, "meta": {"deep": [1.0, bad]}},
    )


@pytest.mark.parametrize("kind", [[], {}, 1, None, True])
def test_non_string_geometry_type_is_a_value_error(kind):  # Codex r2 N4
    rejects(SpatialBlock, (), "geometry.type must be one of", geometry={"type": kind, "coordinates": [0, 0]})


# --- 3D bbox altitude order and huge integers (Codex r3 C2, C3) -----------


def test_3d_bbox_with_reversed_altitudes_is_rejected():
    rejects(
        SpatialBlock,
        (),
        "a 3D bbox must satisfy min altitude <= max altitude",
        geometry={**_PT, "bbox": [0, 0, 10, 1, 1, 0]},
    )


def test_3d_bbox_with_ordered_altitudes_is_accepted():
    geometry = {**_PT, "bbox": [0, 0, 0, 1, 1, 5]}
    assert SpatialBlock(geometry=geometry).geometry["bbox"] == [0, 0, 0, 1, 1, 5]


@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "Point", "coordinates": [10**400, 0]},
        {**_PT, "bbox": [0, 0, 10**400, 1]},
    ],
)
def test_huge_integer_in_a_lon_slot_is_a_value_error_not_an_overflow(geometry):
    rejects(SpatialBlock, (), "longitude must be in [-180, 180]", geometry=geometry)


@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "Point", "coordinates": [0, 0, 10**400]},
        {**_PT, "bbox": [0, 0, -(10**400), 1, 1, 10**400]},
    ],
)
def test_huge_integer_altitude_is_finite_and_has_no_range(geometry):
    assert SpatialBlock(geometry=geometry).geometry == geometry
