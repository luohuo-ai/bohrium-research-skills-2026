# Apply the actual target template, including distinct real placeholders

Inspect source and target masters/layouts and choose an actually compatible layout. Set `apply_template_rules: true` and `inherit_theme: true` in the adaptation configuration. Source text placeholders bind to the actual target IDs and geometry; multiple body columns receive distinct compatible slots. An explicit per-slide `placeholder_map` can map source placeholder indices to actual target indices. If there are too few slots, choose a suitable layout or redesign the page; do not overlap bodies to force completion. Foreground charts/tables/media remain editable, scientific sub/superscripts remain intact, and direct font/color overrides are cleared when adopting the target theme. Table grids, margins and explicit fonts scale consistently. Review every page for real footer/title/body alignment, fonts, chart readability and source meaning. Export the exact adapted PPTX with the actual Office renderer and audit its actual PDF regions; use previews to resolve remaining visual checks.

```sh
python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input TARGET_TEMPLATE.pptx --out /app/work/target-layouts.json
python3 /skills/weekly-skill/scripts/slide_tools.py adapt --input SOURCE.pptx --template TARGET_TEMPLATE.pptx --config /app/work/template-map.json --out /app/output/adapted.pptx
python3 /skills/weekly-skill/scripts/runtime_tools.py render --path /app/output/adapted.pptx --out /app/output/previews
python3 /skills/weekly-skill/scripts/presentation_audit.py render-audit --pptx /app/output/adapted.pptx --pdf /app/output/previews/adapted.pdf --out /app/output/render-review.json
```

For template adaptation, an example explicit configuration is `{"layout": 1, "apply_template_rules": true, "inherit_theme": true, "placeholder_map": {"1": {"1": 42, "2": 43}}}`. Those IDs are synthetic: inspect and use the actual case template. For multi-figure plans, `charts` contains uniquely named actual-data plot specs. Do not copy these examples as case outputs.

Local before/after regression evidence is summarized in validation.json. It demonstrates deterministic helper behavior and real file/Office checks; it is not an official Agent benchmark or a prediction of a higher formal score.
