"""``CRICObject`` and its first subtypes (Architecture Freeze Point 2).

Validates the base object contract of ADR-0019 and the ``Entity``,
``SourceObject`` and ``Observation`` subtypes. Every model is frozen with
``extra="forbid"``: a subtype key is an extra top-level key, and a subtype may
not redefine a base key (ADR-0019 Decision 1).

Rules enforced here:

- A ``ProvenanceRecord`` is a canonical type but not a ``CRICObject``
  (ADR-0019 Decision 2).
- ``CRICObject`` is never instantiated directly, and a core type name is
  constructed only through its own class (``Entity``, ``SourceObject``,
  ``Observation``), so a subtype's checks cannot be skipped by building it as
  another class. A core type with no class yet cannot be constructed.
- ``id`` is a canonical CRIC ID whose type segment matches ``type`` through the
  stored type map, ``TYPE_SPECS`` (ADR-0004 decisions 5-6, ADR-0020). A domain
  subclass adds its own types with ``type_registry.extension_type``; the map is
  checked and frozen when the class is defined.
- Lineage minimum: every object except a Source names a parent, through
  ``provenance.parent_nodes`` or ``provenance.record_ids``; ``source_nodes``
  alone never suffices (ADR-0019 negative tests). Which nodes those IDs name,
  and whether the chain roots at a Source, is checked on the graph, not here.
- A Source may still carry ``parent_nodes`` and ``record_ids``: a lineage path
  stops at the first Source, so nothing forbids it.
- A Source has no ``uris`` or ``publisher`` key: the PRD gives ``Source``
  neither attribute; the provider is on the ProvenanceRecord's ``source``. A
  ``SourceObject`` subclass with a field accepting either key (by name,
  ``alias``, ``validation_alias``, ``AliasChoices`` or ``AliasPath``) is
  refused when it is defined.
- Key closure cannot be reopened: every subclass must keep ``extra="forbid"``
  and ``frozen=True``, checked when it is defined. A Source subclass may
  also not write ``uris`` or ``publisher``: no field or computed field may
  output either name, by name, alias, ``serialization_alias`` or generated
  alias.
- Key closure applies to a CRICObject's own keys. A domain subclass that
  nests a loose ``BaseModel``, or rewrites its input in a ``mode="before"``
  validator, is deliberate code outside this check, in the same category as
  ruling DR (open question D37).
- ``CORE_TYPE_CLASSES`` maps each core type that has a class to that class;
  the OKF loader's default type map is this mapping.
- An Observation's time is ``temporal.observation_time`` and must state
  something: an empty block asserts nothing (ADR-0021) and is rejected.

See ``decisions/0019-freeze-point-2-cricobject-and-okf-frontmatter.md``,
``decisions/0020-freeze-point-1-domain-namespaces.md`` and
``decisions/0021-freeze-point-3-event-time-uncertainty.md``.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Annotated, Any, ClassVar, Final, Literal, Self

from pydantic import (
    AliasChoices,
    AliasGenerator,
    AliasPath,
    BaseModel,
    ConfigDict,
    StrictStr,
    StringConstraints,
    model_validator,
)

from cric_core.identifiers import CricId
from cric_core.objects.blocks import (
    EpistemicBlock,
    FiniteFloat,
    KnowledgeStateBlock,
    ObjectId,
    ObjectLicensing,
    ProvenancePointer,
    RelationshipEntry,
    SpatialBlock,
)
from cric_core.temporal import Temporal
from cric_core.type_registry import (
    CORE_TYPE_SPECS,
    TypeSpec,
    check_id_for_type,
    validate_type_specs,
)

_NOT_AN_OBJECT: Final = "ProvenanceRecord"
_SOURCE: Final = "Source"

NonEmptyStr = Annotated[StrictStr, StringConstraints(min_length=1)]


_SOURCE_FORBIDDEN: Final = frozenset({"uris", "publisher"})


def _input_keys(name: str, field: Any) -> set[str]:
    """Every top-level input key a field accepts: its name, ``alias``, and
    ``validation_alias`` (a str, each ``AliasChoices`` choice, and the first
    element of each ``AliasPath``). Pydantic 2.14 exposes no resolved list."""
    keys = {name}
    if isinstance(field.alias, str):
        keys.add(field.alias)
    va = field.validation_alias
    paths: list[list[str | int]] = []
    if isinstance(va, str):
        keys.add(va)
    elif isinstance(va, AliasPath):
        paths = [va.convert_to_aliases()]
    elif isinstance(va, AliasChoices):
        paths = va.convert_to_aliases()
    for path in paths:
        if path and isinstance(path[0], str):
            keys.add(path[0])
    return keys


def _generated(generator: Any, name: str) -> set[str]:
    """The names an ``alias_generator`` produces for ``name``."""
    if isinstance(generator, AliasGenerator):
        produced = [
            fn(name)
            for fn in (generator.alias, generator.serialization_alias)
            if fn is not None
        ]
    elif callable(generator):
        produced = [generator(name)]
    else:
        produced = []
    return {key for key in produced if isinstance(key, str)}


def _output_keys(cls: type[BaseModel]) -> set[str]:
    """Every key a model can write: field and computed-field names, their
    ``alias`` and ``serialization_alias``, and whatever a configured
    ``alias_generator`` produces for those names."""
    generator = cls.model_config.get("alias_generator")
    keys: set[str] = set()
    named: list[tuple[str, Any]] = [*cls.model_fields.items()]
    named += cls.model_computed_fields.items()
    for name, info in named:
        keys.add(name)
        for attr in ("alias", "serialization_alias"):
            value = getattr(info, attr, None)
            if isinstance(value, str):
                keys.add(value)
        keys |= _generated(generator, name)
    return keys


class CRICObject(BaseModel):
    """The base object contract (ADR-0019 Decision 1), fields in ADR order.

    Not instantiated directly: construct a typed subclass. ``epistemic`` has
    no default block: an absent block is not ``unknown``.

    A domain subclass extends ``TYPE_SPECS``; the map is validated and frozen
    when the class is defined::

        class GlacialLake(Entity):
            TYPE_SPECS = MappingProxyType(
                {
                    **CORE_TYPE_SPECS,
                    **dict([extension_type("GlacialLake", "cryosphere", "glacial_lake")]),
                }
            )
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    TYPE_SPECS: ClassVar[Mapping[str, TypeSpec]] = CORE_TYPE_SPECS
    # Input keys no field of this class or its subclasses may accept. Collected
    # over the whole MRO, so a subclass cannot clear its parent's set.
    _FORBIDDEN_KEYS: ClassVar[frozenset[str]] = frozenset()

    id: ObjectId
    type: StrictStr
    subtype: StrictStr | None = None
    title: StrictStr
    aliases: tuple[StrictStr, ...] = ()
    schema_version: StrictStr
    ontology_version: StrictStr
    knowledge_state: KnowledgeStateBlock
    temporal: Temporal = Temporal()
    provenance: ProvenancePointer
    licensing: ObjectLicensing
    relationships: tuple[RelationshipEntry, ...] = ()
    tags: tuple[StrictStr, ...] = ()
    spatial: SpatialBlock | None = None
    epistemic: EpistemicBlock | None = None

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:
        super().__pydantic_init_subclass__(**kwargs)
        cls.TYPE_SPECS = validate_type_specs(cls.TYPE_SPECS)
        config = cls.model_config
        if config.get("extra") != "forbid" or config.get("frozen") is not True:
            raise TypeError(
                f"{cls.__name__}: a CRICObject subclass must keep "
                "model_config extra='forbid' and frozen=True (ADR-0019 key "
                f"closure); got extra={config.get('extra')!r}, "
                f"frozen={config.get('frozen')!r}"
            )
        forbidden: set[str] = set()
        for base in cls.__mro__:
            forbidden.update(vars(base).get("_FORBIDDEN_KEYS", ()))
        accepted = {
            key for name, field in cls.model_fields.items() for key in _input_keys(name, field)
        }
        clash = sorted(accepted & forbidden)
        if clash:
            raise TypeError(
                f"{cls.__name__}: a Source may not declare {clash}, as a field "
                "name or any alias; the PRD gives Source neither attribute "
                "(ADR-0019)"
            )
        written = sorted(_output_keys(cls) & forbidden)
        if written:
            raise TypeError(
                f"{cls.__name__}: a Source may not write {written}, as a field "
                "or computed-field name, alias, serialization_alias or "
                "generated alias; the PRD gives Source neither attribute "
                "(ADR-0019)"
            )

    @model_validator(mode="after")
    def _check_type(self) -> Self:
        if self.type == _NOT_AN_OBJECT:
            raise ValueError(
                "a ProvenanceRecord is not a CRICObject (ADR-0019 Decision 2)"
            )
        if type(self) is CRICObject:
            raise ValueError(
                "CRICObject is not instantiated directly; construct a typed subclass"
            )
        if self.type in CORE_TYPE_SPECS:
            owner = CORE_TYPE_CLASSES.get(self.type)
            if owner is None:
                raise ValueError(
                    f"core type {self.type!r} has no class yet and cannot be "
                    "constructed"
                )
            if not isinstance(self, owner):
                raise ValueError(
                    f"core type {self.type!r} is constructed only as "
                    f"{owner.__name__}, not {type(self).__name__}"
                )
        check_id_for_type(CricId.parse(self.id), self.type, type(self).TYPE_SPECS)
        return self

    @model_validator(mode="after")
    def _lineage_minimum(self) -> Self:
        if self.type == _SOURCE:
            return self
        if not (self.provenance.parent_nodes or self.provenance.record_ids):
            raise ValueError(
                "lineage minimum: a non-Source object needs "
                "`provenance.parent_nodes` or `provenance.record_ids`; "
                "`source_nodes` alone does not suffice (ADR-0019)"
            )
        return self


