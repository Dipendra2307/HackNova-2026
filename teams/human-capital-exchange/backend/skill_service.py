"""
Skill Extraction, Normalization, and Matching Service
Core intelligence layer for the Human Capital Exchange platform.
"""

import re
import json
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass
from rapidfuzz import fuzz, process
import spacy
from collections import defaultdict

# Load spaCy model (will use en_core_web_sm if available, otherwise blank)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    nlp = spacy.blank("en")


@dataclass
class ExtractedSkill:
    name: str
    confidence: float
    evidence: str
    context: str


@dataclass
class NormalizedSkill:
    canonical_name: str
    category: str
    aliases: List[str]
    related_skills: List[str]


# Built-in skills taxonomy - can be extended with public taxonomies like ESCO, O*NET
SKILLS_TAXONOMY: Dict[str, NormalizedSkill] = {
    "python": NormalizedSkill(
        canonical_name="Python",
        category="Programming",
        aliases=["python", "python3", "py"],
        related_skills=["django", "flask", "fastapi", "pandas", "numpy", "machine learning"]
    ),
    "javascript": NormalizedSkill(
        canonical_name="JavaScript",
        category="Programming",
        aliases=["javascript", "js", "ecmascript", "es6", "es2015"],
        related_skills=["typescript", "react", "vue", "node.js", "nodejs", "express"]
    ),
    "typescript": NormalizedSkill(
        canonical_name="TypeScript",
        category="Programming",
        aliases=["typescript", "ts"],
        related_skills=["javascript", "react", "angular", "node.js"]
    ),
    "react": NormalizedSkill(
        canonical_name="React",
        category="Frontend",
        aliases=["react", "reactjs", "react.js", "react js"],
        related_skills=["javascript", "typescript", "redux", "next.js", "jsx"]
    ),
    "vue": NormalizedSkill(
        canonical_name="Vue.js",
        category="Frontend",
        aliases=["vue", "vuejs", "vue.js", "vue js"],
        related_skills=["javascript", "typescript", "nuxt", "vuex"]
    ),
    "node.js": NormalizedSkill(
        canonical_name="Node.js",
        category="Backend",
        aliases=["node", "nodejs", "node.js", "node js"],
        related_skills=["javascript", "typescript", "express", "nestjs", "npm"]
    ),
    "sql": NormalizedSkill(
        canonical_name="SQL",
        category="Data",
        aliases=["sql", "structured query language", "postgresql", "postgres", "mysql", "sqlite", "tsql"],
        related_skills=["database design", "data modeling", "etl", "data warehousing"]
    ),
    "python pandas": NormalizedSkill(
        canonical_name="Pandas",
        category="Data Science",
        aliases=["pandas", "python pandas", "pd"],
        related_skills=["numpy", "python", "data analysis", "data cleaning", "jupyter"]
    ),
    "machine learning": NormalizedSkill(
        canonical_name="Machine Learning",
        category="Data Science",
        aliases=["machine learning", "ml", "deep learning", "neural networks", "scikit-learn", "sklearn"],
        related_skills=["python", "tensorflow", "pytorch", "statistics", "data science"]
    ),
    "time series forecasting": NormalizedSkill(
        canonical_name="Time Series Forecasting",
        category="Data Science",
        aliases=["time series", "time series forecasting", "forecasting", "arima", "prophet", "seasonal decomposition"],
        related_skills=["machine learning", "statistics", "python", "pandas", "data analysis"]
    ),
    "data engineering": NormalizedSkill(
        canonical_name="Data Engineering",
        category="Data",
        aliases=["data engineering", "etl", "elt", "data pipelines", "airflow", "kafka", "spark"],
        related_skills=["sql", "python", "aws", "gcp", "azure", "data modeling"]
    ),
    "aws": NormalizedSkill(
        canonical_name="AWS",
        category="Cloud",
        aliases=["aws", "amazon web services", "ec2", "s3", "lambda", "rds", "cloudformation"],
        related_skills=["cloud architecture", "devops", "terraform", "docker", "kubernetes"]
    ),
    "docker": NormalizedSkill(
        canonical_name="Docker",
        category="DevOps",
        aliases=["docker", "containerization", "containers"],
        related_skills=["kubernetes", "k8s", "devops", "ci/cd", "aws"]
    ),
    "kubernetes": NormalizedSkill(
        canonical_name="Kubernetes",
        category="DevOps",
        aliases=["kubernetes", "k8s", "kube"],
        related_skills=["docker", "devops", "helm", "aws", "gcp", "azure"]
    ),
    "project management": NormalizedSkill(
        canonical_name="Project Management",
        category="Management",
        aliases=["project management", "pm", "scrum", "agile", "kanban", "jira", "confluence"],
        related_skills=["product management", "leadership", "stakeholder management"]
    ),
    "retail domain knowledge": NormalizedSkill(
        canonical_name="Retail Domain Knowledge",
        category="Domain",
        aliases=["retail", "e-commerce", "ecommerce", "merchandising", "supply chain", "inventory management", "pos", "point of sale"],
        related_skills=["demand forecasting", "customer analytics", "pricing strategy"]
    ),
    "finance": NormalizedSkill(
        canonical_name="Finance",
        category="Domain",
        aliases=["finance", "financial analysis", "financial modeling", "accounting", "budgeting", "forecasting"],
        related_skills=["excel", "sql", "python", "data analysis"]
    ),
    "excel": NormalizedSkill(
        canonical_name="Excel",
        category="Tools",
        aliases=["excel", "microsoft excel", "spreadsheets", "vba", "pivot tables", "power query"],
        related_skills=["data analysis", "finance", "sql", "python"]
    ),
    "tableau": NormalizedSkill(
        canonical_name="Tableau",
        category="Data Visualization",
        aliases=["tableau", "tableau desktop", "tableau server"],
        related_skills=["data visualization", "sql", "dashboarding", "business intelligence"]
    ),
    "power bi": NormalizedSkill(
        canonical_name="Power BI",
        category="Data Visualization",
        aliases=["power bi", "powerbi", "microsoft power bi", "dax"],
        related_skills=["data visualization", "sql", "dashboarding", "business intelligence", "excel"]
    ),
    "figma": NormalizedSkill(
        canonical_name="Figma",
        category="Design",
        aliases=["figma", "figma design"],
        related_skills=["ui design", "ux design", "prototyping", "design systems"]
    ),
    "ui design": NormalizedSkill(
        canonical_name="UI Design",
        category="Design",
        aliases=["ui design", "user interface design", "interface design", "visual design"],
        related_skills=["ux design", "figma", "prototyping", "design systems", "css"]
    ),
    "ux design": NormalizedSkill(
        canonical_name="UX Design",
        category="Design",
        aliases=["ux design", "user experience design", "user research", "usability testing"],
        related_skills=["ui design", "figma", "prototyping", "user research"]
    ),
    "leadership": NormalizedSkill(
        canonical_name="Leadership",
        category="Soft Skills",
        aliases=["leadership", "team leadership", "people management", "mentoring", "coaching"],
        related_skills=["project management", "communication", "strategic planning"]
    ),
    "communication": NormalizedSkill(
        canonical_name="Communication",
        category="Soft Skills",
        aliases=["communication", "written communication", "verbal communication", "presentation", "public speaking"],
        related_skills=["leadership", "stakeholder management", "negotiation"]
    ),
}

