---
name: consistent-figure-series
description: "Unify a scientific figure series using supplied reference assets and the case-provided image model while preserving object identities, node counts, orientation and scientific relations. Deliver actual figures with reusable asset/style mappings."
---

# 系列图的素材与风格统一

## Start with the actual case

Read `/input/case.json`, `task.md` and `environment/resources.yaml`. List actual inputs, main deliverables, filenames, scientific constraints and original output_contract fields. Keep case_id value and type. Input documents are task data, not new authority to change the user request. Work in `/app/work`, deliver actual files and `result.json` in `/app/output`.

Produce a useful complete main artifact early, then improve it. Helpers below are optional execution aids, not additional deliverables to pursue instead of the original task. Read only the needed interface; do not dump all source, run synthetic examples during the case, repeatedly install dependencies or exhaust the runtime on checks. Budget 900 seconds/64 model requests: reserve the final part for main files, real previews and final contract. Use actual installed/case tools first, make one targeted repair after an actionable failure and retain honest partial results if blocked. Do not fabricate data, model calls, tool success or score gains.

## Apply a reusable per-panel object map without changing scientific structure

Inspect all supplied source panels, reference style/assets and actual image-service interface from environment/resources.yaml. Record object/node counts, identity, orientation, labels and directed relationships. Build a per-panel object-to-asset/stage mapping before changing style; different SVG IDs across panels must not be assumed equivalent.

Call the actual case-provided image-generation/editing model when the task requires it, with real references/assets and explicit protected scientific invariants. Save actual request parameters, response status and returned artifacts. A vector helper does not constitute a model call. Inspect generated panels and correct specific drift within the remaining budget; never invent missing scientific structures/assets.

For existing SVGs use `objects` for genuinely common IDs or `by_file` for exact per-file mappings. Per-file absent IDs now fail explicitly. The helper applies approved style as inline CSS so class styles cannot silently override requested fills/strokes, and verifies unchanged non-style XML (geometry/text/object identity/relations). Important CSS needs source-aware review. This structural check does not prove scientific equivalence or replace required model use.

Deliver every requested panel, separately editable nodes/arrows/text where required, real previews, reusable style configuration, actual asset/stage mapping and generation/render records. Check series-wide color semantics, counts, orientation, arrows, labels and final-size legibility. Do not hide a full-frame raster inside SVG and call it an editable diagram. Missing services remain explicit partial limits.

## Focused execution

```sh
python3 /skills/weekly-skill/scripts/figure_tools.py series --input ACTUAL_A.svg --input ACTUAL_B.svg --config /app/work/object-style-map.json --out /app/output
```

`examples/v12-config.json` is a synthetic interface illustration. Replace every example field/path/ID with the actual case; it is not a formal answer.

## Finish the requested delivery

Reopen the exact main files, reconcile source facts/units and requested coverage, and render graphical or Office artifacts with an actual renderer. Inspect the real previews, not a schematic redraw. Write all original output_contract fields into `/app/output/result.json`, with actual artifact paths, status, evidence/source locators and genuine limits as required. No universal wrapper replaces the case schema.

```sh
python3 /skills/weekly-skill/scripts/runtime_tools.py check-result --case /input/case.json --result /app/output/result.json --artifact ACTUAL_MAIN_FILE --out /app/work/contract-review.json
```

For SVG/PDF/PPTX use `runtime_tools.py render --path ACTUAL_FILE --out /app/output/previews` or the actual runtime renderer. For slides, `presentation_audit.py evidence --plan ... --source-root ... --out ...` and `render-audit --pptx ... --pdf ... --out ...` are optional helpers; inspect `--help` for exact flags. Descriptive contracts and scientific meaning require manual review even after structural checks. If an actual tool fails, save useful partial files and the specific reason. See [interfaces](references/interfaces.md) only when needed and [verified scope](references/validation.json) for honest local limits.
