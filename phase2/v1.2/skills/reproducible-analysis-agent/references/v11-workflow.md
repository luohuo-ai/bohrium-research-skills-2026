# An executable analysis chain whose success requires fresh evidence

Use the new `research_delivery.py` cleaning/statistics/charts commands as matching stages of the reviewed actual workorder; each generates its report and reproducibility resources. Declare code/configuration/data as inputs and actual files as outputs. Stage signatures also include upstream signatures and output hashes. Changed upstream data cannot reuse an old dependent report. On a cache miss, an unchanged pre-existing output does not establish execution success. Partial statistical deliveries return nonzero, and downstream stages stop. Keep the actual diagnostic and supported partial artifacts, repair only the failing stage when justified, then resume verified checkpoints. Assemble the final report from the saved computations/figures rather than a narrative written before execution. Final JSON must follow the original case contract, not the pipeline-state schema.

```sh
python3 /skills/weekly-skill/scripts/pipeline_tools.py --plan /app/work/reviewed-pipeline.json --workdir /app/work/analysis
```

For template adaptation, an example explicit configuration is `{"layout": 1, "apply_template_rules": true, "inherit_theme": true, "placeholder_map": {"1": {"1": 42, "2": 43}}}`. Those IDs are synthetic: inspect and use the actual case template. For multi-figure plans, `charts` contains uniquely named actual-data plot specs. Do not copy these examples as case outputs.

Local before/after regression evidence is summarized in validation.json. It demonstrates deterministic helper behavior and real file/Office checks; it is not an official Agent benchmark or a prediction of a higher formal score.
