"""A test-only domain extension: ``GlacialLake``, an ``Entity`` subtype.

Registers its own type segment on its own class with ``extension_type``,
never derived from the class name and never in the core map (ADR-0020
decision 4). The ``cryosphere`` namespace is not registered: these IDs live
only in ``tests/`` and mint nothing (ADR-0020 decision 6, ruling AW).
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import ClassVar, Literal

from cric_core.objects import CRICObject, Entity
from cric_core.okf import DEFAULT_TYPES
from cric_core.type_registry import CORE_TYPE_SPECS, TypeSpec, extension_type


class LakeClassification(StrEnum):
    """Glacial-lake classification; ``unknown`` is not a negative (Rule 6)."""

    PROGLACIAL = "proglacial"
    SUPRAGLACIAL = "supraglacial"
    MORAINE_DAMMED = "moraine_dammed"
    ICE_DAMMED = "ice_dammed"
    BEDROCK_DAMMED = "bedrock_dammed"
    LANDSLIDE_DAMMED = "landslide_dammed"
    COMPOSITE = "composite"
    UNCLASSIFIED = "unclassified"
    UNKNOWN = "unknown"


class GlacialLake(Entity):
    """A glacial lake (test-only extension of ``Entity``)."""

    TYPE_SPECS: ClassVar[Mapping[str, TypeSpec]] = MappingProxyType(
        {
            **CORE_TYPE_SPECS,
            **dict([extension_type("GlacialLake", "cryosphere", "glacial_lake")]),
        }
    )

    type: Literal["GlacialLake"] = "GlacialLake"
    classification: tuple[LakeClassification, ...] = ()


SLICE_TYPES: Mapping[str, type[CRICObject]] = {
    **DEFAULT_TYPES,
    "GlacialLake": GlacialLake,
}
