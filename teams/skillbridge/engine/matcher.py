"""Role matching, adjacent-skill scoring, team builder, and Train/Move/Hire recommendations."""

from __future__ import annotations

from typing import Any, Dict, List, Set

from .taxonomy import ADJACENT_SKILLS, LEARNING_PATHS, normalize_skill

LEVEL_RANK = {"beginner": 1, "intermediate": 2, "advanced": 3}

# Realistic mid-market India hiring benchmarks (transparently labelled as estimates)
EXTERNAL_HIRE_COST_INR = 180_000
EXTERNAL_HIRE_DAYS = 45
TRAIN_COST_INR = 12_000


def _score_candidate_for_role(
    profile: Dict[str, Any],
    role: Dict[str, Any],
    remaining_availability: int,
) -> Dict[str, Any]:
    """Evaluate one employee profile for a specific project role."""
    req_skills = [normalize_skill(s) for s in role.get("skills", [])]
    req_level = LEVEL_RANK.get(role.get("level", "intermediate"), 2)
    req_alloc = int(role.get("allocation_percent", 40))

    emp_skill_map = {s["skill"]: s for s in profile.get("skills", [])}

    direct_matches: List[Dict[str, Any]] = []
    adjacent_matches: List[Dict[str, Any]] = []
    missing_skills: List[str] = []
    reasons: List[str] = []
    hidden_matched_skills: List[str] = []

    skill_points = 0.0
    max_points = max(1, len(req_skills))

    for req_s in req_skills:
        if req_s in emp_skill_map:
            emp_s = emp_skill_map[req_s]
            emp_lvl = LEVEL_RANK.get(emp_s["proficiency"], 2)
            level_factor = 1.0 if emp_lvl >= req_level else 0.8
            ev_factor = emp_s["confidence"]
            pts = min(1.0, 0.55 + 0.45 * ev_factor) * level_factor
            skill_points += pts

            top_ev = emp_s["evidence"][0] if emp_s["evidence"] else {}
            direct_matches.append(
                {
                    "skill": req_s,
                    "proficiency": emp_s["proficiency"],
                    "confidence": emp_s["confidence"],
                    "is_hidden_talent": emp_s["is_hidden_talent"],
                    "top_evidence": top_ev,
                }
            )
            if emp_s["is_hidden_talent"]:
                hidden_matched_skills.append(req_s)
                reasons.append(
                    f"Hidden talent for {req_s}: not in job title '{profile['title']}', "
                    f"evidenced by {top_ev.get('source_type', 'record')}: \"{top_ev.get('quote', '')}\""
                )
            else:
                reasons.append(
                    f"Verified {req_s} ({emp_s['proficiency']}) via {top_ev.get('source_type', 'record')}: "
                    f"\"{top_ev.get('quote', '')}\""
                )
        else:
            # Look for adjacent transferable skills
            best_adj = None
            for emp_skill_name, emp_s in emp_skill_map.items():
                for adj_target, weight, days, adj_reason in ADJACENT_SKILLS.get(
                    emp_skill_name, []
                ):
                    if adj_target == req_s:
                        cand = {
                            "target_skill": req_s,
                            "from_skill": emp_skill_name,
                            "transfer_weight": weight,
                            "upskill_days": days,
                            "reason": adj_reason,
                        }
                        if not best_adj or cand["transfer_weight"] > best_adj["transfer_weight"]:
                            best_adj = cand
            if best_adj:
                skill_points += best_adj["transfer_weight"] * 0.75
                adjacent_matches.append(best_adj)
                reasons.append(
                    f"Adjacent fit for {req_s} via {best_adj['from_skill']} "
                    f"(~{best_adj['upskill_days']}d upskill): {best_adj['reason']}"
                )
            else:
                missing_skills.append(req_s)

    skill_fit_pct = round((skill_points / max_points) * 100)

    # Availability evaluation
    if remaining_availability == 0:
        avail_status = "unavailable"
        avail_factor = 0.25
        reasons.append(
            f"Blocked on availability: 0% free (needs {req_alloc}%). Cannot be staffed without freeing current work."
        )
    elif remaining_availability >= req_alloc:
        avail_status = "available"
        avail_factor = 1.0
        reasons.append(
            f"Availability fits: {remaining_availability}% free vs {req_alloc}% required."
        )
    else:
        avail_status = "partial"
        avail_factor = 0.65
        reasons.append(
            f"Partial availability: {remaining_availability}% free vs {req_alloc}% required "
            f"(short by {req_alloc - remaining_availability}%)."
        )

    # Final composite match score (0-100): heavily penalizes 0% availability while keeping skill fit visible
    overall_score = round(skill_fit_pct * (0.35 + 0.65 * avail_factor))

    # Determine learning path for any missing or adjacent skills
    gap_skills = [a["target_skill"] for a in adjacent_matches] + missing_skills
    learning_plan = [
        {
            "skill": gs,
            "plan": LEARNING_PATHS.get(
                gs, f"Targeted 5-day internal mentorship & sandbox project on {gs}."
            ),
            "estimated_days": next(
                (a["upskill_days"] for a in adjacent_matches if a["target_skill"] == gs),
                7,
            ),
        }
        for gs in gap_skills
    ]

    return {
        "employee_id": profile["id"],
        "name": profile["name"],
        "title": profile["title"],
        "department": profile["department"],
        "location": profile["location"],
        "availability_percent": remaining_availability,
        "required_allocation_percent": req_alloc,
        "availability_status": avail_status,
        "skill_fit_percent": skill_fit_pct,
        "overall_score": overall_score,
        "is_hidden_talent_match": len(hidden_matched_skills) > 0,
        "hidden_matched_skills": hidden_matched_skills,
        "direct_matches": direct_matches,
        "adjacent_matches": adjacent_matches,
        "missing_skills": missing_skills,
        "learning_plan": learning_plan,
        "reasons": reasons,
        "approval_status": "suggested",
    }


