# Human Capital Exchange

A skills intelligence platform for internal talent discovery and project staffing — built for **Track 2: Human Capital Exchange** hackathon.

## 🎯 Demo Scenario: Nimbus Retail

**Nimbus Retail** (60 employees) wins a project to build a **Demand Forecasting Dashboard**. It needs:
- Data Engineer
- Time-Series Forecasting
- Frontend Developer (React)
- Retail Domain Knowledge

The system discovers **hidden talent**:
- 🎯 **Jennifer Adams** (Finance Analyst) → Has Time-Series Forecasting from building demand models
- 🎯 **Christopher Lee** (Store Operations Manager) → Has deep Retail Domain Knowledge

---

## 🚀 Quick Start

### Option 1: Docker (Recommended)
```bash
# From the project root
docker-compose up --build

# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Option 2: Manual Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm  # Optional: for better NLP
python seed_data.py
uvicorn main:app --reload --port 8000
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173` for the app, `http://localhost:8000/docs` for API docs.

---

## ✨ Core Features (MVP)

| Feature | Description |
|---------|-------------|
| **Skill Profiles** | Each employee has skills with proficiency levels and evidence sources |
| **Skill Extraction** | Parse unstructured text (CVs, project descriptions) into structured skills |
| **Skill Normalization** | Map variations ("ReactJS", "React.js", "React") to canonical skills |
| **Project Intake** | Natural language project descriptions → required skills & levels |
| **Internal Matching** | Ranked candidates with evidence, missing skills, availability |
| **Gap Analysis** | Team/org view of skills needed vs available with train/move/hire recommendations |

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      React Frontend                          │
│  Dashboard │ Project Intake │ Talent Match │ Gap Analysis   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                           │
│  REST API │ Skill Extraction │ Matching │ Gap Analysis      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      SQLite Database                         │
│  Employees │ Skills │ Projects │ Evidence │ Availability    │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Success Metrics (Demo)

Run the demo and see these metrics in action:

| Metric | Target | Location |
|--------|--------|----------|
| **Internal Fill Rate** | >70% | Talent Match summary, Gap Analysis |
| **Hidden Talent Rate** | >20% | Talent Match (star badges), Gap Analysis |
| **Extraction Accuracy** | Test with 20 CVs | Project Intake page |
| **Match Quality** | Compare top 3 vs human ranking | Talent Match page |

---

## 🔐 Privacy & Ethics (Constraints)

- ✅ **Evidence for every skill** — No skill without a source
- ✅ **No protected attributes** — No gender, age, religion, caste, disability
- ✅ **Recommend, don't decide** — Human approves every assignment
- ✅ **Employee visibility** — Employees see and correct their own profiles
- ✅ **No surveillance** — No private message or activity monitoring

---

## 💰 Business Model

| Aspect | Details |
|--------|---------|
| **Buyer** | HR Leadership / CTO / Business Unit Heads |
| **Daily Users** | Project Leads, HR Business Partners, Employees |
| **Pricing** | Per employee/month (tiered: SMB $8, Mid-market $12, Enterprise $18) |
| **Savings** | ~$30-50k per external hire avoided (recruiter fees + ramp time) |
| **Day-One Data** | HRMS (Workday/BambooHR), Project Tools (Jira/Asana), Code (GitHub/GitLab), Learning (Coursera/Udemy) |
| **Retention** | Employees update profiles for project visibility, learning recommendations, career growth |

---

## 🛠 Tech Stack

**Backend:**
- FastAPI (Python 3.11+)
- SQLAlchemy + SQLite (dev) / PostgreSQL (prod)
- spaCy + RapidFuzz for NLP/skill extraction
- Pydantic for validation

**Frontend:**
- React 18 + TypeScript
- Vite for build tooling
- Tailwind CSS for styling
- Recharts for visualizations
- Lucide React for icons

---

## 📁 Project Structure

```
HumanCapitalExchange/
├── backend/
│   ├── main.py              # FastAPI app with all routes
│   ├── models.py            # SQLAlchemy models
│   ├── database.py          # DB configuration
│   ├── skill_service.py     # Core intelligence: extraction, normalization, matching
│   ├── seed_data.py         # 60 employees, demo project, skills taxonomy
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── pages/           # Dashboard, ProjectIntake, TalentMatch, GapAnalysis, Employees, Settings
│   │   ├── components/      # Layout
│   │   ├── lib/api.ts       # TypeScript API client
│   │   ├── App.tsx          # Routes
│   │   └── main.tsx         # Entry point
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.js
├── docker-compose.yml
└── README.md
```

---

## 🎬 Demo Script

1. **Start at Dashboard** — See org overview (60 employees, 189 skills, 6 projects)
2. **Go to Project Intake** — Click "Load Demo Scenario" → "Extract Skills with AI"
3. **Review extracted skills** — Data Engineering, Time Series Forecasting, React, Retail Domain Knowledge
4. **Click "Create Project & Find Talent"** — Redirects to Talent Match
5. **Explore Talent Match** — See ranked candidates, filter by "Hidden talent only"
6. **Find Jennifer Adams** (Finance Analyst) — Has Time Series Forecasting ⭐
7. **Find Christopher Lee** (Store Ops Manager) — Has Retail Domain Knowledge ⭐
8. **Go to Gap Analysis** — See train/move/hire recommendations for remaining gaps
9. **Browse Employees** — Search by skill, department, availability

---

## 🧪 API Endpoints

### Skills
- `GET /api/skills/taxonomy` — All skills
- `GET /api/skills/taxonomy/categories` — Categories
- `POST /api/skills/extract` — Extract skills from text

### Employees
- `GET /api/employees` — List with filters
- `GET /api/employees/{id}` — Full profile with evidence
- `POST /api/employees` — Create employee (auto-extracts from CV)
- `POST /api/employees/{id}/skills/extract` — Re-extract skills

### Projects
- `GET /api/projects` — List projects
- `POST /api/projects` — Create project
- `POST /api/projects/intake` — Natural language → skills
- `POST /api/projects/{id}/match` — Find internal talent

### Analytics
- `POST /api/analytics/gap-analysis` — Skills gap analysis
- `GET /api/dashboard/metrics` — Dashboard summary

---

## 📝 License

MIT License — Built for hackathon demonstration.