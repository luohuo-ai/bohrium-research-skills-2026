# A source-verified, genuinely editable and rendered research talk

Plan one scientific claim per slide from the actual full source and audience/time/page constraints. Record the original file/page or line plus a short exact quotation/value anchor for each claim. Run the evidence checker against actual case-material roots; incorrect pages/quotes are errors, while locator-only evidence still needs review of meaning. A matching quotation does not prove entailment: check units, conditions, figure identity, baselines and uncertainty yourself. Build from the actual template, retain native editable content and distinct speaker notes, export the exact PPTX through the actual Office renderer, then run the PDF region auditor. It checks native text/tables, repeated occurrences and visible chart labels within their actual regions. Inspect all actual preview pages for visual/semantic issues that text extraction cannot decide. Repair actual faults without treating an extraction limitation as proof of visual loss.

```sh
python3 /skills/weekly-skill/scripts/presentation_audit.py evidence --plan /app/work/slide-plan.json --source-root /input --out /app/work/source-review.json
python3 /skills/weekly-skill/scripts/slide_tools.py build --plan /app/work/slide-plan.json --out /app/output/talk.pptx
python3 /skills/weekly-skill/scripts/runtime_tools.py render --path /app/output/talk.pptx --out /app/output/previews
python3 /skills/weekly-skill/scripts/presentation_audit.py render-audit --pptx /app/output/talk.pptx --pdf /app/output/previews/talk.pdf --out /app/output/render-review.json
```

For template adaptation, an example explicit configuration is `{"layout": 1, "apply_template_rules": true, "inherit_theme": true, "placeholder_map": {"1": {"1": 42, "2": 43}}}`. Those IDs are synthetic: inspect and use the actual case template. For multi-figure plans, `charts` contains uniquely named actual-data plot specs. Do not copy these examples as case outputs.

Local before/after regression evidence is summarized in validation.json. It demonstrates deterministic helper behavior and real file/Office checks; it is not an official Agent benchmark or a prediction of a higher formal score.
