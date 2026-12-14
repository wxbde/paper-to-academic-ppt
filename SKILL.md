---
name: paper-to-academic-ppt
description: >
  把一篇论文或研究材料组织成按听众与时长裁剪、证据可追溯、可编辑的学术汇报（幻灯片 + 讲稿/备注 +
  问答准备），并产出页级证据映射与渲染验证。当任务要求把论文或研究材料做成面向指定听众、指定时长
  与页数的汇报页面/演示文件时使用；也用于把已有汇报改为另一个听众或时长。不用于论文写作、文献综述
  成稿、从原始数据新绘科研图或数据清洗。
---

# 论文转学术 PPT（证据可追溯）

把「论文」变成「能上台讲的页面」，而不是把论文压缩一遍。核心产出四件事，缺一不可：

1. **研究主线**：研究问题、方法、结果、限制，能串成一段话。
2. **页级主张与证据映射**：每页一句主张，每句主张都能指回源材料的章节/图表/页码/原文。
3. **按听众与时长裁剪**：听众、时长、页数决定哪些内容上页、按什么顺序、每页留哪句话。
4. **可编辑产物与渲染验证**：可编辑演示文件 + 讲稿/备注 + 问答准备 + 渲染后的可复核预览。

## 何时使用 / 不使用

**使用**：输入有「论文或研究材料 + 听众 + 时长/页数」三要素的汇报组织任务；组会/答辩/评审/合作会等
不同场景把同一份材料改成不同讲法；已有幻灯片按新听众或新时长重排。

**不使用**：只要求写论文/综述/摘要；要求从原始数据画新图；输入没有听众与时长约束（那只是摘要压缩）。

## 输入（运行时先读实际文件，不要假设内容）

原始输入通常位于 `/input/`，工作目录 `/app/work`，产物写 `/app/output`。开始动手前先读：

1. `/input/case.json`：逐字段读，尤其 `audience`、`duration_seconds`/`time_limit`、`max_slides`/`slide_count`、
   `goal`/`talk_goal`、`source`/`material`/`paper`、`template`/`starting_deck`、`output_contract`。
2. `/input/task.md` 与 `environment/resources.yaml`：确认题目约束与可用工具。
3. 源材料（论文 PDF）：用 pdf-text-tool 抽取全文（含页码），用 pdf-render-tool 渲染每页核对图表；
   公式/表格丢失时用 ocr-tool 补。**不要只读摘要**，要读到正文、图表、限制与补充材料。
4. 模板/起始 deck：用 office-renderer 或 python-pptx 读出母版、版式、占位符、字体、配色；改模板时
   **沿用它的版式与母版**，不新建与模板冲突的样式。

若 `case.json` 缺字段，按默认值并在 result.json 的 `assumptions` 里写明，不要空等。

## 工作流程（每步落一个文件，尽早保存，失败只重做失效步）

脚本在 `/skills/weekly-skill/scripts/`。预算约 64 次模型请求 / 900 秒，不要反复整包重做。

### 一键编排（两条命令，其余全自动）

```bash
# 阶段 A：探测 case -> 抽取论文(paper.json + source_text.json) -> 脚手架 plan.json
python /skills/weekly-skill/scripts/harbor_run.py /input/case.json /app/work /app/output
# （此时读 /app/work/paper.json 与 /app/work/plan.json，按下方 schema 填 plan.json）
# 阶段 B：校验 -> 建 deck -> 成品校验 -> 渲染 -> 写 result.json
python /skills/weekly-skill/scripts/harbor_run.py /input/case.json /app/work /app/output
```

阶段 B 会在 plan.json 内容未填时停下并如实报告。以下步骤说明 harbor_run 内部做了什么，便于你定位失败时手动单步重跑。

### 步骤 0：盘点与抽取
- `extract_paper.py <paper> work/paper.json --source-text work/source_text.json`：产出论文骨架 +
  `source_text.json`（`{"text":"<全文>","pages":[{"page":1,"text":"…"}]}`），供步骤 4 逐字核对。

### 步骤 1–2：主线 + 听众
- 写研究主线（research_question / method / results / limitations，各一句，附来源定位）。
- 归一听众为 `defense|group_meeting|review|collaborator|custom`（映射见 references/audience-and-duration.md 顶部），
  写一句话汇报目标 talk_goal，再定页数与每页秒数，总秒数 ≤（时长 − 问答预留）。

### 步骤 3：页级计划（核心产出）
编辑 `work/plan.json`（完整字段见 references/output-contract.md，骨架见 assets/plan.template.json）。硬性要求：

- 每页一句 `claim`（观众只记这一句）；`points` 支撑这句，不另起炉灶；**跨页 claim 不得重复**（validate_plan 拦截）。
- 页标题 ≤ 80 字符（长标题会被预警）；多图/大表拆分或转备注。
- 每页 `evidence[]` 非空：每条含 `section`、`figure_or_table`、`page`、`quote`（**逐字原文摘录**）、`role`。
- 每页 `notes` 是**讲出来的话**（口语、有过渡、有时间提示），不是复读页面文字。
- 每页 `time_seconds`；合计 ≤ 可用讲述秒数；页数 ≤ `max_slides`；`index` 从 1 连续。
- `qa_prep[]` 针对机制/数据/对照/局限各预判至少 1 个（共 ≥4）。
- `omissions[]` 写清从源材料砍了什么、为什么、去向（`dropped`/`moved_to_backup`/`merged`）。

