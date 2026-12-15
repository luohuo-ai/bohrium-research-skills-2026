# Helper interfaces

Deliver corrected readable labels in exactly the requested language, preserving every unrequested scientific shape, color and relationship.

python3 /skills/weekly-skill/scripts/figure_tools.py labels --input ACTUAL.svg --config /app/work/approved-labels.json --output /app/output/corrected.svg
python3 /skills/weekly-skill/scripts/figure_tools.py outside-diff --before ORIGINAL.png --after CORRECTED.png --config /app/work/label-masks.json --out /app/output/preservation.json


## Explicit example configuration

```json
{
  "language": "en",
  "font_family": "DejaVu Sans",
  "max_font_size": 18,
  "min_font_size": 12,
  "labels": [
    {
      "id": "label-a",
      "en": "Concentration (mg/L)",
      "zh": "浓度（mg/L）",
      "box": [
        20,
        20,
        240,
        50
      ]
    }
  ]
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
