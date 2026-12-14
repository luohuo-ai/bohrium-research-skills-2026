# 好任务

科研数据清洗与处理：Cleaned data and a reconciled complete quality delivery。以实际案例的输入、科研含义、原始输出约定和完整主产物为准。

# 好作品

Execute the actual dictionary/workorder, including per-metric bounds and explicit per-row units where provided. `unit_column`, `target_unit` and `unit_conversions` declare permitted conversions; unknown units stay unchanged and flagged. Do not infer a conversion from spelling. Preserve source bytes, expose every changed cell, and reopen the saved cleaned CSV before accepting report counts. Never impute missing published aggregate values. The new delivery command writes the cleaned table, per-cell changes, actual-count Markdown/JSON report, source snapshot, used configuration and reproducible executed code together. Preserve unresolved QC flags for downstream analysis; declared unit labels alone are not proof of unit verification.

SKILL.md给出决策与运行顺序；scripts提供实际可执行辅助；v11-workflow.md说明接口；examples仅为合成配置。保留原始文件，支持复跑，按真实失败状态保留部分成果。

# 好效果

本轮通过59项行为/回归检查、七题完整合成演练，以及真实PowerPoint12.0导出和逐区域文本核验。两次独立实操检查发现的问题已以可复现输入修复；具体范围见references/validation.json。以上验证是本地合成证据，不是正式案例的预制答案，也不能证明新正式分数已提高；平台新评分尚待返回。原版本与首次评分记录保留。
