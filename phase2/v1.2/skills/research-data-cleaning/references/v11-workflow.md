# Cleaned data and a reconciled complete quality delivery

Execute the actual dictionary/workorder, including per-metric bounds and explicit per-row units where provided. `unit_column`, `target_unit` and `unit_conversions` declare permitted conversions; unknown units stay unchanged and flagged. Do not infer a conversion from spelling. Preserve source bytes, expose every changed cell, and reopen the saved cleaned CSV before accepting report counts. Never impute missing published aggregate values. The new delivery command writes the cleaned table, per-cell changes, actual-count Markdown/JSON report, source snapshot, used configuration and reproducible executed code together. Preserve unresolved QC flags for downstream analysis; declared unit labels alone are not proof of unit verification.

```sh
python3 /skills/weekly-skill/scripts/research_delivery.py clean --input ACTUAL.csv --config /app/work/dictionary-rules.json --out /app/output
```

For template adaptation, an example explicit configuration is `{"layout": 1, "apply_template_rules": true, "inherit_theme": true, "placeholder_map": {"1": {"1": 42, "2": 43}}}`. Those IDs are synthetic: inspect and use the actual case template. For multi-figure plans, `charts` contains uniquely named actual-data plot specs. Do not copy these examples as case outputs.

Local before/after regression evidence is summarized in validation.json. It demonstrates deterministic helper behavior and real file/Office checks; it is not an official Agent benchmark or a prediction of a higher formal score.
