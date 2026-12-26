---
name: academic-slide-deck
description: >-
  从科研论文/材料生成或编辑一版可编辑、证据可追溯、符合模板的学术演示稿。读取
  /input 的 case/material/workorder 与论文 PDF，规划页级主张与图表引用，产出可编辑
  .pptx、PDF/PNG 预览，并按 output_contract 的 7 个根字段写出 result.json。
---

# 学术幻灯片生成与编辑 Skill

## 用途与适用边界

把一份固定的科研材料（论文 PDF / 研究材料）翻译成「能讲、能查、能改、能交付」的学术演示稿：

- **能讲**：围绕论文主线，每页只承担一个叙事角色（标题、问题、方法、结果、讨论、结论），页序合理，讲者备注齐全。
- **能查**：每页的关键数字、图表编号、图注与论文原文逐字对应，页级来源映射可复核，绝不按印象取整或编造。
- **能改**：输出真实可编辑的 `.pptx`（文本框占位符，不是整页截图），保留模板母版与版式；多轮修改只改目标页，不破坏母版和后续页。
- **能交付**：输出可打开、可导出的 PDF 与逐页 PNG 预览，附计划、来源映射、时间与修改记录。

**适用**：组会汇报、开题/中期/答辩、项目评审、基金申请等「同一份研究材料 → 幻灯片」的场景。
**不适用**：文献综述精读、科研绘图算法本身、论文文字润色、PPT 软件插件开发。

## 运行契约（必须遵守）

- 输入在 `/input/`：`case.json`、`material.json`、`artifacts/slide-workorder.json`、模板 `artifacts/target-template.pptx`、编辑起点 `artifacts/starting-deck.pptx`、论文 PDF。
- 工作区 `/app/work`；最终结果与可编辑产物放 `/app/output/`。
- 预算：约 64 次模型调用、900 秒、单次回复 ≤16384 tokens。**尽早落盘，先出可用稿再逐步改进。**
- 提交的是「Skill 及资源」，不得用预制答案；正式案例结果由平台运行生成。

## 输入自检（第 1 步）

`$SKILL_DIR` 指本 SKILL 所在目录（平台安装为 `/skills/weekly-skill`，脚本在其 `scripts/` 子目录）。若不确定，先 `ls /skills/weekly-skill/scripts` 确认。

先运行：

```bash
python "$SKILL_DIR/scripts/inspect_input.py" /input /app/work --out /app/output/inspection.json
```

读取输出 JSON 摘要，确认并记录：

1. `case.json` / `material.json` / `slide-workorder.json` 的实际路径与字段结构；
2. `target-template.pptx`、`starting-deck.pptx`（如有）、论文 PDF 的实际路径；
3. 可用的图片/数据文件（figures/、data/ 等）。

**规则**：不要根据标签或记忆臆测文件内容，一切以 `inspect_input.py` 实际输出为准。若论文为扫描件，用 OCR 工具取文本。

## 读题约束（第 2 步）

打开 `case.json`（及 `slide-workorder.json`），逐项提取并写进计划：

- `mode`：`create`（从模板新建）还是 `edit`（在起点稿上改/增页）；
- 总页数要求（min/max）、听众（导师/评审/同行）、时长、语言；
- 源材料保留规则（如「数字必须逐字一致」「引用编号保留」）；
- 模板继承要求（用哪个模板、是否必须保留页脚/配色/字号层级）；
- workorder 中每页的叙事角色或指定编辑项。

若 `case.json` 字段名与本模板假设不同，以实际字段为准，先打印其键名再取用，不要报错退出。

## 精读源材料（第 3 步）

用 PDF 文本工具提取论文全文（`pdftotext -layout <pdf> /app/work/paper.txt`），必要时 OCR。按以下清单摘录，**摘录时保留原文措辞与精确数字**：

1. 标题、作者、期刊/年份；
2. 研究问题与假设（1–2 句）；
3. 方法（压成 3–6 个关键步骤/设置，含关键参数值）；
4. 结果（每条结果一个精确数字 + 其所在图/表编号与图注原文）；
5. 结论与限制（原文如何表述局限）。

把摘录写进 `/app/work/notes.md`，每条附「来源位置」（图/表/章节/页）。**禁止**：按印象取整、改写数字、张冠李戴图注。

## 规划页级内容（第 4 步）

写 `/app/work/plan.json`，结构见下。规划原则：

- 一页一个主张；每页要点 ≤4 条，每条 ≤ 约 90 字（中文）或 ≤ 约 140 字符（英文）；
- 结果页：一条核心数字 + 一张图/表；图注与编号用原文；
- 方法页：压到 3–6 条，只保留听众需要的设置；
- 每页 `sources` 写明证据定位与逐字证据串。

