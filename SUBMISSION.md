# 论文转学术 PPT —— 提交说明

## 好任务

论文是连续叙述，学术 PPT 是页级离散表达：一页一个主张，主张背后要挂着论文里的图、表或结论，还要在给定模板里排得下、讲得通、打开就能放映。现有 Agent 最常见的失败是生成了进不了真实科研流程的产物：按段落顺序贴摘要导致主线丢失、图表编号与正文引用错位、示意图被当实验数据、数字与单位被改写、长句溢出、备注缺失或复读页面文字、导出换机后字体替换版面崩坏。

本 Skill 只对「论文内容如何变成可讲、可核验、可编辑的学术 PPT」负责：提取问题/方法/结果/限制形成主线，按听众与时长决定上页信息，为每页保留论文定位并逐字核对，生成不重复页面文字的讲解备注与问答准备，产出可编辑演示 + 渲染预览。

## 好作品

**怎么用**（两条命令，LLM 只做中间的判断）：

```bash
# 阶段 A：探测案例 -> 抽取论文 -> 脚手架 plan.json
python scripts/harbor_run.py /input/case.json /app/work /app/output
# 由 LLM 填 /app/work/plan.json（页级 claim + evidence + notes + qa_prep + omissions）
# 阶段 B：校验 -> 建 deck -> 成品校验 -> 渲染 -> result.json
python scripts/harbor_run.py /input/case.json /app/work /app/output
```

**关键流程**：候选抽取 → LLM 写 plan.json（每页一句 claim + 逐字 quote 的证据定位 + 讲稿 + 问答 + 取舍记录）→
`validate_plan.py`（含「quote 是否真在原文 / 图表编号是否存在 / 页码是否越界」的逐字核对）→
`build_deck.py`（python-pptx，复用模板母版/版式，缺 python-pptx 时 `build_pptx.py` 纯标准库 OOXML 回退）→
`verify_deck.py`（核对成品标题/claim/备注/图表真实挂上/无占位残留）→ LibreOffice 渲染 PDF/PNG → `result.json`。

**输入**：`/input/case.json` + `task.md` + 论文材料（PDF）+ 可选模板（.pptx）。
**输出**：`deck.pptx`（可编辑）+ `speaker_notes.md`（讲稿）+ `evidence_map.json`（页级证据映射）+ `preview/`（PDF/PNG）+
`plan.json` + `result.json`（case_id + output_contract 全字段 + 状态/来源/不确定性/取舍记录）。

**关键技术点**：
- 显式 plan.json 中间表示，把 LLM 判断与确定性构建分离；证据 `quote` 逐字核对防编造；
- 模板母版/版式复用；无模板用内置 16:9；
- 纯标准库 OOXML 回退（zipfile + XML），任何 Python 环境可跑，不依赖网络或 python-pptx；
- 18 项负对照证明校验「坏例必 fail」，8 维 baseline 对照证明增益。

## 好效果

同输入、同约束做「朴素基线（按章节贴段落，无 claim/evidence/notes/qa/取舍）vs 本 Skill」的 8 维对照：
朴素基线在 claim/evidence/notes/spine/时长闭环/qa/omissions 等维几乎全 0，Skill 全 1（见 baseline_compare.py 输出）。
`validate_plan.py` 的逐字核对能抓住「quote 不在原文 / 图表编号不存在 / 图注张冠李戴 / 页码越界 / 备注复读页面 /
跨页重复主张 / claim 数字无原文锚点 / 示意图当数据 / 他人结果当本文结果 / 时长超限」等真实缺陷
（negative_controls_test.py 23/23）。六类异常（页数超限/缺图/不可提取 PDF/模板占位符不足/字体缺失/渲染器缺失）
人造触发均有诚实降级（exception_test.py 6/6）。模板真实使用由 template_preservation_test.py 证明（母版页脚/版式保留、起始稿就地编辑、旧图清除）。真实 PDF
端到端由 real_pdf_test.py 证明（pdftotext 抽取标题/章节/图注/表注/页码拆分/数字原样，7 项）。稳定性测试覆盖
抽取/脚手架/纯 OOXML 与 python-pptx 两种构建的确定性（5/5）。确定性流水线端到端约 1 秒、自动化 6 项原本需手动的操作、
18 项自动校验（measure_efficiency.py，人工修改页数下降的代理指标），LLM 只写 plan.json；大表格渲染为真实表格、
多图并排列各有明确规则。

正式 3 案例的实际效果由平台 DeepSeek Harness 对照基础 Agent 运行得出；本仓库不预置正式案例答案。
