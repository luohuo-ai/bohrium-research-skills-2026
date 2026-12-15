# Complete figure collections with current-run evidence

Specify every requested figure in `charts`, each with a unique name and explicit x/y/group, units, ordering and error definition. Distribution histograms use shared actual bin edges; declared ISO datetime line plots sort the genuine time coordinate and retain original dates in the ledger. SD/SEM/CI are not interchangeable. Produce actual SVG/PDF/PNG plus plotted data, derived counts/estimates, standalone captions and an index tied to source and configuration hashes. A failed rerun invalidates the old success index and identifies only outputs actually completed in the current run. Avoid presenting unlisted old files as current artifacts. Render and inspect each figure at requested final dimensions; verify legends, labels, scientific encodings and evidence against source data.

```sh
python3 /skills/weekly-skill/scripts/research_delivery.py charts --input ACTUAL.csv --config /app/work/figure-plan.json --out /app/output
```

For template adaptation, an example explicit configuration is `{"layout": 1, "apply_template_rules": true, "inherit_theme": true, "placeholder_map": {"1": {"1": 42, "2": 43}}}`. Those IDs are synthetic: inspect and use the actual case template. For multi-figure plans, `charts` contains uniquely named actual-data plot specs. Do not copy these examples as case outputs.

Local before/after regression evidence is summarized in validation.json. It demonstrates deterministic helper behavior and real file/Office checks; it is not an official Agent benchmark or a prediction of a higher formal score.
