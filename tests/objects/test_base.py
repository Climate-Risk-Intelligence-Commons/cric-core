"""Tests for `cric_core.objects.base` (Freeze Point 2, ADR-0019).

Covers the base field set, the lineage minimum (ADR-0019 negative tests), the
stored type map (ADR-0004 decision 5, ADR-0020) and the Observation subtype
(Core-Ontology `:171-185`, ADR-0021).
"""

import copy
import typing
from types import MappingProxyType

import pytest
from pydantic import ValidationError

from cric_core.objects import (
    CRICObject,
    Entity,
    EpistemicStatus,
    Observation,
    SourceObject,
    ValueUncertainty,
)
from cric_core.temporal import Temporal
from cric_core.type_registry import (
    CORE_TYPE_SPECS,
    TypeRegistryError,
    TypeSpec,
    extension_type,
)

OBS_ID = "CRIC:core:observation:01HZY3K7Q8M2N4P6R8T0V2W4X8"
RECORD_ID = "CRIC:core:provenance_record:01HZY3K7Q8M2N4P6R8T0V2W4XA"
SOURCE_ID = "CRIC:core:source:01HZY3K7Q8M2N4P6R8T0V2W4X6"
ENTITY_ID = "CRIC:core:entity:01HZY3K7Q8M2N4P6R8T0V2W4X4"
CLAIM_ID = "CRIC:core:claim:01HZY3K7Q8M2N4P6R8T0V2W4X8"
FLOOD_SOURCE_ID = "CRIC:flood:source:01HZY3K7Q8M2N4P6R8T0V2W4X6"
LAKE_ID = "CRIC:cryosphere:glacial_lake:01HZY3K7Q8M2N4P6R8T0V2W4X2"


def rejects(model, loc, msg=None, **kwargs):
    """Assert construction fails with an error at `loc` (and containing `msg`)."""
    with pytest.raises(ValidationError) as exc:
        model(**kwargs)
    errors = exc.value.errors()
    hits = [e for e in errors if e["loc"][: len(loc)] == tuple(loc)]
    assert hits, f"no error at {tuple(loc)}: {errors}"
    if msg is not None:
        assert any(msg in e["msg"] or msg == e["type"] for e in hits), errors


def base_fields(**overrides):
    raw = {
        "id": ENTITY_ID,
        "type": "Entity",
        "title": "An entity",
        "schema_version": "0.1.0",
        "ontology_version": "0.1.0",
        "knowledge_state": {"status": "candidate", "origin": "human"},
        "provenance": {"record_ids": [RECORD_ID]},
        "licensing": {"licence": "reference_only"},
    }
    raw.update(overrides)
    return raw


def make_source(**overrides):
    return base_fields(
        **{
            "id": SOURCE_ID,
            "type": "Source",
            "title": "A source",
            "provenance": {},
            **overrides,
        }
    )


def make_observation(**overrides):
    raw = base_fields(
        id=OBS_ID,
        type="Observation",
        title="Lake area",
        provenance={"record_ids": [RECORD_ID], "source_nodes": [SOURCE_ID]},
        temporal={"observation_time": {"acquisition_time": "2024-09-14T05:10:00Z"}},
        subject_id=ENTITY_ID,
        variable="lake_area",
        value=1.23,
        unit="km2",
        source=SOURCE_ID,
        uncertainty={"lower": 1.18, "upper": 1.28},
    )
    raw.update(copy.deepcopy(overrides))
    return raw


# --- valid ---------------------------------------------------------------


def test_valid_observation():
    o = Observation(**make_observation())
    assert o.value == 1.23
    assert o.unit == "km2"
    assert o.uncertainty == ValueUncertainty(lower=1.18, upper=1.28)
    assert o.temporal.observation_time.acquisition_time == "2024-09-14T05:10:00Z"
    assert o.type == "Observation"


def test_observation_type_defaults():
    raw = make_observation()
    del raw["type"]
    assert Observation(**raw).type == "Observation"


def test_field_order_follows_adr_0019():
    assert list(CRICObject.model_fields) == [
        "id",
        "type",
        "subtype",
        "title",
        "aliases",
        "schema_version",
        "ontology_version",
        "knowledge_state",
        "temporal",
        "provenance",
        "licensing",
        "relationships",
        "tags",
        "spatial",
        "epistemic",
    ]


