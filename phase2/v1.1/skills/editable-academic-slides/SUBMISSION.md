# 好任务

学术PPT生成与编辑：Minimal edits that preserve unrelated scientific formatting。以实际案例的输入、科研含义、原始输出约定和完整主产物为准。

# 好作品

Inspect the actual starting deck and identify the intended slide/shape and expected original text. The updated editor applies text differences within existing runs, retaining unchanged subscripts, superscripts and mixed styles instead of flattening all content into the first run. It also finds shapes inside groups. Fields/soft breaks or more complex objects that need a direct case-aware editor are reported rather than silently corrupted. Edit only authorized scientific content, and preserve untouched slides, figure data, references and notes. Keep exact before/after versions and operations. Export the real revised PPTX and audit the resulting PDF by actual slide/table/chart regions; repeated visible strings cannot satisfy several clipped source paragraphs. Visually inspect scientific symbols, images and chart geometry, and confirm all requested revisions and no unrequested ones.

SKILL.md给出决策与运行顺序；scripts提供实际可执行辅助；v11-workflow.md说明接口；examples仅为合成配置。保留原始文件，支持复跑，按真实失败状态保留部分成果。

# 好效果

本轮通过59项行为/回归检查、七题完整合成演练，以及真实PowerPoint12.0导出和逐区域文本核验。两次独立实操检查发现的问题已以可复现输入修复；具体范围见references/validation.json。以上验证是本地合成证据，不是正式案例的预制答案，也不能证明新正式分数已提高；平台新评分尚待返回。原版本与首次评分记录保留。
