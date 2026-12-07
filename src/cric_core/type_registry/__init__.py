"""The stored type map: CRIC type name to ID type segment.

A type segment is resolved through stored values, never derived from a class
name: ADR-0004 decision 6 makes a PascalCase-to-snake_case derivation
non-authoritative, and ADR-0020 decision 4 resolves a segment through a stored
registry carrying an explicit ``id_segment`` per type. ADR-0020 decision 4a
ratifies the 34 core segments written out below. An unknown type fails
(ADR-0004 decision 5); there is no experimental-type allowance.

A core segment is reserved: it means its core type in every namespace. A
domain type is registered per class with :func:`extension_type` and resolves
by the pair (namespace, segment); :func:`validate_type_specs` checks a whole
map (core entries unchanged, domain entries namespaced, outside the core
segments, and unique per pair). That in-code entry is not ADR-0020's
registration list (decision 6) and mints nothing. Open question D37 (the
registry proper) stays open.

See ``decisions/0004-freeze-point-1-identifier-format.md`` and
``decisions/0020-freeze-point-1-domain-namespaces.md``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from types import MappingProxyType
from typing import Final, NamedTuple

from cric_core.identifiers import CricId


class TypeSpec(NamedTuple):
    """How a type's ID segment resolves.

    ``namespace is None`` marks a core type: its segment is reserved and means
    that type in every namespace (ADR-0020 decision 4). A domain type carries
    its owning namespace.
    """

    id_segment: str
    namespace: str | None = None


# ADR-0020 decision 4a: the 34 registry §3 types, stored, never computed.
# CRICObject and the five roots have no entry.
CORE_TYPE_SPECS: Final[Mapping[str, TypeSpec]] = MappingProxyType(
    {
        "Entity": TypeSpec("entity"),
        "Event": TypeSpec("event"),
        "Observation": TypeSpec("observation"),
        "StateSnapshot": TypeSpec("state_snapshot"),
        "Claim": TypeSpec("claim"),
        "Evidence": TypeSpec("evidence"),
        "Assessment": TypeSpec("assessment"),
        "Source": TypeSpec("source"),
        "Dataset": TypeSpec("dataset"),
        "DatasetVersion": TypeSpec("dataset_version"),
        "DataAsset": TypeSpec("data_asset"),
        "Licence": TypeSpec("licence"),
        "Workflow": TypeSpec("workflow"),
        "TraversalProfile": TypeSpec("traversal_profile"),
        "Agent": TypeSpec("agent"),
        "AgentRun": TypeSpec("agent_run"),
        "Toolset": TypeSpec("toolset"),
        "Model": TypeSpec("model"),
        "ModelRun": TypeSpec("model_run"),
        "TrainingRun": TypeSpec("training_run"),
        "EvaluationRun": TypeSpec("evaluation_run"),
        "TrainingSample": TypeSpec("training_sample"),
        "Label": TypeSpec("label"),
        "FeatureSet": TypeSpec("feature_set"),
        "Prediction": TypeSpec("prediction"),
        "ContextSubgraph": TypeSpec("context_subgraph"),
        "ContextPack": TypeSpec("context_pack"),
        "ReviewRequest": TypeSpec("review_request"),
        "ReviewDecision": TypeSpec("review_decision"),
        "OntologyProposal": TypeSpec("ontology_proposal"),
        "MigrationRecord": TypeSpec("migration_record"),
        "ProvenanceRecord": TypeSpec("provenance_record"),
        "QualityAssessment": TypeSpec("quality_assessment"),
        "UncertaintyAssessment": TypeSpec("uncertainty_assessment"),
    }
)

CORE_ID_SEGMENTS: Final[frozenset[str]] = frozenset(
    spec.id_segment for spec in CORE_TYPE_SPECS.values()
)

_SEGMENT = re.compile(r"[a-z][a-z0-9_]*")


class TypeRegistryError(ValueError):
    """Raised when a type name or ID does not resolve through the type map."""


def extension_type(
    type_name: str, namespace: str, id_segment: str
) -> tuple[str, TypeSpec]:
    """Build a domain type's map entry, for a class's ``TYPE_SPECS``.

    A domain may not redefine a core type, and core segments are reserved in
    every namespace (ADR-0020 decision 4).

    A namespace in ``CORE_NAMESPACES`` is for types owned by the Core
    Maintainer (ADR-0020 ruling AP). This function does not refuse one: a
    domain that registers a type under a core namespace is non-conforming, and
    that is caught at review, not here.
    """
    if type_name in CORE_TYPE_SPECS:
        raise TypeRegistryError(
            f"{type_name!r} is a core type; a domain may not redefine it"
        )
    if not _SEGMENT.fullmatch(namespace):
        raise TypeRegistryError(
            f"namespace {namespace!r} does not match [a-z][a-z0-9_]*"
        )
    if not _SEGMENT.fullmatch(id_segment):
        raise TypeRegistryError(
            f"id_segment {id_segment!r} does not match [a-z][a-z0-9_]*"
        )
    if id_segment in CORE_ID_SEGMENTS:
        raise TypeRegistryError(
            f"id_segment {id_segment!r} is reserved by a core type (ADR-0020)"
        )
    return type_name, TypeSpec(id_segment, namespace)


def validate_type_specs(specs: Mapping[str, TypeSpec]) -> Mapping[str, TypeSpec]:
    """Check a class's whole type map and return it frozen.

    Every core entry must be present and unchanged; every other entry must
    carry a namespace and a segment outside ``CORE_ID_SEGMENTS``; and no two
    non-core entries may share a (namespace, id_segment) pair (ADR-0020
    decision 4). Raises :class:`TypeRegistryError`.
    """
    for name, core in CORE_TYPE_SPECS.items():
        if specs.get(name) != core:
            raise TypeRegistryError(
                f"core type {name!r} must map to {core!r}, got {specs.get(name)!r}"
            )
    seen: dict[tuple[str, str], str] = {}
    for name, spec in specs.items():
        if name in CORE_TYPE_SPECS:
            continue
        if spec.namespace is None:
            raise TypeRegistryError(f"non-core type {name!r} has no namespace")
        if not (
            _SEGMENT.fullmatch(spec.namespace) and _SEGMENT.fullmatch(spec.id_segment)
        ):
            raise TypeRegistryError(
                f"type {name!r}: namespace and id_segment must match [a-z][a-z0-9_]*"
            )
        if spec.id_segment in CORE_ID_SEGMENTS:
            raise TypeRegistryError(
                f"type {name!r}: id_segment {spec.id_segment!r} is reserved "
                f"by a core type (ADR-0020)"
            )
        pair = (spec.namespace, spec.id_segment)
        if pair in seen:
            raise TypeRegistryError(
                f"types {seen[pair]!r} and {name!r} share namespace/segment {pair!r}"
            )
        seen[pair] = name
    return MappingProxyType(dict(specs))


def check_id_for_type(
    cric_id: CricId, type_name: str, specs: Mapping[str, TypeSpec]
) -> None:
    """Check that ``cric_id`` is an ID of type ``type_name`` under ``specs``.

    Raises :class:`TypeRegistryError` for an unknown type (ADR-0004 decision
    5), a segment mismatch, or a domain type outside its own namespace.
    """
    spec = specs.get(type_name)
    if spec is None:
        raise TypeRegistryError(
            f"unknown type {type_name!r} (ADR-0004 decision 5)"
        )
    if cric_id.type != spec.id_segment:
        raise TypeRegistryError(
            f"type {type_name!r} has ID segment {spec.id_segment!r}, "
            f"but the ID has {cric_id.type!r}"
        )
    if spec.namespace is not None and cric_id.namespace != spec.namespace:
        raise TypeRegistryError(
            f"type {type_name!r} belongs to namespace {spec.namespace!r}, "
            f"but the ID has {cric_id.namespace!r}"
        )


__all__ = [
    "CORE_ID_SEGMENTS",
    "CORE_TYPE_SPECS",
    "TypeRegistryError",
    "TypeSpec",
    "check_id_for_type",
    "extension_type",
    "validate_type_specs",
]
