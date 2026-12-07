---
okf_version: '0.1'
id: CRIC:core:observation:01HZY3K7Q8M2N4P6R8T0V2W4X8
type: Observation
title: Lake area, 2024-09-14 (fixture)
aliases: []
schema_version: 0.1.0
ontology_version: 0.1.0
knowledge_state:
  status: candidate
  origin: deterministic_pipeline
temporal:
  observation_time:
    instant: false
    start_approximate: false
    end_approximate: false
    acquisition_time: '2024-09-14T05:10:00Z'
    acquisition_approximate: false
provenance:
  record_ids:
  - CRIC:core:provenance_record:01HZY3K7Q8M2N4P6R8T0V2W4XA
  source_nodes:
  - CRIC:core:source:01HZY3K7Q8M2N4P6R8T0V2W4X6
  parent_nodes: []
  content_sha256: efd0274340bd2336ae2197b49a5897eca36b60135624d684d298cd7c6791cd19
licensing:
  licence: open_redistribution
relationships:
- predicate: derived_from
  target: CRIC:core:source:01HZY3K7Q8M2N4P6R8T0V2W4X6
  source_nodes: []
tags: []
epistemic:
  status: observed
subject_id: CRIC:cryosphere:glacial_lake:01HZY3K7Q8M2N4P6R8T0V2W4X7
variable: lake_area
value: 1.23
unit: km2
source: CRIC:core:source:01HZY3K7Q8M2N4P6R8T0V2W4X6
uncertainty:
  lower: 1.18
  upper: 1.28
---
# Lake area, 2024-09-14 (fixture)

Lake surface area delineated from one Sentinel-2 scene.
