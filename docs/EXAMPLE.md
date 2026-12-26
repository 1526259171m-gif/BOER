# 最小调用示例

> 以下为**示意示例**，用于说明接口与完整流程；示例中的论文内容为虚构，不冒充任何正式案例结果。

## 输入（示意）

`/input/case.json`：

```json
{"case_id": "SYN-SLIDES", "mode": "create", "slides": {"min": 8, "max": 12},
 "audience": "peer review", "language": "en",
 "source_preservation": "numbers must match the paper verbatim",
 "template": "artifacts/target-template.pptx"}
```

`/app/work/plan.json`（示意，节选）：

```json
{"title": "A Method for X", "audience": "peer review", "language": "en",
 "slides": [
  {"index": 1, "role": "title", "title": "A Method for X",
   "bullets": ["Alice B., Carol D. (2024). *Journal of Y*."],
   "sources": [{"kind": "section", "ref": "Title/Author", "location": "p.1"}]},
  {"index": 3, "role": "result", "title": "Method achieves 87.3% accuracy",
   "bullets": ["Accuracy 87.3% (n=1,024)", "Outperforms baseline by 4.2 pts"],
   "figure": {"ref": "Figure 3", "redraw": false, "image": "figures/fig3.png",
              "caption": "Figure 3: accuracy vs. baseline"},
   "speaker_notes": "Emphasize the 4.2-pt gap.",
   "sources": [{"kind": "figure", "ref": "Figure 3", "location": "Sec 4.2 / p.7",
                "verbatim": "achieves 87.3% accuracy on 1,024 test instances"}]}
 ]}
```

## 调用

```bash
python scripts/build_deck.py --plan /app/work/plan.json \
  --template /input/artifacts/target-template.pptx \
  --figures-dir /input --out /app/output/presentation.pptx

python scripts/export_deck.py --deck /app/output/presentation.pptx --outdir /app/output

python scripts/make_result.py --case-id SYN-SLIDES \
  --plan /app/work/plan.json --outdir /app/output
```

## 示意输出

`/app/output/result.json`（节选）：

```json
{
  "case_id": "SYN-SLIDES",
  "status": "complete",
  "editable_source": "presentation.pptx",
  "export_artifact": {"pdf": "presentation.pdf", "previews": ["pages/page-01.png"]},
  "content_map": [
    {"page": 3, "role": "result", "title": "Method achieves 87.3% accuracy",
     "claims": ["Accuracy 87.3% (n=1,024)"],
     "sources": [{"kind": "figure", "ref": "Figure 3", "location": "Sec 4.2 / p.7",
                  "verbatim": "achieves 87.3% accuracy on 1,024 test instances"}]}
  ],
  "compliance_checks": [{"check": "editable_pptx", "status": "pass", "detail": "presentation.pptx 已生成"}],
  "exceptions": []
}
```

同时生成 `presentation.pptx`（可编辑）、`presentation.pdf`、`pages/page-*.png`、`plan.md`、`claim-source.md`。
