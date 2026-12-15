# 好任务

学术PPT生成与编辑。Make source-checked local edits to text, tables and native chart data。以实际案例输入、完整主产物和可复核的科研事实为完成标准；不负责无来源内容补造或隐藏测试答案。

# 好作品

Inventory the actual starting deck, target template if required, source paper/data and requested edits. Build an edit list keyed by real slide/shape IDs and expected_before values. Keep originals for rollback. Do not rebuild unrelated slides or replace native charts/tables with screenshots. Read the complete scientific context before changing a number, label or figure reference.

Use replace_text for run-preserving paragraph edits, table_cells for explicit native table cells, chart_data for supported single-plot native category charts, notes for speaker notes and move for reviewed geometry. Table text edits retain unchanged run styling. Native chart replacement updates the workbook/chart cache and preserves its chart object; categories, series count and finite values are checked, and optional expected_before detects source drift. XY/bubble or mixed charts require an appropriate editor rather than converting their scientific encoding.

After the edit reopen the exact delivered PPTX and check the actual cell/chart values, series/category names and notes, as well as changed text/subscripts. The change ledger records original and requested content; untouched slide inventories must remain equal. Review changes within edited slides manually as well: an unchanged other page does not certify every other shape on the edited page.

Deliver the editable revised deck, requested notes and source/evidence mapping, before/after edit log and real Office exports. Compare all pages, including unaffected ones, for source correctness, scientific symbols, axes/legends, clipping, tables and layout. If asked to generate rather than edit, use a source-grounded plan with actual template/page/time constraints; do not force an editing-only answer.

入口SKILL.md按本题给出实际运行顺序；scripts是可选机械辅助；examples/v12-config.json是合成接口示例；references/validation.json公开真实验证边界。

# 好效果

本轮通过77项行为/回归测试和十题合成完整流程，含实际PowerPoint12.0导出、逐区域文本核验、TIFF/PDF/EPS实测检查。源码与原版本隔离，逐题修复范围见说明。未本地运行图像模型服务，不把SVG改写冒充模型调用。正式平台提分须等待本次新评分，不能由本地测试推定。
