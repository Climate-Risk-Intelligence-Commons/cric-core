"""Tests for `cric_core.okf`: OKF load/dump and the graph check (ADR-0019).

Covers the frontmatter loader (safe YAML only, no coercion, reserved record
segment, content hash), the dumper round trip, and `check_graph`'s reference,
record and lineage checks (ADR-0019 Decision 3 and its negative tests).
"""

import hashlib
import time

import pytest

from cric_core.objects import Entity, Observation, SourceObject
from cric_core.okf import (
    DEFAULT_TYPES,
    OKF_VERSION,
    GraphProblem,
    OkfDocument,
    OkfError,
    check_graph,
    dumps,
    load_file,
    loads,
)
from cric_core.provenance import ProvenanceRecord

S = "CRIC:core:source:01HZY3K7Q8M2N4P6R8T0V2W4X6"
E = "CRIC:core:entity:01HZY3K7Q8M2N4P6R8T0V2W4X4"
O = "CRIC:core:observation:01HZY3K7Q8M2N4P6R8T0V2W4X8"
R = "CRIC:core:provenance_record:01HZY3K7Q8M2N4P6R8T0V2W4XA"
A = "CRIC:core:entity:01HZY3K7Q8M2N4P6R8T0V2W4XC"
B = "CRIC:core:entity:01HZY3K7Q8M2N4P6R8T0V2W4XD"
RA = "CRIC:core:provenance_record:01HZY3K7Q8M2N4P6R8T0V2W4XE"
UNKNOWN = "CRIC:core:entity:01HZY3K7Q8M2N4P6R8T0V2W4XZ"

BODY = "# Lake area\n\nMeasured from imagery.\n"


def _common(**overrides):
    raw = {
        "title": "A node",
        "schema_version": "0.1.0",
        "ontology_version": "0.1.0",
        "knowledge_state": {"status": "candidate", "origin": "human"},
        "licensing": {"licence": "reference_only"},
    }
    raw.update(overrides)
    return raw


def make_source(**overrides):
    return SourceObject(**_common(**{"id": S, "title": "A source", "provenance": {}, **overrides}))


def make_entity(id=E, **overrides):
    kwargs = _common(
        id=id,
        type="Entity",
        title="An entity",
        provenance={"source_nodes": [S], "parent_nodes": [S]},
    )
    kwargs.update(overrides)
    return Entity(**kwargs)


def make_observation(**overrides):
    kwargs = _common(
        id=O,
        type="Observation",
        title="Lake area",
        provenance={"record_ids": [R], "source_nodes": [S]},
        temporal={"observation_time": {"acquisition_time": "2024-09-14T05:10:00Z"}},
        subject_id=E,
        variable="lake_area",
        value=1.23,
        unit="km2",
        source=S,
        uncertainty={"lower": 1.18, "upper": 1.28},
    )
    kwargs.update(overrides)
    return Observation(**kwargs)


def make_record(id=R, object_id=O, parents=(S,), node_ids=(S,)):
    return ProvenanceRecord(
        id=id,
        object_id=object_id,
        source={"node_ids": list(node_ids)},
        acquisition={"retrieved_at": "2026-09-05T10:00:00Z"},
        parents=list(parents),
        integrity={},
        licensing={"licence": "unknown"},
    )


def doc(node, body=""):
    return OkfDocument(node, body)


def small_graph(*, source=None, entity=None, observation=None, record=None):
    return [
        doc(source or make_source()),
        doc(entity or make_entity()),
        doc(observation or make_observation(), BODY),
        doc(record or make_record()),
    ]


def problems(result):
    return [(p.node_id, p.kind) for p in result]


def frontmatter(text):
    """Swap the frontmatter of a dumped Observation for `text`."""
    return f"---\n{text}---\n{BODY}"


def obs_text(**replace):
    text = dumps(doc(make_observation(), BODY))
    for old, new in replace.items():
        assert old in text, old
        text = text.replace(old, new)
    return text


