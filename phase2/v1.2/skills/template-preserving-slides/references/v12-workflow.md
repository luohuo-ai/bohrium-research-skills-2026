# Adapt every page to real target placeholders and authored template furniture

Inspect both actual source deck and target master/layout/placeholder structure, page size, theme fonts/colors and authored footer/date/page-number rules. Build a page-by-page layout map, not one layout blindly applied to all page types. The actual source paper/data still controls the scientific facts.

Use apply_template_rules:true and inherit_theme:true where the task requires target inheritance. Match real placeholder IDs; supply placeholder_map per slide for distinct multi-column bodies. Too few compatible placeholders is a redesign decision, not permission to overlap bodies. Target master/layout inheritance remains real OOXML. Source foreground charts/tables/media remain editable; body content is fit into the actual target region without distorting images.

The adapter now excludes old source footer/date/slide-number placeholders from scientific-body scaling and adopts authored target footer/slide-number placeholders, including actual target relationships and native page-number fields. preserve_template_furniture controls this; dates are adopted only with include_template_date:true so sample/stale template dates are not silently injected. Review static footer text and page numbering against actual case rules.

Preserve text/subscript/superscript content while clearing applicable direct font/color overrides for theme inheritance. Review every page for correct page type, alignment, font/spacing hierarchy and chart readability; do not shrink below a readable font to hide overflow. If a single layout cannot fit the source, choose a real compatible layout or explicitly redesign the page.

Save the complete adapted deck, exact source/template hashes, per-page real bindings/furniture/change map, notes and evidence locators, then render the exact PPTX with actual Office to PDF/PNG. Inspect all pages and audit real PDF text regions. Structural/text checks do not certify scientific quality, charts, image loss or visual consistency; resolve those from actual previews before completing result.json.

```sh
python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input ACTUAL_TEMPLATE.pptx --out /app/work/template-inventory.json
python3 /skills/weekly-skill/scripts/slide_tools.py adapt --input ACTUAL_SOURCE.pptx --template ACTUAL_TEMPLATE.pptx --config /app/work/reviewed-layout-map.json --out /app/output/adapted.pptx
```
