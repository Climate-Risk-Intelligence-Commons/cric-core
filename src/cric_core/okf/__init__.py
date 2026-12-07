"""OKF files: load and dump one node, and check a loaded graph (Freeze Point 2).

An OKF file is YAML frontmatter between two ``---`` lines, then a Markdown
body. :func:`loads` builds one node from it; :func:`dumps` writes one back;
:func:`check_graph` checks what a set of loaded nodes say about each other.

Rules enforced here:

- YAML is read with a ``yaml.SafeLoader`` subclass, so a tag such as
  ``!!python/object`` is refused, never run. It also refuses anchors and
  aliases (an alias bomb fails at once; :func:`dumps` never writes one),
  merge keys (``<<``) and repeated keys (ADR-0019).
- No temporal value is coerced. In a CRICObject an unquoted date or year loads
  as a YAML ``date`` or ``int`` and fails the strict temporal strings
  (ADR-0021). In a ProvenanceRecord, whose Freeze Point 4 ``retrieved_at`` is
  a lax ``datetime``, every datetime-typed field must be a YAML string and no
  value anywhere may be a YAML ``date`` or ``datetime``. Other Pydantic
  coercion is the models' own. OKF files quote every temporal value;
  :func:`dumps` does so itself.
- The loader dispatches on the file's ``type`` through the ``types`` map and
  never falls back to a base class (ADR-0019). ``DataAsset`` is not a default
  type: its URI and hash keys are a subtype contract outside Freeze Point 2.
- A ``ProvenanceRecord`` file may carry no key, at any depth, outside the
  fields of the record and its sub-models, and its ID must use the ``provenance_record`` segment: core segments
  are reserved (ADR-0020 decision 4).
- A set ``provenance.content_sha256`` must match the SHA-256 of the body, with
  ``\\r\\n`` normalised to ``\\n``.
- :func:`check_graph` applies the validation boundary of ADR-0019 Decision 3:
  references (a record's ``object_id`` included) must resolve, records must
  describe the object naming them, and
  every lineage branch must end at a Source without a cycle. A Source may
  itself carry lineage references; they are checked for dangling IDs, but a
  lineage path stops at the first Source and never follows them (ADR-0019).

See ``decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md``,
``decisions/0020-freeze-point-1-domain-namespaces.md`` and
``decisions/0021-freeze-point-3-event-time-uncertainty.md``.
"""

from __future__ import annotations

import hashlib
import types as _types
import typing
from collections import deque
from collections.abc import Hashable, Iterable, Mapping
from datetime import date
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, NamedTuple

import yaml
from pydantic import BaseModel, ValidationError
from yaml.constructor import ConstructorError

from cric_core.identifiers import CricId, InvalidCricId
from cric_core.objects import CRICObject, Entity, Observation, SourceObject
from cric_core.provenance import ProvenanceRecord
from cric_core.type_registry import CORE_TYPE_SPECS

OKF_VERSION: Final = "0.1"

_DELIMITER: Final = "---"
_RECORD: Final = "ProvenanceRecord"
_SOURCE: Final = "Source"

Node = CRICObject | ProvenanceRecord


class OkfError(ValueError):
    """Raised when an OKF file cannot be loaded as a valid node."""


class OkfDocument(NamedTuple):
    """One OKF file: its node and its Markdown body."""

    node: Node
    body: str


DEFAULT_TYPES: Final[Mapping[str, type[CRICObject]]] = MappingProxyType(
    {"Entity": Entity, "Source": SourceObject, "Observation": Observation}
)


_MERGE_TAG: Final = "tag:yaml.org,2002:merge"


