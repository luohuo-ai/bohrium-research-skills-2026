# 好任务

多步骤数据分析Agent。A bounded analysis chain with code-aware checkpoints and useful partial delivery。以实际案例输入、完整主产物和可复核的科研事实为完成标准；不负责无来源内容补造或隐藏测试答案。

# 好作品

Turn the actual request into input inventory, analysis plan and a small DAG: read/clean, analyze, plot, explain, package. Each stage declares its executable command, source inputs, imported `code_files`, required outputs, predecessors and timeout. Use argv lists, actual mounted helper paths and the original data dictionary; never guess a database field or service endpoint.

The runner hashes actual scripts invoked in the command and declared imported code, as well as inputs, predecessor signatures/output hashes and explicit environment. A code edit therefore invalidates a stale checkpoint even when the data bytes are unchanged. A cached success requires actual nonempty outputs matching the recorded hashes. Cache-miss commands must regenerate declared outputs. A nonzero/partial statistics stage cannot silently pass to a dependent plot.

Save the first useful main result early, not only a plan. On failure, retain completed files, exact stdout/stderr, failed stage and recovery action; do not relabel the entire chain successful or repeatedly retry external services. Re-run only affected stages after a specific correction. Complete actual cleaned data, analyses, figures and readable interpretation requested by the case, then reconcile the current artifact inventory and original result contract. The runner is an execution aid, not a substitute for checking statistical design or source meaning.

入口SKILL.md按本题给出实际运行顺序；scripts是可选机械辅助；examples/v12-config.json是合成接口示例；references/validation.json公开真实验证边界。

# 好效果

本轮通过77项行为/回归测试和十题合成完整流程，含实际PowerPoint12.0导出、逐区域文本核验、TIFF/PDF/EPS实测检查。源码与原版本隔离，逐题修复范围见说明。未本地运行图像模型服务，不把SVG改写冒充模型调用。正式平台提分须等待本次新评分，不能由本地测试推定。
