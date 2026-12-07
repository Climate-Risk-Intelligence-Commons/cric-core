"""OKF files: load and dump one node, and check a loaded graph (Freeze Point 2).

An OKF file is YAML frontmatter between two ``---`` lines, then a Markdown
body. :func:`loads` builds one node from it; :func:`dumps` writes one back;
:func:`check_graph` checks what a set of loaded nodes say about each other.

Rules enforced here:

- YAML is read with a ``yaml.SafeLoader`` subclass, so a tag such as
  ``!!python/object`` is refused, never run. It also refuses anchors and
  aliases (an alias bomb fails at once; :func:`dumps` never writes one),
  merge keys (``<<``) and repeated keys (ADR-0019).
- The frontmatter is at most 1 MiB and nests at most 64 levels. A
  ``RecursionError`` or ``MemoryError`` while parsing or validating becomes an
  :class:`OkfError`.
- Temporal values. In a CRICObject every temporal value is a strict string
  kept verbatim: an unquoted date or year loads as a YAML ``date`` or ``int``
  and fails (ADR-0021). In a ProvenanceRecord, no value anywhere may be a YAML
  ``date`` or ``datetime``, and every datetime-typed field (Freeze Point 4's
  ``retrieved_at``) must be a quoted string in the ADR-0021 zoned-timestamp
  grammar, so ``'0'``, ``'2024'`` and ``'2024-10-01'`` are refused. That
  string is then parsed by the Freeze Point 4 model's ``datetime`` field: it
  is not kept verbatim, and :func:`dumps` may write an equal instant in another
  form (``+00:00`` as ``Z``). A fraction finer than microseconds (more than 6
  digits) is refused rather than silently truncated; keeping it needs a
  Freeze Point 4 migration (follow-up).
  Other Pydantic coercion is the models' own. :func:`dumps` quotes every
  temporal value itself.
- The loader dispatches on the file's ``type`` through the ``types`` map and
  never falls back to a base class (ADR-0019). Before validating, it checks
  the whole map: each class declares ``type`` as ``Literal[name]`` with
  default ``name`` (or is the core class of a core name) and has ``name`` in
  its ``TYPE_SPECS``, and no two names share a domain (namespace, segment).
  Known limitation (ruling DR, a D37 follow-up): a declared ``Literal`` is
  taken as ownership, so a caller who maps a class that declares the right
  ``Literal`` but omits the real class's fields still loads through it; only
  an authoritative name-to-class registry can close that.
  ``DataAsset`` is not a default type: its URI and hash keys are a subtype
  contract outside Freeze Point 2.
- A ``ProvenanceRecord`` file may carry no key, at any depth, outside the
  fields of the record and its sub-models, and its ID must use the
  ``provenance_record`` segment: core segments are reserved (ADR-0020
  decision 4). A free-form mapping (``transformation.parameters``) must be a
  ``dict[str, JsonValue]`` of finite numbers, so ``!!set``, ``!!omap`` and
  ``!!binary`` values are refused.
- A set ``provenance.content_sha256`` must match the SHA-256 of the body, with
  ``\\r\\n`` normalised to ``\\n``. :func:`dumps` checks it too, and raises
  only :class:`OkfError`.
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
import re
import types as _types
import typing
from collections import deque
from collections.abc import Hashable, Iterable, Mapping
from datetime import date
from pathlib import Path
from typing import Any, Final, Literal, NamedTuple

import yaml
from pydantic import BaseModel, JsonValue, TypeAdapter, ValidationError
from pydantic_core import PydanticSerializationError
from yaml.constructor import ConstructorError

from cric_core.identifiers import CricId, InvalidCricId
from cric_core.objects import CORE_TYPE_CLASSES, CRICObject, Observation
from cric_core.objects.blocks import non_finite_path
from cric_core.provenance import ProvenanceRecord
from cric_core.temporal import ZonedTimestamp
from cric_core.type_registry import CORE_TYPE_SPECS

OKF_VERSION: Final = "0.1"

_DELIMITER: Final = "---"
_RECORD: Final = "ProvenanceRecord"
_SOURCE: Final = "Source"
MAX_FRONTMATTER_BYTES: Final = 1024 * 1024
MAX_DEPTH: Final = 64

Node = CRICObject | ProvenanceRecord


class OkfError(ValueError):
    """Raised when an OKF file cannot be loaded as a valid node."""


class OkfDocument(NamedTuple):
    """One OKF file: its node and its Markdown body."""

    node: Node
    body: str


# The core classes, from the one map in cric_core.objects.base.
DEFAULT_TYPES: Final[Mapping[str, type[CRICObject]]] = CORE_TYPE_CLASSES


_MERGE_TAG: Final = "tag:yaml.org,2002:merge"


class _OkfLoader(yaml.SafeLoader):
    """``SafeLoader`` that also refuses anchors, aliases, merge keys, repeated
    keys and nesting deeper than ``MAX_DEPTH``."""

    _depth = 0

    def compose_node(self, parent: Any, index: Any) -> Any:
        event = self.peek_event()
        mark: Any = event.start_mark
        if self._depth >= MAX_DEPTH:
            raise ConstructorError(
                None, None, f"YAML nests deeper than {MAX_DEPTH} levels", mark
            )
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
        self._depth += 1
        try:
            return super().compose_node(parent, index)
        finally:
            self._depth -= 1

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


def _check_types(types: Mapping[str, type[CRICObject]]) -> None:
    """Check that each class in a loader map is bound to its name.

    A class is bound to ``name`` if ``name`` is in its ``TYPE_SPECS`` and it
    declares ``type`` as ``Literal[name]`` with default ``name``. A core class
    (``Entity``) is bound to its own core name, though its ``type`` is open
    for subclasses to narrow. No two names may share a domain (namespace,
    segment) pair. Raises :class:`OkfError`.
    """
    pairs: dict[tuple[str, str], str] = {}
    for name, cls in types.items():
        if not (isinstance(cls, type) and issubclass(cls, CRICObject)):
            raise OkfError(f"type map: {name!r} maps to {cls!r}, not a CRICObject class")
        if name not in cls.TYPE_SPECS:
            raise OkfError(
                f"type map: {cls.__name__} does not register {name!r} in its TYPE_SPECS"
            )
        field = cls.model_fields.get("type")
        bound = field is not None and (
            typing.get_origin(field.annotation) is Literal
            and typing.get_args(field.annotation) == (name,)
            and field.default == name
        )
        if not bound and CORE_TYPE_CLASSES.get(name) is not cls:
            raise OkfError(
                f"type map: {cls.__name__} is not bound to {name!r}: it must "
                f"declare `type: Literal[{name!r}] = {name!r}`"
            )
        spec = cls.TYPE_SPECS[name]
        if spec.namespace is None:
            continue
        pair = (spec.namespace, spec.id_segment)
        if pair in pairs:
            raise OkfError(
                f"type map: {pairs[pair]!r} and {name!r} both claim "
                f"namespace/segment {pair!r}"
            )
        pairs[pair] = name


def _load(text: str, types: Mapping[str, type[CRICObject]]) -> OkfDocument:
    try:
        return _load_unguarded(text, types)
    except (RecursionError, MemoryError) as exc:
        raise OkfError(
            f"the frontmatter is too large or too deep to load: {type(exc).__name__}"
        ) from exc


def _load_unguarded(text: str, types: Mapping[str, type[CRICObject]]) -> OkfDocument:
    _check_types(types)
    raw, body = _split(text)
    size = len(raw.encode("utf-8"))
    if size > MAX_FRONTMATTER_BYTES:
        raise OkfError(
            f"the frontmatter is {size} bytes; the limit is {MAX_FRONTMATTER_BYTES}"
        )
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

    _check_body_hash(node, body)
    return OkfDocument(node, body)


def _check_body_hash(node: Node, body: str) -> None:
    if not isinstance(node, CRICObject):
        return
    expected = node.provenance.content_sha256
    if expected is None:
        return
    actual = hashlib.sha256(body.replace("\r\n", "\n").encode("utf-8")).hexdigest()
    if actual != expected:
        raise OkfError(
            f"body SHA-256 {actual} does not match provenance.content_sha256 {expected}"
        )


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


def _is_free_form(annotation: Any) -> bool:
    """Whether a field annotation is (or includes) a free-form ``dict``."""
    if typing.get_origin(annotation) is dict or annotation is dict:
        return True
    return any(_is_free_form(arg) for arg in typing.get_args(annotation))


_ZONED: Final = TypeAdapter(ZonedTimestamp)
# The fraction of an already grammar-checked timestamp: its only '.'.
_FRACTION: Final = re.compile(r"\.([0-9]+)")
_MAX_FRACTION_DIGITS: Final = 6  # a Python datetime holds microseconds
_JSON_OBJECT: Final = TypeAdapter(dict[str, JsonValue])


def _check_record_keys(
    model: type[BaseModel],
    data: Mapping[Any, Any],
    path: str,
    free_form: list[tuple[str, Any]],
) -> None:
    """Reject unknown keys at any depth, and datetime fields that are not
    zoned-timestamp strings. The Freeze Point 4 models neither forbid extras
    nor are strict. Free-form mappings are collected into ``free_form``."""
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
        if _is_datetime(field.annotation):
            if not isinstance(value, str):
                raise OkfError(
                    f"ProvenanceRecord {path}{key} must be a quoted YAML string, "
                    f"got {type(value).__name__} {value!r}"
                )
            try:
                _ZONED.validate_python(value)
            except ValidationError as exc:
                raise OkfError(
                    f"ProvenanceRecord {path}{key} must be a zoned timestamp "
                    f"(ADR-0021), got {value!r}: {exc.errors()[0]['msg']}"
                ) from exc
            fraction = _FRACTION.search(value)
            if fraction is not None and len(fraction[1]) > _MAX_FRACTION_DIGITS:
                raise OkfError(
                    f"ProvenanceRecord {path}{key} {value!r} has "
                    f"{len(fraction[1])} fractional-second digits; the Freeze "
                    f"Point 4 model keeps microseconds ({_MAX_FRACTION_DIGITS} "
                    "digits) and would silently truncate it. Finer precision "
                    "needs a model migration (follow-up)."
                )
        if _is_free_form(field.annotation):
            free_form.append((f"{path}{key}", value))
        elif isinstance(value, Mapping):
            for sub in _models_in(field.annotation):
                _check_record_keys(sub, value, f"{path}{key}.", free_form)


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


def _check_json_object(path: str, value: Any) -> None:
    """A free-form record mapping must be ``dict[str, JsonValue]`` with finite
    numbers, so that it dumps and loads back unchanged."""
    try:
        _JSON_OBJECT.validate_python(value, strict=True)
    except ValidationError as exc:
        raise OkfError(
            f"ProvenanceRecord {path} must be a JSON object (dict[str, JsonValue]): {exc}"
        ) from exc
    bad = non_finite_path(value, path)
    if bad is not None:
        raise OkfError(f"ProvenanceRecord {bad} holds a non-finite number")


def _load_record(data: dict[Any, Any]) -> ProvenanceRecord:
    free_form: list[tuple[str, Any]] = []
    _check_record_keys(ProvenanceRecord, data, "", free_form)
    _no_yaml_timestamps(data, "")
    for path, value in free_form:
        _check_json_object(path, value)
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
    """Write one OKF document; :func:`loads` reads it back to an equal one.

    Raises :class:`OkfError`, never another exception, for a document that
    could not load back: a body that does not match a set
    ``provenance.content_sha256``, or a record whose free-form mapping is not
    a JSON object.
    """
    _check_body_hash(doc.node, doc.body)
    node = doc.node
    transformation = node.transformation if isinstance(node, ProvenanceRecord) else None
    if transformation is not None and transformation.parameters is not None:
        _check_json_object("transformation.parameters", transformation.parameters)
    try:
        data = {
            "okf_version": OKF_VERSION,
            **node.model_dump(
                mode="json", by_alias=True, exclude_none=True, exclude_defaults=False
            ),
        }
        frontmatter = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    except (PydanticSerializationError, yaml.YAMLError, ValueError, TypeError) as exc:
        raise OkfError(f"cannot dump {node.type} {node.id}: {exc}") from exc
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

    Known gaps, left as follow-ups:

    - ``Observation.source`` must resolve, but the node it names is not checked
      to be a Source.
    - A record whose ``object_id`` names a loaded object that does not list the
      record in ``provenance.record_ids`` is not reported.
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
    "MAX_DEPTH",
    "MAX_FRONTMATTER_BYTES",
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