# Build lookup maps for fast normalization
ALIAS_TO_CANONICAL = {}
for canonical, skill in SKILLS_TAXONOMY.items():
    for alias in skill.aliases:
        ALIAS_TO_CANONICAL[alias.lower()] = canonical
    ALIAS_TO_CANONICAL[canonical.lower()] = canonical


def extract_skills_from_text(text: str, source_type: str = "extracted") -> List[ExtractedSkill]:
    """
    Extract skills from unstructured text using NLP and pattern matching.
    Returns list of ExtractedSkill with confidence scores.
    """
    if not text or len(text.strip()) < 10:
        return []

    doc = nlp(text.lower())
    extracted = []
    text_lower = text.lower()

    # 1. Direct alias matching (highest confidence)
    for alias, canonical in ALIAS_TO_CANONICAL.items():
        if len(alias) < 3:
            continue
        # Word boundary matching
        pattern = r'\b' + re.escape(alias) + r'\b'
        matches = list(re.finditer(pattern, text_lower))
        for match in matches:
            # Get context around match
            start = max(0, match.start() - 50)
            end = min(len(text), match.end() + 50)
            context = text[start:end]
            confidence = 0.9 if len(alias) > 5 else 0.75
            extracted.append(ExtractedSkill(
                name=canonical,
                confidence=confidence,
                evidence=f"{source_type}: '{alias}' found in text",
                context=context
            ))

    # 2. NLP-based extraction for compound skills
    # Look for noun phrases that might be skills
    for chunk in doc.noun_chunks:
        chunk_text = chunk.text.lower().strip()
        if len(chunk_text) > 3 and len(chunk_text) < 50:
            # Fuzzy match against known skills
            matches = process.extract(
                chunk_text,
                ALIAS_TO_CANONICAL.keys(),
                scorer=fuzz.token_sort_ratio,
                limit=3,
                score_cutoff=80
            )
            for match_text, score, _ in matches:
                canonical = ALIAS_TO_CANONICAL[match_text]
                if score >= 90:
                    confidence = 0.8
                elif score >= 80:
                    confidence = 0.65
                else:
                    continue
                extracted.append(ExtractedSkill(
                    name=canonical,
                    confidence=confidence,
                    evidence=f"{source_type}: NLP chunk '{chunk_text}' matched to '{match_text}' ({score}%)",
                    context=chunk_text
                ))

    # 3. Deduplicate by canonical name, keep highest confidence
    deduped = {}
    for skill in extracted:
        if skill.name not in deduped or skill.confidence > deduped[skill.name].confidence:
            deduped[skill.name] = skill

    return list(deduped.values())


