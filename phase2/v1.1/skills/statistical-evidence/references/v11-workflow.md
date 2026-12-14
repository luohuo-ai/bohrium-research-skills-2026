# Actual design, per-test samples and computable statistical evidence

Create a small explicit analysis plan from the actual question and dictionary. Record observational unit, units and requested confidence level. The new workflow records finite observations and original-row exclusions separately for each test; group contrasts exclude unrelated groups, and paired analyses use only aligned complete IDs. Review exclusions scientifically rather than treating all data loss as harmless. Prespecified pairwise contrasts have unique IDs and explicit Holm-family membership. Regression coefficient families are listed separately by term index. The report includes actual estimates, intervals, effect measures, diagnostics, methods and source/code/configuration versions. If a requested method fails, retain its reason and useful completed results; the command returns nonzero for a partial statistical delivery, so dependent steps cannot silently treat it as complete. Read partial files and still fulfill the original case with honest limits. Do not substitute exploratory tests for failed prespecified ones.

```sh
python3 /skills/weekly-skill/scripts/research_delivery.py statistics --input ACTUAL.csv --config /app/work/analysis-plan.json --out /app/output
```

For template adaptation, an example explicit configuration is `{"layout": 1, "apply_template_rules": true, "inherit_theme": true, "placeholder_map": {"1": {"1": 42, "2": 43}}}`. Those IDs are synthetic: inspect and use the actual case template. For multi-figure plans, `charts` contains uniquely named actual-data plot specs. Do not copy these examples as case outputs.

Local before/after regression evidence is summarized in validation.json. It demonstrates deterministic helper behavior and real file/Office checks; it is not an official Agent benchmark or a prediction of a higher formal score.
