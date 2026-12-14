# Helper interfaces

Produce the complete requested series with a reusable style/asset system and unchanged scientific content, including new or replacement panels.

python3 /skills/weekly-skill/scripts/figure_tools.py series --input /app/work/panel-a.svg --input /app/work/panel-b.svg --config /app/work/approved-style.json --out /app/output


## Explicit example configuration

```json
{
  "objects": {
    "object-a": {
      "fill": "#D6E4F0",
      "stroke": "#274C77",
      "stroke-width": 2
    },
    "object-a-label": {
      "font-family": "DejaVu Sans",
      "font-size": 16
    }
  }
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