class _OkfLoader(yaml.SafeLoader):
    """``SafeLoader`` that also refuses anchors, aliases, merge keys and
    repeated keys."""

    def compose_node(self, parent: Any, index: Any) -> Any:
        event = self.peek_event()
        mark: Any = event.start_mark
        if isinstance(event, yaml.AliasEvent):
            raise ConstructorError(
                None, None, f"YAML alias *{event.anchor} is not allowed", mark
            )
        anchor = getattr(event, "anchor", None)
        if anchor is not None:
            raise ConstructorError(
                None,
                None,
                f"YAML anchor &{anchor} is not allowed (no alias may refer to it)",
                mark,
            )
        return super().compose_node(parent, index)

    def construct_mapping(self, node: Any, deep: bool = False) -> Any:
        seen: set[Any] = set()
        for key_node, _ in node.value:
            if key_node.tag == _MERGE_TAG:
                raise ConstructorError(
                    None, None, "YAML merge key '<<' is not allowed", key_node.start_mark
                )
            key = self.construct_object(key_node, deep=True)
            if isinstance(key, Hashable) and key in seen:
                raise ConstructorError(
                    None, None, f"repeated key {key!r}", key_node.start_mark
                )
            if isinstance(key, Hashable):
                seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _split(text: str) -> tuple[str, str]:
    """Split ``text`` into frontmatter and body; ``\\n`` or ``\\r\\n`` lines."""
    first = text.find("\n")
    if first == -1 or text[:first].removesuffix("\r") != _DELIMITER:
        raise OkfError("an OKF file must start with '---' on its own line")
    start = pos = first + 1
    while pos <= len(text):
        end = text.find("\n", pos)
        line_end = len(text) if end == -1 else end
        if text[pos:line_end].removesuffix("\r") == _DELIMITER:
            body = "" if end == -1 else text[end + 1 :]
            return text[start:pos], body
        if end == -1:
            break
        pos = end + 1
    raise OkfError("the frontmatter is not closed by a '---' line")


