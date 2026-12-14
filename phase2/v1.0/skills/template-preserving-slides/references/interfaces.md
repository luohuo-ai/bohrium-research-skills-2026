# Helper interfaces

Apply the actual target template to the complete deck, preserve scientific content/editability and deliver a visually checked adaptation with reproducible mappings.

python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input TARGET_TEMPLATE.pptx --out /app/work/target-layouts.json
python3 /skills/weekly-skill/scripts/slide_tools.py adapt --input SOURCE.pptx --template TARGET_TEMPLATE.pptx --config /app/work/template-map.json --out /app/output/adapted.pptx


## Explicit example configuration

```json
{
  "layout": 1,
  "slide_layouts": {
    "1": 0,
    "2": 1
  },
  "min_font_size": 18,
  "max_slides": 12
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