def _recommend_action_for_role(
    candidates: List[Dict[str, Any]],
    req_alloc: int,
) -> Dict[str, Any]:
    """Recommend Move / Train + Move / Reallocate / Hire for a role."""
    viable_now = [
        c
        for c in candidates
        if c["availability_status"] == "available" and c["skill_fit_percent"] >= 50
    ]
    if viable_now:
        top = viable_now[0]
        if not top["missing_skills"] and not top["adjacent_matches"] and top["skill_fit_percent"] >= 75:
            return {
                "action": "Move",
                "badge": "ready",
                "selected_employee_id": top["employee_id"],
                "selected_employee_name": top["name"],
                "estimated_days_to_ready": 2,
                "estimated_cost_inr": 0,
                "summary": (
                    f"Move {top['name']} ({top['title']}) internally. Meets all core skills "
                    f"with {top['availability_percent']}% availability."
                ),
            }
        upskill_days = sum(lp["estimated_days"] for lp in top["learning_plan"]) or 5
        return {
            "action": "Train + Move",
            "badge": "train",
            "selected_employee_id": top["employee_id"],
            "selected_employee_name": top["name"],
            "estimated_days_to_ready": upskill_days,
            "estimated_cost_inr": TRAIN_COST_INR,
            "summary": (
                f"Train & Move {top['name']} ({top['title']}): {top['skill_fit_percent']}% skill fit, "
                f"{top['availability_percent']}% free. Close remaining gap in ~{upskill_days} days."
            ),
        }

    partial_strong = [
        c
        for c in candidates
        if c["availability_status"] == "partial" and c["skill_fit_percent"] >= 70
    ]
    if partial_strong:
        top = partial_strong[0]
        deficit = req_alloc - top["availability_percent"]
        return {
            "action": "Reallocate or Hire",
            "badge": "reallocate",
            "selected_employee_id": top["employee_id"],
            "selected_employee_name": top["name"],
            "estimated_days_to_ready": 7,
            "estimated_cost_inr": 0,
            "summary": (
                f"{top['name']} ({top['title']}) has {top['skill_fit_percent']}% skill fit "
                f"but only {top['availability_percent']}% free (needs {req_alloc}%). "
                f"Free {deficit}% of their current workload or bring in an external contractor."
            ),
        }

    return {
        "action": "Hire",
        "badge": "hire",
        "selected_employee_id": None,
        "selected_employee_name": None,
        "estimated_days_to_ready": EXTERNAL_HIRE_DAYS,
        "estimated_cost_inr": EXTERNAL_HIRE_COST_INR,
        "summary": (
            f"No available internal candidate meets >=50% skill threshold at {req_alloc}% allocation. "
            f"Recommend external hire/contractor (~{EXTERNAL_HIRE_DAYS} days, ~INR {EXTERNAL_HIRE_COST_INR:,})."
        ),
    }


