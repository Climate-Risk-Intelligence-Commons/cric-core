"""Tests for `cric_core.schema`: JSON Schema export and the drift check (ADR-0019)."""

import json
from pathlib import Path

import jsonschema
import pytest

from cric_core.schema import EXPORTED, export_schemas, main, write_schemas

EXPECTED_NAMES = {
    "CRICObject.schema.json",
    "Entity.schema.json",
    "SourceObject.schema.json",
    "Observation.schema.json",
    "ProvenanceRecord.schema.json",
}


def _crico() -> dict[str, object]:
    loaded: dict[str, object] = json.loads(export_schemas()["CRICObject.schema.json"])
    return loaded


def test_exported_filenames() -> None:
    assert set(export_schemas()) == EXPECTED_NAMES
    assert len(EXPORTED) == 5


def test_every_schema_is_valid_json_schema() -> None:
    for text in export_schemas().values():
        jsonschema.Draft202012Validator.check_schema(json.loads(text))


def test_export_is_deterministic_and_sorted() -> None:
    first = export_schemas()
    assert first == export_schemas()
    for text in first.values():
        assert text.endswith("\n")
        assert text == json.dumps(json.loads(text), indent=2, sort_keys=True) + "\n"


def test_valid_time_uses_from_alias() -> None:
    defs = _crico()["$defs"]
    assert isinstance(defs, dict)
    entry = defs["RelationshipEntry"]["properties"]["valid_time"]
    assert entry["anyOf"][0] == {"$ref": "#/$defs/ValidTime"}
    props = defs["ValidTime"]["properties"]
    assert "from" in props
    assert "valid_from" not in props


def test_confidence_is_object_with_required_value_and_scale() -> None:
    defs = _crico()["$defs"]
    assert isinstance(defs, dict)
    conf = defs["Confidence"]
    assert conf["type"] == "object"
    assert {"value", "scale"} <= set(conf["required"])


def test_source_object_has_no_uris() -> None:
    schema = json.loads(export_schemas()["SourceObject.schema.json"])
    assert "uris" not in schema["properties"]


def test_check_passes_after_write_and_fails_after_edit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_schemas(tmp_path)
    assert main(["--check", "--out", str(tmp_path)]) == 0
    target = tmp_path / "Entity.schema.json"
    target.write_text(target.read_text() + " ")
    assert main(["--check", "--out", str(tmp_path)]) == 1
    assert "Entity.schema.json" in capsys.readouterr().out


def test_check_reports_missing_file(tmp_path: Path) -> None:
    write_schemas(tmp_path)
    (tmp_path / "Observation.schema.json").unlink()
    assert main(["--check", "--out", str(tmp_path)]) == 1


def test_default_write_then_check(tmp_path: Path) -> None:
    assert main(["--out", str(tmp_path)]) == 0
    assert {p.name for p in tmp_path.iterdir()} == EXPECTED_NAMES
