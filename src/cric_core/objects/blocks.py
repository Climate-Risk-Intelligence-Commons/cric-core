"""The component blocks of a CRICObject (Architecture Freeze Point 2).

Validates the knowledge-state, licensing, relationship, spatial, epistemic and
provenance-pointer blocks that an object embeds, per ADR-0019. Every model is
frozen with ``extra="forbid"``, so a misspelt or retired key is an error, not
silently dropped.

Rules enforced here:

- Numbers are finite floats; ``bool`` and ``str`` are never coerced (ADR-0019).
- ``NegativeCaseValue`` is the closed registry §6 vocabulary, in which unknown
  is not negative (Constitutional Rule 6). It is not yet attached to any field.
  ``false`` and ``absent`` are not epistemic statuses.
- A spatial block always carries a CRS. Inline ``geometry`` must be a valid
  RFC 7946 geometry and requires WGS84. Every WGS84 position is range-checked:
  each geometry position, the centroid and the bbox corners (ADR-0015).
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

# A number PyYAML (YAML 1.1) leaves as a string: an exponent with no dot or no
# sign, such as ``1e-3`` or ``1.0e3``.
_EXPONENT_STRING = re.compile(r"[-+]?([0-9]+(\.[0-9]*)?|\.[0-9]+)[eE][-+]?[0-9]+")


def _reject_bool_and_str(value: Any) -> Any:
    # Pydantic's lax float turns `true` into 1.0 and "0.9" into 0.9. A ValueError
    # (not TypeError) is what Pydantic reports as a ValidationError.
    if isinstance(value, str) and _EXPONENT_STRING.fullmatch(value):
        raise ValueError(
            f"must be a number, not a bool or str: YAML 1.1 reads {value!r} as a "
            "string; write floats with a dot, e.g. 1.0e-3"
        )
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


_COLLECTION: Final = "GeometryCollection"
_GEOMETRY_TYPES: Final = frozenset(
    {
        "Point",
        "MultiPoint",
        "LineString",
        "MultiLineString",
        "Polygon",
        "MultiPolygon",
        _COLLECTION,
    }
)
_WGS84: Final = "EPSG:4326"


# Pydantic reports a ValueError raised in a validator as a ValidationError, so
# the type checks below raise ValueError, not TypeError.
def _check_lon_lat(lon: float, lat: float, where: str = "") -> None:
    if not -180.0 <= lon <= 180.0:
        raise ValueError(f"{where}longitude must be in [-180, 180] for EPSG:4326")
    if not -90.0 <= lat <= 90.0:
        raise ValueError(f"{where}latitude must be in [-90, 90] for EPSG:4326")


def _finite(n: float) -> bool:
    """Finite without converting an ``int`` to ``float``: a huge int would
    raise ``OverflowError``; the range checks then reject it."""
    return isinstance(n, int) or math.isfinite(n)


def _position(value: Any, where: str) -> list[float]:
    """An RFC 7946 position: 2-3 finite numbers, longitude and latitude in range."""
    if not isinstance(value, list) or not 2 <= len(value) <= 3:
        raise ValueError(f"{where}: a position is an array of 2 or 3 numbers")
    for n in value:
        if isinstance(n, bool) or not isinstance(n, int | float):
            raise ValueError(f"{where}: a coordinate must be a number, not {n!r}")  # noqa: TRY004
        if not _finite(n):
            raise ValueError(f"{where}: a coordinate must be finite")
    _check_lon_lat(value[0], value[1], f"{where}: ")
    return value


def _array(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{where}: must be an array")  # noqa: TRY004
    return value


def _positions(value: Any, where: str, minimum: int = 0) -> list[list[float]]:
    out = [_position(p, f"{where}[{n}]") for n, p in enumerate(_array(value, where))]
    if len(out) < minimum:
        raise ValueError(f"{where}: needs at least {minimum} positions")
    return out


def _line(value: Any, where: str) -> None:
    _positions(value, where, minimum=2)  # RFC 7946 §3.1.4


def _polygon(value: Any, where: str) -> None:
    for n, ring in enumerate(_array(value, where)):  # RFC 7946 §3.1.6
        positions = _positions(ring, f"{where}[{n}]", minimum=4)
        if positions[0] != positions[-1]:
            raise ValueError(f"{where}[{n}]: a linear ring must be closed")


def non_finite_path(value: Any, path: str = "") -> str | None:
    """The path of the first NaN or infinite float in a JSON value, or None.

    Shared by the spatial block and the OKF record checks; iterative, so depth
    is not limited by the Python stack.
    """
    stack: list[tuple[Any, str]] = [(value, path)]
    while stack:
        item, at = stack.pop()
        if isinstance(item, float) and not math.isfinite(item):
            return at or "(root)"
        if isinstance(item, dict):
            stack.extend((v, f"{at}.{k}" if at else str(k)) for k, v in item.items())
        elif isinstance(item, list):
            stack.extend((v, f"{at}[{n}]") for n, v in enumerate(item))
    return None


def _member_bbox(value: Any, where: str) -> None:
    """An RFC 7946 §5 ``bbox`` member: 2n finite numbers, n = 2 or 3, in range."""
    if not isinstance(value, list) or len(value) not in (4, 6):
        raise ValueError(f"{where}: a bbox is an array of 4 or 6 numbers")
    for n in value:
        if isinstance(n, bool) or not isinstance(n, int | float):
            raise ValueError(f"{where}: a bbox value must be a number, not {n!r}")  # noqa: TRY004
        if not _finite(n):
            raise ValueError(f"{where}: a bbox value must be finite")
    half = len(value) // 2
    west, south, east, north = value[0], value[1], value[half], value[half + 1]
    _check_lon_lat(west, south, f"{where}: ")
    _check_lon_lat(east, north, f"{where}: ")
    # west > east is a box crossing the antimeridian (RFC 7946 §5.2).
    if south > north:
        raise ValueError(f"{where}: a bbox must satisfy south <= north")
    if len(value) == 6 and value[2] > value[5]:
        raise ValueError(f"{where}: a 3D bbox must satisfy min altitude <= max altitude")


def _check_geometry(geometry: Any, where: str = "geometry") -> None:
    """Check one RFC 7946 geometry, recursing into a GeometryCollection."""
    if not isinstance(geometry, dict):
        raise ValueError(f"{where}: must be a GeoJSON geometry object")  # noqa: TRY004
    kind = geometry.get("type")
    if not isinstance(kind, str) or kind not in _GEOMETRY_TYPES:
        raise ValueError(f"{where}.type must be one of {sorted(_GEOMETRY_TYPES)}")
    if "bbox" in geometry:
        _member_bbox(geometry["bbox"], f"{where}.bbox")
    if kind == _COLLECTION:
        if "geometries" not in geometry:
            raise ValueError(f"{where}: a GeometryCollection needs `geometries`")
        if "coordinates" in geometry:
            raise ValueError(f"{where}: a GeometryCollection has no `coordinates`")
        for n, member in enumerate(_array(geometry["geometries"], f"{where}.geometries")):
            _check_geometry(member, f"{where}.geometries[{n}]")
        return
    if "coordinates" not in geometry:
        raise ValueError(f"{where}: a {kind} needs `coordinates`")
    if "geometries" in geometry:
        raise ValueError(f"{where}: a {kind} has no `geometries`")
    coords, at = geometry["coordinates"], f"{where}.coordinates"
    if kind == "Point":
        _position(coords, at)
    elif kind == "MultiPoint":
        _positions(coords, at)
    elif kind == "LineString":
        _line(coords, at)
    elif kind == "MultiLineString":
        for n, line in enumerate(_array(coords, at)):
            _line(line, f"{at}[{n}]")
    elif kind == "Polygon":
        _polygon(coords, at)
    else:  # MultiPolygon
        for n, polygon in enumerate(_array(coords, at)):
            _polygon(polygon, f"{at}[{n}]")


class SpatialBlock(_Block):
    """Spatial footprint (ADR-0019, ADR-0015).

    ``geometry`` is an RFC 7946 geometry in EPSG:4326: one of the seven
    geometry types (a GeometryCollection may nest), each position 2-3 finite
    numbers with longitude in [-180, 180] and latitude in [-90, 90], a
    LineString of 2 or more positions, and closed Polygon rings of 4 or more.
    A ``bbox`` member, at any level, is 4 or 6 finite numbers in range, with
    south <= north and, in 3D, min altitude <= max altitude.
    Foreign members are allowed but must be finite JSON values throughout.
    Ring winding order is not checked. It is the one mutable container in this
    module: a dict cannot be frozen by Pydantic.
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
            if self.crs != _WGS84:
                raise ValueError(f"inline GeoJSON geometry requires crs {_WGS84}")
            bad = non_finite_path(self.geometry, "geometry")
            if bad is not None:
                raise ValueError(f"{bad}: every number in a geometry must be finite")
            _check_geometry(self.geometry)
        # min_lon > max_lon is a box crossing the antimeridian (RFC 7946 §5).
        if self.bbox is not None and self.bbox[1] > self.bbox[3]:
            raise ValueError("`bbox` must satisfy min_lat <= max_lat")
        if self.crs == _WGS84:
            if self.centroid is not None:
                _check_lon_lat(*self.centroid)
            if self.bbox is not None:
                _check_lon_lat(self.bbox[0], self.bbox[1])
                _check_lon_lat(self.bbox[2], self.bbox[3])
        return self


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