def rejects(text, *msgs, **kwargs):
    with pytest.raises(OkfError) as exc:
        loads(text, **kwargs)
    for msg in msgs:
        assert msg in str(exc.value), str(exc.value)


# --- interface ------------------------------------------------------------


def test_constants():
    assert OKF_VERSION == "0.1"
    assert dict(DEFAULT_TYPES) == {
        "Entity": Entity,
        "Source": SourceObject,
        "Observation": Observation,
    }
    assert issubclass(OkfError, ValueError)


# --- loads / dumps ----------------------------------------------------------


def test_round_trip_observation():
    d = doc(make_observation(), BODY)
    text = dumps(d)
    assert text.startswith("---\nokf_version: '0.1'\nid: ")
    assert text.endswith("---\n" + BODY)
    assert loads(text) == d


def test_round_trip_provenance_record():
    d = doc(make_record(), "")
    assert loads(dumps(d)) == d


def test_round_trip_source_and_entity():
    for node in (make_source(), make_entity()):
        assert loads(dumps(doc(node, BODY))) == doc(node, BODY)


def test_dump_quotes_temporal_strings():
    text = dumps(doc(make_observation(), BODY))
    assert "acquisition_time: '2024-09-14T05:10:00Z'" in text


def test_crlf_loads_to_the_same_node():
    text = dumps(doc(make_observation(), BODY))
    crlf = loads(text.replace("\n", "\r\n"))
    assert crlf.node == make_observation()
    assert crlf.body == BODY.replace("\n", "\r\n")


def test_load_file(tmp_path):
    path = tmp_path / "obs.md"
    path.write_bytes(dumps(doc(make_observation(), BODY)).encode("utf-8"))
    assert load_file(path) == doc(make_observation(), BODY)


def test_load_file_names_the_file_on_error(tmp_path):
    path = tmp_path / "bad.md"
    path.write_text(obs_text(**{"unit: km2\n": ""}), encoding="utf-8")
    with pytest.raises(OkfError) as exc:
        load_file(path)
    assert "bad.md" in str(exc.value)
    assert "unit" in str(exc.value)


def test_no_frontmatter():
    rejects("no frontmatter", "must start with '---'")


def test_unclosed_frontmatter():
    rejects("---\nid: x\n", "not closed")


def test_frontmatter_not_a_mapping():
    rejects("---\n- a\n---\n", "must be a YAML mapping")


def test_wrong_okf_version():
    rejects(obs_text(**{"okf_version: '0.1'": "okf_version: '9.9'"}), "'9.9'")


def test_missing_okf_version():
    rejects(obs_text(**{"okf_version: '0.1'\n": ""}), "okf_version")


def test_unknown_type_is_named():
    rejects(obs_text(**{"type: Observation": "type: Glacier"}), "Glacier")


def test_missing_type():
    rejects(obs_text(**{"type: Observation\n": ""}), "no `type`")


def test_data_asset_is_not_a_default_type():
    rejects(obs_text(**{"type: Observation": "type: DataAsset"}), "DataAsset")


def test_types_mapping_is_used_for_dispatch():
    # Observation is not in this map, so the file cannot load as it.
    text = dumps(doc(make_observation(), BODY))
    rejects(text, "'Observation'", types={"Entity": Entity})


def test_provenance_record_with_reserved_segment():
    claim_id = "CRIC:core:claim:01HZY3K7Q8M2N4P6R8T0V2W4XA"
    text = dumps(doc(make_record())).replace(R, claim_id)
    rejects(text, "reserved", "'claim'")


def test_python_object_tag_is_refused(tmp_path):
    marker = tmp_path / "ran"
    text = frontmatter(f'x: !!python/object/apply:os.system ["touch {marker}"]\n')
    rejects(text, "python/object")
    assert not marker.exists()


def test_invalid_yaml():
    rejects(frontmatter("a: [unclosed\n"), "YAML")


def test_extra_key_on_an_object():
    text = obs_text(**{"knowledge_state:": "knowlege_state: {}\nknowledge_state:"})
    rejects(text, "knowlege_state")