`plan.json` 结构（示例）：

```json
{
  "title": "报告标题",
  "audience": "同行评审",
  "language": "zh",
  "slides": [
    {
      "index": 1,
      "role": "title|outline|background|question|method|result|discussion|conclusion",
      "title": "页标题（主张）",
      "bullets": ["要点1", "要点2"],
      "figure": {"ref": "Figure 3", "redraw": false, "image": "figures/fig3.png", "caption": "原文图注"},
      "speaker_notes": "讲者备注",
      "sources": [
        {"kind": "figure|table|section|page", "ref": "Figure 3", "location": "Sec 4.2 / p.7", "verbatim": "精确数字或原文措辞"}
      ]
    }
  ]
}
```

`figure.image` 只填真实存在的文件路径（相对 `/input` 或 `/app/work`）；没有可提取图片时留空，`build_deck.py` 会画一个带原文编号的占位框并记入 exceptions，绝不伪造曲线。`redraw:true` 仅当你已从论文/数据表提取到真实数据并准备好重绘规格时才用。

## 生成可编辑稿（第 5 步）

```bash
python "$SKILL_DIR/scripts/build_deck.py" \
  --plan /app/work/plan.json \
  --template <实际模板.pptx 路径> \
  --figures-dir <图片根目录> \
  --out /app/output/presentation.pptx
```

- 若 `mode=edit`，加 `--deck <starting-deck.pptx>`：脚本只改计划指定的页（`replace_index`），不动母版与其它页。
- 脚本自动选择版式：title→标题版式、section→节标题、content→标题+内容、two_column→双栏。
- 依赖 `python-pptx`；若报 `ModuleNotFoundError`，先 `pip install python-pptx` 再重跑。

## 导出与预览（第 6 步）

```bash
python "$SKILL_DIR/scripts/export_deck.py" --deck /app/output/presentation.pptx --outdir /app/output
```

生成 `presentation.pdf` 与 `pages/page-*.png`。核对：页数是否达标、有无文字溢出/图片裁切告警、字体是否被替换。若导出失败，把 soffice 报错原样记入 exceptions。

## 汇总结论（第 7 步）

```bash
python "$SKILL_DIR/scripts/make_result.py" \
  --case-id <case_id> \
  --plan /app/work/plan.json \
  --outdir /app/output \
  --status complete   # 或 partial，按实际
```

脚本生成 `result.json`（含 7 个根字段）+ `plan.md` + `claim-source.md`。你再手写两个记录并把发现的任何限制追加到 `exceptions`：

- `timing.md`：真实时间线，逐行记「时刻 · 动作 · 耗时」，例如 `00:12 读题约束完成（2 min）`；
- `change-log.md`：逐轮记「改了什么 · 为什么 · 如何回退」，例如 `v2: 结果页拆为两页，因页数超限；回退：v1 保留在 /app/work/plan.v1.json`。每轮修改前先把当前 `plan.json` 复制为 `plan.vN.json`，保证可回退、可对比。

## result.json 契约

根字段（原 output_contract）：

| 字段 | 含义 |
|-|-|
| `case_id` | 输入案例标识 |
| `status` | `complete` / `partial` |
| `editable_source` | 可编辑 .pptx 路径 |
| `export_artifact` | PDF 与逐页预览路径 |
| `content_map` | 页级证据映射（每页 claims + sources） |
| `compliance_checks` | 逐项合规检查（页数/模板/数字/图表/导出/字体/溢出） |
| `exceptions` | 诚实记录的限制、缺失与不确定 |

## 铁律（防扣分）

1. **数字逐字**：所有数字、图注、引用编号照抄论文，禁止取整/编造。
2. **不伪造图表**：无图就不放图，放「带原文编号的占位框」并记 exceptions；有真实数据才重绘。
3. **不破坏模板**：只加页/填槽位，不删改母版与版式。
4. **真可编辑**：.pptx 用文本框占位符，不是整页截图。
5. **诚实 status**：缺材料/失败/不确定分别说明，不假装完成。
6. **早落盘**：先写 plan.json 再构建，逐步完善，避免超预算。

## 异常处理速查

- 论文缺图/图为位图无法取数 → 引用原图编号，记 exceptions。
- 模板槽位不足 → 用相近版式 + 新建文本框，仍保留母版，记 compliance。
- 字体缺失 → 记录替换字体，提醒导出后核对。
- 页数超限 → 合并要点/拆页，回到 plan.json 重排，记 change-log。
- 导出失败 → 记录 soffice 原始报错，仍交付 .pptx 并标 status=partial。
- 预算告急 → 优先保住 presentation.pptx + result.json，其余记录可后补。
