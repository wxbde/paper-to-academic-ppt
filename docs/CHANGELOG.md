# 变更记录

## 0.8.0 (2026-12-14)

补中文论文支持（不同论文类型 × 可靠性矩阵）。

- common.read_text：先按 utf-8-sig 读，剥离 BOM（标题不再带 \ufeff）。
- extract_paper.py：新增中文序号标题识别（一、引言 / 二、方法 / 第一章）；摘要分隔符补全角冒号「：」；
  摘要截断支持中文序号标题。
- chinese_paper_test.py：中文论文全链路（抽取标题/章节/图注/摘要 → 校验 → 建 deck CJK 保留 → 成品校验）7 项。

## 0.7.0 (2026-12-14)

自检修复 + 全流程集成回归。

- harbor_run.py：修复 `sources` 被探测列表覆盖导致模板来源丢失的 bug（现合并 paper+template）；
  `uncertainty`/`limits` 改为列表拼接，不再因 make_result 产出非空而丢渲染/校验提示。
- harbor_integration_test.py：真实 PDF + 真实模板 + case.json 跑 harbor_run 两阶段，验证 deck/evidence_map/
  speaker_notes/result.json 全产物、output_contract 全字段、sources 含 paper+template、渲染缺失诚实 partial（9 项）。

## 0.6.0 (2026-12-14)

补真实 PDF 端到端验证与起始稿旧内容清除。

- real_pdf_test.py：用 fpdf2（仅测试夹具依赖，非运行时依赖）生成真实多页 PDF，验证 pdftotext 抽取标题/章节/
  图注/表注/页码拆分/数字原样保留（7 项）。
- build_deck.py：`remove_stale_content` 就地编辑起始稿时清除旧图片/旧表格，避免旧图残留。
- template_preservation_test.py：新增「旧图清除」反例，2→3 项。
- measure_efficiency.py：新增 n_automated_validation_checks（18 项自动校验 = 人工修改页数下降的代理指标）。

## 0.5.0 (2026-12-14)

补模板真实使用验证与两项科学正确性启发式。

- template_preservation_test.py：证明 build_deck.py 真实复用模板母版/版式（母版页脚保留、版式数量不变），
  起始稿就地编辑（旧内容清除、多余页移除、页脚保留）。
- validate_plan.py 两项启发式（WARNING）：measurement/stated_conclusion 引用示意/流程/框图 → 预警「示意图当数据」；
  第一人称 claim 但 quote 报告他人工作 → 预警「他人结果当本文结果」。
- negative_controls_test.py：新增 schematic-as-data、other-work-as-ours 两个反例，21→23 项。

## 0.4.0 (2026-12-14)

补图注/单位保留与表格渲染，负对照增至 21 项。

- validate_plan.py：`figures[].caption` 须逐字在源材料（防图表张冠李戴）；claim 数字须在 evidence quote 找到原文锚点（防数值改写）；
  一页一句判定不再把小数点当句号。
- build_deck.py + build_pptx.py：`table` 字段渲染为真实表格（纯 OOXML 回退渲染为分行文本）。
- 大表格/多图并列表规则：每页 ≤2 图、表格 ≤6 行，超出拆页或转备用页。
- negative_controls_test.py：新增图注不在源、跨页重复 claim、claim 数字无锚点三个反例，18→21 项。

## 0.3.0 (2026-12-14)

按评分标准逐点补强可靠性、效率与正确性。

- validate_plan.py：新增「跨页不复读」（同一 claim 不得在两页重复）、长标题预警（>80 字符）、一页一句预警（多句 claim）。
- build_deck.py：模板缺标题/正文占位符时回退到显式文本框，内容不静默丢失。
- exception_test.py：六类异常（页数超限/缺图/不可提取 PDF/模板占位符不足/字体缺失/渲染器缺失）人造触发并验证诚实降级。
- measure_efficiency.py：端到端耗时（约 1s）与 6 项自动化操作量化。

## 0.2.0 (2026-12-14)

对齐 Harbor 参考接口（plan.json schema），并加入独立验证。

- plan.json 中间表示：spine（research_question/method/results/limitations）、slides[]（claim/claim_type/
  evidence_strength/points/figures/evidence/notes/transition/time_seconds/qa）、qa_prep、omissions。
- validate_plan.py：结构/闭环/逐字核对（quote 在原文、图表编号存在、页码越界、备注不重复、时长闭环、索引连续）。
- build_deck.py：python-pptx 打开模板、复用母版/版式、编辑起始 deck、挂图、写 speaker_notes.md + evidence_map.json。
- verify_deck.py：成品级核对（页数/标题/claim/备注/图表真实挂上/占位残留/几何越界）。
- make_result.py：result.json 骨架（含 output_contract 字段映射）。
- harbor_run.py：两阶段编排（探测→抽取→脚手架 plan / 校验→建 deck→成品校验→渲染→result.json）。
- build_pptx.py：纯标准库 OOXML 回退，自动识别 plan.json，无 python-pptx 依赖。
- extract_paper.py：新增 source_text.json（{"text","pages"}）供逐字核对；Markdown 标题识别。
- scaffold_plan.py：由论文骨架 + 约束生成 plan 脚手架，归一听众。

## 0.1.0 (2026-12-14)

首个版本（deck.json schema）。修复：`_notes_text` 误用 `"\n".join(str)` 按字符拆分；约束键后缀匹配；
slide→notesSlide 关系缺失。之后整体重构为 plan.json schema（本版本）。
