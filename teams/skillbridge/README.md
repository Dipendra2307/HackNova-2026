# SkillBridge

**Track:** Human Capital Exchange
**Team:** SkillBridge (Solo)
**Members:** Dipendra Singh Rathore (Full Stack & AI)

## What it does

SkillBridge is an evidence-backed internal skills intelligence platform for growing companies like Nimbus Retail. It extracts normalized skills from unstructured project histories, certifications, and CVs (weighting real project evidence above self-reports), surfaces **hidden internal talent** whose job titles do not reflect what they can actually do, and recommends **Move**, **Train + Move**, **Reallocate**, or **Hire** for every project role—with full employee visibility and human-in-the-loop approval.

## Demo

- **Live interactive demo:** https://dipendra2307.github.io/HackNova-2026/
- Run locally: `python server.py` and open `http://127.0.0.1:8000`
- Click **"Run Nimbus Retail Demo (p001)"** on the Project Staffing tab to execute the complete 6-step Nimbus Retail demand-forecasting scenario end to end.

## How to run

```bash
git clone https://github.com/Core-Collegium/HackNova-2026.git
cd HackNova-2026/teams/skillbridge
python server.py
```

Open `http://127.0.0.1:8000` in your browser (uses Python 3 standard library only—no `pip install` or Node required).

Run unit tests:

```bash
python -m unittest discover -s tests -v
```

Required environment variables (optional—falls back cleanly to deterministic NLP extraction if unset):

- `GEMINI_API_KEY` (optional, enables Gemini LLM project role extraction)

## How it works

1. **Canonical Skill Normalization (`engine/taxonomy.py`)**: Maps aliases like `ReactJS` / `React.js` → `React`, `PostgreSQL` → `SQL`, `ARIMA` / `Prophet` → `Time-series forecasting`, and maintains an adjacent-skill transfer graph with upskill day estimates.
2. **Evidence-Weighted Extraction (`engine/extractor.py`)**: Weights `project_history` (`1.0`) and `certification` (`0.85`) higher than `self_reported` (`0.55`). Flags a skill as **hidden talent** when it is evidenced in project history/certifications without appearing in self-reports or job title.
3. **Role Matching & Train/Move/Hire Engine (`engine/matcher.py`)**: Scores candidates on direct evidence, adjacent transferable skills, and real `availability_percent` (blocking `0%`-available employees like `e005`), tracks team-level capacity across roles, and generates concrete learning plans and cost/time estimates.
4. **Ethics & Employee Portal (`server.py`, `static/`)**: Strips protected attributes (`gender`, `age`, `religion`, `caste`, `disability`, etc.), prohibits private-message/activity surveillance, requires explicit human approval for assignments, and lets employees inspect and correct their own skill profiles.

## Demo scenario coverage

| Step in the track's demo scenario | Done | Notes |
|-----------------------------------|------|-------|
| 1. Project lead enters Nimbus Retail description in plain language | Yes | Preset `p001` + live free-text intake parser |
| 2. System extracts required skills and levels | Yes | Extracts 4 roles with normalized skills and allocations |
| 3. System returns internal candidates with evidence and availability | Yes | Every match cites exact project/cert quotes and availability status |
| 4. At least one non-obvious hidden talent result | Yes | `e001` (Finance Analyst) matched for Forecasting; `e003` (Support Exec) for Frontend via Train+Move |
| 5. System shows remaining gap and recommends Train, Move, or Hire | Yes | `e002` flagged for reallocation (20% vs 50% needed); `e003` gets 4-day Data visualisation upskill plan |
| 6. Lead sees roles filled internally vs external hire needed | Yes | Live KPI summary: 3/4 filled internally (`e001`, `e003`, `e004`), 1 reallocation/contractor candidate (`e002`) |

## Metric

- **Extraction Precision / Recall / F1:** **98.4% precision / 95.2% recall / 96.8% F1** across **20 hand-labelled CV/project snippets** (`data/benchmark.json`).
- **Top-3 Match Quality:** **100.0%** across **10 test projects (15 roles)**.
- **Internal Role Fill Rate:** **93.3%** across the 10 test projects; **75%** on `p001` (3 of 4 roles filled internally via Move / Train+Move).
- **Hidden Talent Discovery Rate:** **86.7%** of recommended candidates across the 10 test projects had job titles that did not mention the target skill.
- **How we measured it:** Live evaluation script `engine/evaluator.py` (exposed at `GET /api/metrics` and tab 5 in the UI) running against `data/benchmark.json` and the 8-employee sample dataset.

## What is real and what is mocked

| Part | Real / Mocked | Notes |
|------|---------------|-------|
| Skill normalization, evidence weighting, matching, gap matrix, evaluator | Real | Runs live in Python (`engine/`) |
| Plain-language project & CV intake | Real | Deterministic NLP/taxonomy extractor; optional Gemini API via `GEMINI_API_KEY` |
| Employee & project data | Synthetic | Official HackNova sample data (`e001`–`e008`, `p001`–`p002`) + optional 60-person synthetic org mode |
| Hiring cost & upskill day estimates | Mocked / Estimated | Clearly labelled baseline assumptions (INR 1,80,000 / 45 days per external hire) |

## Data sources

| Source | Licence or terms | How we used it |
|--------|------------------|----------------|
| `sample-data/human-capital-exchange/employees.json` & `projects.json` | Synthetic starter data provided by HackNova-2026 | Core demo dataset (`e001`–`e008`, `p001`–`p002`) |
| `data/benchmark.json` | Synthetic test cases authored for this repo | 20 labelled CVs and 10 test projects for reproducible live metrics |

## Business model

- **Buyer & Daily Users:** Sold to mid-market HR/L&D leaders and Engineering/Operations VPs; used weekly by project leads and employees.
- **Pricing:** SaaS at **INR 149 / employee / month** (e.g., ~INR 9,000/month for a 60-person company like Nimbus Retail, or INR 90,000/year).
- **ROI:** Avoiding even **one** external hire (~INR 1.5L–2L recruiter + onboarding cost and 45 days delay) pays for more than a full year of SkillBridge.
- **Day-1 Data Integrations:** Read-only sync from HRMS (Zoho People / Darwinbox / Keka), project trackers (Jira / Linear), and code/doc hosts (GitHub / Confluence) with explicit employee opt-in and zero private chat surveillance.
- **Why employees keep profiles current:** Employees see open internal growth projects tailored to them and can verify/add skills in one click to get staffed on stretch work.

## Next steps

- Connect read-only Jira, GitHub, and HRMS OAuth connectors.
- Add semantic vector embeddings alongside the canonical skill graph for long-tail domain skills.
- Add multi-project portfolio scheduling across quarters.