def test_extra_key_on_a_provenance_record():
    text = dumps(doc(make_record())).replace("parents:", "parent: []\nparents:")
    rejects(text, "'parent'")


def test_validation_error_names_the_type():
    rejects(obs_text(**{"unit: km2\n": ""}), "Observation")


def test_unquoted_date_is_not_coerced():
    text = obs_text(
        **{"acquisition_time: '2024-09-14T05:10:00Z'": "acquisition_time: 2024-09-14"}
    )
    rejects(text, "acquisition_time", "valid string")


def test_unquoted_year_is_not_coerced():
    text = obs_text(
        **{
            "temporal:\n": "temporal:\n  event_time:\n    start: 1994\n",
        }
    )
    rejects(text, "event_time", "valid string")


def test_content_hash_matches():
    digest = hashlib.sha256(BODY.encode("utf-8")).hexdigest()
    node = make_observation(
        provenance={"record_ids": [R], "content_sha256": digest}
    )
    text = dumps(doc(node, BODY))
    assert loads(text).node == node
    # CRLF is normalised before hashing.
    assert loads(text.replace("\n", "\r\n")).node == node


def test_body_edited_after_hashing():
    digest = hashlib.sha256(BODY.encode("utf-8")).hexdigest()
    node = make_observation(
        provenance={"record_ids": [R], "content_sha256": digest}
    )
    rejects(dumps(doc(node, BODY)) + "edited\n", "content_sha256")


def test_dumps_refuses_a_body_that_does_not_match_its_hash():
    digest = hashlib.sha256(BODY.encode("utf-8")).hexdigest()
    node = make_observation(provenance={"record_ids": [R], "content_sha256": digest})
    with pytest.raises(OkfError, match="does not match provenance.content_sha256"):
        dumps(doc(node, BODY + "edited\n"))


# --- check_graph: references and records ------------------------------------


def test_small_graph_is_clean():
    assert check_graph(small_graph()) == []


def test_missing_record_only():
    graph = small_graph()[:3]
    result = check_graph(graph)
    assert problems(result) == [(O, "missing_record")]
    assert R in result[0].detail


def test_record_id_that_is_not_a_record():
    obs = make_observation(provenance={"record_ids": [E]})
    result = check_graph(small_graph(observation=obs))
    assert problems(result) == [(O, "missing_record")]
    assert "not a ProvenanceRecord" in result[0].detail


def test_record_object_mismatch():
    result = check_graph(small_graph(record=make_record(object_id=E)))
    assert problems(result) == [(O, "record_object_mismatch")]
    assert E in result[0].detail


def test_duplicate_id():
    graph = small_graph()
    result = check_graph([*graph, graph[1]])
    assert result == [GraphProblem(E, "duplicate_id", result[0].detail)]
    assert "2" in result[0].detail


def test_dangling_relationship_target():
    ent = make_entity(relationships=[{"predicate": "located_in", "target": UNKNOWN}])
    result = check_graph(small_graph(entity=ent))
    assert problems(result) == [(E, "dangling_reference")]
    assert UNKNOWN in result[0].detail


def test_dangling_parent_node():
    ent = make_entity(provenance={"parent_nodes": [UNKNOWN]})
    assert problems(check_graph(small_graph(entity=ent))) == [
        (E, "dangling_reference")
    ]


def test_dangling_source_node():
    ent = make_entity(provenance={"parent_nodes": [S], "source_nodes": [UNKNOWN]})
    assert problems(check_graph(small_graph(entity=ent))) == [
        (E, "dangling_reference")
    ]


def test_dangling_relationship_source_node_on_a_source():
    src = make_source(
        relationships=[
            {"predicate": "located_in", "target": E, "source_nodes": [UNKNOWN]}
        ]
    )
    result = check_graph(small_graph(source=src))
    assert problems(result) == [(S, "dangling_reference")]
    assert UNKNOWN in result[0].detail


def test_dangling_lineage_references_on_a_source():
    src = make_source(provenance={"parent_nodes": [UNKNOWN], "source_nodes": [UNKNOWN]})
    assert problems(check_graph(small_graph(source=src))) == [
        (S, "dangling_reference"),
        (S, "dangling_reference"),
    ]


