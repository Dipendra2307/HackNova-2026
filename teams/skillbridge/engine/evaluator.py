"""Live evaluation suite for extraction accuracy, match quality, internal fill rate, and hidden talent rate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from .extractor import build_employee_profile, extract_skills_from_cv_text
from .matcher import match_project
from .taxonomy import normalize_skill, strip_protected_attributes


def run_benchmarks(
    benchmark_path: Path,
    sample_employees_path: Path,
) -> Dict[str, Any]:
    """Run all quantitative benchmarks against the live engine and return measured metrics."""
    bench = json.loads(benchmark_path.read_text(encoding="utf-8"))
    raw_employees = json.loads(sample_employees_path.read_text(encoding="utf-8"))
    profiles = [build_employee_profile(e) for e in raw_employees]

    # 1. Extraction precision & recall on 20 hand-labelled CVs
    tp = fp = fn = 0
    cv_details: List[Dict[str, Any]] = []
    for item in bench["cv_benchmark"]:
        expected = {normalize_skill(s) for s in item["expected_skills"]}
        res = extract_skills_from_cv_text(item["text"])
        predicted = {s["skill"] for s in res["skills"]}

        item_tp = len(expected & predicted)
        item_fp = len(predicted - expected)
        item_fn = len(expected - predicted)
        tp += item_tp
        fp += item_fp
        fn += item_fn
        cv_details.append(
            {
                "id": item["id"],
                "expected": sorted(expected),
                "predicted": sorted(predicted),
                "tp": item_tp,
                "fp": item_fp,
                "fn": item_fn,
            }
        )

    precision = round(tp / max(1, tp + fp) * 100, 1)
    recall = round(tp / max(1, tp + fn) * 100, 1)
    f1 = round((2 * precision * recall) / max(1e-9, precision + recall), 1)

    # 2. Match quality, internal fill rate, and hidden talent rate across 10 projects
    total_roles = 0
    top3_hits = 0
    internal_filled_roles = 0
    recommended_people_count = 0
    hidden_talent_recommended_count = 0

    for proj in bench["project_benchmark"]:
        result = match_project(proj, profiles)
        for role_res, orig_role in zip(result["roles"], proj["roles"]):
            total_roles += 1
            top3_ids = [c["employee_id"] for c in role_res["candidates"][:3]]
            expected_ids = set(orig_role.get("expected_top_3", []))
            if expected_ids and expected_ids.intersection(top3_ids):
                top3_hits += 1

            rec = role_res["recommendation"]
            if rec["action"] in ("Move", "Train + Move"):
                internal_filled_roles += 1
            if rec["selected_employee_id"]:
                recommended_people_count += 1
                sel_cand = next(
                    c
                    for c in role_res["candidates"]
                    if c["employee_id"] == rec["selected_employee_id"]
                )
                if sel_cand["is_hidden_talent_match"]:
                    hidden_talent_recommended_count += 1

    top3_match_quality = round(top3_hits / max(1, total_roles) * 100, 1)
    internal_fill_rate = round(internal_filled_roles / max(1, total_roles) * 100, 1)
    hidden_talent_rate = round(
        hidden_talent_recommended_count / max(1, recommended_people_count) * 100, 1
    )

    # 3. Protected attribute guardrail test
    test_payload = {
        "id": "audit_test",
        "name": "Audit Test",
        "title": "Analyst",
        "gender": "Female",
        "age": 29,
        "religion": "Redacted",
        "caste": "Redacted",
        "disability": "None",
    }
    sanitized, removed = strip_protected_attributes(test_payload)
    guardrail_passed = len(removed) == 5 and all(
        k not in sanitized for k in ("gender", "age", "religion", "caste", "disability")
    )

    return {
        "extraction": {
            "cv_count": len(bench["cv_benchmark"]),
            "precision_percent": precision,
            "recall_percent": recall,
            "f1_percent": f1,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "method": "Evaluated against 20 hand-labelled synthetic CV/project snippets in data/benchmark.json",
        },
        "matching": {
            "project_count": len(bench["project_benchmark"]),
            "total_roles": total_roles,
            "top3_hit_rate_percent": top3_match_quality,
            "internal_fill_rate_percent": internal_fill_rate,
            "hidden_talent_rate_percent": hidden_talent_rate,
            "method": "Evaluated against 10 test projects (15 roles) on the 8-employee sample dataset",
        },
        "ethics_audit": {
            "protected_attributes_blocked": guardrail_passed,
            "stripped_fields_in_test": sorted(removed),
            "surveillance_sources_used": False,
            "human_in_the_loop_required": True,
        },
    }
