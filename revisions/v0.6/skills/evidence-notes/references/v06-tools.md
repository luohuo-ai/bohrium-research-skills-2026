# v0.6 optional delivery and domain checks

The actual case/task/output_contract is authoritative. These checks inspect actual files and explicit source-derived values; they do not make scientific conclusions or replace the requested artifact.

## Final deliverables

Build `/app/work/deliverables.json` from the actual task as `{ "deliverables": [{"id":"requested_draft","path":"draft.md","required":true}] }`. This filename/example is synthetic: use the actual required files and formats. Paths are relative to `/app/output` (or absolute inside it). Preserve all requirements; do not omit a missing required artifact or mark it optional merely to pass. `required:false` is for genuinely optional task outputs.

```sh
python3 /skills/weekly-skill/scripts/delivery_tools.py --case /input/case.json --result /app/output/result.json --requirements /app/work/deliverables.json --output-root /app/output --out /app/work/delivery-review.json
```

It compares the original case_id including type, applies the unchanged original contract checks, and inspects nonempty local artifacts. It parses actual JSON/CSV/XML, basic Office package XML, source ZIP CRC, PDF pages and image decoding when those libraries exist. Unsupported checks remain needs_review; unknown binary formats are not assumed corrupt. Office XML parsing is not rendered-layout verification. The checklist itself and scientific content still require task/source inspection. Keep unresolved problems visible and save honest partial outputs. Preview files are required whenever the actual runtime contract requires them.

## Domain notes

When present, editor_tools accepts optional per-pair `quantities:[{before_value,before_unit,after_value,after_unit}]`. Limited scalar SI/time/ratio conversion is an exact numeric review aid. It does not infer units from prose or establish semantic equivalence; ranges, uncertainty, comparison signs, unsupported units and source association require manual inspection. It does not auto-approve protected-token changes.

Evidence notes with status not_reported/unassessable need search_scope. Conflicting notes need both evidence IDs; checking ID presence does not verify the source support. Duplicate comparison IDs are rejected. Cyclic configurations return bounded errors; use already verified facts and report the unsupported source.

Knowledge graph paths has `--direction outgoing|incoming|either`. Original edges are retained; traversal describes how they were followed. Scope answers to the actual graph and each hop's evidence. No reverse/causal/transitive relation is invented.

BibTeX percent-prefixed @ entries are retained with a warning. Explicit @comment blocks are skipped. Primary technical explanation: [BibTeX information by Nelson H. F. Beebe](https://ftp.math.utah.edu/pub/bibnet/bibtex-info.html). Complex macros remain unresolved. RDF objects require explicit scalar values/IRIs; structured conditions remain JSON text, not inferred ontological facts.

PDF `--check-layout layout.json` compares actual source hash, requested pages and ID/bbox structure. It is not an accuracy or whole-document completeness certificate. TeX audit recognizes cref-style lists; actual compilation remains necessary.

All helpers are optional. If a checker cannot represent a valid original contract feature, inspect it manually and retain that unverified limitation rather than altering the contract or destroying valid scientific content.