def test_missing_record_on_a_source():
    src = make_source(provenance={"record_ids": [RA]})
    assert problems(check_graph(small_graph(source=src))) == [(S, "missing_record")]


def test_dangling_observation_subject_and_source():
    obs = make_observation(subject_id=UNKNOWN, source="CRIC:core:source:01HZY3K7Q8M2N4P6R8T0V2W4XY")
    assert problems(check_graph(small_graph(observation=obs))) == [
        (O, "dangling_reference"),
        (O, "dangling_reference"),
    ]


def test_dangling_record_parents_and_source_nodes():
    rec = make_record(parents=(UNKNOWN,), node_ids=(UNKNOWN,))
    result = problems(check_graph(small_graph(record=rec)))
    # O's lineage runs through R to an unloaded ID: unresolved, not unrooted.
    assert result == [(R, "dangling_reference"), (R, "dangling_reference")]


# --- check_graph: lineage (ADR-0019 negative tests) --------------------------


def test_two_entity_cycle():
    a = make_entity(A, provenance={"parent_nodes": [B]})
    b = make_entity(B, provenance={"parent_nodes": [A]})
    assert problems(check_graph([doc(a), doc(b)])) == [
        (A, "lineage_cycle"),
        (B, "lineage_cycle"),
    ]


def test_cycle_through_a_record():
    a = make_entity(A, provenance={"record_ids": [RA]})
    b = make_entity(B, provenance={"parent_nodes": [A]})
    ra = make_record(RA, object_id=A, parents=(B,), node_ids=(B,))
    assert problems(check_graph([doc(a), doc(b), doc(ra)])) == [
        (A, "lineage_cycle"),
        (B, "lineage_cycle"),
    ]


def test_self_edge_is_a_cycle():
    a = make_entity(A, provenance={"parent_nodes": [A]})
    assert problems(check_graph([doc(a)])) == [(A, "lineage_cycle")]


def test_record_as_parent_is_unrooted():
    obs = make_observation(provenance={"record_ids": [R], "parent_nodes": [S, R]})
    assert problems(check_graph(small_graph(observation=obs))) == [
        (O, "lineage_unrooted")
    ]


def test_unrooted_propagates_to_descendants():
    obs = make_observation(provenance={"record_ids": [R], "parent_nodes": [S, R]})
    ent = make_entity(provenance={"parent_nodes": [O]})
    assert problems(check_graph(small_graph(observation=obs, entity=ent))) == [
        (E, "lineage_unrooted"),
        (O, "lineage_unrooted"),
    ]


def test_record_naming_a_source_leaves_the_object_unrooted():
    # The record describes S, so it may have no parents; O then has no edge.
    rec = make_record(object_id=S, parents=())
    result = problems(check_graph(small_graph(record=rec)))
    assert result == [(O, "lineage_unrooted"), (O, "record_object_mismatch")]


def test_two_step_chain_is_rooted():
    ent = make_entity(provenance={"parent_nodes": [O], "source_nodes": [S]})
    assert check_graph(small_graph(entity=ent)) == []


def test_source_lineage_is_not_followed():
    src = make_source(provenance={"parent_nodes": [E]})
    assert check_graph(small_graph(source=src)) == []


def test_unresolved_lineage_is_not_unrooted():
    ent = make_entity(provenance={"parent_nodes": [O]})
    # R is missing: O is unresolved, and so E's chain is not a dead end.
    assert problems(check_graph(small_graph(entity=ent)[:3])) == [
        (O, "missing_record")
    ]


def test_result_is_sorted():
    a = make_entity(A, provenance={"parent_nodes": [B]})
    b = make_entity(B, provenance={"parent_nodes": [A, UNKNOWN]})
    result = check_graph([doc(b), doc(a)])
    keys = [(p.node_id, p.kind) for p in result]
    assert keys == sorted(keys)
    assert keys == [(A, "lineage_cycle"), (B, "dangling_reference"), (B, "lineage_cycle")]


