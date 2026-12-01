# Nanopublication task workflow

1. Read actual source materials and the required assertion schema. Split independently assessable scientific statements while preserving entity identity, relation direction, negation, conditions, units and comparison scope. Separate direct findings, hypotheses and inferences.
2. Attach sufficient actual evidence with paper/version identity and exact page/section/table location to every assertion. Preserve both sides of contradictions. A plausible URI or matching short quote does not prove that the assertion follows from the evidence.
3. Produce the requested assertion/provenance dataset first. When RDF is requested, optional knowledge_tools nanopub writes real head/assertion/provenance/publication-info graphs from the schema in references/tools.md. Use real source identities or explicitly local urn IDs; do not claim public publication, signatures or trusty URIs without the actual operation and evidence.
4. Reparse actual RDF when a parser exists; check graph links, subject/object types, datatypes and provenance/qualifiers. Verify scientific scope against original text separately. Deliver original-contract JSON plus requested RDF/index/human-readable explanations. Generate only the supported requested assertions, not unrelated demonstration records.

The actual case and output contract control the deliverables. Optional helper schemas: [tools](tools.md).
