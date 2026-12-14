# 好任务

多步骤数据分析Agent：An executable analysis chain whose success requires fresh evidence。以实际案例的输入、科研含义、原始输出约定和完整主产物为准。

# 好作品

Use the new `research_delivery.py` cleaning/statistics/charts commands as matching stages of the reviewed actual workorder; each generates its report and reproducibility resources. Declare code/configuration/data as inputs and actual files as outputs. Stage signatures also include upstream signatures and output hashes. Changed upstream data cannot reuse an old dependent report. On a cache miss, an unchanged pre-existing output does not establish execution success. Partial statistical deliveries return nonzero, and downstream stages stop. Keep the actual diagnostic and supported partial artifacts, repair only the failing stage when justified, then resume verified checkpoints. Assemble the final report from the saved computations/figures rather than a narrative written before execution. Final JSON must follow the original case contract, not the pipeline-state schema.

SKILL.md给出决策与运行顺序；scripts提供实际可执行辅助；v11-workflow.md说明接口；examples仅为合成配置。保留原始文件，支持复跑，按真实失败状态保留部分成果。

# 好效果

本轮通过59项行为/回归检查、七题完整合成演练，以及真实PowerPoint12.0导出和逐区域文本核验。两次独立实操检查发现的问题已以可复现输入修复；具体范围见references/validation.json。以上验证是本地合成证据，不是正式案例的预制答案，也不能证明新正式分数已提高；平台新评分尚待返回。原版本与首次评分记录保留。