# --- loader hardening -------------------------------------------------------


def test_alias_bomb_fails_fast():
    bomb = "l0: &l0 [x, x, x, x, x, x, x, x, x, x]\n" + "".join(
        f"l{i}: &l{i} [{', '.join([f'*l{i - 1}'] * 10)}]\n" for i in range(1, 9)
    )
    start = time.monotonic()
    rejects(frontmatter(bomb), "alias")
    assert time.monotonic() - start < 1.0


def test_alias_is_refused():
    text = obs_text(**{"title: Lake area\n": "title: Lake area\ntags: *t\n"})
    rejects(text, "alias *t")


def test_alias_in_geometry_is_refused():
    geometry = (
        "spatial:\n  geometry:\n    type: Point\n    a: &a [1, 1]\n    b: [*a, *a]\n"
    )
    start = time.monotonic()
    rejects(obs_text(**{"title: Lake area\n": "title: Lake area\n" + geometry}), "anchor &a")
    assert time.monotonic() - start < 1.0


def test_merge_key_is_refused():
    text = obs_text(**{"title: Lake area\n": "title: Lake area\n<<: {quality: x}\n"})
    rejects(text, "merge key")


def test_repeated_key_is_refused():
    other = "CRIC:core:observation:01HZY3K7Q8M2N4P6R8T0V2W4X9"
    text = obs_text(**{"title: Lake area\n": f"title: Lake area\nid: {other}\n"})
    rejects(text, "repeated key 'id'")


def test_repeated_nested_key_is_refused():
    text = obs_text(**{"  origin: human\n": "  origin: human\n  origin: agent\n"})
    rejects(text, "repeated key 'origin'")


def record_text(**replace):
    text = dumps(doc(make_record()))
    for old, new in replace.items():
        assert old in text, old
        text = text.replace(old, new)
    return text


def test_nested_record_key_in_transformation():
    rejects(record_text(parents="transformation:\n  sofware: X\nparents"), "transformation.sofware")


def test_nested_record_key_in_source():
    rejects(record_text(**{"source:\n": f"source:\n  uri:\n  - {S}\n"}), "source.uri")


def test_unquoted_record_retrieved_at():
    text = record_text(**{"'2026-09-05T10:00:00Z'": "2026-09-05T10:00:00Z"})
    rejects(text, "acquisition.retrieved_at", "quoted YAML string")


def test_integer_record_retrieved_at():
    text = record_text(**{"'2026-09-05T10:00:00Z'": "1700000000"})
    rejects(text, "acquisition.retrieved_at", "quoted YAML string")


def test_unquoted_date_in_record_parameters():
    text = record_text(parents="transformation:\n  parameters:\n    when: 2002-08-14\nparents")
    rejects(text, "transformation.parameters.when", "unquoted YAML date")


def test_record_with_quoted_values_still_loads():
    text = record_text(
        parents="transformation:\n  software: X\n  parameters:\n    when: '2002-08-14'\nparents"
    )
    assert loads(text).node.transformation.parameters == {"when": "2002-08-14"}


def test_orphan_record_object_id():
    rec = make_record(object_id=UNKNOWN)
    result = check_graph([doc(make_source()), doc(rec)])
    assert problems(result) == [(R, "dangling_reference")]
    assert "object_id" in result[0].detail and UNKNOWN in result[0].detail


# --- PR 5 final review: record datetimes, free-form mappings, limits -------


def test_default_types_is_the_core_class_map():
    from cric_core.objects import CORE_TYPE_CLASSES

    assert DEFAULT_TYPES is CORE_TYPE_CLASSES
    assert dict(DEFAULT_TYPES) == {
        "Entity": Entity,
        "Source": SourceObject,
        "Observation": Observation,
    }


@pytest.mark.parametrize("value", ["0", "2024", "1727740800", "2024-10-01"])
def test_record_retrieved_at_must_be_a_zoned_timestamp(value):  # Codex finding 4
    text = record_text(**{"'2026-09-05T10:00:00Z'": f"'{value}'"})
    rejects(text, "acquisition.retrieved_at must be a zoned timestamp", repr(value))