def test_type_specs_is_not_a_field():
    assert "TYPE_SPECS" not in CRICObject.model_fields
    assert CRICObject.TYPE_SPECS is CORE_TYPE_SPECS


def test_defaults():
    e = Entity(**base_fields())
    assert e.subtype is None
    assert e.aliases == ()
    assert e.relationships == ()
    assert e.tags == ()
    assert e.temporal == Temporal()
    assert e.spatial is None


def test_absent_epistemic_is_none_not_unknown():
    e = Entity(**base_fields())
    assert e.epistemic is None
    assert e.epistemic != EpistemicStatus.UNKNOWN


def test_objects_are_frozen():
    e = Entity(**base_fields())
    with pytest.raises(ValidationError):
        e.title = "changed"


def test_observation_time_uncertainty_only_validates():
    # ADR-0021 AD12/AD13: an instant dated only by its source's bounds.
    o = Observation(
        **make_observation(
            temporal={
                "observation_time": {
                    "instant": True,
                    "uncertainty": {
                        "start": {"earliest": "2024-09-10", "latest": "2024-09-14"}
                    },
                }
            }
        )
    )
    assert o.temporal.observation_time.start is None


def test_observation_without_uncertainty():
    raw = make_observation()
    del raw["uncertainty"]
    assert Observation(**raw).uncertainty is None


def test_uncertainty_bounds_inclusive():
    Observation(**make_observation(uncertainty={"lower": 1.23, "upper": 1.23}))


# --- Observation value ---------------------------------------------------


@pytest.mark.parametrize("bad", [False, "1.23"])
def test_value_rejects_bool_and_str(bad):
    rejects(Observation, ("value",), "not a bool or str", **make_observation(value=bad))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_value_rejects_non_finite(bad):
    rejects(Observation, ("value",), "finite", **make_observation(value=bad))


def test_value_outside_uncertainty():
    rejects(
        Observation,
        (),
        "lower <= value <= upper",
        **make_observation(uncertainty={"lower": 1.30, "upper": 1.40}),
    )


def test_value_uncertainty_lower_above_upper():
    rejects(ValueUncertainty, (), "lower <= upper", lower=2.0, upper=1.0)


def test_value_uncertainty_rejects_bool():
    rejects(ValueUncertainty, ("lower",), "not a bool or str", lower=True, upper=2.0)


def test_unit_must_be_non_empty():
    rejects(Observation, ("unit",), "string_too_short", **make_observation(unit=""))


def test_variable_must_be_non_empty():
    rejects(
        Observation, ("variable",), "string_too_short", **make_observation(variable="")
    )


def test_subject_id_must_be_cric_id():
    rejects(
        Observation,
        ("subject_id",),
        "colon-separated",
        **make_observation(subject_id="CRIC-LAKE-001"),
    )


def test_source_must_be_cric_id():
    rejects(
        Observation,
        ("source",),
        "colon-separated",
        **make_observation(source="CRIC-SRC-001"),
    )


def test_observation_rejects_redefined_observation_time_key():
    # observation_time is `temporal.observation_time`, not a subtype key.
    rejects(
        Observation,
        ("observation_time",),
        "extra_forbidden",
        **make_observation(observation_time="2024-09-14"),
    )


# --- Observation time ----------------------------------------------------


def test_missing_observation_time_rejected():
    rejects(
        Observation,
        (),
        "temporal.observation_time",
        **make_observation(temporal={}),
    )


def test_empty_observation_time_rejected():
    rejects(
        Observation,
        (),
        "temporal.observation_time",
        **make_observation(temporal={"observation_time": {}}),
    )


def test_instant_flag_alone_rejected():
    rejects(
        Observation,
        (),
        "temporal.observation_time",
        **make_observation(temporal={"observation_time": {"instant": True}}),
    )


# --- type and id ---------------------------------------------------------


def test_id_segment_mismatch():
    rejects(Observation, (), "'claim'", **make_observation(id=CLAIM_ID))


def test_id_must_be_cric_id():
    rejects(Entity, ("id",), "colon-separated", **base_fields(id="CRIC-LAKE-001"))


