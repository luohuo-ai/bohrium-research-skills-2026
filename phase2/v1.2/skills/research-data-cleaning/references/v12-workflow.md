# Preserve identity, resolve explicit rules, expose unresolved quality flags

Read the actual data dictionary before converting anything. Inspect header uniqueness, source encoding, sheet/table selection and observational keys. Preserve ID spelling and leading zeros; a number-looking ID is not a measurement. Excel duplicate/blank headers now fail explicitly rather than silently losing a column.

Use explicit missing tokens, numeric formats, row-wise unit mappings and metric-specific bounds. Unrecognized units/censoring stay visible; do not convert or impute by guess. A normalized missing deduplication key is an error. Duplicate keys include conflicting columns and their actual keep/flag policy in the audit; a keep-first rule does not prove the conflicting measurements interchangeable. Review scientifically before removing rows.

Deliver the full cleaned table early. `cleaning_delivery` reopens the CSV and reconciles row and missing counts, exports cell changes and row lineage, snapshots the source/config/code, and writes `retained_quality_flags` plus `analysis_ready_without_review`. Preserve unresolved flags in the narrative and downstream result; never declare a flagged table analysis-ready solely because it was saved. For cross-table joins, check one-to-one/one-to-many cardinality and unmatched keys explicitly before merging.

```sh
python3 /skills/weekly-skill/scripts/research_delivery.py clean --input ACTUAL_TABLE --config /app/work/dictionary-rules.json --out /app/output
```