def test_record_retrieved_at_without_a_zone_is_rejected():
    text = record_text(**{"'2026-09-05T10:00:00Z'": "'2026-09-05T10:00:00'"})
    rejects(text, "must be a zoned timestamp", "requires a zoned timestamp")


def test_record_retrieved_at_with_an_offset_loads():
    text = record_text(**{"'2026-09-05T10:00:00Z'": "'2026-09-05T15:45:00+05:45'"})
    assert loads(text).node.acquisition.retrieved_at.isoformat() == "2026-09-05T15:45:00+05:45"


@pytest.mark.parametrize(
    ("yaml_value", "reason"),
    [
        ("!!set {B3: null, B8: null}", "input_type=set"),
        ("!!omap [{a: 1}, {b: 2}]", "input_type=tuple"),
        ("!!binary aGVsbG8=", "input_type=bytes"),
        ("!!binary /w==", "input_type=bytes"),
        (".nan", "non-finite number"),
    ],
)
def test_record_parameters_must_be_a_json_object(yaml_value, reason):
    text = record_text(
        parents=f"transformation:\n  parameters:\n    bands: {yaml_value}\nparents"
    )
    rejects(text, "transformation.parameters", reason)


def test_record_parameters_with_a_non_string_key_is_rejected():
    text = record_text(parents="transformation:\n  parameters:\n    1: x\nparents")
    rejects(text, "transformation.parameters must be a JSON object", "valid string")


def test_dumps_refuses_parameters_that_are_not_json():
    rec = ProvenanceRecord(
        **{
            **make_record().model_dump(),
            "transformation": {"parameters": {"raw": b"\xff", "bands": {"B3"}}},
        }
    )
    with pytest.raises(OkfError, match="transformation.parameters must be a JSON object"):
        dumps(doc(rec))


def test_json_parameters_round_trip():
    text = record_text(
        parents="transformation:\n  parameters:\n    bands: [B3, B8]\n"
        "    scale: 1.0e-3\n    nested: {k: null}\nparents"
    )
    loaded = loads(text)
    assert loaded.node.transformation.parameters == {
        "bands": ["B3", "B8"],
        "scale": 0.001,
        "nested": {"k": None},
    }
    assert loads(dumps(loaded)) == loaded


def _nested(depth):
    return "x: " + "[" * depth + "]" * depth + "\n"


def test_deep_flow_sequence_fails_fast():  # Codex finding 5: 1,100 deep
    start = time.monotonic()
    rejects(frontmatter(_nested(1100)), "nests deeper than 64 levels")
    assert time.monotonic() - start < 1.0


def test_deep_block_sequence_fails_fast():
    start = time.monotonic()
    rejects(frontmatter("x:\n" + "- " * 1100 + "y\n"), "nests deeper than 64 levels")
    assert time.monotonic() - start < 1.0


def test_nesting_at_the_limit_parses():
    # The root mapping is level 1, so 63 nested sequences reach level 64.
    rejects(frontmatter(_nested(63)), "okf_version must be")
    rejects(frontmatter(_nested(64)), "nests deeper than 64 levels")


def test_oversized_frontmatter_is_rejected():
    big = "title: " + "a" * (1024 * 1024) + "\n"
    rejects(frontmatter(big), "the limit is 1048576")


def test_recursion_error_becomes_okf_error(monkeypatch):
    from cric_core import okf

    def boom(*args, **kwargs):
        raise RecursionError("maximum recursion depth exceeded")

    monkeypatch.setattr(okf.yaml, "load", boom)
    rejects(obs_text(), "too large or too deep", "RecursionError")


def test_memory_error_becomes_okf_error(monkeypatch):
    from cric_core import okf

    def boom(*args, **kwargs):
        raise MemoryError

    text = obs_text()
    monkeypatch.setattr(okf.Observation, "model_validate", boom)
    rejects(text, "too large or too deep", "MemoryError")


# --- the loader's type map is checked before validation (DJ) -------------


