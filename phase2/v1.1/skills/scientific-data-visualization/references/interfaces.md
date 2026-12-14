# Helper interfaces

Deliver the actual requested figures, plotting code and plotted-data ledger so another person can reproduce every mark and error bar.

python3 /skills/weekly-skill/scripts/plot_tools.py --input ACTUAL.csv --config /app/work/chart-spec.json --out /app/output


## Explicit example configuration

```json
{
  "kind": "group_mean",
  "x": "condition",
  "y": "response",
  "error": "ci95",
  "xlabel": "Condition",
  "ylabel": "Response (explicit unit)",
  "width_mm": 160,
  "height_mm": 100,
  "dpi": 300,
  "formats": [
    "svg",
    "pdf",
    "png"
  ],
  "name": "comparison"
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
