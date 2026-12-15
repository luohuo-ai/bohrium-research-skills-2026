# 好任务

文字修正与中英双语排版。Preserve the strong label-repair workflow and reject unrenderable glyphs。以实际案例输入、完整主产物和可复核的科研事实为完成标准；不负责无来源内容补造或隐藏测试答案。

# 好作品

Read the exact approved before/after strings, target locations, output language and font constraints. Preserve numbers, units, signs, Greek characters, scientific qualifiers and sub/superscripts. A Chinese user prompt is not permission to translate an English-only figure. Do not make extra language versions.

Use the actual case-provided image-editing model for required image edits, passing the original and approved target regions/text while protecting non-target content. Save actual call evidence. For raster correction composite only the approved regions over the unchanged original, retaining antialiasing inside masks; for SVG target exact text IDs and preserve unrelated XML/geometry. Neither an SVG-only edit nor a prompt text proves model execution.

Fit exact text with an approved font and bounded readable size. The helper now inspects the selected real font cmap and rejects missing glyphs instead of reporting a fitted line that renders tofu. Use a covering case font and ensure that family/file is actually available to the final renderer. Measure and inspect final glyphs; font advances alone do not certify visibility or mathematical layout.

Compare approved target versus actual rendered labels, then unrequested XML/pixels. An all-canvas mask now gives pass=null because it provides no non-target preservation evidence. Use tight approved masks that leave real background witness pixels, and inspect nearby arrows/curves. Deliver corrected requested images, editable source where required, label/preservation audit, real previews and honest unresolved issues. This round preserves the prior successful method and adds narrowly scoped safeguards.

入口SKILL.md按本题给出实际运行顺序；scripts是可选机械辅助；examples/v12-config.json是合成接口示例；references/validation.json公开真实验证边界。

# 好效果

本轮通过77项行为/回归测试和十题合成完整流程，含实际PowerPoint12.0导出、逐区域文本核验、TIFF/PDF/EPS实测检查。源码与原版本隔离，逐题修复范围见说明。未本地运行图像模型服务，不把SVG改写冒充模型调用。正式平台提分须等待本次新评分，不能由本地测试推定。
