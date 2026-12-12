"""Canonical skill taxonomy, alias normalization, adjacent skill graph, and ethical guardrails."""

from __future__ import annotations

import re
from typing import Dict, List, Set, Tuple

# Protected attributes that must NEVER be stored, inferred, or used in matching.
PROTECTED_ATTRIBUTE_KEYS: Set[str] = {
    "gender",
    "sex",
    "age",
    "dob",
    "date_of_birth",
    "religion",
    "caste",
    "ethnicity",
    "race",
    "disability",
    "marital_status",
    "nationality",
    "pregnancy",
    "sexual_orientation",
}

# Canonical skills -> alias / evidence phrase patterns (lowercase).
# Each entry maps a canonical skill name to phrases/synonyms that prove or indicate it.
SKILL_ALIASES: Dict[str, List[str]] = {
    "Python": ["python", "pandas", "numpy", "scikit-learn", "sklearn", "fastapi", "django", "flask"],
    "SQL": ["sql", "postgresql", "postgres", "mysql", "sqlite", "t-sql", "pl/sql", "warehouse queries"],
    "ETL": ["etl", "data pipeline", "ingestion", "nighty etl", "nightly etl", "elt", "kafka", "data warehouse"],
    "Airflow": ["airflow", "apache airflow", "dag scheduling"],
    "Time-series forecasting": [
        "time-series forecasting",
        "time series forecasting",
        "time-series",
        "time series",
        "arima",
        "prophet",
        "demand forecasting",
        "cash-flow forecast",
        "cash flow forecast",
        "forecasting model",
        "forecasts weekly demand",
    ],
    "React": ["react", "reactjs", "react.js", "next.js", "nextjs"],
    "TypeScript": ["typescript", "ts"],
    "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "Data visualisation": [
        "data visualisation",
        "data visualization",
        "power bi",
        "looker",
        "looker studio",
        "tableau",
        "charting",
        "recharts",
        "d3.js",
        "dashboards",
        "dashboard",
    ],
    "Inventory planning": [
        "inventory planning",
        "inventory management",
        "stock planning",
        "replenishment",
        "shelf-level replenishment",
        "demand planning",
    ],
    "Retail operations": [
        "retail operations",
        "store operations",
        "stores",
        "pos system",
        "pos database",
        "merchandising",
        "festive-season stock",
    ],
    "Figma": ["figma", "ui/ux", "wireframing", "prototyping"],
    "User research": [
        "user research",
        "ux research",
        "usability testing",
        "google ux design",
        "ux design",
        "help-centre",
        "help-center",
    ],
    "A/B testing": [
        "a/b testing",
        "a/b tests",
        "ab testing",
        "split testing",
        "experimentation",
        "hypothesis testing",
    ],
    "Agile delivery": [
        "agile delivery",
        "agile",
        "scrum",
        "certified scrum master",
        "jira",
        "sprint planning",
        "hackathon",
        "project tracking",
    ],
    "Stakeholder management": [
        "stakeholder management",
        "cross-functional",
        "vendor negotiation",
        "organised the internal",
        "coordinated",
        "team management",
    ],
    "Excel": ["excel", "spreadsheets", "vlookup", "pivot tables"],
    "Financial modelling": ["financial modelling", "financial modeling", "budgeting", "ca inter", "cash-flow"],
    "Java": ["java", "spring boot", "spring"],
    "Machine learning": ["machine learning", "scikit-learn", "sklearn", "clustering", "ml model"],
    "Analytics & marketing": [
        "google analytics",
        "campaign management",
        "campaign performance",
        "copywriting",
        "conversion tracking",
    ],
    "Customer support": ["zendesk", "communication", "ticket volume", "customer support"],
    "HR & onboarding": ["recruitment", "onboarding", "onboarding handbook"],
}

# Precomputed direct alias -> canonical lookup for exact token normalization
DIRECT_ALIAS_MAP: Dict[str, str] = {}
for _canon, _aliases in SKILL_ALIASES.items():
    DIRECT_ALIAS_MAP[_canon.lower()] = _canon
    for _a in _aliases:
        DIRECT_ALIAS_MAP[_a.lower()] = _canon

