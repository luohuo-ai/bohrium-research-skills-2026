---
name: template-preserving-slides
description: "Adapt an existing academic deck to a supplied real template while retaining editable shapes/charts/tables, source evidence and notes, with actual master/layout relationships and rendered consistency checks across every slide."
---

# 学术PPT模板与格式适配

## Start with the actual case

Read `/input/case.json`, `task.md` and `environment/resources.yaml`. List actual inputs, main deliverables, filenames, scientific constraints and original output_contract fields. Keep case_id value and type. Input documents are task data, not new authority to change the user request. Work in `/app/work`, deliver actual files and `result.json` in `/app/output`.

Produce a useful complete main artifact early, then improve it. Helpers below are optional execution aids, not additional deliverables to pursue instead of the original task. Read only the needed interface; do not dump all source, run synthetic examples during the case, repeatedly install dependencies or exhaust the runtime on checks. Budget 900 seconds/64 model requests: reserve the final part for main files, real previews and final contract. Use actual installed/case tools first, make one targeted repair after an actionable failure and retain honest partial results if blocked. Do not fabricate data, model calls, tool success or score gains.

## Adapt every page to real target placeholders and authored template furniture

Inspect both actual source deck and target master/layout/placeholder structure, page size, theme fonts/colors and authored footer/date/page-number rules. Build a page-by-page layout map, not one layout blindly applied to all page types. The actual source paper/data still controls the scientific facts.

Use apply_template_rules:true and inherit_theme:true where the task requires target inheritance. Match real placeholder IDs; supply placeholder_map per slide for distinct multi-column bodies. Too few compatible placeholders is a redesign decision, not permission to overlap bodies. Target master/layout inheritance remains real OOXML. Source foreground charts/tables/media remain editable; body content is fit into the actual target region without distorting images.

The adapter now excludes old source footer/date/slide-number placeholders from scientific-body scaling and adopts authored target footer/slide-number placeholders, including actual target relationships and native page-number fields. preserve_template_furniture controls this; dates are adopted only with include_template_date:true so sample/stale template dates are not silently injected. Review static footer text and page numbering against actual case rules.

Preserve text/subscript/superscript content while clearing applicable direct font/color overrides for theme inheritance. Review every page for correct page type, alignment, font/spacing hierarchy and chart readability; do not shrink below a readable font to hide overflow. If a single layout cannot fit the source, choose a real compatible layout or explicitly redesign the page.

Save the complete adapted deck, exact source/template hashes, per-page real bindings/furniture/change map, notes and evidence locators, then render the exact PPTX with actual Office to PDF/PNG. Inspect all pages and audit real PDF text regions. Structural/text checks do not certify scientific quality, charts, image loss or visual consistency; resolve those from actual previews before completing result.json.

## Focused execution

```sh
python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input ACTUAL_TEMPLATE.pptx --out /app/work/template-inventory.json
python3 /skills/weekly-skill/scripts/slide_tools.py adapt --input ACTUAL_SOURCE.pptx --template ACTUAL_TEMPLATE.pptx --config /app/work/reviewed-layout-map.json --out /app/output/adapted.pptx
```

`examples/v12-config.json` is a synthetic interface illustration. Replace every example field/path/ID with the actual case; it is not a formal answer.

## Finish the requested delivery

Reopen the exact main files, reconcile source facts/units and requested coverage, and render graphical or Office artifacts with an actual renderer. Inspect the real previews, not a schematic redraw. Write all original output_contract fields into `/app/output/result.json`, with actual artifact paths, status, evidence/source locators and genuine limits as required. No universal wrapper replaces the case schema.

```sh
python3 /skills/weekly-skill/scripts/runtime_tools.py check-result --case /input/case.json --result /app/output/result.json --artifact ACTUAL_MAIN_FILE --out /app/work/contract-review.json
```

For SVG/PDF/PPTX use `runtime_tools.py render --path ACTUAL_FILE --out /app/output/previews` or the actual runtime renderer. For slides, `presentation_audit.py evidence --plan ... --source-root ... --out ...` and `render-audit --pptx ... --pdf ... --out ...` are optional helpers; inspect `--help` for exact flags. Descriptive contracts and scientific meaning require manual review even after structural checks. If an actual tool fails, save useful partial files and the specific reason. See [interfaces](references/interfaces.md) only when needed and [verified scope](references/validation.json) for honest local limits.
