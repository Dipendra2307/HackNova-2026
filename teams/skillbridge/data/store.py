"""In-memory state & synthetic dataset loader for SkillBridge."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, List

from engine.extractor import build_employee_profile

TEAM_DIR = Path(__file__).resolve().parent.parent
REPO_SAMPLE_DIR = TEAM_DIR.parent.parent / "sample-data" / "human-capital-exchange"
LOCAL_DATA_DIR = TEAM_DIR / "data"


def _resolve_sample_file(filename: str) -> Path:
    repo_file = REPO_SAMPLE_DIR / filename
    if repo_file.exists():
        return repo_file
    return LOCAL_DATA_DIR / filename


def _build_additional_nimbus_employees() -> List[Dict[str, Any]]:
    """Generate 52 additional synthetic employees to simulate a 60-person Nimbus Retail org."""
    templates = [
        ("Store Associate", "Operations", "Bhopal", 2, 35, ["Inventory management", "Customer support"], ["Assisted festive stock counts and POS billing reconciliation."], []),
        ("Junior Accountant", "Finance", "Bhopal", 2, 45, ["Excel", "Budgeting"], ["Maintained daily store reconciliation sheets in Excel."], []),
        ("QA Analyst", "Engineering", "Indore", 3, 40, ["SQL", "Testing"], ["Wrote SQL data validation checks for nightly warehouse loads."], []),
        ("Support Specialist", "Support", "Jabalpur", 2, 55, ["Zendesk", "Communication"], ["Created user research interview summaries from 80 customer calls."], []),
        ("Operations Coordinator", "Operations", "Indore", 4, 25, ["Vendor negotiation", "Excel"], ["Coordinated supplier replenishment schedules across 6 stores."], []),
        ("Growth Associate", "Marketing", "Bhopal", 1, 50, ["Copywriting", "Google Analytics"], ["Ran A/B tests on festive push notifications and tracked funnel metrics."], []),
        ("Software Engineer", "Engineering", "Indore", 3, 15, ["Java", "PostgreSQL"], ["Maintained Spring Boot microservices and SQL schema migrations."], []),
        ("UI Designer", "Engineering", "Bhopal", 2, 30, ["Figma"], ["Created Figma component kits for internal store tablets."], ["Google UX Design Certificate"]),
        ("Business Analyst", "Analytics", "Indore", 3, 20, ["Power BI", "Excel"], ["Built regional sales dashboards in Power BI with SQL queries."], []),
        ("People Ops Coordinator", "HR", "Bhopal", 2, 60, ["Onboarding", "Communication"], ["Coordinated cross-functional training sprints in Jira."], []),
    ]
    cities = ["Bhopal", "Indore", "Jabalpur", "Gwalior"]
    extra: List[Dict[str, Any]] = []
    for idx in range(9, 61):
        tpl = templates[(idx - 9) % len(templates)]
        extra.append(
            {
                "id": f"e{idx:03d}",
                "name": f"Nimbus Member {idx}",
                "title": tpl[0],
                "department": tpl[1],
                "location": cities[idx % len(cities)],
                "years_at_company": tpl[3],
                "availability_percent": tpl[4] if idx % 4 != 0 else 0,
                "self_reported_skills": list(tpl[5]),
                "project_history": list(tpl[6]),
                "certifications": list(tpl[7]),
            }
        )
    return extra


class SkillBridgeStore:
    """Holds live employees, projects, dataset mode, and manager approval decisions."""

    def __init__(self) -> None:
        self.dataset_mode = "official_8"
        self.raw_employees: List[Dict[str, Any]] = []
        self.projects: List[Dict[str, Any]] = []
        self.approved_assignments: List[Dict[str, Any]] = []
        self.reset(mode="official_8")

    def reset(self, mode: str = "official_8") -> None:
        self.dataset_mode = mode
        emp_path = _resolve_sample_file("employees.json")
        proj_path = _resolve_sample_file("projects.json")
        base_employees = json.loads(emp_path.read_text(encoding="utf-8"))
        self.projects = json.loads(proj_path.read_text(encoding="utf-8"))
        if mode == "nimbus_60":
            self.raw_employees = copy.deepcopy(base_employees) + _build_additional_nimbus_employees()
        else:
            self.raw_employees = copy.deepcopy(base_employees)
        self.approved_assignments = []

    def get_profiles(self) -> List[Dict[str, Any]]:
        return [build_employee_profile(e) for e in self.raw_employees]

    def add_employee(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        next_num = len(self.raw_employees) + 1
        new_emp = {
            "id": payload.get("id") or f"e{next_num:03d}",
            "name": payload.get("name", f"Employee {next_num}"),
            "title": payload.get("title", "Specialist"),
            "department": payload.get("department", "General"),
            "location": payload.get("location", "Bhopal"),
            "years_at_company": int(payload.get("years_at_company", 2)),
            "availability_percent": int(payload.get("availability_percent", 50)),
            "self_reported_skills": payload.get("self_reported_skills", []),
            "project_history": payload.get("project_history", []),
            "certifications": payload.get("certifications", []),
        }
        self.raw_employees.append(new_emp)
        return build_employee_profile(new_emp)

    def apply_employee_correction(
        self, emp_id: str, action: str, skill: str, note: str = ""
    ) -> Dict[str, Any] | None:
        for emp in self.raw_employees:
            if emp["id"] == emp_id:
                corrections = emp.setdefault("employee_corrections", [])
                corrections.append(
                    {
                        "action": action,
                        "skill": skill,
                        "note": note or f"Employee {action}ed '{skill}' via self-service portal",
                    }
                )
                return build_employee_profile(emp)
        return None

    def decide_assignment(
        self,
        project_id: str,
        project_name: str,
        role: str,
        employee_id: str,
        allocation_percent: int,
        decision: str,
    ) -> Dict[str, Any]:
        emp = next((e for e in self.raw_employees if e["id"] == employee_id), None)
        if not emp:
            raise ValueError(f"Employee {employee_id} not found")

        if decision == "approved":
            already = any(
                a["project_id"] == project_id
                and a["role"] == role
                and a["employee_id"] == employee_id
                and a["decision"] == "approved"
                for a in self.approved_assignments
            )
            if not already:
                emp["availability_percent"] = max(
                    0, int(emp["availability_percent"]) - int(allocation_percent)
                )

        record = {
            "project_id": project_id,
            "project_name": project_name,
            "role": role,
            "employee_id": employee_id,
            "employee_name": emp["name"],
            "allocation_percent": allocation_percent,
            "decision": decision,
        }
        self.approved_assignments.append(record)
        return {
            "assignment": record,
            "updated_profile": build_employee_profile(emp),
        }
