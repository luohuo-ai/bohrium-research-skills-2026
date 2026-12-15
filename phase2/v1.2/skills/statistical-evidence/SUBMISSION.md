# 好任务

统计分析与结果解读。Tie conclusions to actual estimates, included observations and prespecified tests。以实际案例输入、完整主产物和可复核的科研事实为完成标准；不负责无来源内容补造或隐藏测试答案。

# 好作品

Identify the observational unit, estimand, units, independence/paired/clustered design and requested confidence level from actual sources. Resolve data quality before inference. Published summary cells are not replicates. Document excluded rows and missingness per test, not only per column; do not silently remove scientific outliers or impute.

Specify each requested analysis before computing: Welch for two independent means, ID-aligned paired tests for pairs, rank methods only with their correct distributional interpretation, explicit omnibus/pairwise methods and Holm families, Pearson/Spearman with their assumptions, or OLS with appropriate design. The helper supports these bounded methods; extend actual code for a different requested design rather than substitute one. A normality test does not establish independence.

The complete command now delivers descriptive statistics in the readable report, `test-summary.csv`, full test results, actual estimates/intervals and contrast direction, raw and adjusted p-values, per-test row exclusions, source/config/code and versions. Reopen computed numbers before interpreting them. Explain estimate size, direction, interval width and relevant scientific limits. A large p-value does not prove no effect/equivalence; correlation/regression does not establish causality. Undefined numerical results produce honest partial status and nonzero exit, retaining useful completed results instead of an unparseable NaN report.

入口SKILL.md按本题给出实际运行顺序；scripts是可选机械辅助；examples/v12-config.json是合成接口示例；references/validation.json公开真实验证边界。

# 好效果

本轮通过77项行为/回归测试和十题合成完整流程，含实际PowerPoint12.0导出、逐区域文本核验、TIFF/PDF/EPS实测检查。源码与原版本隔离，逐题修复范围见说明。未本地运行图像模型服务，不把SVG改写冒充模型调用。正式平台提分须等待本次新评分，不能由本地测试推定。