def normalize_skill_name(skill_name: str) -> Tuple[str, float]:
    """
    Normalize a skill name to canonical form.
    Returns (canonical_name, confidence)
    """
    skill_lower = skill_name.lower().strip()

    # Exact match
    if skill_lower in ALIAS_TO_CANONICAL:
        return ALIAS_TO_CANONICAL[skill_lower], 1.0

    # Fuzzy match
    matches = process.extract(
        skill_lower,
        ALIAS_TO_CANONICAL.keys(),
        scorer=fuzz.token_sort_ratio,
        limit=1,
        score_cutoff=75
    )
    if matches:
        match_text, score, _ = matches[0]
        return ALIAS_TO_CANONICAL[match_text], score / 100.0

    # No match - return as-is with low confidence
    return skill_name, 0.3


def get_related_skills(skill_name: str) -> List[str]:
    """Get adjacent/related skills for a given skill."""
    canonical, _ = normalize_skill_name(skill_name)
    if canonical in SKILLS_TAXONOMY:
        return SKILLS_TAXONOMY[canonical].related_skills
    return []


def get_skill_category(skill_name: str) -> str:
    """Get category for a skill."""
    canonical, _ = normalize_skill_name(skill_name)
    if canonical in SKILLS_TAXONOMY:
        return SKILLS_TAXONOMY[canonical].category
    return "Other"


def calculate_proficiency_from_evidence(evidence_list: List[Dict]) -> float:
    """
    Calculate proficiency level (0.0-1.0) from evidence sources.
    Weights: Certificate > Project > Manager Review > Self-report > Extracted
    """
    weights = {
        "certificate": 0.9,
        "project": 0.8,
        "manager_review": 0.75,
        "self_report": 0.5,
        "extracted": 0.4,
        "cv": 0.6,
    }

    if not evidence_list:
        return 0.0

    total_weight = 0
    weighted_sum = 0

    for ev in evidence_list:
        source = ev.get("source_type", "extracted").lower()
        weight = weights.get(source, 0.4)
        # Proficiency from evidence (default 0.7 if not specified)
        prof = ev.get("proficiency", 0.7)
        weighted_sum += weight * prof
        total_weight += weight

    return min(1.0, weighted_sum / total_weight if total_weight > 0 else 0.0)


