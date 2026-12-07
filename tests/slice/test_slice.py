"""The first working slice: five OKF fixtures for a glacial lake, end to end.

Loads a Source, a test-only ``GlacialLake``, a lake-area Observation and the
two ProvenanceRecords that describe them, and checks the loaded graph. This is
the first OKF slice, validated end to end; it is not by itself the Phase 1
exit criterion (ADR-0008). The ``cryosphere`` IDs are test-only and mint
nothing (ADR-0020 decision 6, ruling AW).

Each negative test mutates a copy of one fixture's text in memory and asserts
the specific failure. See ADR-0019, ADR-0020 and ADR-0021.
"""

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import ClassVar, Literal

import jsonschema
import pytest
import yaml

from cric_core.objects import Entity
from cric_core.okf import OkfDocument, OkfError, check_graph, dumps, load_file, loads
from cric_core.provenance import ProvenanceRecord
from cric_core.type_registry import CORE_TYPE_SPECS, TypeSpec, extension_type

from .glacial_lake import SLICE_TYPES, GlacialLake, LakeClassification

FIX = Path(__file__).parent / "fixtures"
SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"

P = "01HZY3K7Q8M2N4P6R8T0V2W4"
S = f"CRIC:core:source:{P}X6"
L = f"CRIC:cryosphere:glacial_lake:{P}X7"
O = f"CRIC:core:observation:{P}X8"
RL = f"CRIC:core:provenance_record:{P}X9"
RO = f"CRIC:core:provenance_record:{P}XA"
UNLOADED = f"CRIC:core:entity:{P}XZ"

SOURCE = "source.md"
LAKE = "glacial-lake.md"
OBS = "lake-area-observation.md"
LAKE_REC = "lake-provenance.md"
OBS_REC = "observation-provenance.md"


def load_all():
    return [load_file(p, SLICE_TYPES) for p in sorted(FIX.glob("*.md"))]


