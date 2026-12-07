"""cric-core: contract root of the Climate Risk Intelligence Commons (CRIC).

The Phase 1 executable contracts shipped so far:

- ``identifiers``: the canonical CRIC ID (Freeze Point 1);
- ``type_registry``: the stored type map, type name to ID segment;
- ``temporal``: the registry §7 temporal block (Freeze Point 3);
- ``provenance``: the standalone ProvenanceRecord (Freeze Point 4);
- ``relationships``: the relationship predicates (Freeze Point 5);
- ``knowledge_state``: the knowledge-state vocabulary, transitions and review
  decision (Freeze Points 6 and 7);
- ``review``: the registry §10 review vocabularies;
- ``objects``: CRICObject, Entity, SourceObject and Observation (Freeze Point 2);
- ``okf``: the OKF file loader, dumper and graph check;
- ``schema``: the JSON Schema export of the object models.
"""

__version__ = "0.1.0"