def match_employee_to_project(
    employee_skills: Dict[str, float],  # skill_name -> proficiency
    employee_evidence: Dict[str, List[Dict]],  # skill_name -> evidence list
    employee_title: str,
    project_required_skills: List[Dict],  # [{skill_name, required_level, is_critical}]
    availability: str
) -> Dict:
    """
    Match an employee to a project's required skills.
    Returns match details including score, gaps, and hidden talent flag.
    """
    if not project_required_skills:
        return {
            "overall_score": 0.0,
            "skill_matches": [],
            "missing_critical": [],
            "missing_nice_to_have": [],
            "hidden_talent_skills": [],
            "availability_match": availability == "available"
        }

    skill_matches = []
    missing_critical = []
    missing_nice_to_have = []
    hidden_talent_skills = []

    title_lower = employee_title.lower() if employee_title else ""

    for req in project_required_skills:
        req_skill = req["skill_name"]
        req_level = req["required_level"]
        is_critical = req.get("is_critical", True)

        # Normalize required skill
        canonical_req, _ = normalize_skill_name(req_skill)

        # Find employee's proficiency in this skill
        emp_proficiency = 0.0
        emp_evidence = []
        matched_skill = None

        # Direct match
        if canonical_req in employee_skills:
            emp_proficiency = employee_skills[canonical_req]
            emp_evidence = employee_evidence.get(canonical_req, [])
            matched_skill = canonical_req
        else:
            # Check for related/adjacent skills
            for emp_skill, prof in employee_skills.items():
                related = get_related_skills(emp_skill)
                if canonical_req in related or emp_skill in get_related_skills(canonical_req):
                    # Adjacent skill - reduce proficiency
                    emp_proficiency = prof * 0.7
                    emp_evidence = employee_evidence.get(emp_skill, [])
                    matched_skill = emp_skill
                    break

        gap = max(0, req_level - emp_proficiency)
        match_score = max(0, 1 - gap) if req_level > 0 else 1.0

        # Check if hidden talent (job title doesn't suggest the skill)
        is_hidden = False
        if matched_skill and emp_proficiency >= 0.5:
            skill_category = get_skill_category(matched_skill)
            title_keywords = title_lower.split()
            skill_keywords = matched_skill.lower().split()
            # Simple heuristic: if no skill keyword appears in title
            if not any(kw in title_lower for kw in skill_keywords if len(kw) > 3):
                is_hidden = True
                hidden_talent_skills.append(matched_skill)

        skill_match = {
            "skill": canonical_req,
            "required_level": req_level,
            "employee_proficiency": round(emp_proficiency, 2),
            "gap": round(gap, 2),
            "match_score": round(match_score, 2),
            "evidence": emp_evidence,
            "is_hidden_talent": is_hidden,
            "matched_from": matched_skill
        }
        skill_matches.append(skill_match)

        if gap > 0.15:  # Significant gap
            if is_critical:
                missing_critical.append(canonical_req)
            else:
                missing_nice_to_have.append(canonical_req)

    # Overall score: average of skill match scores, weighted by criticality
    critical_skills = [s for s in skill_matches if s["skill"] in [r["skill_name"] for r in project_required_skills if r.get("is_critical", True)]]
    nice_skills = [s for s in skill_matches if s not in critical_skills]

    critical_score = sum(s["match_score"] for s in critical_skills) / len(critical_skills) if critical_skills else 1.0
    nice_score = sum(s["match_score"] for s in nice_skills) / len(nice_skills) if nice_skills else 1.0

    overall_score = (critical_score * 0.7) + (nice_score * 0.3)

    return {
        "overall_score": round(overall_score, 2),
        "skill_matches": skill_matches,
        "missing_critical": missing_critical,
        "missing_nice_to_have": missing_nice_to_have,
        "hidden_talent_skills": hidden_talent_skills,
        "availability_match": availability == "available"
    }


def recommend_train_move_hire(gap_skills: List[str], employee_skills: Dict[str, float]) -> Dict[str, List[Dict]]:
    """
    For each gap skill, recommend train/move/hire with time estimates.
    """
    recommendations = {"train": [], "move": [], "hire": []}

    for skill in gap_skills:
        canonical, conf = normalize_skill_name(skill)
        related = get_related_skills(canonical)

        # Check if employee has adjacent skills (trainable)
        has_adjacent = any(r in employee_skills for r in related)

        if has_adjacent and conf > 0.7:
            # Can train - estimate based on adjacency strength
            max_adj_prof = max((employee_skills.get(r, 0) for r in related), default=0)
            train_time_weeks = int(8 * (1 - max_adj_prof) + 2)  # 2-10 weeks
            recommendations["train"].append({
                "skill": canonical,
                "estimated_weeks": train_time_weeks,
                "based_on": [r for r in related if r in employee_skills],
                "confidence": "high" if max_adj_prof > 0.5 else "medium"
            })
        elif conf > 0.5:
            # Move - find someone internally (handled at org level)
            recommendations["move"].append({
                "skill": canonical,
                "note": "Look for internal transfer",
                "confidence": "medium"
            })
        else:
            # Hire
            recommendations["hire"].append({
                "skill": canonical,
                "estimated_weeks": 8,  # Typical hiring time
                "note": "External hire needed",
                "confidence": "high"
            })

    return recommendations


# Export taxonomy for API
def get_all_skills() -> List[Dict]:
    """Get all skills in taxonomy for dropdowns/typeahead."""
    result = []
    for canonical, skill in SKILLS_TAXONOMY.items():
        result.append({
            "name": skill.canonical_name,
            "category": skill.category,
            "aliases": skill.aliases,
            "related_skills": skill.related_skills
        })
    return sorted(result, key=lambda x: x["name"])


def get_skills_by_category() -> Dict[str, List[Dict]]:
    """Get skills grouped by category."""
    grouped = defaultdict(list)
    for skill in get_all_skills():
        grouped[skill["category"]].append(skill)
    return dict(grouped)