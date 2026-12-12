"""Evidence-weighted skill extractor and plain-language project requirement intake."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .taxonomy import (
    SKILL_ALIASES,
    check_title_mentions_skill,
    normalize_skill,
    strip_protected_attributes,
)

SOURCE_WEIGHTS: Dict[str, float] = {
    "project_history": 1.0,
    "certification": 0.85,
    "manager_review": 0.9,
    "employee_verified": 0.8,
    "self_reported": 0.55,
}


def _find_skills_in_text(text: str) -> List[str]:
    """Extract canonical skills mentioned or evidenced in free text."""
    low = text.lower()
    found: List[str] = []
    seen = set()
    for canon, aliases in SKILL_ALIASES.items():
        matched = False
        # Check canonical name directly
        canon_pat = r"(?<![a-z0-9])" + re.escape(canon.lower()) + r"(?![a-z0-9])"
        if re.search(canon_pat, low):
            matched = True
        else:
            for alias in aliases:
                pat = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
                if re.search(pat, low):
                    matched = True
                    break
        if matched and canon not in seen:
            seen.add(canon)
            found.append(canon)
    return found


def _infer_proficiency(
    evidence_items: List[Dict[str, Any]],
    years_at_company: int = 1,
) -> Tuple[str, float]:
    """Derive proficiency label and numeric strength (0-1) from weighted evidence."""
    best_weight = 0.0
    total_bonus = 0.0
    has_advanced_cue = False

    advanced_cues = (
        "five years",
        "5 years",
        "2 million",
        "led ",
        "owns ",
        "built ",
        "designed",
        "redesigned",
        "replaced a manual",
        "certified",
    )

    for ev in evidence_items:
        w = SOURCE_WEIGHTS.get(ev["source_type"], 0.5)
        if w > best_weight:
            best_weight = w
        total_bonus += 0.08
        quote_low = ev.get("quote", "").lower()
        if any(cue in quote_low for cue in advanced_cues):
            has_advanced_cue = True

    score = min(1.0, best_weight + min(0.2, total_bonus - 0.08))
    if any(ev["source_type"] == "project_history" for ev in evidence_items):
        if has_advanced_cue and years_at_company >= 4:
            return "advanced", round(max(score, 0.9), 2)
        if has_advanced_cue or len(evidence_items) >= 2:
            return "intermediate", round(max(score, 0.8), 2)
        return "intermediate", round(max(score, 0.72), 2)
    if any(ev["source_type"] == "certification" for ev in evidence_items):
        return "intermediate", round(score, 2)
    return "beginner", round(min(score, 0.6), 2)


def build_employee_profile(raw_employee: Dict[str, Any]) -> Dict[str, Any]:
    """Build an evidence-backed, normalized skill profile for one employee."""
    emp, removed_attrs = strip_protected_attributes(raw_employee)
    skill_map: Dict[str, Dict[str, Any]] = {}

    def add_evidence(raw_skill: str, source_type: str, quote: str) -> None:
        canon = normalize_skill(raw_skill)
        if not canon:
            return
        entry = skill_map.setdefault(
            canon,
            {
                "skill": canon,
                "evidence": [],
                "in_self_report": False,
                "in_project_or_cert": False,
            },
        )
        # Avoid duplicate identical quotes
        if not any(
            e["source_type"] == source_type and e["quote"] == quote
            for e in entry["evidence"]
        ):
            entry["evidence"].append(
                {
                    "source_type": source_type,
                    "weight": SOURCE_WEIGHTS.get(source_type, 0.5),
                    "quote": quote,
                }
            )
        if source_type == "self_reported":
            entry["in_self_report"] = True
        if source_type in ("project_history", "certification", "manager_review"):
            entry["in_project_or_cert"] = True

    for s in emp.get("self_reported_skills", []):
        add_evidence(s, "self_reported", f"Self-reported as '{s}'")

    for proj_line in emp.get("project_history", []):
        for canon in _find_skills_in_text(proj_line):
            add_evidence(canon, "project_history", proj_line)

    for cert in emp.get("certifications", []):
        matched_skills = _find_skills_in_text(cert)
        if matched_skills:
            for canon in matched_skills:
                add_evidence(canon, "certification", f"Certification: {cert}")
        else:
            add_evidence(cert, "certification", f"Certification: {cert}")

    # Apply any employee self-service corrections if present
    for corr in emp.get("employee_corrections", []):
        action = corr.get("action")
        skill_name = normalize_skill(corr.get("skill", ""))
        if not skill_name:
            continue
        if action == "remove" and skill_name in skill_map:
            del skill_map[skill_name]
        elif action == "add":
            add_evidence(
                skill_name,
                "employee_verified",
                corr.get("note", f"Added & verified by employee"),
            )

    years = int(emp.get("years_at_company", 1) or 1)
    title = emp.get("title", "")
    skills_list: List[Dict[str, Any]] = []
    hidden_skills: List[str] = []

    for canon, info in skill_map.items():
        proficiency, confidence = _infer_proficiency(info["evidence"], years)
        is_hidden = (
            info["in_project_or_cert"]
            and not info["in_self_report"]
            and not check_title_mentions_skill(title, canon)
        )
        if is_hidden:
            hidden_skills.append(canon)
        skills_list.append(
            {
                "skill": canon,
                "proficiency": proficiency,
                "confidence": confidence,
                "is_hidden_talent": is_hidden,
                "evidence": sorted(
                    info["evidence"], key=lambda x: x["weight"], reverse=True
                ),
            }
        )

    skills_list.sort(key=lambda s: (s["confidence"], s["is_hidden_talent"]), reverse=True)

    return {
        "id": emp.get("id"),
        "name": emp.get("name"),
        "title": title,
        "department": emp.get("department", ""),
        "location": emp.get("location", ""),
        "years_at_company": years,
        "availability_percent": int(emp.get("availability_percent", 0)),
        "self_reported_skills": emp.get("self_reported_skills", []),
        "project_history": emp.get("project_history", []),
        "certifications": emp.get("certifications", []),
        "skills": skills_list,
        "hidden_skills": hidden_skills,
        "removed_protected_attributes": removed_attrs,
    }


def extract_skills_from_cv_text(cv_text: str) -> Dict[str, Any]:
    """Extract normalized, evidence-backed skills from raw CV / work summary text."""
    lines = [ln.strip("•-* \t") for ln in re.split(r"[\n.;]+", cv_text) if ln.strip()]
    evidence_by_skill: Dict[str, List[Dict[str, Any]]] = {}

    for line in lines:
        low = line.lower()
        source_type = "project_history"
        if any(k in low for k in ("certified", "certificate", "certification", "diploma")):
            source_type = "certification"
        elif any(k in low for k in ("skills:", "proficient in", "familiar with")):
            source_type = "self_reported"

        for canon in _find_skills_in_text(line):
            evidence_by_skill.setdefault(canon, []).append(
                {
                    "source_type": source_type,
                    "weight": SOURCE_WEIGHTS[source_type],
                    "quote": line,
                }
            )

    extracted = []
    for canon, evs in evidence_by_skill.items():
        prof, conf = _infer_proficiency(evs, years_at_company=3)
        extracted.append(
            {
                "skill": canon,
                "proficiency": prof,
                "confidence": conf,
                "evidence": evs,
            }
        )
    extracted.sort(key=lambda x: x["confidence"], reverse=True)
    return {"skills": extracted, "raw_segments": len(lines)}


def _try_gemini_project_parse(description: str) -> Optional[Dict[str, Any]]:
    """Optionally call Gemini API if GEMINI_API_KEY is configured."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    prompt = (
        "Extract project roles from this project description as strict JSON with keys "
        "'name' (string), 'duration_weeks' (int), and 'roles' (list of objects with "
        "'role' string, 'skills' list of strings, 'level' in ['beginner','intermediate','advanced'], "
        "'allocation_percent' int 10-100). Return JSON only.\n\nDescription:\n" + description
    )
    payload = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        text = re.sub(r"^```json\s*|\s*```$", "", text.strip())
        parsed = json.loads(text)
        if isinstance(parsed, dict) and isinstance(parsed.get("roles"), list):
            for r in parsed["roles"]:
                r["skills"] = [normalize_skill(s) for s in r.get("skills", [])]
            parsed["extraction_mode"] = "gemini_llm"
            return parsed
    except (urllib.error.URLError, KeyError, ValueError, TimeoutError):
        return None
    return None