def match_project(
    project: Dict[str, Any],
    profiles: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Match all roles in a project with team-level availability tracking."""
    remaining_avail: Dict[str, int] = {
        p["id"]: int(p.get("availability_percent", 0)) for p in profiles
    }
    role_results: List[Dict[str, Any]] = []
    assigned_employees: Set[str] = set()

    filled_internally = 0
    reallocate_count = 0
    external_hire_count = 0
    hidden_talent_discoveries = 0
    estimated_internal_cost = 0

    for role in project.get("roles", []):
        req_alloc = int(role.get("allocation_percent", 40))
        scored = [
            _score_candidate_for_role(p, role, remaining_avail[p["id"]])
            for p in profiles
        ]
        # Rank primarily by overall_score, then direct matches, then availability
        scored.sort(
            key=lambda c: (
                c["overall_score"],
                len(c["direct_matches"]),
                c["availability_percent"],
            ),
            reverse=True,
        )

        decision = _recommend_action_for_role(scored, req_alloc)
        sel_id = decision["selected_employee_id"]

        if decision["action"] in ("Move", "Train + Move") and sel_id:
            filled_internally += 1
            remaining_avail[sel_id] = max(0, remaining_avail[sel_id] - req_alloc)
            assigned_employees.add(sel_id)
            estimated_internal_cost += decision["estimated_cost_inr"]
            top_cand = next(c for c in scored if c["employee_id"] == sel_id)
            if top_cand["is_hidden_talent_match"]:
                hidden_talent_discoveries += 1
        elif decision["action"] == "Reallocate or Hire":
            reallocate_count += 1
            estimated_internal_cost += EXTERNAL_HIRE_COST_INR
        else:
            external_hire_count += 1
            estimated_internal_cost += EXTERNAL_HIRE_COST_INR

        role_results.append(
            {
                "role": role["role"],
                "required_skills": [normalize_skill(s) for s in role.get("skills", [])],
                "level": role.get("level", "intermediate"),
                "allocation_percent": req_alloc,
                "recommendation": decision,
                "candidates": scored[:5],
                "all_candidates_count": len(scored),
            }
        )

    total_roles = len(role_results)
    baseline_external_cost = total_roles * EXTERNAL_HIRE_COST_INR
    estimated_savings = max(0, baseline_external_cost - estimated_internal_cost)

    return {
        "project": {
            "id": project.get("id", "custom"),
            "name": project.get("name", "Custom Project"),
            "company": project.get("company", "Nimbus Retail"),
            "description": project.get("description", ""),
            "duration_weeks": project.get("duration_weeks", 12),
        },
        "summary": {
            "total_roles": total_roles,
            "filled_internally": filled_internally,
            "reallocation_candidates": reallocate_count,
            "external_hires_needed": external_hire_count,
            "internal_fill_rate_percent": round((filled_internally / max(1, total_roles)) * 100),
            "hidden_talent_discoveries": hidden_talent_discoveries,
            "estimated_cost_savings_inr": estimated_savings,
            "assumptions_note": (
                f"Estimated savings compare Move/Train against baseline external hire cost "
                f"(INR {EXTERNAL_HIRE_COST_INR:,}/role, {EXTERNAL_HIRE_DAYS} days lead time)."
            ),
            "human_approval_required": True,
        },
        "roles": role_results,
    }


def compute_org_skill_gaps(
    profiles: List[Dict[str, Any]],
    projects: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute organization-wide skill supply vs planned project demand."""
    demand: Dict[str, Dict[str, Any]] = {}
    for proj in projects:
        for role in proj.get("roles", []):
            alloc = int(role.get("allocation_percent", 40))
            for raw_s in role.get("skills", []):
                s = normalize_skill(raw_s)
                entry = demand.setdefault(
                    s, {"skill": s, "roles_needing": 0, "total_alloc_needed": 0, "projects": []}
                )
                entry["roles_needing"] += 1
                entry["total_alloc_needed"] += alloc
                if proj["name"] not in entry["projects"]:
                    entry["projects"].append(proj["name"])

    supply: Dict[str, Dict[str, Any]] = {}
    for p in profiles:
        avail = int(p.get("availability_percent", 0))
        for s_obj in p.get("skills", []):
            s = s_obj["skill"]
            entry = supply.setdefault(
                s,
                {
                    "people_total": 0,
                    "people_available": 0,
                    "available_capacity_pct": 0,
                    "hidden_talent_count": 0,
                    "holders": [],
                },
            )
            entry["people_total"] += 1
            if avail > 0:
                entry["people_available"] += 1
                entry["available_capacity_pct"] += avail
            if s_obj.get("is_hidden_talent"):
                entry["hidden_talent_count"] += 1
            entry["holders"].append(
                {
                    "id": p["id"],
                    "name": p["name"],
                    "title": p["title"],
                    "availability_percent": avail,
                    "proficiency": s_obj["proficiency"],
                    "is_hidden_talent": s_obj["is_hidden_talent"],
                }
            )

    gap_rows: List[Dict[str, Any]] = []
    for skill, d in demand.items():
        sup = supply.get(
            skill,
            {
                "people_total": 0,
                "people_available": 0,
                "available_capacity_pct": 0,
                "hidden_talent_count": 0,
                "holders": [],
            },
        )
        capacity_gap = max(0, d["total_alloc_needed"] - sup["available_capacity_pct"])
        if sup["people_available"] == 0:
            status = "Critical Gap (Train or Hire)"
        elif capacity_gap > 0:
            status = "Capacity Constrained (Reallocate / Train)"
        else:
            status = "Covered Internally"

        gap_rows.append(
            {
                "skill": skill,
                "roles_needing": d["roles_needing"],
                "demand_alloc_pct": d["total_alloc_needed"],
                "projects": d["projects"],
                "internal_people_total": sup["people_total"],
                "internal_people_available": sup["people_available"],
                "available_capacity_pct": sup["available_capacity_pct"],
                "capacity_gap_pct": capacity_gap,
                "hidden_talent_count": sup["hidden_talent_count"],
                "status": status,
                "holders": sup["holders"],
            }
        )

    gap_rows.sort(key=lambda r: (r["capacity_gap_pct"], r["roles_needing"]), reverse=True)
    return {
        "total_employees": len(profiles),
        "total_projects": len(projects),
        "skills_analyzed": len(gap_rows),
        "gaps": gap_rows,
    }
