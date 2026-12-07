---
okf_version: '0.1'
id: CRIC:core:observation:01HZY3K7Q8M2N4P6R8T0V2W4X8
type: Observation
title: Lake area (illustrative fixture)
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
  content_sha256: 2df08ae954d2bda8bd1e4b08c6fd068b262e8146f3215611a3b70c341795d14d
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
# Lake area (illustrative fixture)

An illustrative value for tests only. It is not a measurement of any real
lake, and no imagery was analysed to produce it.
