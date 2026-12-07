"""The component blocks of a CRICObject (Architecture Freeze Point 2).

Validates the knowledge-state, licensing, relationship, spatial, epistemic and
provenance-pointer blocks that an object embeds, per ADR-0019. Every model is
frozen with ``extra="forbid"``, so a misspelt or retired key is an error, not
silently dropped.

Rules enforced here:

- Numbers are finite floats; ``bool`` and ``str`` are never coerced (ADR-0019).
- Negative-case wording is closed: ``false``/``absent`` are not statuses, and
  unknown is not negative (registry §6, Constitutional Rule 6).
- A spatial block always carries a CRS; GeoJSON geometry requires WGS84 and
  WGS84 coordinates are range-checked (ADR-0015).
- ``verified_at`` is a verbatim zoned-timestamp string (ADR-0021).
- ``ProvenancePointer`` holds only plain lineage; transformation, software,
  agent-run and review detail lives on the ProvenanceRecord (ADR-0019
  Decision 7).

See ``decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md``,
``decisions/0015-spatial-closure-geometry-encoding-and-crs.md`` and
``decisions/0021-freeze-point-3-event-time-uncertainty.md``.
"""

from __future__ import annotations

import math
import re
from enum import StrEnum
from typing import Annotated, Any, Final, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    JsonValue,
    StrictStr,
    StringConstraints,
    model_validator,
)

from cric_core.identifiers import CricId
from cric_core.knowledge_state import KnowledgeStateStatus, Origin, VerificationMethod
from cric_core.provenance import LicenceStatus
from cric_core.relationships import RelationshipPredicate
from cric_core.temporal import ValidTime, ZonedTimestamp


def _reject_bool_and_str(value: Any) -> Any:
    # Pydantic's lax float turns `true` into 1.0 and "0.9" into 0.9. A ValueError
    # (not TypeError) is what Pydantic reports as a ValidationError.
    if isinstance(value, bool | str):
        raise ValueError("must be a number, not a bool or str")  # noqa: TRY004
    return value