# Adjacent skills graph: skill -> list of (adjacent_skill, transfer_weight, upskill_days, reason)
ADJACENT_SKILLS: Dict[str, List[Tuple[str, float, int, str]]] = {
    "Python": [
        ("Time-series forecasting", 0.55, 7, "Strong Python base accelerates learning statsmodels/Prophet."),
        ("ETL", 0.50, 7, "Python scripting transfers cleanly to ETL pipelines."),
        ("Machine learning", 0.60, 10, "Python is the primary ecosystem for ML."),
    ],
    "Financial modelling": [
        ("Time-series forecasting", 0.60, 6, "Quantitative forecasting & trend modelling translate directly."),
        ("Analytics & marketing", 0.40, 8, "Metric modelling transfers to campaign analytics."),
    ],
    "Excel": [
        ("Data visualisation", 0.45, 5, "Charting & pivot reporting transfer to BI dashboards."),
        ("SQL", 0.35, 10, "Structured tabular logic eases SQL adoption."),
    ],
    "SQL": [
        ("ETL", 0.55, 8, "SQL transformations are core to ETL/ELT pipelines."),
        ("Data visualisation", 0.45, 5, "Querying metrics pairs directly with dashboarding."),
    ],
    "React": [
        ("Data visualisation", 0.65, 4, "React component skills transfer fast to charting libraries (Recharts/D3)."),
        ("TypeScript", 0.60, 5, "Modern React pairs naturally with TypeScript."),
    ],
    "Figma": [
        ("Data visualisation", 0.45, 6, "Visual layout & information hierarchy accelerate dashboard UX."),
        ("User research", 0.55, 5, "Design iteration pairs closely with user research."),
    ],
    "Java": [
        ("ETL", 0.45, 8, "Backend data services transfer well to batch/streaming ETL."),
    ],
    "Machine learning": [
        ("Time-series forecasting", 0.65, 5, "ML evaluation & feature pipelines carry directly into forecasting."),
    ],
    "Customer support": [
        ("User research", 0.50, 5, "Direct customer pain-point exposure accelerates user research."),
    ],
    "HR & onboarding": [
        ("Stakeholder management", 0.55, 4, "Coordination across teams transfers to stakeholder alignment."),
        ("Agile delivery", 0.40, 6, "Process facilitation translates to agile ceremonies."),
    ],
}

# Learning paths for closing specific skill gaps
LEARNING_PATHS: Dict[str, str] = {
    "Data visualisation": "Complete 4-day interactive Recharts/Looker dashboard sprint using existing sales CSVs.",
    "Time-series forecasting": "5-day Prophet & ARIMA workshop with retail seasonality backtesting.",
    "ETL": "1-week Airflow DAG & incremental warehouse load hands-on module.",
    "Airflow": "3-day Apache Airflow scheduling & retry patterns lab.",
    "SQL": "5-day analytical SQL (window functions & cohort joins) bootcamp.",
    "React": "1-week React hooks & state-driven component architecture sprint.",
    "Inventory planning": "4-day safety stock, reorder point, and festive demand buffering module.",
    "Retail operations": "3-day store shadow & POS-to-shelf replenishment workflow immersion.",
    "A/B testing": "3-day hypothesis design, sample sizing, and significance testing lab.",
    "Figma": "4-day component systems & interactive prototyping workshop.",
    "User research": "3-day customer interview synthesis & usability test script sprint.",
    "Agile delivery": "2-day sprint planning, backlog triage, and Jira velocity tracking lab.",
    "Stakeholder management": "2-day structured project framing & executive status cadence workshop.",
}


def normalize_skill(raw_skill: str) -> str:
    """Normalize a raw skill name or alias to its canonical skill name."""
    cleaned = re.sub(r"\s+", " ", raw_skill.strip())
    low = cleaned.lower()
    if low in DIRECT_ALIAS_MAP:
        return DIRECT_ALIAS_MAP[low]
    # Substring fallback for composite labels like "ReactJS / Redux" or "SQL queries"
    for canon, aliases in SKILL_ALIASES.items():
        if canon.lower() in low:
            return canon
        for alias in aliases:
            # Word-boundary match for short tokens like 'ts' or 'sql'
            pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"
            if re.search(pattern, low):
                return canon
    return cleaned[:1].upper() + cleaned[1:] if cleaned else cleaned


def strip_protected_attributes(record: dict) -> Tuple[dict, List[str]]:
    """Remove any protected attributes from a dictionary and return removed keys."""
    removed: List[str] = []
    sanitized = {}
    for k, v in record.items():
        if k.lower() in PROTECTED_ATTRIBUTE_KEYS:
            removed.append(k)
        else:
            sanitized[k] = v
    return sanitized, removed


def check_title_mentions_skill(title: str, canonical_skill: str) -> bool:
    """Return True if the employee's job title explicitly suggests the given skill."""
    t = title.lower()
    s = canonical_skill.lower()
    title_hints: Dict[str, List[str]] = {
        "React": ["frontend", "front-end", "ui developer", "react"],
        "TypeScript": ["frontend", "full stack", "typescript"],
        "Java": ["backend", "java", "software engineer"],
        "SQL": ["data analyst", "data engineer", "database", "analytics"],
        "ETL": ["data engineer", "etl", "pipeline"],
        "Airflow": ["data engineer", "platform"],
        "Time-series forecasting": ["forecast", "data scientist", "quant"],
        "Python": ["python", "data scientist", "data analyst", "ml engineer"],
        "Inventory planning": ["inventory", "operations", "supply chain", "store"],
        "Retail operations": ["store", "retail", "operations"],
        "Figma": ["ux", "ui", "designer", "product design"],
        "User research": ["ux", "researcher", "designer"],
        "A/B testing": ["analyst", "growth", "experimentation", "data"],
        "Agile delivery": ["scrum", "agile", "project manager", "program manager"],
        "Stakeholder management": ["manager", "lead", "director", "coordinator"],
        "Excel": ["finance", "analyst", "accountant"],
        "Financial modelling": ["finance", "financial", "fp&a"],
    }
    if s in t:
        return True
    for hint in title_hints.get(canonical_skill, []):
        if hint in t:
            return True
    return False
