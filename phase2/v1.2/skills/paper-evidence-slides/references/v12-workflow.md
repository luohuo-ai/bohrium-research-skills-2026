# Build a timed, source-linked narrative within the actual slide contract

Read the full actual source, figures/tables and target template; identify audience, allotted duration and exact/max slide count. Write a concise evidence-backed story: research question/gap, method, decisive results, meaning, limitations and conclusion as required. Each page carries one claim and an appropriate narrative role; source paragraphs are evidence, not slide bullets.

Create a plan from actual materials with role, notes, source locators and optional duration_seconds for every page. Set exact_slides/max_slides and required_roles to the actual task constraints. The builder now rejects wrong exact count, missing requested narrative roles, missing/nonpositive timing or a total exceeding the allotted duration. These checks enforce the plan, not scientific entailment.

For every numerical or scientific claim retain source page/figure/table/line and an exact short source quote where applicable. The evidence checker verifies actual file/locator/quote within allowed roots; a textual match still requires checking that the source supports the slide claim, units and uncertainty. Distinguish this paper's findings, cited prior work and schematic content. Use original figures or source-accurate editable charts/tables without inventing data from a raster image.

Use actual template layouts/placeholders and readable bounded fonts. Keep visible text concise; put explanation, transitions, limits and source detail in speaker notes. Save a complete editable PPTX early, then source map, real Office PDF/PNG, actual render/text review and version logs. Inspect all pages and revise clipping/legend/source-reference errors. Preserve the requested audience/time/page order rather than producing more pages or more checking paperwork.

```sh
python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input ACTUAL_TEMPLATE.pptx --out /app/work/template-inventory.json
python3 /skills/weekly-skill/scripts/slide_tools.py build --plan /app/work/source-grounded-plan.json --out /app/output/talk.pptx
```
