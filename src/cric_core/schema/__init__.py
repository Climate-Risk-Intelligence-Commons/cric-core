"""JSON Schema export for the published object models (ADR-0019).

Exports one schema per model in :data:`EXPORTED`. Output is deterministic
(sorted keys, two-space indent, trailing newline) so the CI drift check
(``python -m cric_core.schema --check``) never flaps.

The schema carries structure and key closure only. Everything below is
enforced in Python only, and the Pydantic models are the authority:

- the temporal string grammar, ordering and ``from <= to``;
- the CRIC id pattern;
- type and class ownership, and the type map (a ``ClassVar``);
- lineage;
- every ``model_validator`` cross-field check.

A schema-valid document can therefore still fail Pydantic validation or
``check_graph``; never treat the schema as a validator of record.

Pydantic drift: a pydantic upgrade can change the generated schemas and turn
the Schema freshness check red. When that happens, regenerate in the same
commit as the version bump and review the diff. Pydantic is not pinned
exactly (see ``pyproject.toml``).

``--check`` reports a missing or differing expected file, and any unexpected
``*.schema.json`` in the directory; other files are ignored.
"""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from cric_core.objects import CRICObject, Entity, Observation, SourceObject
from cric_core.provenance import ProvenanceRecord

EXPORTED: Final[tuple[type[BaseModel], ...]] = (
    CRICObject,
    Entity,
    SourceObject,
    Observation,
    ProvenanceRecord,
)

__all__ = ["EXPORTED", "export_schemas", "main", "write_schemas"]


def export_schemas() -> dict[str, str]:
    """Return ``{filename: schema text}`` for every exported model."""
    return {
        f"{cls.__name__}.schema.json": json.dumps(
            cls.model_json_schema(by_alias=True, mode="validation"),
            indent=2,
            sort_keys=True,
        )
        + "\n"
        for cls in EXPORTED
    }


def write_schemas(out_dir: Path) -> None:
    """Write every exported schema into ``out_dir``, creating it if needed."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, text in export_schemas().items():
        (out_dir / name).write_text(text, encoding="utf-8", newline="\n")


def _drifted(out_dir: Path) -> list[str]:
    drifted = []
    for name, text in export_schemas().items():
        path = out_dir / name
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            drifted.append(name)
    if out_dir.is_dir():
        expected = set(export_schemas())
        drifted.extend(
            p.name for p in sorted(out_dir.glob("*.schema.json")) if p.name not in expected
        )
    return drifted


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry: write the schemas, or with ``--check`` report drift."""
    parser = argparse.ArgumentParser(prog="python -m cric_core.schema")
    parser.add_argument("--check", action="store_true", help="fail if files differ")
    parser.add_argument("--out", type=Path, default=Path("schemas"))
    args = parser.parse_args(argv)
    if args.check:
        drifted = _drifted(args.out)
        if drifted:
            print("Schema drift:", *drifted, sep="\n  ")
            print("Run: python -m cric_core.schema")
            return 1
        return 0
    write_schemas(args.out)
    return 0
