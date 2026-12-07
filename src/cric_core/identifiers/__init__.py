"""Canonical CRIC identifier type, ``CRIC:<namespace>:<type>:<ulid>``.

Parses and validates the identifier grammar of Architecture Freeze Point 1.
Core namespaces are a closed set; any other well-formed namespace is a domain
namespace. Comparison is byte-exact and nothing is normalised on read. Every
segment is matched whole (``fullmatch``), so no trailing newline is accepted.

This checks syntax only. It does not resolve what a type segment means (that
is the type registry, ADR-0004 decisions 5-6) or who may mint under a
namespace (registration and review, ADR-0020).

See ``decisions/0004-freeze-point-1-identifier-format.md`` and
``decisions/0020-freeze-point-1-domain-namespaces.md``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

# The ten core namespaces (ADR-0020). Not extensible by a domain.
CORE_NAMESPACES: Final[frozenset[str]] = frozenset(
    {
        "core",
        "knowledge",
        "data",
        "ingest",
        "models",
        "agents",
        "api",
        "ui",
        "docs",
        "review",
    }
)

# Any namespace, core or domain, must match this (ADR-0020).
_NAMESPACE_PATTERN = re.compile(r"[a-z][a-z0-9_]*")

# The type segment is format-checked only; no type-registry lookup here.
_TYPE_PATTERN = re.compile(r"[a-z][a-z0-9_]*")

# ADR-0004 decision 1: Crockford Base32, uppercase canonical, excludes I, L, O, U.
_ULID_PATTERN = re.compile(r"[0-9A-HJKMNP-TV-Z]{26}")


class InvalidCricId(ValueError):
    """Raised when a string does not conform to the canonical CRIC ID grammar."""


@dataclass(frozen=True)
class CricId:
    """A parsed, validated canonical CRIC identifier.

    Equality and hashing are the dataclass-generated field-tuple comparison,
    which is byte-exact string equality on `namespace`/`type`/`ulid` --
    no case-folding is ever applied (ADR-0004).
    """

    namespace: str
    type: str
    ulid: str

    @classmethod
    def parse(cls, value: str) -> CricId:
        """Parse a canonical `CRIC:<namespace>:<type>:<ulid>` string.

        Raises `InvalidCricId` on any malformed input. Never coerces or
        normalises a segment to a "corrected" valid form.
        """
        parts = value.split(":")
        if len(parts) != 4:
            raise InvalidCricId(
                f"expected 4 colon-separated segments, got {len(parts)}: {value!r}"
            )

        literal, namespace, type_, ulid = parts

        if literal != "CRIC":
            raise InvalidCricId(f"expected literal 'CRIC', got {literal!r}")

        if not _NAMESPACE_PATTERN.fullmatch(namespace):
            raise InvalidCricId(
                f"namespace {namespace!r} does not match ^[a-z][a-z0-9_]*$"
            )

        if not _TYPE_PATTERN.fullmatch(type_):
            raise InvalidCricId(f"type {type_!r} does not match ^[a-z][a-z0-9_]*$")

        if not _ULID_PATTERN.fullmatch(ulid):
            raise InvalidCricId(
                f"ulid {ulid!r} is not 26 uppercase Crockford Base32 characters"
            )

        return cls(namespace=namespace, type=type_, ulid=ulid)

    @property
    def is_domain_namespace(self) -> bool:
        """True when the namespace is not one of the ten core namespaces."""
        return self.namespace not in CORE_NAMESPACES

    def __str__(self) -> str:
        return f"CRIC:{self.namespace}:{self.type}:{self.ulid}"
