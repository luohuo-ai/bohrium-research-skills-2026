# Tie conclusions to actual estimates, included observations and prespecified tests

Identify the observational unit, estimand, units, independence/paired/clustered design and requested confidence level from actual sources. Resolve data quality before inference. Published summary cells are not replicates. Document excluded rows and missingness per test, not only per column; do not silently remove scientific outliers or impute.

Specify each requested analysis before computing: Welch for two independent means, ID-aligned paired tests for pairs, rank methods only with their correct distributional interpretation, explicit omnibus/pairwise methods and Holm families, Pearson/Spearman with their assumptions, or OLS with appropriate design. The helper supports these bounded methods; extend actual code for a different requested design rather than substitute one. A normality test does not establish independence.

The complete command now delivers descriptive statistics in the readable report, `test-summary.csv`, full test results, actual estimates/intervals and contrast direction, raw and adjusted p-values, per-test row exclusions, source/config/code and versions. Reopen computed numbers before interpreting them. Explain estimate size, direction, interval width and relevant scientific limits. A large p-value does not prove no effect/equivalence; correlation/regression does not establish causality. Undefined numerical results produce honest partial status and nonzero exit, retaining useful completed results instead of an unparseable NaN report.

```sh
python3 /skills/weekly-skill/scripts/research_delivery.py statistics --input ACTUAL_TABLE --config /app/work/analysis-plan.json --out /app/output
```