def text(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def _obs_hash() -> str:
    body = text(OBS).split("---\n", 2)[2]
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


# The record's integrity hash is of the acquired source content (ADR-0011 D4),
# an illustrative value, not the Observation body's hash.
ACQUIRED_SHA256 = "217e969726da98bdc656c5d4ecb9518d418c4fa87880d28531ffa5429f79344a"


def mutate(name: str, *swaps: tuple[str, str]) -> str:
    """A fixture's text with each ``(old, new)`` swapped; ``old`` must occur once."""
    out = text(name)
    for old, new in swaps:
        assert out.count(old) == 1, f"{old!r} occurs {out.count(old)} times in {name}"
        out = out.replace(old, new)
    return out


def graph(
    replace: dict[str, str] | None = None, omit: tuple[str, ...] = ()
) -> list[OkfDocument]:
    """Load the fixtures, with some texts replaced and some files left out."""
    replace = replace or {}
    return [
        loads(replace[p.name], SLICE_TYPES)
        if p.name in replace
        else load_file(p, SLICE_TYPES)
        for p in sorted(FIX.glob("*.md"))
        if p.name not in omit
    ]


def problems(docs):
    return [(p.node_id, p.kind) for p in check_graph(docs)]


# --- the slice loads ------------------------------------------------------------


def test_all_five_fixtures_load_and_the_graph_is_clean():
    docs = load_all()
    assert len(docs) == 5
    assert {d.node.id for d in docs} == {S, L, O, RL, RO}
    assert check_graph(docs) == []


def test_every_fixture_round_trips():
    for doc in load_all():
        assert loads(dumps(doc), SLICE_TYPES) == doc


def test_every_fixture_file_is_its_own_dump():
    # The fixtures are generated with dumps(), so the text is canonical too.
    for p in sorted(FIX.glob("*.md")):
        assert dumps(load_file(p, SLICE_TYPES)) == p.read_text(encoding="utf-8"), p.name


def _fixture_json(p: Path) -> dict:
    raw = yaml.safe_load(p.read_text().split("---\n", 2)[1])
    raw.pop("okf_version")
    return json.loads(json.dumps(raw, default=str))


def test_every_fixture_matches_its_exported_json_schema():
    for p in sorted(FIX.glob("*.md")):
        raw = _fixture_json(p)
        cls = (
            ProvenanceRecord
            if raw["type"] == "ProvenanceRecord"
            else SLICE_TYPES[raw["type"]]
        )
        jsonschema.validate(raw, cls.model_json_schema(by_alias=True))


def test_every_core_fixture_matches_its_committed_schema_file():
    # The published files, not freshly generated ones. GlacialLake is a
    # test-only class with no committed schema.
    committed = {
        "Source": "SourceObject",
        "Observation": "Observation",
        "ProvenanceRecord": "ProvenanceRecord",
    }
    checked = []
    for p in sorted(FIX.glob("*.md")):
        raw = _fixture_json(p)
        name = committed.get(raw["type"])
        if name is None:
            continue
        schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
        jsonschema.validate(raw, schema)
        checked.append(p.name)
    assert sorted(checked) == sorted([SOURCE, OBS, LAKE_REC, OBS_REC])


def test_record_integrity_hash_is_not_the_observation_body_hash():
    record = next(d.node for d in load_all() if d.node.id == RO)
    assert record.integrity.content_sha256 == ACQUIRED_SHA256
    assert ACQUIRED_SHA256 != _obs_hash()


def test_unknown_classification_survives_round_trip():  # Rule 6
    lake = next(d for d in load_all() if d.node.type == "GlacialLake")
    assert loads(dumps(lake), SLICE_TYPES).node.classification == (
        LakeClassification.UNKNOWN,
    )


def test_temporal_values_are_kept_verbatim():  # ADR-0021, No normalisation
    obs = next(d for d in load_all() if d.node.type == "Observation")
    assert obs.node.temporal.observation_time.acquisition_time == "2024-09-14T05:10:00Z"


def test_both_records_name_the_source_as_source_and_parent():  # ruling V
    for doc in load_all():
        if isinstance(doc.node, ProvenanceRecord):
            assert doc.node.source.node_ids == (S,)
            assert doc.node.parents == (S,)


# --- negative tests -------------------------------------------------------------


def test_observation_value_false_is_rejected():
    bad = mutate(OBS, ("value: 1.23\n", "value: false\n"))
    with pytest.raises(OkfError, match=r"value\n.*must be a number, not a bool"):
        loads(bad, SLICE_TYPES)


def test_epistemic_status_absent_is_rejected():  # absent is not a status
    bad = mutate(
        OBS, ("epistemic:\n  status: observed\n", "epistemic:\n  status: absent\n")
    )
    with pytest.raises(
        OkfError, match=r"epistemic\.status\n.*Input should be 'observed'"
    ):
        loads(bad, SLICE_TYPES)


def test_lake_record_with_no_parents_is_rejected():  # FP4 significant rule
    bad = mutate(LAKE_REC, (f"parents:\n- {S}\n", "parents: []\n"))
    with pytest.raises(OkfError, match="parents must be non-empty"):
        loads(bad, SLICE_TYPES)


def test_observation_record_with_only_a_uri_and_no_hash_is_rejected():  # FP4, prov:308
    bad = mutate(
        OBS_REC,
        (f"  node_ids:\n  - {S}\n", ""),
        (f"  content_sha256: {ACQUIRED_SHA256}\n", ""),
    )
    with pytest.raises(
        OkfError, match="content_sha256 is required when source has only uris"
    ):
        loads(bad, SLICE_TYPES)


def test_omitting_the_lake_record_is_a_missing_record():
    assert (L, "missing_record") in problems(graph(omit=(LAKE_REC,)))


def test_lake_relationship_to_an_unloaded_id_dangles():
    bad = mutate(LAKE, (f"  target: {S}\n", f"  target: {UNLOADED}\n"))
    found = check_graph(graph({LAKE: bad}))
    assert [(p.node_id, p.kind) for p in found] == [(L, "dangling_reference")]
    assert "relationships[0].target" in found[0].detail


def test_observation_with_no_record_and_no_parent_is_rejected():  # rule Z, AD8
    bad = mutate(OBS, (f"  record_ids:\n  - {RO}\n", "  record_ids: []\n"))
    with pytest.raises(OkfError, match="lineage minimum"):
        loads(bad, SLICE_TYPES)


def test_observation_with_embedded_lineage_only_is_clean():  # ruling V
    good = mutate(
        OBS,
        (f"  record_ids:\n  - {RO}\n", "  record_ids: []\n"),
        ("  parent_nodes: []\n", f"  parent_nodes:\n  - {S}\n"),
    )
    obs = loads(good, SLICE_TYPES).node
    assert obs.provenance.record_ids == ()
    assert obs.provenance.parent_nodes == (S,)
    docs = graph({OBS: good}, omit=(OBS_REC,))
    assert len(docs) == 4
    assert check_graph(docs) == []


def test_source_with_uris_is_rejected():  # ruling U
    bad = mutate(
        SOURCE,
        ("tags: []\n", "tags: []\nuris:\n- https://example.org/scene/S2A-fixture\n"),
    )
    with pytest.raises(OkfError, match=r"uris\n.*Extra inputs are not permitted"):
        loads(bad, SLICE_TYPES)


def test_lake_in_the_wrong_namespace_is_rejected():
    bad = mutate(LAKE, (f"id: {L}\n", f"id: CRIC:glof:glacial_lake:{P}X7\n"))
    with pytest.raises(
        OkfError, match="belongs to namespace 'cryosphere', but the ID has 'glof'"
    ):
        loads(bad, SLICE_TYPES)


def test_unquoted_acquisition_time_is_rejected():  # ADR-0021, no coercion
    bad = mutate(
        OBS,
        (
            "    acquisition_time: '2024-09-14T05:10:00Z'\n",
            "    acquisition_time: 2024-09-14T05:10:00Z\n",
        ),
    )
    with pytest.raises(
        OkfError, match=r"acquisition_time\n.*Input should be a valid string"
    ):
        loads(bad, SLICE_TYPES)


# --- the inferred-interval lineage test (ADR-0021 ruling CH, 0021:103) ----------

_OBSERVATION_TIME = (
    "  observation_time:\n"
    "    instant: false\n"
    "    start_approximate: false\n"
    "    end_approximate: false\n"
    "    acquisition_time: '2024-09-14T05:10:00Z'\n"
    "    acquisition_approximate: false\n"
)
_INFERRED_START = (
    "  observation_time:\n"
    "    uncertainty:\n"
    "      start:\n"
    "        earliest: '2024-07'\n"
    "        latest: '2024-08'\n"
)
_STEP = "infer observation_time.start bounds from the scene-gap interval"
_TRANSFORMATION = (
    f"transformation:\n  step_id: {_STEP}\n  deterministic: true\nhuman_reviews: []\n"
)


def _inferred_pair(start_block: str = _INFERRED_START) -> dict[str, str]:
    return {
        OBS: mutate(OBS, (_OBSERVATION_TIME, start_block)),
        OBS_REC: mutate(OBS_REC, ("human_reviews: []\n", _TRANSFORMATION)),
    }


def test_inferred_interval_is_traced_to_its_inference_step():
    docs = graph(_inferred_pair())
    by_id = {d.node.id: d.node for d in docs}
    obs, record = by_id[O], by_id[RO]

    ot = obs.temporal.observation_time
    assert ot.acquisition_time is None
    assert ot.uncertainty.start.earliest == "2024-07"
    assert ot.uncertainty.start.latest == "2024-08"

    # The inference is carried by lineage, not by a temporal flag.
    assert obs.provenance.record_ids == (RO,)
    assert isinstance(record, ProvenanceRecord)
    assert record.object_id == O
    assert record.parents == (S,)
    assert record.transformation is not None
    assert record.transformation.step_id == _STEP
    assert "observation_time" in record.transformation.step_id
    assert record.transformation.deterministic is True

    assert len(docs) == 5
    assert check_graph(docs) == []


def test_no_temporal_field_marks_inference():
    flagged = _INFERRED_START + "        inferred: true\n"
    with pytest.raises(OkfError, match=r"inferred\n.*Extra inputs are not permitted"):
        graph(_inferred_pair(flagged))


# --- the loader's type map binds each class to its name (DJ) -------------


class _WeakLake(Entity):
    """An Entity subclass that registers GlacialLake but drops its fields."""

    TYPE_SPECS: ClassVar[Mapping[str, TypeSpec]] = MappingProxyType(
        {
            **CORE_TYPE_SPECS,
            **dict([extension_type("GlacialLake", "cryosphere", "glacial_lake")]),
        }
    )


class _Moraine(Entity):
    """Claims the lake's (namespace, segment) under another name."""

    TYPE_SPECS: ClassVar[Mapping[str, TypeSpec]] = MappingProxyType(
        {
            **CORE_TYPE_SPECS,
            **dict([extension_type("Moraine", "cryosphere", "glacial_lake")]),
        }
    )

    type: Literal["Moraine"] = "Moraine"


def test_weaker_entity_bound_to_glacial_lake_is_refused():  # Codex finding 3
    weak = {**SLICE_TYPES, "GlacialLake": _WeakLake}
    unclassified = mutate(LAKE, ("classification:\n- unknown\n", ""))
    with pytest.raises(OkfError, match="_WeakLake is not bound to 'GlacialLake'"):
        loads(unclassified, weak)


def test_two_names_claiming_one_namespace_segment_are_refused():
    types = {**SLICE_TYPES, "Moraine": _Moraine}
    with pytest.raises(
        OkfError,
        match=r"'GlacialLake' and 'Moraine' both claim namespace/segment "
        r"\('cryosphere', 'glacial_lake'\)",
    ):
        loads(text(LAKE), types)


def test_the_slice_type_map_is_bound():
    assert loads(text(LAKE), SLICE_TYPES).node.__class__ is GlacialLake


def test_yaml_exponent_value_gets_a_float_hint():
    bad = mutate(OBS, ("value: 1.23\n", "value: 1e-3\n"))
    with pytest.raises(OkfError, match=r"write floats with a dot, e\.g\. 1\.0e-3"):
        loads(bad, SLICE_TYPES)