### 步骤 4：校验计划（硬门槛）
`python validate_plan.py work/plan.json --source-text work/source_text.json --duration <秒> --max-slides <页数>`。
`--source-text` 逐条核对：quote 是否真在原文（去掉引注/标点/换行后逐字比对）、figure_or_table 编号是否真在原文、
figures[].caption 图注是否逐字在原文、page 是否在页码范围、claim 中的数字是否能在 evidence quote 里找到原文锚点。
另有两项启发式预警：measurement/stated_conclusion 不得引用示意/流程/框图（示意图当数据），第一人称 claim 不得
只用报告他人工作的 quote 支撑（他人结果当本文结果）。不过就逐条修，不跳过。任何字段不得残留 `PLACEHOLDER`。

### 步骤 5：生成可编辑演示
- `python build_deck.py --plan work/plan.json --template <模板> --out work/deck.pptx`：用 python-pptx 打开模板、
  复用版式与母版、写标题/正文/备注，把 `figures[].image_path` 的图挂到页面右侧；`table` 字段渲染为真实表格。
- **缺 python-pptx 时**：`python build_pptx.py work/plan.json work/deck.pptx --template <模板>`（纯标准库 OOXML，
  自动识别 plan.json，无第三方依赖）。
- 模板与页面冲突：保留母版，改用「标题 + 内容」版式；放不下就拆页或转备注，不缩小字号硬塞、不覆盖模板配色。
- **多图并列**：每页最多 2 张图（左右并排）；更多图拆页，不缩到看不清。**大表格**：只保留关键行/列上页（`table`），
  完整表格挪备用页或转备注；每页表格 ≤ 6 行。

### 步骤 6：成品校验 + 渲染
- `python verify_deck.py --plan work/plan.json --deck work/deck.pptx --evidence-map work/evidence_map.json
  --notes work/speaker_notes.md`：核对页数、每页标题==计划标题（占位已替换）、正文载有 claim、备注非空、
  计划声明的图表编号确在该页出现、声明 image_path 的页确挂上图。
- `python render_preview.py work/deck.pptx work/preview`：LibreOffice 导 PDF + 逐页 PNG。
- 渲染失败/缺字体：用 font-discovery 查字体，回到步骤 5 改字体重渲染；仍失败就诚实记进 change_log 与 limits。

### 步骤 7：写结果
把 `deck.pptx`、`speaker_notes.md`、`evidence_map.json`、`plan.json`、`preview/` 复制到 `/app/output/`，再：

`python make_result.py --plan work/plan.json --case /input/case.json --out /app/output/result.json`

然后补全：`case_id` 复制 case.json；逐字段过 `output_contract`（字段名原样，找不到对应产物填 `null` 并在 limits 说明，
不删字段）；叠加标准字段 `status`/`summary`/`deliverables`/`sources`/`uncertainty`/`limits`/`assumptions`/`change_log`。

## 硬规则（任何一步不许违反）

1. **证据优先**：每个论断都要来源定位；找不到来源的要么删，要么显式 `evidence_strength: "unverified"` 并写进 uncertainty。
2. **一页一句**：每页只讲一句主张；多一句就多一页或挪到备注/备用页。
3. **备注≠页面**：备注是「讲什么」，页面是「看什么」，不许逐字重复。
4. **时长闭环**：总讲述秒数 ≤（总时长 − 问答预留），页数 ≤ max_slides；超了先砍背景、再砍次级结果。
5. **强度匹配**：结论措辞与证据强度一致（measurement > stated_conclusion > inference > context）；
   `strong` 才可用「证明/显示」，`moderate` 用「支持/提示」，`weak` 用「可能/初步」。
6. **模板服从**：沿用模板母版/版式/字体/配色。
7. **诚实**：缺图、低清、公式丢失、导出失败、超时都要如实说明，产部分结果并标局限。

## 输出契约（result.json 标准字段，叠加 case.json 声明的字段）

```json
{
  "case_id": "…",
  "status": "success | partial | failed",
  "summary": "一句可复核的完成情况",
  "deliverables": {"deck": "deck.pptx", "speaker_notes": "speaker_notes.md",
                   "evidence_map": "evidence_map.json", "previews": "preview/", "plan": "plan.json"},
  "sources": [{"path": "…", "role": "paper|template|…", "used": true}],
  "uncertainty": [{"item": "…", "why": "…"}],
  "limits": ["…"],
  "assumptions": {"…": "…"},
  "change_log": [{"step": "…", "action": "…", "reason": "…"}]
}
```

`evidence_map.json` = case_id/talk_goal/audience/omissions + 逐页 `slides[]`（每页 claim + 全部 evidence），供独立复核。

## 失败与异常处理（分类处置，不硬撑）

- **缺图/低清**：标「图缺失，用文字+来源替代」或「低清，保留编号提示查看原文页」。
- **公式/符号丢失**：改用文字描述或 LaTeX 片段，记录「符号以原文为准」。
- **字体缺失**：font-discovery 查可用字体，用同类开源字体替换并记录。
- **模板冲突**：保留母版，牺牲装饰、保住内容与证据。
- **导出失败**：换 office-renderer；仍失败至少交付可编辑源文件 + 计划 + 证据映射，标 `status: partial`。
- **python-pptx 缺失**：用 `build_pptx.py`（纯标准库 OOXML 回退），不阻塞。
- **超时**：优先保 plan.json、evidence_map.json、result.json 三个可复核文本，再保 deck，最后保渲染。

详细规则见 references/：audience-and-duration.md（听众与时长）、evidence-mapping.md（定位语法与强度）、
output-contract.md（plan.json/result.json 字段与校验项）。最小示例见 examples/minimal_example/（标注为示例，非正式案例答案）。