@pytest.mark.parametrize("model", [CRICObject, Entity])
def test_provenance_record_is_not_a_cricobject(model):
    rejects(
        model,
        (),
        "not a CRICObject",
        **base_fields(id=RECORD_ID, type="ProvenanceRecord"),
    )


def test_unknown_type_rejected():
    rejects(
        Entity,
        (),
        "unknown type",
        **base_fields(id="CRIC:core:glacier:01HZY3K7Q8M2N4P6R8T0V2W4X4", type="Glacier"),
    )


def test_core_type_in_domain_namespace():
    s = SourceObject(**make_source(id=FLOOD_SOURCE_ID))
    assert s.id == FLOOD_SOURCE_ID


def test_extension_entry_on_subclass():
    class GlacialLake(Entity):
        TYPE_SPECS = MappingProxyType(
            {
                **CORE_TYPE_SPECS,
                **dict([extension_type("GlacialLake", "cryosphere", "glacial_lake")]),
            }
        )

    lake = GlacialLake(**base_fields(id=LAKE_ID, type="GlacialLake"))
    assert lake.type == "GlacialLake"
    # A subclass of Entity is still an Entity.
    assert GlacialLake(**base_fields()).type == "Entity"
    rejects(
        GlacialLake,
        (),
        "namespace",
        **base_fields(
            id="CRIC:glof:glacial_lake:01HZY3K7Q8M2N4P6R8T0V2W4X2",
            type="GlacialLake",
        ),
    )
    # The base class does not know the extension type.
    assert "GlacialLake" not in Entity.TYPE_SPECS
    rejects(Entity, (), "unknown type", **base_fields(id=LAKE_ID, type="GlacialLake"))


def test_subclass_type_specs_frozen_at_definition():
    class Pond(Entity):
        TYPE_SPECS = {  # noqa: RUF012 -- a plain dict, frozen by the base class
            **CORE_TYPE_SPECS,
            **dict([extension_type("Pond", "cryosphere", "pond")]),
        }

    assert isinstance(Pond.TYPE_SPECS, MappingProxyType)
    with pytest.raises(TypeError):
        Pond.TYPE_SPECS["Lake"] = TypeSpec("lake", "cryosphere")  # type: ignore[index]


def test_subclass_duplicate_pair_rejected():
    with pytest.raises(TypeRegistryError, match="share namespace/segment"):

        class Collide(Entity):
            TYPE_SPECS = MappingProxyType(
                {
                    **CORE_TYPE_SPECS,
                    **dict(
                        [
                            extension_type("Lake", "cryo", "lake"),
                            extension_type("Pond", "cryo", "lake"),
                        ]
                    ),
                }
            )


def test_subclass_core_rebind_rejected():
    with pytest.raises(TypeRegistryError, match="core type 'Claim'"):

        class Rebind(Entity):
            TYPE_SPECS = MappingProxyType(
                {**CORE_TYPE_SPECS, "Claim": TypeSpec("source")}
            )


def test_subclass_hand_built_core_segment_rejected():
    with pytest.raises(TypeRegistryError, match="reserved"):

        class Steal(Entity):
            TYPE_SPECS = MappingProxyType(
                {**CORE_TYPE_SPECS, "FloodThing": TypeSpec("event", "flood")}
            )


# --- typed classes own their core types ----------------------------------


def test_cricobject_not_instantiated_directly():
    rejects(CRICObject, (), "not instantiated directly", **base_fields())


def test_observation_typed_entity_rejected():
    rejects(
        Entity,
        (),
        "constructed only as Observation",
        **base_fields(id=OBS_ID, type="Observation"),
    )


def test_source_typed_entity_rejected():
    # Otherwise it would skip the lineage minimum.
    rejects(
        Entity,
        (),
        "constructed only as SourceObject",
        **base_fields(id=SOURCE_ID, type="Source", provenance={}),
    )


def test_data_asset_via_cricobject_rejected():
    rejects(
        CRICObject,
        (),
        "not instantiated directly",
        **base_fields(id="CRIC:core:data_asset:01HZY3K7Q8M2N4P6R8T0V2W4X2", type="DataAsset"),
    )


