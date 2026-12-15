# Helper interfaces

Execute export_artwork.py requirements.json figure.py output_dir, deliver the exact configured file_name, preflight.json and original-case result.json.

python3 /skills/weekly-skill/scripts/export_artwork.py /app/work/requirements-adapted.json PROVIDED_FIGURE.py /app/output


## Explicit example configuration

```json
{
  "file_name": "figure.tiff",
  "format": "TIFF",
  "width_mm": 160,
  "height_mm": 100,
  "dpi": 300,
  "color_mode": "RGB",
  "compression": "lzw",
  "font_family": "DejaVu Sans",
  "max_file_size_mb": 20
}
```

File examples/config.json contains this synthetic interface example. Replace source paths and values with the actual case. It is not a platform test result. Read each script --help for the CLI. File-format adapters belong in /app/work and must preserve the original dictionary/schema semantics.

## Dependencies and boundaries

Python 3.10+; declared Python packages are in requirements.txt. Install only missing packages if the runtime permits; prefer the case-provided tools. Source extraction and drawing checks do not certify scientific interpretation. Office rendering requires the actual available Office renderer; the generic helper discovers soffice/libreoffice. Windows local validation uses installed PowerPoint separately, and records the version. Image-generation topics require the actual case-provided model; no model endpoint or credential is hardcoded.
