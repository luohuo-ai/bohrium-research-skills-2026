# Helper interfaces

Produce the requested complete generation/editing result while preserving untouched material, editability and a reviewable version history.

python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input STARTING.pptx --out /app/work/before.json
python3 /skills/weekly-skill/scripts/slide_tools.py edit --input STARTING.pptx --operations /app/work/operations.json --out /app/output/revised.pptx


## Explicit example configuration

```json
[
  {
    "slide": 1,
    "shape_id": 2,
    "action": "replace_text",
    "expected_before": "Synthetic old heading",
    "text": "Synthetic revised heading"
  }
]
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
