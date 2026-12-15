# Make source-checked local edits to text, tables and native chart data

Inventory the actual starting deck, target template if required, source paper/data and requested edits. Build an edit list keyed by real slide/shape IDs and expected_before values. Keep originals for rollback. Do not rebuild unrelated slides or replace native charts/tables with screenshots. Read the complete scientific context before changing a number, label or figure reference.

Use replace_text for run-preserving paragraph edits, table_cells for explicit native table cells, chart_data for supported single-plot native category charts, notes for speaker notes and move for reviewed geometry. Table text edits retain unchanged run styling. Native chart replacement updates the workbook/chart cache and preserves its chart object; categories, series count and finite values are checked, and optional expected_before detects source drift. XY/bubble or mixed charts require an appropriate editor rather than converting their scientific encoding.

After the edit reopen the exact delivered PPTX and check the actual cell/chart values, series/category names and notes, as well as changed text/subscripts. The change ledger records original and requested content; untouched slide inventories must remain equal. Review changes within edited slides manually as well: an unchanged other page does not certify every other shape on the edited page.

Deliver the editable revised deck, requested notes and source/evidence mapping, before/after edit log and real Office exports. Compare all pages, including unaffected ones, for source correctness, scientific symbols, axes/legends, clipping, tables and layout. If asked to generate rather than edit, use a source-grounded plan with actual template/page/time constraints; do not force an editing-only answer.

```sh
python3 /skills/weekly-skill/scripts/slide_tools.py inspect --input ACTUAL_START.pptx --out /app/work/deck-inventory.json
python3 /skills/weekly-skill/scripts/slide_tools.py edit --input ACTUAL_START.pptx --operations /app/work/source-checked-edits.json --out /app/output/revised.pptx
```
