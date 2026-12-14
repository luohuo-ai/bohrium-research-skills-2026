# 好任务

学术PPT模板与格式适配：Apply the actual target template, including distinct real placeholders。以实际案例的输入、科研含义、原始输出约定和完整主产物为准。

# 好作品

Inspect source and target masters/layouts and choose an actually compatible layout. Set `apply_template_rules: true` and `inherit_theme: true` in the adaptation configuration. Source text placeholders bind to the actual target IDs and geometry; multiple body columns receive distinct compatible slots. An explicit per-slide `placeholder_map` can map source placeholder indices to actual target indices. If there are too few slots, choose a suitable layout or redesign the page; do not overlap bodies to force completion. Foreground charts/tables/media remain editable, scientific sub/superscripts remain intact, and direct font/color overrides are cleared when adopting the target theme. Table grids, margins and explicit fonts scale consistently. Review every page for real footer/title/body alignment, fonts, chart readability and source meaning. Export the exact adapted PPTX with the actual Office renderer and audit its actual PDF regions; use previews to resolve remaining visual checks.

SKILL.md给出决策与运行顺序；scripts提供实际可执行辅助；v11-workflow.md说明接口；examples仅为合成配置。保留原始文件，支持复跑，按真实失败状态保留部分成果。

# 好效果

本轮通过59项行为/回归检查、七题完整合成演练，以及真实PowerPoint12.0导出和逐区域文本核验。两次独立实操检查发现的问题已以可复现输入修复；具体范围见references/validation.json。以上验证是本地合成证据，不是正式案例的预制答案，也不能证明新正式分数已提高；平台新评分尚待返回。原版本与首次评分记录保留。