def _load(text: str, types: Mapping[str, type[CRICObject]]) -> OkfDocument:
    raw, body = _split(text)
    try:
        data = yaml.load(raw, Loader=_OkfLoader)  # a SafeLoader subclass
    except yaml.YAMLError as exc:
        raise OkfError(f"the frontmatter is not valid safe YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise OkfError("the frontmatter must be a YAML mapping")

    version = data.pop("okf_version", None)
    if version != OKF_VERSION:
        raise OkfError(f"okf_version must be {OKF_VERSION!r}, got {version!r}")

    type_name = data.get("type")
    if not isinstance(type_name, str):
        raise OkfError(f"the frontmatter has no `type` string, got {type_name!r}")

    node: Node
    if type_name == _RECORD:
        node = _load_record(data)
    else:
        cls = types.get(type_name)
        if cls is None:
            raise OkfError(
                f"unknown type {type_name!r}: not in the loader's type map "
                f"{sorted(types)}"
            )
        try:
            node = cls.model_validate(data)
        except ValidationError as exc:
            raise OkfError(f"invalid {type_name}: {exc}") from exc

    if isinstance(node, CRICObject):
        expected = node.provenance.content_sha256
        if expected is not None:
            actual = hashlib.sha256(
                body.replace("\r\n", "\n").encode("utf-8")
            ).hexdigest()
            if actual != expected:
                raise OkfError(
                    f"body SHA-256 {actual} does not match "
                    f"provenance.content_sha256 {expected}"
                )
    return OkfDocument(node, body)


def _models_in(annotation: Any) -> list[type[BaseModel]]:
    """The BaseModel classes in a field annotation (through ``X | None``)."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return [annotation]
    if typing.get_origin(annotation) in (typing.Union, _types.UnionType):
        return [m for arg in typing.get_args(annotation) for m in _models_in(arg)]
    return []


def _is_datetime(annotation: Any) -> bool:
    if isinstance(annotation, type):
        return issubclass(annotation, date)
    return any(_is_datetime(arg) for arg in typing.get_args(annotation))


def _check_record_keys(model: type[BaseModel], data: Mapping[Any, Any], path: str) -> None:
    """Reject unknown keys at any depth, and datetime fields that are not
    strings. The Freeze Point 4 models neither forbid extras nor are strict."""
    fields = model.model_fields
    known = set(fields) | {f.alias for f in fields.values() if f.alias}
    extra = sorted(f"{path}{key}" for key in map(str, data) if key not in known)
    if extra:
        raise OkfError(f"unknown ProvenanceRecord keys: {extra}")
    for name, field in fields.items():
        key = field.alias or name
        if key not in data or data[key] is None:
            continue
        value = data[key]
        if _is_datetime(field.annotation) and not isinstance(value, str):
            raise OkfError(
                f"ProvenanceRecord {path}{key} must be a quoted YAML string, "
                f"got {type(value).__name__} {value!r}"
            )
        if isinstance(value, Mapping):
            for sub in _models_in(field.annotation):
                _check_record_keys(sub, value, f"{path}{key}.")


def _no_yaml_timestamps(value: Any, path: str) -> None:
    if isinstance(value, date):
        raise OkfError(
            f"ProvenanceRecord {path.rstrip('.')} is an unquoted YAML "
            f"{type(value).__name__}; OKF quotes every temporal value"
        )
    if isinstance(value, Mapping):
        for key, item in value.items():
            _no_yaml_timestamps(item, f"{path}{key}.")
    elif isinstance(value, list):
        for n, item in enumerate(value):
            _no_yaml_timestamps(item, f"{path}[{n}].")


def _load_record(data: dict[Any, Any]) -> ProvenanceRecord:
    _check_record_keys(ProvenanceRecord, data, "")
    _no_yaml_timestamps(data, "")
    segment = CORE_TYPE_SPECS[_RECORD].id_segment
    record_id = data.get("id")
    try:
        parsed = CricId.parse(record_id) if isinstance(record_id, str) else None
    except InvalidCricId as exc:
        raise OkfError(f"invalid ProvenanceRecord id: {exc}") from exc
    if parsed is not None and parsed.type != segment:
        raise OkfError(
            f"a ProvenanceRecord ID must have type segment {segment!r}, got "
            f"{parsed.type!r}: core segments are reserved (ADR-0020 decision 4)"
        )
    try:
        return ProvenanceRecord.model_validate(data)
    except ValidationError as exc:
        raise OkfError(f"invalid {_RECORD}: {exc}") from exc


def loads(
    text: str, types: Mapping[str, type[CRICObject]] = DEFAULT_TYPES
) -> OkfDocument:
    """Load one OKF document from ``text``. Raises :class:`OkfError`."""
    return _load(text, types)


def load_file(
    path: Path, types: Mapping[str, type[CRICObject]] = DEFAULT_TYPES
) -> OkfDocument:
    """Load one OKF file, keeping its line endings. Raises :class:`OkfError`."""
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise OkfError(f"{path}: not UTF-8: {exc}") from exc
    try:
        return _load(text, types)
    except OkfError as exc:
        raise OkfError(f"{path}: {exc}") from exc


def dumps(doc: OkfDocument) -> str:
    """Write one OKF document; :func:`loads` reads it back to an equal one."""
    data = {
        "okf_version": OKF_VERSION,
        **doc.node.model_dump(
            mode="json", by_alias=True, exclude_none=True, exclude_defaults=False
        ),
    }
    frontmatter = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    return f"{_DELIMITER}\n{frontmatter}{_DELIMITER}\n{doc.body}"


# --- the graph check ------------------------------------------------------------


class GraphProblem(NamedTuple):
    """One problem :func:`check_graph` found, attributed to one node."""

    node_id: str
    kind: str
    detail: str


def _references(node: CRICObject) -> list[tuple[str, str]]:
    """(field, ID) pairs that must name a loaded node."""
    refs = [("provenance.parent_nodes", i) for i in node.provenance.parent_nodes]
    refs += [("provenance.source_nodes", i) for i in node.provenance.source_nodes]
    for n, rel in enumerate(node.relationships):
        refs.append((f"relationships[{n}].target", rel.target))
        refs += [(f"relationships[{n}].source_nodes", i) for i in rel.source_nodes]
    if isinstance(node, Observation):
        refs += [("subject_id", node.subject_id), ("source", node.source)]
    return refs


def check_graph(docs: Iterable[OkfDocument]) -> list[GraphProblem]:
    """Check a set of loaded documents against each other (ADR-0019 Decision 3).

    Problem kinds: ``duplicate_id``, ``missing_record``,
    ``record_object_mismatch``, ``dangling_reference``, ``lineage_cycle`` and
    ``lineage_unrooted``. The result is sorted by ``(node_id, kind)``.
    """
    found: list[GraphProblem] = []
    nodes: dict[str, Node] = {}
    counts: dict[str, int] = {}
    for d in docs:
        counts[d.node.id] = counts.get(d.node.id, 0) + 1
        nodes.setdefault(d.node.id, d.node)
    for node_id, count in counts.items():
        if count > 1:
            found.append(
                GraphProblem(node_id, "duplicate_id", f"loaded {count} times")
            )

    edges: dict[str, list[str]] = {}
    unresolved: set[str] = set()
    for node_id, node in nodes.items():
        if isinstance(node, ProvenanceRecord):
            # human_reviews is free text in the FP4 model, so it is not checked.
            refs = [("object_id", node.object_id)]
            refs += [("parents", i) for i in node.parents]
            refs += [("source.node_ids", i) for i in node.source.node_ids]
            found += [
                GraphProblem(node_id, "dangling_reference", f"{field} {ref} is not loaded")
                for field, ref in refs
                if ref not in nodes
            ]
            continue

        found += [
            GraphProblem(node_id, "dangling_reference", f"{field} {ref} is not loaded")
            for field, ref in _references(node)
            if ref not in nodes
        ]
        targets = list(node.provenance.parent_nodes)
        lineage_ok = True
        for record_id in node.provenance.record_ids:
            record = nodes.get(record_id)
            if not isinstance(record, ProvenanceRecord):
                reason = "is not loaded" if record is None else "is not a ProvenanceRecord"
                found.append(
                    GraphProblem(node_id, "missing_record", f"record {record_id} {reason}")
                )
                lineage_ok = False
                continue
            if record.object_id != node_id:
                found.append(
                    GraphProblem(
                        node_id,
                        "record_object_mismatch",
                        f"record {record_id} describes {record.object_id}",
                    )
                )
            targets += record.parents

        if node.type == _SOURCE:
            continue  # a lineage path stops at the first Source
        if any(t not in nodes for t in targets):
            lineage_ok = False
        if not lineage_ok:
            unresolved.add(node_id)
        edges[node_id] = list(dict.fromkeys(t for t in targets if t in nodes))

    for node_id in sorted(_on_cycles(edges)):
        found.append(GraphProblem(node_id, "lineage_cycle", "lies on a lineage cycle"))

    dead_ends = {
        node_id
        for node_id, node in nodes.items()
        if node.type != _SOURCE and not edges.get(node_id) and node_id not in unresolved
    }
    for node_id in sorted(_reaching(dead_ends, edges)):
        node = nodes[node_id]
        if isinstance(node, CRICObject) and node.type != _SOURCE:
            found.append(
                GraphProblem(
                    node_id,
                    "lineage_unrooted",
                    "a lineage branch ends at a node that is not a Source",
                )
            )

    return sorted(found, key=lambda p: (p.node_id, p.kind))


def _on_cycles(edges: Mapping[str, list[str]]) -> set[str]:
    """Nodes on a cycle: in a strongly connected component of two or more
    nodes, or with a self-edge (iterative Tarjan)."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    cyclic: set[str] = set()
    counter = 0
    for root in edges:
        if root in index:
            continue
        work = [(root, 0)]
        while work:
            v, i = work.pop()
            if i == 0:
                index[v] = low[v] = counter
                counter += 1
                stack.append(v)
                on_stack.add(v)
            succ = edges.get(v, [])
            if i < len(succ):
                work.append((v, i + 1))
                w = succ[i]
                if w not in index:
                    work.append((w, 0))
                elif w in on_stack:
                    low[v] = min(low[v], index[w])
                continue
            if low[v] == index[v]:
                component = []
                while True:
                    w = stack.pop()
                    on_stack.discard(w)
                    component.append(w)
                    if w == v:
                        break
                if len(component) > 1 or v in edges.get(v, []):
                    cyclic.update(component)
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[v])
    return cyclic


def _reaching(targets: set[str], edges: Mapping[str, list[str]]) -> set[str]:
    """Every node from which some node in ``targets`` is reachable (inclusive)."""
    reverse: dict[str, list[str]] = {}
    for v, succ in edges.items():
        for w in succ:
            reverse.setdefault(w, []).append(v)
    seen = set(targets)
    queue = deque(targets)
    while queue:
        w = queue.popleft()
        for v in reverse.get(w, []):
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return seen


__all__ = [
    "DEFAULT_TYPES",
    "OKF_VERSION",
    "GraphProblem",
    "Node",
    "OkfDocument",
    "OkfError",
    "check_graph",
    "dumps",
    "load_file",
    "loads",
]