@pytest.mark.parametrize("type_name", ["Claim", "DataAsset"])
def test_core_type_without_class_rejected(type_name):
    segment = CORE_TYPE_SPECS[type_name].id_segment
    rejects(
        Entity,
        (),
        "has no class yet",
        **base_fields(id=f"CRIC:core:{segment}:01HZY3K7Q8M2N4P6R8T0V2W4X2", type=type_name),
    )


def test_cric_schema_version_rejected():
    raw = base_fields()
    raw["cric_schema_version"] = raw.pop("schema_version")
    with pytest.raises(ValidationError) as exc:
        Entity(**raw)
    locs = {(e["loc"], e["type"]) for e in exc.value.errors()}
    assert (("cric_schema_version",), "extra_forbidden") in locs
    assert (("schema_version",), "missing") in locs


# --- lineage minimum (AD8, rule Z) ---------------------------------------


def test_non_source_with_no_lineage_rejected():
    rejects(Entity, (), "lineage", **base_fields(provenance={}))


def test_source_nodes_alone_rejected():
    rejects(
        Observation,
        (),
        "lineage",
        **make_observation(
            provenance={"source_nodes": [SOURCE_ID], "parent_nodes": [], "record_ids": []}
        ),
    )


def test_embedded_only_lineage_validates():
    o = Observation(
        **make_observation(
            provenance={"source_nodes": [SOURCE_ID], "parent_nodes": [SOURCE_ID]}
        )
    )
    assert o.provenance.record_ids == ()


def test_record_ids_alone_validates():
    e = Entity(**base_fields(provenance={"record_ids": [RECORD_ID]}))
    assert e.provenance.record_ids == (RECORD_ID,)


# --- SourceObject --------------------------------------------------------


def test_source_with_no_lineage_validates():
    s = SourceObject(**make_source())
    assert s.type == "Source"
    assert s.provenance.record_ids == ()


def test_source_may_carry_lineage():
    s = SourceObject(
        **make_source(provenance={"record_ids": [RECORD_ID], "parent_nodes": [SOURCE_ID]})
    )
    assert s.provenance.parent_nodes == (SOURCE_ID,)


def test_source_type_is_fixed():
    rejects(SourceObject, ("type",), "literal_error", **make_source(type="Entity"))


@pytest.mark.parametrize(
    ("key", "value"),
    [("uris", ["https://example.org/a"]), ("publisher", "Some agency")],
)
def test_source_rejects_unlisted_keys(key, value):
    rejects(SourceObject, (key,), "extra_forbidden", **make_source(**{key: value}))


# --- a Source subclass may not add the forbidden keys (DH) ----------------


def test_source_subclass_declaring_uris_is_refused():  # Codex PR 5 finding 1
    with pytest.raises(TypeError, match=r"a Source may not declare \['uris'\]"):

        class UriSource(SourceObject):
            uris: tuple[str, ...]


def test_source_subclass_declaring_publisher_is_refused():
    with pytest.raises(TypeError, match=r"a Source may not declare \['publisher'\]"):

        class PublisherSource(SourceObject):
            publisher: str | None = None


def test_source_subclass_declaring_a_forbidden_alias_is_refused():
    from pydantic import Field

    with pytest.raises(TypeError, match=r"a Source may not declare \['uris'\]"):

        class AliasedSource(SourceObject):
            links: tuple[str, ...] = Field(default=(), alias="uris")


def test_source_subclass_with_other_fields_is_allowed():
    class ArchiveSource(SourceObject):
        archive: str | None = None

    assert "archive" in ArchiveSource.model_fields


# --- key closure cannot be reopened by a subclass (DQ) --------------------


@pytest.mark.parametrize(
    ("config", "reason"),
    [
        ({"extra": "allow"}, "extra='allow', frozen=True"),
        ({"extra": "ignore"}, "extra='ignore', frozen=True"),
        ({"frozen": False}, "extra='forbid', frozen=False"),
    ],
)
@pytest.mark.parametrize("base", [Entity, SourceObject, Observation])
def test_subclass_may_not_loosen_model_config(base, config, reason):
    from pydantic import ConfigDict

    with pytest.raises(
        TypeError, match=rf"must keep model_config extra='forbid' and frozen=True.*{reason}"
    ):
        type("Loose", (base,), {"model_config": ConfigDict(**config)})


