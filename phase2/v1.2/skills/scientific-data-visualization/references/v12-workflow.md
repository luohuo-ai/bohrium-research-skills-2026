# Plot raw observations or reported intervals using the actual evidence level

Map the actual scientific question, source columns, units, data level and required figure set before plotting. Use line plots for genuine ordered coordinates, scatter for relationships, distributions for observations, and group summaries only when the source supports that aggregation. A published mean/CI table must not be treated as raw replicates.

For reported summary tables use `kind: summary_errorbar` with explicit estimate/lower/upper columns and the actual `interval_definition`. Endpoints must contain the estimate; no pseudo-observations or new SD/SEM are invented. Raw group means require explicit error=sd/sem/ci95/none and actual n; histograms share bin edges; datetime line plots use actual ISO coordinates. Preserve missingness/exclusion records.

Use explicit axes, labels/units, category order, legend, panel labels, source-based significance references if requested, and colorbar limits. Axis limits must not silently crop data or uncertainty intervals: the helper rejects them unless `allow_clipping` is explicitly true and records/discloses cropped rows/groups. Match requested dimensions/DPI/formats. Deliver the complete figure collection, editable vector where required, real PNG/PDF, plotted and derived CSV, captions and current-run index. A failed rerun invalidates the old success index. Inspect each rendered figure at final size; numerical provenance does not certify readability or a correct scientific message.

```sh
python3 /skills/weekly-skill/scripts/research_delivery.py charts --input ACTUAL_TABLE --config /app/work/figure-plan.json --out /app/output
```
