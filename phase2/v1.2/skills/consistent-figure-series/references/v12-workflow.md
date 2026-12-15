# Apply a reusable per-panel object map without changing scientific structure

Inspect all supplied source panels, reference style/assets and actual image-service interface from environment/resources.yaml. Record object/node counts, identity, orientation, labels and directed relationships. Build a per-panel object-to-asset/stage mapping before changing style; different SVG IDs across panels must not be assumed equivalent.

Call the actual case-provided image-generation/editing model when the task requires it, with real references/assets and explicit protected scientific invariants. Save actual request parameters, response status and returned artifacts. A vector helper does not constitute a model call. Inspect generated panels and correct specific drift within the remaining budget; never invent missing scientific structures/assets.

For existing SVGs use `objects` for genuinely common IDs or `by_file` for exact per-file mappings. Per-file absent IDs now fail explicitly. The helper applies approved style as inline CSS so class styles cannot silently override requested fills/strokes, and verifies unchanged non-style XML (geometry/text/object identity/relations). Important CSS needs source-aware review. This structural check does not prove scientific equivalence or replace required model use.

Deliver every requested panel, separately editable nodes/arrows/text where required, real previews, reusable style configuration, actual asset/stage mapping and generation/render records. Check series-wide color semantics, counts, orientation, arrows, labels and final-size legibility. Do not hide a full-frame raster inside SVG and call it an editable diagram. Missing services remain explicit partial limits.

```sh
python3 /skills/weekly-skill/scripts/figure_tools.py series --input ACTUAL_A.svg --input ACTUAL_B.svg --config /app/work/object-style-map.json --out /app/output
```