def test_subclass_restating_the_closed_config_is_allowed():
    from pydantic import ConfigDict

    class Restated(Entity):
        model_config = ConfigDict(extra="forbid", frozen=True)

    assert Restated.model_config["extra"] == "forbid"


def test_source_subclass_alias_choices_naming_uris_is_refused():  # Codex r2 N1
    from pydantic import AliasChoices, Field

    with pytest.raises(TypeError, match=r"a Source may not declare \['uris'\]"):

        class ChoiceSource(SourceObject):
            x: str | None = Field(default=None, validation_alias=AliasChoices("uris", "x"))


def test_source_subclass_alias_path_starting_at_uris_is_refused():
    from pydantic import AliasPath, Field

    with pytest.raises(TypeError, match=r"a Source may not declare \['uris'\]"):

        class PathSource(SourceObject):
            first: str | None = Field(default=None, validation_alias=AliasPath("uris", 0))


def test_source_subclass_plain_alias_publisher_is_refused():
    from pydantic import Field

    with pytest.raises(TypeError, match=r"a Source may not declare \['publisher'\]"):

        class AliasPublisher(SourceObject):
            issuer: str | None = Field(default=None, alias="publisher")


def test_source_subclass_validation_alias_str_is_refused():
    from pydantic import Field

    with pytest.raises(TypeError, match=r"a Source may not declare \['uris'\]"):

        class StrAlias(SourceObject):
            links: tuple[str, ...] = Field(default=(), validation_alias="uris")


def test_forbidden_keys_cannot_be_cleared_by_a_subclass():
    with pytest.raises(TypeError, match=r"a Source may not declare \['uris'\]"):

        class Cleared(SourceObject):
            _FORBIDDEN_KEYS: typing.ClassVar[frozenset[str]] = frozenset()
            uris: tuple[str, ...] = ()


def test_entity_subclass_may_use_the_source_forbidden_names():
    class Catalogue(Entity):
        publisher: str | None = None

    assert "publisher" in Catalogue.model_fields


# --- a Source subclass may not write the forbidden keys (Codex r3 C1) -----


def test_source_subclass_computed_field_uris_is_refused():
    from pydantic import computed_field

    with pytest.raises(TypeError, match=r"a Source may not write \['uris'\]"):

        class ComputedSource(SourceObject):
            @computed_field  # type: ignore[prop-decorator]
            @property
            def uris(self) -> tuple[str, ...]:
                return ("https://example.org/a",)


def test_source_subclass_computed_field_alias_is_refused():
    from pydantic import computed_field

    with pytest.raises(TypeError, match=r"a Source may not write \['publisher'\]"):

        class ComputedAliasSource(SourceObject):
            @computed_field(alias="publisher")  # type: ignore[prop-decorator]
            @property
            def issuer(self) -> str:
                return "agency"


def test_source_subclass_serialization_alias_publisher_is_refused():
    from pydantic import Field

    with pytest.raises(TypeError, match=r"a Source may not write \['publisher'\]"):

        class SerialSource(SourceObject):
            x: str = Field(default="bad", serialization_alias="publisher")


def test_source_subclass_alias_generator_producing_uris_is_refused():
    from pydantic import ConfigDict

    with pytest.raises(TypeError, match=r"a Source may not (declare|write) \['uris'\]"):

        class GeneratedSource(SourceObject):
            model_config = ConfigDict(
                alias_generator=lambda name: "uris" if name == "links" else name
            )
            links: tuple[str, ...] = ()


def test_source_subclass_serialization_alias_generator_producing_uris_is_refused():
    from pydantic import AliasGenerator, ConfigDict

    with pytest.raises(TypeError, match=r"a Source may not write \['uris'\]"):

        class SerialGeneratedSource(SourceObject):
            model_config = ConfigDict(
                alias_generator=AliasGenerator(
                    serialization_alias=lambda name: "uris" if name == "links" else name
                )
            )
            links: tuple[str, ...] = ()


def test_source_subclass_with_harmless_output_names_is_allowed():
    from pydantic import Field, computed_field

    class Fine(SourceObject):
        archive: str = Field(default="a", serialization_alias="archive_name")

        @computed_field  # type: ignore[prop-decorator]
        @property
        def label(self) -> str:
            return "x"

    assert "label" in Fine.model_computed_fields
