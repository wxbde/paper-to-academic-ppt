# 变更记录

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
