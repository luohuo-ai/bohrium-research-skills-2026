# 好任务

科研数据可视化。Plot raw observations or reported intervals using the actual evidence level。以实际案例输入、完整主产物和可复核的科研事实为完成标准；不负责无来源内容补造或隐藏测试答案。

# 好作品

Map the actual scientific question, source columns, units, data level and required figure set before plotting. Use line plots for genuine ordered coordinates, scatter for relationships, distributions for observations, and group summaries only when the source supports that aggregation. A published mean/CI table must not be treated as raw replicates.

For reported summary tables use `kind: summary_errorbar` with explicit estimate/lower/upper columns and the actual `interval_definition`. Endpoints must contain the estimate; no pseudo-observations or new SD/SEM are invented. Raw group means require explicit error=sd/sem/ci95/none and actual n; histograms share bin edges; datetime line plots use actual ISO coordinates. Preserve missingness/exclusion records.

Use explicit axes, labels/units, category order, legend, panel labels, source-based significance references if requested, and colorbar limits. Axis limits must not silently crop data or uncertainty intervals: the helper rejects them unless `allow_clipping` is explicitly true and records/discloses cropped rows/groups. Match requested dimensions/DPI/formats. Deliver the complete figure collection, editable vector where required, real PNG/PDF, plotted and derived CSV, captions and current-run index. A failed rerun invalidates the old success index. Inspect each rendered figure at final size; numerical provenance does not certify readability or a correct scientific message.

入口SKILL.md按本题给出实际运行顺序；scripts是可选机械辅助；examples/v12-config.json是合成接口示例；references/validation.json公开真实验证边界。

# 好效果

本轮通过77项行为/回归测试和十题合成完整流程，含实际PowerPoint12.0导出、逐区域文本核验、TIFF/PDF/EPS实测检查。源码与原版本隔离，逐题修复范围见说明。未本地运行图像模型服务，不把SVG改写冒充模型调用。正式平台提分须等待本次新评分，不能由本地测试推定。