def test_type_map_entry_that_is_not_a_cricobject_class():
    rejects(obs_text(), "not a CRICObject class", types={**DEFAULT_TYPES, "X": dict})


def test_type_map_entry_bound_to_the_wrong_name():
    # Source's class is bound to 'Source', not to 'Entity'.
    rejects(
        obs_text(),
        "SourceObject does not register 'Thing'",
        types={**DEFAULT_TYPES, "Thing": SourceObject},
    )
    rejects(
        obs_text(),
        "SourceObject is not bound to 'Entity'",
        types={**DEFAULT_TYPES, "Entity": SourceObject},
    )


# --- PR 5 residuals: geometry error boundary, timestamp precision ---------


@pytest.mark.parametrize(
    "geometry",
    [
        "    type: []\n    coordinates: [0, 0]\n",
        "    type: {a: 1}\n    coordinates: [0, 0]\n",
        "    type: 1\n    coordinates: [0, 0]\n",
        "    type: Point\n    coordinates: {a: 1}\n",
        "    type: Point\n    coordinates: [[0, 0]]\n",
        "    type: Point\n    coordinates: [0, 0]\n    bbox: [999]\n",
        "    type: Point\n    coordinates: [0, 0]\n    x: .nan\n",
        "    type: Polygon\n    coordinates: [[1, 2]]\n",
        "    type: MultiPolygon\n    coordinates: [[[[0, 0], 1]]]\n",
        "    type: GeometryCollection\n    geometries: [1, [], {type: []}]\n",
        "    type: GeometryCollection\n    geometries: {a: 1}\n",
        "    type: LineString\n    coordinates: 7\n",
    ],
)
def test_malformed_geometry_through_loads_is_always_an_okf_error(geometry):
    text = obs_text(**{"title: Lake area\n": "title: Lake area\nspatial:\n  geometry:\n" + geometry})
    with pytest.raises(
        OkfError, match=r"invalid Observation: 1 validation error for Observation\nspatial\n  Value error, geometry"
    ):
        loads(text)


@pytest.mark.parametrize("fraction", [".1234567", ".123456789"])
def test_record_timestamp_finer_than_microseconds_is_refused(fraction):  # Codex r2 N5
    text = record_text(**{"'2026-09-05T10:00:00Z'": f"'2026-09-05T10:00:00{fraction}Z'"})
    rejects(
        text,
        "acquisition.retrieved_at",
        f"has {len(fraction) - 1} fractional-second digits",
        "keeps microseconds",
        "migration",
    )


def test_record_timestamp_with_microseconds_loads_unchanged():
    text = record_text(**{"'2026-09-05T10:00:00Z'": "'2026-09-05T10:00:00.123456Z'"})
    doc_ = loads(text)
    assert doc_.node.acquisition.retrieved_at.microsecond == 123456
    assert "'2026-09-05T10:00:00.123456Z'" in dumps(doc_)


# --- Codex r3 C2: huge integers stay inside the error boundary ------------

_HUGE = str(10**400)


@pytest.mark.parametrize(
    "geometry",
    [
        f"    type: Point\n    coordinates: [{_HUGE}, 0]\n",
        f"    type: Point\n    coordinates: [0, 0]\n    bbox: [0, 0, {_HUGE}, 1]\n",
        f"    type: LineString\n    coordinates: [[0, 0], [0, {_HUGE}]]\n",
    ],
)
def test_huge_integer_in_geometry_through_loads_is_an_okf_error(geometry):
    text = obs_text(**{"title: Lake area\n": "title: Lake area\nspatial:\n  geometry:\n" + geometry})
    with pytest.raises(OkfError, match=r"spatial\n  Value error, geometry\..*must be in \["):
        loads(text)


def test_huge_integer_in_record_parameters_is_finite_and_round_trips():
    # The record walk shares non_finite_path, which never converts an int.
    text = record_text(parents=f"transformation:\n  parameters:\n    n: {_HUGE}\nparents")
    loaded = loads(text)
    assert loaded.node.transformation.parameters == {"n": 10**400}
    assert loads(dumps(loaded)) == loaded
