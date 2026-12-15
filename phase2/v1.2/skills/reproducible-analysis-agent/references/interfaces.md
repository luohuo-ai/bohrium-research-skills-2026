# Helper interfaces

Finish the requested analysis chain and a report grounded in computed artifacts, with recoverable, independently checkable stages.

python3 /skills/weekly-skill/scripts/pipeline_tools.py --plan /app/work/reviewed-pipeline.json --workdir /app/work/analysis-run


## Explicit example configuration

```json
{
  "stages": [
    {
      "id": "analyze",
      "command": [
        "$PYTHON",
        "/app/work/analysis.py"
      ],
      "inputs": [
        "/app/work/analysis.py",
        "/input/data.csv"
      ],
      "outputs": [
        "/app/output/statistics.json"
      ],
      "depends_on": [],
      "timeout_seconds": 120
    }
  ]
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
