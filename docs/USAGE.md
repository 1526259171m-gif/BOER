# 使用与方法说明（academic-slide-deck）

## 1. 用途

把一份固定的科研材料（论文 PDF 或研究材料）转成结构清楚、证据可追溯、可编辑、符合模板的学术演示稿（组会/开题/答辩/评审/基金）。

## 2. 输入

运行环境（平台提供）：

- `/input/case.json` —— 任务要求：mode、页数、听众、时长、语言、源材料保留与模板继承规则；
- `/input/material.json` —— 材料清单与元数据；
- `/input/artifacts/slide-workorder.json` —— 逐页工作单（叙事角色/指定编辑项）；
- `/input/artifacts/target-template.pptx` —— 目标模板（母版+版式）；
- `/input/artifacts/starting-deck.pptx` —— 编辑起点稿（`mode=edit` 时提供）；
- 论文 PDF —— 源内容与图表/数据。

## 3. 输出（写到 `/app/output/`）

| 文件 | 说明 |
|-|-|
| `presentation.pptx` | 真实可编辑的演示稿（文本框占位符，保留模板母版/版式） |
| `presentation.pdf` | 实际导出的 PDF |
| `pages/page-*.png` | 逐页 PNG 预览 |
| `plan.json` / `plan.md` | 页级计划（每页角色、主张、图引用、备注） |
| `claim-source.md` | 页级证据映射（主张 → 图/表/章节/页 + 逐字证据） |
| `timing.md` / `change-log.md` | 时间线 / 修改记录 |
| `result.json` | 结构化结论（7 个根字段） |

## 4. 调用流程

```bash
# ① 自检输入
python scripts/inspect_input.py /input /app/work --out /app/output/inspection.json
# ② 读 case.json / workorder，提取约束（人工判断）
# ③ pdftotext 精读论文，写 /app/work/notes.md（保留精确数字与原文措辞）
# ④ 写 /app/work/plan.json（页级计划，含逐字证据）
# ⑤ 生成可编辑稿
python scripts/build_deck.py --plan /app/work/plan.json \
    --template /input/artifacts/target-template.pptx \
    --figures-dir /input --out /app/output/presentation.pptx
#   编辑模式追加 --deck /input/artifacts/starting-deck.pptx
# ⑥ 导出 PDF + 逐页 PNG
python scripts/export_deck.py --deck /app/output/presentation.pptx --outdir /app/output
# ⑦ 汇总结论
python scripts/make_result.py --case-id <case_id> --plan /app/work/plan.json --outdir /app/output
# ⑧ 手写 timing.md / change-log.md，追加 exceptions
```

## 5. 关键方法

- **页级主张规划**：一页一个叙事角色（标题/问题/方法/结果/讨论/结论），每页要点 ≤4 条；把「结果页=一条核心数字+一张图/表」作为默认骨架。
- **证据映射**：每条要点在 `plan.json` 中带 `sources`（图/表/章节/页 + 逐字证据串），由 `make_result.py` 汇总成 `content_map`，保证数字可复核、不按印象取整。
- **模板约束**：`build_deck.py` 只「加页 + 填占位符」，不删改母版与版式；字号/配色/页脚随模板继承。
- **图表诚实性**：只插入真实图片文件；缺图时画「带原文编号的占位框」并记 exceptions，绝不伪造曲线；有真实数据时才允许重绘。
- **局部编辑**：`mode=edit` 时只改 `replace_index` 指定页的标题/正文/备注/来源脚注，不动母版与后续页。

## 6. 依赖与环境

- Python 3 + `python-pptx`（缺失时 `pip install python-pptx`）；
- LibreOffice（`soffice --headless`）用于 PPTX→PDF；
- `pdftoppm` 用于逐页 PNG；
- `pdftotext` 用于论文文本提取（扫描件改用 OCR）。

## 7. 适用边界与限制

- 适用：已有明确源材料、需要「同一材料→幻灯片」的场景。
- 不适用：文献综述精读、科研绘图算法本身、文字润色、PPT 软件插件开发。
- 已知限制：论文正文图表若无法自动提取为图像，采用带编号的占位框 + exceptions 说明；跨语言术语一致性依赖模型在 `plan.json` 阶段保持原文措辞。

## 8. 自查清单

1. 页数符合 case 要求；2. 关键数字与论文逐字一致；3. 每页有来源定位；4. 图注/编号与原文一致；5. PDF 可打开、无溢出/裁切；6. 模板母版与页脚未被动过；7. `result.json` 七个根字段齐备且 status 诚实。
