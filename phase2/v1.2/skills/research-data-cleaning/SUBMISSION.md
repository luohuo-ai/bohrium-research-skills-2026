# 好任务

科研数据清洗与处理。Preserve identity, resolve explicit rules, expose unresolved quality flags。以实际案例输入、完整主产物和可复核的科研事实为完成标准；不负责无来源内容补造或隐藏测试答案。

# 好作品

Read the actual data dictionary before converting anything. Inspect header uniqueness, source encoding, sheet/table selection and observational keys. Preserve ID spelling and leading zeros; a number-looking ID is not a measurement. Excel duplicate/blank headers now fail explicitly rather than silently losing a column.

Use explicit missing tokens, numeric formats, row-wise unit mappings and metric-specific bounds. Unrecognized units/censoring stay visible; do not convert or impute by guess. A normalized missing deduplication key is an error. Duplicate keys include conflicting columns and their actual keep/flag policy in the audit; a keep-first rule does not prove the conflicting measurements interchangeable. Review scientifically before removing rows.

Deliver the full cleaned table early. `cleaning_delivery` reopens the CSV and reconciles row and missing counts, exports cell changes and row lineage, snapshots the source/config/code, and writes `retained_quality_flags` plus `analysis_ready_without_review`. Preserve unresolved flags in the narrative and downstream result; never declare a flagged table analysis-ready solely because it was saved. For cross-table joins, check one-to-one/one-to-many cardinality and unmatched keys explicitly before merging.

入口SKILL.md按本题给出实际运行顺序；scripts是可选机械辅助；examples/v12-config.json是合成接口示例；references/validation.json公开真实验证边界。

# 好效果

本轮通过77项行为/回归测试和十题合成完整流程，含实际PowerPoint12.0导出、逐区域文本核验、TIFF/PDF/EPS实测检查。源码与原版本隔离，逐题修复范围见说明。未本地运行图像模型服务，不把SVG改写冒充模型调用。正式平台提分须等待本次新评分，不能由本地测试推定。
