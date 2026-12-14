#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Harbor runtime entry point for the paper-to-PPT skill.

Usage:
  harbor_run.py <case.json> <work_dir> <output_dir>

Two-phase flow (the LLM fills plan.json between the phases, per SKILL.md):
  phase A: probe case -> extract paper + source_text -> scaffold plan.json
  phase B: validate_plan -> build deck (python-pptx, fallback pure OOXML) ->
           verify_deck -> render preview -> make_result -> result.json

Each deterministic stage is a separate script; harbor_run only orchestrates
them and records honest status / uncertainty / limits in result.json.
"""
import json
import os
import re
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import extract_paper  # noqa: E402
import scaffold_plan  # noqa: E402
import render_preview  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MATERIAL_EXTS = (".pdf", ".txt", ".md", ".markdown", ".tex")
TEMPLATE_EXTS = (".pptx", ".potx")


def _flatten_keys(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _flatten_keys(v, prefix + "/" + str(k) if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _flatten_keys(v, "%s/%d" % (prefix, i))
    else:
        yield prefix, obj


def probe_case(case_path, input_dir):
    case = common.load_json(case_path)
    files = common.list_files(input_dir)
    probe = {
        "case_path": case_path,
        "case_id": case.get("case_id", case.get("id", "")),
        "paper": None,
        "template": None,
        "output_contract": case.get("output_contract", {}),
        "input_files": files,
    }
    flat = dict(_flatten_keys(case))
    # 1. explicit paper/template paths from case.json, resolved against input_dir
    for key, val in flat.items():
        low = key.lower()
        if not isinstance(val, str):
            continue
        if probe["paper"] is None and any(t in low for t in ("paper", "document", "material", "source", "pdf")):
            cand = val if os.path.isabs(val) else os.path.join(input_dir, val)
            if os.path.isfile(cand) and os.path.splitext(cand)[1].lower() in MATERIAL_EXTS:
                probe["paper"] = cand
        if probe["template"] is None and any(t in low for t in ("template", "pptx", "potx", "deck")):
            cand = val if os.path.isabs(val) else os.path.join(input_dir, val)
            if os.path.isfile(cand) and os.path.splitext(cand)[1].lower() in TEMPLATE_EXTS:
                probe["template"] = cand
    # 2. extension-scan fallback (skip README/task/plan/etc.)
    if probe["paper"] is None:
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            base = os.path.basename(f).lower()
            if ext in MATERIAL_EXTS and not base.startswith(
                    ("task", "readme", "plan", "submission", "skill", "example")):
                probe["paper"] = f
                break
    if probe["template"] is None:
        for f in files:
            if os.path.splitext(f)[1].lower() in TEMPLATE_EXTS:
                probe["template"] = f
                break
    return probe


def _run(script, args):
    return common.run_cmd([sys.executable, os.path.join(HERE, script)] + args,
                          timeout=300)


def _plan_filled(plan):
    for s in plan.get("slides") or []:
        if (s.get("claim") or "").strip() and (s.get("notes") or "").strip() \
                and s.get("evidence"):
            return True
    return False


def run(case_path, work_dir, output_dir):
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    input_dir = os.path.dirname(os.path.abspath(case_path))

    probe = probe_case(case_path, input_dir)
    common.save_json(os.path.join(work_dir, "probe.json"), probe)

    result = {
        "case_id": probe["case_id"],
        "status": "partial",
        "summary": "",
        "sources": [{"path": probe["paper"], "role": "paper", "used": bool(probe["paper"])}],
        "uncertainty": [],
        "limits": [],
        "assumptions": {},
        "change_log": [],
    }

    # phase A: extract + scaffold
    paper = {}
    if probe["paper"] and os.path.isfile(probe["paper"]):
        paper = extract_paper.extract(probe["paper"])
        common.save_json(os.path.join(work_dir, "paper.json"), paper)
        st = extract_paper.extract_source_text(probe["paper"])
        common.save_json(os.path.join(work_dir, "source_text.json"), st)
    else:
        result["uncertainty"].append("paper file not found; plan was not grounded in a source")

    constraints = scaffold_plan.load_constraints(probe)
    constraints["case_id"] = probe["case_id"]
    if probe["template"]:
        constraints.setdefault("source_refs", []).append(
            {"path": probe["template"], "role": "template"})
    if probe["paper"]:
        constraints.setdefault("source_refs", []).append(
            {"path": probe["paper"], "role": "paper"})

    plan_path = os.path.join(work_dir, "plan.json")
    plan = common.load_json(plan_path)
    if not plan:
        plan = scaffold_plan.scaffold(paper, constraints)
        common.save_json(plan_path, plan)
        result["status"] = "partial"
        result["summary"] = ("plan.json scaffolded; the LLM must fill claims, "
                             "evidence, notes, qa_prep and omissions, then re-run")
        common.save_json(os.path.join(output_dir, "result.json"), result)
        return result

    if not _plan_filled(plan):
        result["status"] = "partial"
        result["summary"] = "plan.json exists but content is unfilled; complete it and re-run"
        common.save_json(os.path.join(output_dir, "result.json"), result)
        return result

    # phase B: validate -> build -> verify -> render -> result
    st_path = os.path.join(work_dir, "source_text.json")
    if not os.path.exists(st_path):
        st_path = None
    vargs = [plan_path]
    if st_path:
        vargs += ["--source-text", st_path]
    vargs += ["--duration", str(plan.get("duration_seconds", 900)),
              "--max-slides", str(plan.get("max_slides", 10))]
    code, out, err = _run("validate_plan.py", vargs)
    plan_ok = (code == 0)

    # build deck: python-pptx primary, pure-OOXML fallback
    pptx_path = os.path.join(output_dir, "deck.pptx")
    code_b, out_b, err_b = _run("build_deck.py",
                                ["--plan", plan_path, "--out", pptx_path]
                                + (["--template", probe["template"]] if probe["template"] else []))
    deck_ok = (code_b == 0)
    if not deck_ok:
        # fallback: pure standard-library OOXML writer
        try:
            import build_pptx
            build_pptx.build_pptx(plan, pptx_path, template=probe["template"])
            deck_ok = os.path.exists(pptx_path)
            result["assumptions"]["deck_builder"] = "pure-OOXML fallback (python-pptx unavailable)"
        except Exception:
            deck_ok = False

    # verify deck
    verify_ok = False
    if deck_ok:
        vvargs = ["--plan", plan_path, "--deck", pptx_path,
                  "--evidence-map", os.path.join(output_dir, "evidence_map.json"),
                  "--notes", os.path.join(output_dir, "speaker_notes.md")]
        code_v, out_v, err_v = _run("verify_deck.py", vvargs)
        verify_ok = (code_v == 0)
        if not verify_ok:
            result["limits"].append("verify_deck failed: %s" % (err_v or out_v).strip()[:200])

    # render
    render = render_preview.render(pptx_path, os.path.join(output_dir, "preview"))
    if render["status"] != "ok":
        result["limits"].append(render.get("message", "render issue"))

    # result skeleton (make_result)
    rcode, _o, _e = _run("make_result.py",
                         ["--plan", plan_path, "--case", case_path,
                          "--out", os.path.join(output_dir, "result.json")])
    final = common.load_json(os.path.join(output_dir, "result.json")) or result
    if plan_ok and deck_ok and verify_ok and render["status"] == "ok":
        final["status"] = "success"
    elif plan_ok and deck_ok:
        final["status"] = "partial"
    else:
        final["status"] = "partial"
    final["summary"] = ("%d slides; plan_validate=%s deck=%s verify=%s render=%s"
                        % (len(plan.get("slides") or []), plan_ok, deck_ok,
                           verify_ok, render["status"]))
    final["uncertainty"] = (final.get("uncertainty") or []) + result["uncertainty"]
    final["limits"] = (final.get("limits") or []) + result["limits"]
    # Prefer the richer sources from make_result (plan.source_refs: paper+template);
    # fall back to the probe's paper-only list.
    final["sources"] = final.get("sources") or result["sources"]
    final["change_log"] = final.get("change_log") or [{
        "step": "harbor_run", "action": "validate+plan+build+verify+render",
        "reason": "end-to-end paper-to-PPT pipeline"}]
    if not plan_ok:
        final["limits"].append("validate_plan: %s" % (err or out).strip()[:200])

    common.save_json(os.path.join(output_dir, "result.json"), final)
    return final


def main(argv):
    if len(argv) < 4:
        print("usage: harbor_run.py <case.json> <work_dir> <output_dir>")
        return 2
    try:
        res = run(argv[1], argv[2], argv[3])
    except Exception:
        traceback.print_exc()
        return 1
    print(json.dumps({k: res.get(k) for k in ("case_id", "status", "summary")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
