# Helper interfaces

Deliver a talkable, editable deck with a research storyline, exact page-level evidence mapping, actual template inheritance and inspected real previews.

python3 /skills/weekly-skill/scripts/source_tools.py extract --input PAPER.pdf --out /app/work/source-segments.json
python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input TEMPLATE.pptx --out /app/work/template-inventory.json
python3 /skills/weekly-skill/scripts/slide_tools.py build --plan /app/work/slide-plan.json --out /app/output/talk.pptx


## Explicit example configuration

```json
{
  "template": "/input/actual-template.pptx",
  "max_slides": 8,
  "slides": [
    {
      "layout": 1,
      "title": "A source-supported research claim",
      "bullets": [
        "A concise factual point from the actual source"
      ],
      "notes": "Explain the evidence and qualify its scope; transition to the next question.",
      "sources": [
        {
          "file": "/input/paper.pdf",
          "page": 3,
          "locator": "Figure 2 and caption"
        }
      ]
    }
  ]
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
