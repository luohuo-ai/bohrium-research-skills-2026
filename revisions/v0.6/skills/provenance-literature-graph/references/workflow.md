# 文献知识图谱构建 task workflow

1. Read actual papers and the questions the graph must answer. Use the smallest useful entity/relation vocabulary. Preserve original mentions and source identity; ambiguous acronyms or similar names require evidence before merging.
2. Build stable nodes and directed edges with relation, conditions, time/version and evidence locators. Separate measured findings, hypotheses, comparisons and contradictions. Co-occurrence is not a scientific relation; a multihop path is not automatically causal or transitive.
3. Validate endpoint/ID integrity and source support, then actually execute the requested queries. knowledge_tools paths returns evidence for directed paths; structured_tools graph-query handles direct relations. Inspect truncation, direction and per-hop conditions. Missing paths mean not established in this graph, not false in science.
4. If updates are supplied, merge with stable IDs and explicit conflict decisions. knowledge_tools merge supports deltas referencing base nodes and retains conflicts for inspection. Answer every requested question with edge/source backlinks; deliver the reusable requested graph plus query answers and readable index. Produce an actual rendered visualization only if requested, with labels that still map to node IDs.

The actual case and output contract control the deliverables. Optional helper schemas: [tools](tools.md).