def parse_project_description(
    description: str,
    name: str = "Custom Project",
    duration_weeks: int = 12,
) -> Dict[str, Any]:
    """Parse plain-language project description into structured roles & normalized skills."""
    llm_res = _try_gemini_project_parse(description)
    if llm_res:
        llm_res.setdefault("name", name)
        llm_res.setdefault("duration_weeks", duration_weeks)
        return llm_res

    low = description.lower()
    roles: List[Dict[str, Any]] = []

    # Role blueprints triggered by domain cues in plain-language descriptions
    blueprints = [
        {
            "role": "Data engineer",
            "triggers": ["data pipeline", "etl", "pos system", "warehouse", "airflow", "ingestion"],
            "skills": ["ETL", "SQL", "Airflow"],
            "level": "intermediate",
            "allocation_percent": 50,
        },
        {
            "role": "Forecasting specialist",
            "triggers": ["forecast", "forecasting", "time-series", "time series", "demand model", "arima", "prophet"],
            "skills": ["Time-series forecasting", "Python"],
            "level": "intermediate",
            "allocation_percent": 40,
        },
        {
            "role": "Frontend developer",
            "triggers": ["frontend", "web app", "dashboard", "react", "ui", "portal"],
            "skills": ["React", "Data visualisation"],
            "level": "intermediate",
            "allocation_percent": 50,
        },
        {
            "role": "Retail domain expert",
            "triggers": ["retail", "stock planning", "inventory", "store", "merchandising", "replenishment"],
            "skills": ["Inventory planning", "Retail operations"],
            "level": "advanced",
            "allocation_percent": 20,
        },
        {
            "role": "UX designer",
            "triggers": ["ux", "figma", "design", "wireframe", "user research", "tier structure"],
            "skills": ["Figma", "User research"],
            "level": "intermediate",
            "allocation_percent": 40,
        },
        {
            "role": "Campaign analyst",
            "triggers": ["campaign", "a/b", "measurement", "email", "analytics", "sql"],
            "skills": ["A/B testing", "SQL"],
            "level": "intermediate",
            "allocation_percent": 40,
        },
        {
            "role": "Project coordinator",
            "triggers": ["coordinator", "agile", "scrum", "launch", "relaunch", "stakeholder"],
            "skills": ["Agile delivery", "Stakeholder management"],
            "level": "intermediate",
            "allocation_percent": 30,
        },
        {
            "role": "Machine learning engineer",
            "triggers": ["machine learning", "clustering", "ml model", "recommendation"],
            "skills": ["Machine learning", "Python"],
            "level": "intermediate",
            "allocation_percent": 50,
        },
    ]

    extracted_skills = set(_find_skills_in_text(description))
    for bp in blueprints:
        if any(t in low for t in bp["triggers"]):
            role_skills = list(bp["skills"])
            # Enrich with explicitly mentioned complementary skills if relevant
            roles.append(
                {
                    "role": bp["role"],
                    "skills": [normalize_skill(s) for s in role_skills],
                    "level": bp["level"],
                    "allocation_percent": bp["allocation_percent"],
                }
            )

    # Fallback if description mentions skills outside known role blueprints
    if not roles:
        fallback_skills = list(extracted_skills) or ["Python", "SQL"]
        roles.append(
            {
                "role": "Project Specialist",
                "skills": fallback_skills,
                "level": "intermediate",
                "allocation_percent": 40,
            }
        )

    # Extract duration if mentioned like "8 weeks" or "12-week"
    dur_match = re.search(r"(\d+)\s*[- ]?weeks?", low)
    if dur_match:
        duration_weeks = int(dur_match.group(1))

    return {
        "name": name,
        "description": description,
        "duration_weeks": duration_weeks,
        "roles": roles,
        "extraction_mode": "deterministic_nlp",
    }
