# academic-slide-deck

一个可被 Agent 调用的 Skill：把科研论文/研究材料转成**结构清楚、证据可追溯、可编辑、符合模板**的学术演示稿（组会 / 开题 / 答辩 / 评审 / 基金）。

## 解决的问题

现有 AI 生成学术 PPT 的常见失败：整段粘贴压满页面、数字按印象取整、图注与图上标注对不上、放占位图或伪造曲线、改一页改坏母版、导出后字体替换/文字溢出/图片裁切。本 Skill 用「页级主张 + 证据映射 + 模板槽位填充 + 导出校验」的结构化流程规避这些失败。

## 设计

**模型负责学术判断，脚本负责确定性机制。**

| 步骤 | 做什么 | 产出 |
|-|-|-|
| 1 自检 | `scripts/inspect_input.py` 递归探查 `/input` | `inspection.json` |
| 2 读约束 | 读 `case.json` / `slide-workorder.json`（mode、页数、听众、模板规则） | 约束清单 |
| 3 精读论文 | `pdftotext` 提取，保留精确数字与原文措辞 | `notes.md` |
| 4 规划 | 一页一个角色、≤4 要点、逐字证据 | `plan.json` |
| 5 构建 | `scripts/build_deck.py` 只加页/填占位符，保留母版 | `presentation.pptx` |
| 6 导出 | `scripts/export_deck.py` LibreOffice + pdftoppm | `presentation.pdf` + `pages/*.png` |
| 7 汇总 | `scripts/make_result.py` 七个根字段 | `result.json` + 记录 |

## 目录

```
SKILL.md                  Skill 主指令（YAML frontmatter）
scripts/
  inspect_input.py        输入自检
  build_deck.py           生成/编辑可编辑 .pptx（保留模板母版）
  export_deck.py          导出 PDF + 逐页 PNG
  make_result.py          组装 result.json 与记录
docs/
  USAGE.md                使用与方法说明
  EXAMPLE.md              最小调用示例
SUBMISSION.md             好任务 / 好作品 / 好效果
```

## 结果契约

`result.json` 七个根字段：`case_id`、`status`、`editable_source`、`export_artifact`、`content_map`、`compliance_checks`、`exceptions`。

## 铁律

1. 数字逐字照抄论文，禁止取整/编造；2. 不伪造图表（缺图用带原文编号的占位框）；3. 不破坏模板母版；4. 输出真实可编辑 `.pptx`；5. 诚实标注 status 与 exceptions；6. 早落盘、逐步改进。

详见 `docs/USAGE.md`。