def _require_finite(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("must be finite")
    return value


FiniteFloat = Annotated[
    float,
    BeforeValidator(_reject_bool_and_str),
    AfterValidator(_require_finite),
]


def _check_cric_id(value: str) -> str:
    CricId.parse(value)  # raises InvalidCricId (a ValueError)
    return value


ObjectId = Annotated[StrictStr, AfterValidator(_check_cric_id)]


class _Block(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class EpistemicStatus(StrEnum):
    """Registry §5 epistemic status."""

    OBSERVED = "observed"
    REPORTED = "reported"
    DERIVED = "derived"
    INFERRED = "inferred"
    SIMULATED = "simulated"
    HYPOTHESISED = "hypothesised"
    DISPUTED = "disputed"
    UNKNOWN = "unknown"


class NegativeCaseValue(StrEnum):
    """Registry §6 negative-case values; unknown is never a negative (registry §6)."""

    CONFIRMED_NEGATIVE = "confirmed_negative"
    PROBABLE_NEGATIVE = "probable_negative"
    NO_KNOWN_EVENT = "no_known_event"
    UNKNOWN = "unknown"
    UNOBSERVED = "unobserved"
    NOT_APPLICABLE = "not_applicable"


class Verification(_Block):
    """Who verified a knowledge state, how and when."""

    method: VerificationMethod | None = None
    verified_by: StrictStr | None = None
    verified_at: ZonedTimestamp | None = None


class KnowledgeStateBlock(_Block):
    """Registry §4 knowledge state (ADR-0019)."""

    status: KnowledgeStateStatus
    origin: Origin
    verification: Verification | None = None


class ObjectLicensing(_Block):
    """Per-object licensing (ADR-0019 Decision 4)."""

    licence: LicenceStatus
    licence_uri: StrictStr | None = None
    attribution: StrictStr | None = None
    redistribution: StrictStr | None = None
    derivative_use: StrictStr | None = None
    notes: StrictStr | None = None


class RelationshipEntry(_Block):
    """An outgoing relationship embedded in an object (ADR-0019).

    There is no ``evidence`` key; evidence linkage is not yet decided.
    """

    predicate: RelationshipPredicate
    target: ObjectId
    confidence: FiniteFloat | None = None
    status: KnowledgeStateStatus | None = None
    source_nodes: tuple[ObjectId, ...] = ()
    valid_time: ValidTime | None = None

    @model_validator(mode="after")
    def _confidence_range(self) -> Self:
        if self.confidence is not None and not 0.0 <= self.confidence <= 1.0:
            raise ValueError("`confidence` must be in [0, 1]")
        return self


_GEOMETRY_TYPES: Final = frozenset(
    {
        "Point",
        "MultiPoint",
        "LineString",
        "MultiLineString",
        "Polygon",
        "MultiPolygon",
        "GeometryCollection",
    }
)
_WGS84: Final = "EPSG:4326"


class SpatialBlock(_Block):
    """Spatial footprint (ADR-0019, ADR-0015).

    ``geometry`` is the one mutable container in this module: a dict cannot be
    frozen by Pydantic. Deeper GeoJSON validation is out of scope.
    """

    geometry: dict[str, JsonValue] | None = None
    geometry_ref: StrictStr | None = None
    centroid: tuple[FiniteFloat, FiniteFloat] | None = None
    bbox: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat] | None = None
    crs: Annotated[StrictStr, StringConstraints(min_length=1)] = _WGS84
    elevation_m: FiniteFloat | None = None
    administrative_units: tuple[StrictStr, ...] = ()
    basin_ids: tuple[StrictStr, ...] = ()

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.geometry is not None:
            if self.geometry.get("type") not in _GEOMETRY_TYPES:
                raise ValueError(
                    f"`geometry.type` must be one of {sorted(_GEOMETRY_TYPES)}"
                )
            if self.crs != _WGS84:
                raise ValueError(f"inline GeoJSON geometry requires crs {_WGS84}")
        # min_lon > max_lon is a box crossing the antimeridian (RFC 7946 §5).
        if self.bbox is not None and self.bbox[1] > self.bbox[3]:
            raise ValueError("`bbox` must satisfy min_lat <= max_lat")
        if self.crs == _WGS84:
            if self.centroid is not None:
                self._check_lon_lat(*self.centroid)
            if self.bbox is not None:
                self._check_lon_lat(self.bbox[0], self.bbox[1])
                self._check_lon_lat(self.bbox[2], self.bbox[3])
        return self

    @staticmethod
    def _check_lon_lat(lon: float, lat: float) -> None:
        if not -180.0 <= lon <= 180.0:
            raise ValueError("longitude must be in [-180, 180] for EPSG:4326")
        if not -90.0 <= lat <= 90.0:
            raise ValueError("latitude must be in [-90, 90] for EPSG:4326")


class Confidence(_Block):
    """A confidence value whose ``scale`` carries its meaning (ADR-0019)."""

    value: FiniteFloat
    scale: Annotated[StrictStr, StringConstraints(min_length=1)]
    method: StrictStr | None = None


class EpistemicBlock(_Block):
    """Registry §5 epistemic block (ADR-0019)."""

    status: EpistemicStatus
    confidence: Confidence | None = None
    uncertainty: StrictStr | None = None
    completeness: StrictStr | None = None


_SHA256 = re.compile(r"[0-9a-f]{64}")


def _check_sha256(value: str) -> str:
    if not _SHA256.fullmatch(value):
        raise ValueError("must be 64 lowercase hex characters")
    return value


class ProvenancePointer(_Block):
    """Embedded lineage pointer: the whole object-level form (ADR-0019 Decision 7).

    Keys that moved to the ProvenanceRecord (transformations, software,
    agent_run_id, human_review_ids, source_uris) are rejected by
    ``extra="forbid"``.
    """

    record_ids: tuple[ObjectId, ...] = ()
    source_nodes: tuple[ObjectId, ...] = ()
    parent_nodes: tuple[ObjectId, ...] = ()
    content_sha256: Annotated[StrictStr, AfterValidator(_check_sha256)] | None = None
