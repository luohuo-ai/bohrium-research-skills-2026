# Minimal edits that preserve unrelated scientific formatting

Inspect the actual starting deck and identify the intended slide/shape and expected original text. The updated editor applies text differences within existing runs, retaining unchanged subscripts, superscripts and mixed styles instead of flattening all content into the first run. It also finds shapes inside groups. Fields/soft breaks or more complex objects that need a direct case-aware editor are reported rather than silently corrupted. Edit only authorized scientific content, and preserve untouched slides, figure data, references and notes. Keep exact before/after versions and operations. Export the real revised PPTX and audit the resulting PDF by actual slide/table/chart regions; repeated visible strings cannot satisfy several clipped source paragraphs. Visually inspect scientific symbols, images and chart geometry, and confirm all requested revisions and no unrequested ones.

```sh
python3 /skills/weekly-skill/scripts/slide_tools.py edit --input STARTING.pptx --operations /app/work/operations.json --out /app/output/revised.pptx
python3 /skills/weekly-skill/scripts/runtime_tools.py render --path /app/output/revised.pptx --out /app/output/previews
python3 /skills/weekly-skill/scripts/presentation_audit.py render-audit --pptx /app/output/revised.pptx --pdf /app/output/previews/revised.pdf --out /app/output/render-review.json
```

For template adaptation, an example explicit configuration is `{"layout": 1, "apply_template_rules": true, "inherit_theme": true, "placeholder_map": {"1": {"1": 42, "2": 43}}}`. Those IDs are synthetic: inspect and use the actual case template. For multi-figure plans, `charts` contains uniquely named actual-data plot specs. Do not copy these examples as case outputs.

Local before/after regression evidence is summarized in validation.json. It demonstrates deterministic helper behavior and real file/Office checks; it is not an official Agent benchmark or a prediction of a higher formal score.
