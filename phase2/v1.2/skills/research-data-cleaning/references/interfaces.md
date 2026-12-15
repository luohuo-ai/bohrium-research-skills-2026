# Helper interfaces

Return the complete cleaned table and a quality report whose counts reconcile with that table. Restore only documented storage/encoding faults; preserve unavailable values as missing, invalid or censored.

python3 /skills/weekly-skill/scripts/data_tools.py clean --input ACTUAL.csv --config /app/work/clean-rules.json --out /app/output


## Explicit example configuration

```json
{
  "required_columns": [
    "sample",
    "value"
  ],
  "columns": {
    "sample": {
      "type": "text",
      "strip": true
    },
    "value": {
      "type": "number",
      "missing_tokens": [
        "",
        "-999"
      ],
      "source_unit": "mg/L",
      "factor": "1",
      "min": "0",
      "invalid_action": "flag"
    }
  },
  "deduplicate": {
    "keys": [
      "sample"
    ],
    "action": "flag"
  }
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
