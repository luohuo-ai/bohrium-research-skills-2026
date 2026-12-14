# Helper interfaces

Deliver actual requested statistics with computational evidence, a justified estimand and design, uncertainty and interpretable limitations.

python3 /skills/weekly-skill/scripts/data_tools.py query --input ACTUAL.sqlite --config /app/work/query-plan.json --out /app/work/query
python3 /skills/weekly-skill/scripts/data_tools.py analyze --input ACTUAL.csv --config /app/work/analysis-plan.json --out /app/output


## Explicit example configuration

```json
{
  "data_level": "individual_observations",
  "numeric_columns": [
    "response"
  ],
  "inference": [
    {
      "kind": "group_compare",
      "value": "response",
      "group": "condition",
      "groups": [
        "A",
        "B"
      ],
      "method": "welch"
    }
  ]
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