class Entity(CRICObject):
    """A core ``Entity``; no fields beyond the base."""


class SourceObject(CRICObject):
    """A core ``Source``: the base fields only, and exempt from the lineage minimum.

    A subclass may add fields, but no field may accept ``uris`` or
    ``publisher`` as an input key, by name or any alias (ADR-0019): defining
    one raises ``TypeError``.
    """

    _FORBIDDEN_KEYS: ClassVar[frozenset[str]] = _SOURCE_FORBIDDEN

    type: Literal["Source"] = "Source"


class ValueUncertainty(BaseModel):
    """Measurement uncertainty of an Observation's value: ``lower <= upper``."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    lower: FiniteFloat
    upper: FiniteFloat

    @model_validator(mode="after")
    def _order(self) -> Self:
        if self.lower > self.upper:
            raise ValueError("uncertainty must satisfy lower <= upper")
        return self


class Observation(CRICObject):
    """A core ``Observation`` (Core-Ontology ``:171-185``).

    Provisional, not frozen: the subtype keys ``value``, ``unit``,
    ``uncertainty``, ``variable``, ``method`` and ``quality`` are not part of
    Freeze Point 2 and may change before Phase 2 consumes them (open question
    D40: categorical or qualitative values, and the coverage meaning of
    ``uncertainty``). The base keys are frozen.

    ``uncertainty`` is a subtype key for measurement uncertainty (ADR-0019).
    The observation time is ``temporal.observation_time``, not a subtype key.
    """

    type: Literal["Observation"] = "Observation"
    subject_id: ObjectId
    variable: NonEmptyStr
    value: FiniteFloat
    unit: NonEmptyStr
    method: StrictStr | None = None
    source: ObjectId
    quality: StrictStr | None = None
    uncertainty: ValueUncertainty | None = None

    @model_validator(mode="after")
    def _observation_time(self) -> Self:
        ot = self.temporal.observation_time
        if ot is None or (
            ot.start is None
            and ot.end is None
            and ot.acquisition_time is None
            and ot.uncertainty is None
        ):
            raise ValueError(
                "`temporal.observation_time` must set start, end, "
                "acquisition_time or uncertainty; an empty block asserts "
                "nothing (ADR-0021)"
            )
        return self

    @model_validator(mode="after")
    def _value_in_uncertainty(self) -> Self:
        u = self.uncertainty
        if u is not None and not u.lower <= self.value <= u.upper:
            raise ValueError(
                "value outside its uncertainty: need lower <= value <= upper"
            )
        return self


# Each core type name is constructed only through its own class (and that
# class's subclasses). A core type absent here has no class yet.
CORE_TYPE_CLASSES: Final[Mapping[str, type[CRICObject]]] = MappingProxyType(
    {
        "Entity": Entity,
        "Source": SourceObject,
        "Observation": Observation,
    }
)
