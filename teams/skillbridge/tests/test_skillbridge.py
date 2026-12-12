"""Unit and integration tests for SkillBridge Human Capital Exchange."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

TEAM_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEAM_DIR))

from data.store import SkillBridgeStore, _resolve_sample_file  # noqa: E402
from engine.evaluator import run_benchmarks  # noqa: E402
from engine.extractor import build_employee_profile, parse_project_description  # noqa: E402
from engine.matcher import compute_org_skill_gaps, match_project  # noqa: E402
from engine.taxonomy import normalize_skill, strip_protected_attributes  # noqa: E402


class TestSkillBridge(unittest.TestCase):
    def test_skill_normalization(self) -> None:
        self.assertEqual(normalize_skill("ReactJS"), "React")
        self.assertEqual(normalize_skill("react.js"), "React")
        self.assertEqual(normalize_skill("PostgreSQL"), "SQL")
        self.assertEqual(normalize_skill("ARIMA"), "Time-series forecasting")

    def test_protected_attributes_stripped(self) -> None:
        sanitized, removed = strip_protected_attributes(
            {"id": "x1", "name": "Test", "gender": "F", "age": 30, "caste": "X"}
        )
        self.assertEqual(set(removed), {"gender", "age", "caste"})
        self.assertNotIn("gender", sanitized)
        self.assertNotIn("age", sanitized)

    def test_hidden_talent_and_evidence_weighting(self) -> None:
        emp_path = _resolve_sample_file("employees.json")
        employees = json.loads(emp_path.read_text(encoding="utf-8"))
        profiles = {e["id"]: build_employee_profile(e) for e in employees}

        # e001 Finance Analyst has hidden Time-series forecasting & Python
        e001 = profiles["e001"]
        self.assertIn("Time-series forecasting", e001["hidden_skills"])
        self.assertIn("Python", e001["hidden_skills"])

        # Project history weight (1.0) > self-reported only (0.55)
        e005 = profiles["e005"]
        ts_skill = next(s for s in e001["skills"] if s["skill"] == "Time-series forecasting")
        self_only_skill = next(s for s in e005["skills"] if s["skill"] == "TypeScript")
        self.assertGreater(ts_skill["confidence"], self_only_skill["confidence"])
        self.assertEqual(self_only_skill["proficiency"], "beginner")

        # e003 Customer Support Executive has hidden React & Figma
        e003 = profiles["e003"]
        self.assertIn("React", e003["hidden_skills"])
        self.assertIn("Figma", e003["hidden_skills"])

    def test_nimbus_retail_demo_scenario_p001(self) -> None:
        store = SkillBridgeStore()
        profiles = store.get_profiles()
        p001 = next(p for p in store.projects if p["id"] == "p001")
        result = match_project(p001, profiles)

        roles_by_name = {r["role"]: r for r in result["roles"]}

        # Forecasting specialist -> e001 (Finance Analyst, hidden talent!)
        forecast_rec = roles_by_name["Forecasting specialist"]["recommendation"]
        self.assertEqual(forecast_rec["selected_employee_id"], "e001")
        self.assertEqual(forecast_rec["action"], "Move")

        # Frontend developer -> e005 has 0% availability so blocked; e003 recommended via Train + Move
        fe_role = roles_by_name["Frontend developer"]
        e005_cand = next(c for c in fe_role["candidates"] if c["employee_id"] == "e005")
        self.assertEqual(e005_cand["availability_status"], "unavailable")
        self.assertEqual(fe_role["recommendation"]["selected_employee_id"], "e003")
        self.assertEqual(fe_role["recommendation"]["action"], "Train + Move")

        # Retail domain expert -> e004
        self.assertEqual(
            roles_by_name["Retail domain expert"]["recommendation"]["selected_employee_id"],
            "e004",
        )

        # Plain-language parser reproduces key roles from p001 description
        parsed = parse_project_description(p001["description"], p001["name"], p001["duration_weeks"])
        parsed_role_names = {r["role"] for r in parsed["roles"]}
        self.assertIn("Data engineer", parsed_role_names)
        self.assertIn("Forecasting specialist", parsed_role_names)
        self.assertIn("Frontend developer", parsed_role_names)
        self.assertIn("Retail domain expert", parsed_role_names)

    def test_employee_self_correction_and_manager_approval(self) -> None:
        store = SkillBridgeStore()
        updated = store.apply_employee_correction("e008", "add", "SQL", "Learned SQL last quarter")
        self.assertIsNotNone(updated)
        self.assertTrue(any(s["skill"] == "SQL" for s in updated["skills"]))

        res = store.decide_assignment("p001", "Demand forecasting dashboard", "Forecasting specialist", "e001", 40, "approved")
        self.assertEqual(res["updated_profile"]["availability_percent"], 0)

    def test_org_gaps_and_benchmarks(self) -> None:
        store = SkillBridgeStore()
        gaps = compute_org_skill_gaps(store.get_profiles(), store.projects)
        self.assertGreater(gaps["skills_analyzed"], 5)

        bench = run_benchmarks(TEAM_DIR / "data" / "benchmark.json", _resolve_sample_file("employees.json"))
        self.assertGreaterEqual(bench["extraction"]["precision_percent"], 85.0)
        self.assertGreaterEqual(bench["extraction"]["recall_percent"], 85.0)
        self.assertGreaterEqual(bench["matching"]["top3_hit_rate_percent"], 85.0)
        self.assertTrue(bench["ethics_audit"]["protected_attributes_blocked"])


if __name__ == "__main__":
    unittest.main()
