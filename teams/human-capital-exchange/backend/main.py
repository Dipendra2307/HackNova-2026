"""
Human Capital Exchange - FastAPI Backend
Skills intelligence platform for internal talent discovery.
"""

from fastapi import FastAPI, Depends, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, or_, and_
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import json

from database import get_db, init_db, engine
from models import (
    Employee, Skill, Project, SkillSourceType, AvailabilityStatus,
    employee_skills, project_required_skills, employee_projects, MatchResult
)
from skill_service import (
    extract_skills_from_text, normalize_skill_name, get_related_skills,
    match_employee_to_project, recommend_train_move_hire,
    get_all_skills, get_skills_by_category, SKILLS_TAXONOMY,
    calculate_proficiency_from_evidence
)

# Initialize database
init_db()

app = FastAPI(
    title="Human Capital Exchange API",
    description="Skills intelligence platform for internal talent discovery and project staffing",
    version="1.0.0"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Pydantic Schemas
# ============================================================

class SkillBase(BaseModel):
    name: str
    category: Optional[str] = None
    aliases: List[str] = []
    description: Optional[str] = None
    related_skills: List[str] = []


class SkillCreate(SkillBase):
    pass


class SkillResponse(SkillBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class EmployeeSkillEvidence(BaseModel):
    source_type: str
    source_detail: str
    proficiency: Optional[float] = None
    verified: bool = False


class EmployeeSkillResponse(BaseModel):
    skill_id: int
    skill_name: str
    category: str
    proficiency: float
    evidence: List[EmployeeSkillEvidence]
    last_updated: datetime


class EmployeeBase(BaseModel):
    employee_id: str
    name: str
    email: str
    job_title: Optional[str] = None
    department: Optional[str] = None
    team: Optional[str] = None
    location: Optional[str] = None
    hire_date: Optional[datetime] = None
    bio: Optional[str] = None
    cv_text: Optional[str] = None
    availability_status: str = "available"
    availability_note: Optional[str] = None
    availability_until: Optional[datetime] = None


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    team: Optional[str] = None
    location: Optional[str] = None
    bio: Optional[str] = None
    cv_text: Optional[str] = None
    availability_status: Optional[str] = None
    availability_note: Optional[str] = None
    availability_until: Optional[datetime] = None


class EmployeeResponse(EmployeeBase):
    id: int
    skills: List[EmployeeSkillResponse] = []
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EmployeeSummary(BaseModel):
    id: int
    employee_id: str
    name: str
    job_title: Optional[str]
    department: Optional[str]
    team: Optional[str]
    availability_status: str
    skills_count: int


class ProjectSkillRequirement(BaseModel):
    skill_name: str
    required_level: float = Field(ge=0, le=1, default=0.7)
    is_critical: bool = True


class ProjectBase(BaseModel):
    project_id: str
    name: str
    description: Optional[str] = None
    status: str = "planning"
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    department: Optional[str] = None
    lead_id: Optional[int] = None


class ProjectCreate(ProjectBase):
    required_skills: List[ProjectSkillRequirement] = []


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    department: Optional[str] = None
    lead_id: Optional[int] = None
    required_skills: Optional[List[ProjectSkillRequirement]] = None


class ProjectSkillResponse(BaseModel):
    skill_id: int
    skill_name: str
    category: str
    required_level: float
    is_critical: bool


class ProjectResponse(ProjectBase):
    id: int
    required_skills: List[ProjectSkillResponse] = []
    team_members: List[EmployeeSummary] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SkillExtractionRequest(BaseModel):
    text: str
    source_type: str = "extracted"


class SkillExtractionResponse(BaseModel):
    extracted_skills: List[Dict]
    normalized_skills: List[Dict]


class ProjectIntakeRequest(BaseModel):
    description: str
    department: Optional[str] = None


class ProjectIntakeResponse(BaseModel):
    required_skills: List[ProjectSkillRequirement]
    extracted_from: str


class CandidateMatch(BaseModel):
    employee: EmployeeSummary
    overall_score: float
    skill_matches: List[Dict]
    missing_critical: List[str]
    missing_nice_to_have: List[str]
    hidden_talent_skills: List[str]
    availability_match: bool
    train_move_hire: Dict[str, List[Dict]]


class ProjectMatchResponse(BaseModel):
    project_id: int
    project_name: str
    candidates: List[CandidateMatch]
    summary: Dict


class GapAnalysisRequest(BaseModel):
    team_id: Optional[int] = None
    department: Optional[str] = None
    project_ids: Optional[List[int]] = None


class GapAnalysisResponse(BaseModel):
    skills_needed: List[Dict]
    skills_available: List[Dict]
    gaps: List[Dict]
    train_move_hire: Dict[str, List[Dict]]
    internal_fill_rate: float
    hidden_talent_rate: float


class DashboardMetrics(BaseModel):
    total_employees: int
    total_skills: int
    total_projects: int
    skills_per_employee: float
    active_projects: int
    available_employees: int
    departments: List[str]
    top_skills: List[Dict]


# ============================================================
# Helper Functions
# ============================================================

def get_or_create_skill(db: Session, name: str, category: str = None) -> Skill:
    """Get existing skill or create new one."""
    canonical, _ = normalize_skill_name(name)
    skill = db.query(Skill).filter(Skill.name == canonical).first()
    if not skill:
        skill = Skill(name=canonical, category=category or "Other")
        db.add(skill)
        db.flush()
    return skill


def update_employee_skills(db: Session, employee_id: int, skills_data: List[Dict]):
    """Update employee's skills with evidence."""
    # Clear existing
    db.execute(employee_skills.delete().where(employee_skills.c.employee_id == employee_id))

    for sd in skills_data:
        skill = get_or_create_skill(db, sd["skill_name"], sd.get("category"))
        proficiency = sd.get("proficiency", 0.7)
        evidence = sd.get("evidence", [])
        source_type = evidence[0].get("source_type", "self_report") if evidence else "self_report"
        source_detail = evidence[0].get("source_detail", "") if evidence else ""

        db.execute(employee_skills.insert().values(
            employee_id=employee_id,
            skill_id=skill.id,
            proficiency=proficiency,
            source_type=source_type,
            source_detail=source_detail,
            verified=sd.get("verified", False)
        ))
    db.commit()


# ============================================================
# API Routes
# ============================================================

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "Human Capital Exchange"}


# --- Skills Taxonomy ---
@app.get("/api/skills/taxonomy", response_model=List[SkillResponse])
def get_skills_taxonomy(category: Optional[str] = None, db: Session = Depends(get_db)):
    """Get all skills in the taxonomy, optionally filtered by category."""
    query = db.query(Skill)
    if category:
        query = query.filter(Skill.category == category)
    return query.order_by(Skill.name).all()


@app.get("/api/skills/taxonomy/categories")
def get_skill_categories(db: Session = Depends(get_db)):
    """Get all skill categories."""
    categories = db.query(Skill.category).distinct().all()
    return [c[0] for c in categories if c[0]]


@app.get("/api/skills/search")
def search_skills(q: str, limit: int = 10, db: Session = Depends(get_db)):
    """Search skills by name (fuzzy)."""
    skills = db.query(Skill).filter(
        or_(
            Skill.name.ilike(f"%{q}%"),
            Skill.aliases.op("@>")([q.lower()])
        )
    ).limit(limit).all()
    return [{"id": s.id, "name": s.name, "category": s.category} for s in skills]


# --- Employees ---
@app.post("/api/employees", response_model=EmployeeResponse)
def create_employee(employee: EmployeeCreate, db: Session = Depends(get_db)):
    """Create a new employee with skill extraction from CV/bio."""
    # Check uniqueness
    if db.query(Employee).filter(Employee.employee_id == employee.employee_id).first():
        raise HTTPException(400, "Employee ID already exists")
    if db.query(Employee).filter(Employee.email == employee.email).first():
        raise HTTPException(400, "Email already exists")

    db_employee = Employee(**employee.model_dump())
    db.add(db_employee)
    db.flush()

    # Extract skills from CV and bio
    all_text = " ".join(filter(None, [employee.cv_text, employee.bio]))
    if all_text:
        extracted = extract_skills_from_text(all_text, "cv")
        skills_data = []
        for es in extracted:
            canonical, conf = normalize_skill_name(es.name)
            skills_data.append({
                "skill_name": canonical,
                "proficiency": min(0.8, conf),  # Cap at 0.8 for extracted
                "evidence": [{"source_type": "cv", "source_detail": es.evidence, "proficiency": conf}],
                "category": get_skill_category(canonical)
            })
        update_employee_skills(db, db_employee.id, skills_data)

    db.commit()
    db.refresh(db_employee)
    return db_employee


@app.get("/api/employees", response_model=List[EmployeeSummary])
def list_employees(
    department: Optional[str] = None,
    team: Optional[str] = None,
    skill: Optional[str] = None,
    availability: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List employees with filters."""
    query = db.query(Employee).filter(Employee.is_active == True)

    if department:
        query = query.filter(Employee.department == department)
    if team:
        query = query.filter(Employee.team == team)
    if availability:
        query = query.filter(Employee.availability_status == availability)
    if skill:
        canonical, _ = normalize_skill_name(skill)
        skill_obj = db.query(Skill).filter(Skill.name == canonical).first()
        if skill_obj:
            query = query.join(employee_skills).filter(employee_skills.c.skill_id == skill_obj.id)

    employees = query.offset(offset).limit(limit).all()

    # Add skills count
    result = []
    for emp in employees:
        skills_count = db.query(func.count(employee_skills.c.skill_id)).filter(
            employee_skills.c.employee_id == emp.id
        ).scalar()
        result.append(EmployeeSummary(
            id=emp.id,
            employee_id=emp.employee_id,
            name=emp.name,
            job_title=emp.job_title,
            department=emp.department,
            team=emp.team,
            availability_status=emp.availability_status.value if emp.availability_status else "available",
            skills_count=skills_count
        ))
    return result


@app.get("/api/employees/{employee_id}", response_model=EmployeeResponse)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    """Get employee with full skill profile and evidence."""
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(404, "Employee not found")

    # Get skills with evidence
    skills_data = db.execute(
        employee_skills.select().where(employee_skills.c.employee_id == employee_id)
    ).fetchall()

    skills = []
    for row in skills_data:
        skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
        if skill:
            evidence = []
            if row.source_detail:
                evidence.append(EmployeeSkillEvidence(
                    source_type=row.source_type.value if row.source_type else "self_report",
                    source_detail=row.source_detail,
                    proficiency=row.proficiency,
                    verified=row.verified
                ))
            skills.append(EmployeeSkillResponse(
                skill_id=skill.id,
                skill_name=skill.name,
                category=skill.category,
                proficiency=row.proficiency,
                evidence=evidence,
                last_updated=row.last_updated
            ))

    return EmployeeResponse(
        id=emp.id,
        employee_id=emp.employee_id,
        name=emp.name,
        email=emp.email,
        job_title=emp.job_title,
        department=emp.department,
        team=emp.team,
        location=emp.location,
        hire_date=emp.hire_date,
        bio=emp.bio,
        cv_text=emp.cv_text,
        availability_status=emp.availability_status.value if emp.availability_status else "available",
        availability_note=emp.availability_note,
        availability_until=emp.availability_until,
        is_active=emp.is_active,
        created_at=emp.created_at,
        updated_at=emp.updated_at,
        skills=skills
    )


@app.patch("/api/employees/{employee_id}", response_model=EmployeeResponse)
def update_employee(employee_id: int, update: EmployeeUpdate, db: Session = Depends(get_db)):
    """Update employee profile."""
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(404, "Employee not found")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(emp, field, value)

    emp.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(emp)
    return get_employee(employee_id, db)


@app.post("/api/employees/{employee_id}/skills/extract")
def extract_employee_skills(employee_id: int, db: Session = Depends(get_db)):
    """Re-extract skills from employee's CV and bio."""
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(404, "Employee not found")

    all_text = " ".join(filter(None, [emp.cv_text, emp.bio]))
    if not all_text:
        return {"extracted": 0, "message": "No text to extract from"}

    extracted = extract_skills_from_text(all_text, "cv")
    skills_data = []
    for es in extracted:
        canonical, conf = normalize_skill_name(es.name)
        skills_data.append({
            "skill_name": canonical,
            "proficiency": min(0.8, conf),
            "evidence": [{"source_type": "cv", "source_detail": es.evidence, "proficiency": conf}],
            "category": get_skill_category(canonical)
        })

    update_employee_skills(db, employee_id, skills_data)
    return {"extracted": len(skills_data), "skills": skills_data}


# --- Projects ---
@app.post("/api/projects", response_model=ProjectResponse)
def create_project(project: ProjectCreate, db: Session = Depends(get_db)):
    """Create a new project with required skills."""
    if db.query(Project).filter(Project.project_id == project.project_id).first():
        raise HTTPException(400, "Project ID already exists")

    db_project = Project(
        project_id=project.project_id,
        name=project.name,
        description=project.description,
        status=project.status,
        start_date=project.start_date,
        end_date=project.end_date,
        department=project.department,
        lead_id=project.lead_id
    )
    db.add(db_project)
    db.flush()

    # Add required skills
    for rs in project.required_skills:
        skill = get_or_create_skill(db, rs.skill_name)
        db.execute(project_required_skills.insert().values(
            project_id=db_project.id,
            skill_id=skill.id,
            required_level=rs.required_level,
            is_critical=rs.is_critical
        ))

    db.commit()
    db.refresh(db_project)
    return get_project(db_project.id, db)


@app.get("/api/projects", response_model=List[ProjectResponse])
def list_projects(
    status: Optional[str] = None,
    department: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List projects with filters."""
    query = db.query(Project)
    if status:
        query = query.filter(Project.status == status)
    if department:
        query = query.filter(Project.department == department)
    return query.offset(offset).limit(limit).all()


@app.get("/api/projects/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    """Get project with required skills and team."""
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(404, "Project not found")

    # Get required skills
    req_skills = db.execute(
        project_required_skills.select().where(project_required_skills.c.project_id == project_id)
    ).fetchall()

    required_skills = []
    for row in req_skills:
        skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
        if skill:
            required_skills.append(ProjectSkillResponse(
                skill_id=skill.id,
                skill_name=skill.name,
                category=skill.category,
                required_level=row.required_level,
                is_critical=row.is_critical
            ))

    # Get team members
    team_members = db.execute(
        employee_projects.select().where(employee_projects.c.project_id == project_id)
    ).fetchall()

    members = []
    for row in team_members:
        emp = db.query(Employee).filter(Employee.id == row.employee_id).first()
        if emp:
            members.append(EmployeeSummary(
                id=emp.id,
                employee_id=emp.employee_id,
                name=emp.name,
                job_title=emp.job_title,
                department=emp.department,
                team=emp.team,
                availability_status=emp.availability_status.value if emp.availability_status else "available",
                skills_count=0
            ))

    return ProjectResponse(
        id=proj.id,
        project_id=proj.project_id,
        name=proj.name,
        description=proj.description,
        status=proj.status,
        start_date=proj.start_date,
        end_date=proj.end_date,
        department=proj.department,
        lead_id=proj.lead_id,
        required_skills=required_skills,
        team_members=members,
        created_at=proj.created_at,
        updated_at=proj.updated_at
    )


@app.patch("/api/projects/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, update: ProjectUpdate, db: Session = Depends(get_db)):
    """Update project."""
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(404, "Project not found")

    update_data = update.model_dump(exclude_unset=True)
    required_skills = update_data.pop("required_skills", None)

    for field, value in update_data.items():
        setattr(proj, field, value)

    if required_skills is not None:
        # Replace required skills
        db.execute(project_required_skills.delete().where(
            project_required_skills.c.project_id == project_id
        ))
        for rs in required_skills:
            skill = get_or_create_skill(db, rs.skill_name)
            db.execute(project_required_skills.insert().values(
                project_id=project_id,
                skill_id=skill.id,
                required_level=rs.required_level,
                is_critical=rs.is_critical
            ))

    proj.updated_at = datetime.utcnow()
    db.commit()
    return get_project(project_id, db)


# --- Skill Extraction ---
@app.post("/api/skills/extract", response_model=SkillExtractionResponse)
def extract_skills(request: SkillExtractionRequest):
    """Extract skills from unstructured text."""
    extracted = extract_skills_from_text(request.text, request.source_type)

    normalized = []
    for es in extracted:
        canonical, conf = normalize_skill_name(es.name)
        normalized.append({
            "canonical_name": canonical,
            "original_name": es.name,
            "confidence": round(conf * es.confidence, 2),
            "category": get_skill_category(canonical),
            "evidence": es.evidence,
            "context": es.context
        })

    return SkillExtractionResponse(
        extracted_skills=[{
            "name": es.name,
            "confidence": es.confidence,
            "evidence": es.evidence,
            "context": es.context
        } for es in extracted],
        normalized_skills=normalized
    )


# --- Project Intake (Natural Language → Skills) ---
@app.post("/api/projects/intake", response_model=ProjectIntakeResponse)
def project_intake(request: ProjectIntakeRequest):
    """Convert natural language project description to required skills."""
    extracted = extract_skills_from_text(request.description, "project_description")

    required_skills = []
    for es in extracted:
        canonical, conf = normalize_skill_name(es.name)
        # Higher required level for skills explicitly mentioned
        required_level = min(0.9, 0.6 + conf * 0.3)
        required_skills.append(ProjectSkillRequirement(
            skill_name=canonical,
            required_level=round(required_level, 1),
            is_critical=conf > 0.7
        ))

    return ProjectIntakeResponse(
        required_skills=required_skills,
        extracted_from=request.description[:200] + "..." if len(request.description) > 200 else request.description
    )


# --- Talent Matching ---
@app.post("/api/projects/{project_id}/match", response_model=ProjectMatchResponse)
def match_talent(project_id: int, db: Session = Depends(get_db)):
    """Find internal candidates for a project."""
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(404, "Project not found")

    # Get required skills
    req_skills = db.execute(
        project_required_skills.select().where(project_required_skills.c.project_id == project_id)
    ).fetchall()

    project_skills = []
    for row in req_skills:
        skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
        if skill:
            project_skills.append({
                "skill_name": skill.name,
                "required_level": row.required_level,
                "is_critical": row.is_critical
            })

    # Get all active employees
    employees = db.query(Employee).filter(Employee.is_active == True).all()

    candidates = []
    for emp in employees:
        # Build employee skills dict
        emp_skills_rows = db.execute(
            employee_skills.select().where(employee_skills.c.employee_id == emp.id)
        ).fetchall()

        emp_skills = {}
        emp_evidence = {}
        for row in emp_skills_rows:
            skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
            if skill:
                emp_skills[skill.name] = row.proficiency
                if skill.name not in emp_evidence:
                    emp_evidence[skill.name] = []
                if row.source_detail:
                    emp_evidence[skill.name].append({
                        "source_type": row.source_type.value if row.source_type else "self_report",
                        "source_detail": row.source_detail,
                        "proficiency": row.proficiency,
                        "verified": row.verified
                    })

        # Match
        match_result = match_employee_to_project(
            emp_skills,
            emp_evidence,
            emp.job_title or "",
            project_skills,
            emp.availability_status.value if emp.availability_status else "available"
        )

        # Train/move/hire recommendations
        all_missing = match_result["missing_critical"] + match_result["missing_nice_to_have"]
        train_move_hire = recommend_train_move_hire(all_missing, emp_skills)

        candidates.append(CandidateMatch(
            employee=EmployeeSummary(
                id=emp.id,
                employee_id=emp.employee_id,
                name=emp.name,
                job_title=emp.job_title,
                department=emp.department,
                team=emp.team,
                availability_status=emp.availability_status.value if emp.availability_status else "available",
                skills_count=len(emp_skills)
            ),
            overall_score=match_result["overall_score"],
            skill_matches=match_result["skill_matches"],
            missing_critical=match_result["missing_critical"],
            missing_nice_to_have=match_result["missing_nice_to_have"],
            hidden_talent_skills=match_result["hidden_talent_skills"],
            availability_match=match_result["availability_match"],
            train_move_hire=train_move_hire
        ))

    # Sort by overall score descending
    candidates.sort(key=lambda c: c.overall_score, reverse=True)

    # Summary stats
    total_roles = len(project_skills)
    filled_roles = sum(1 for c in candidates if c.overall_score > 0.7)
    hidden_talent_count = sum(1 for c in candidates if c.hidden_talent_skills)

    return ProjectMatchResponse(
        project_id=project_id,
        project_name=proj.name,
        candidates=candidates[:20],  # Top 20
        summary={
            "total_candidates": len(candidates),
            "roles_needed": total_roles,
            "roles_fillable_internally": filled_roles,
            "internal_fill_rate": round(filled_roles / total_roles * 100, 1) if total_roles > 0 else 0,
            "hidden_talent_found": hidden_talent_count,
            "hidden_talent_rate": round(hidden_talent_count / len(candidates) * 100, 1) if candidates else 0,
            "available_candidates": sum(1 for c in candidates if c.availability_match)
        }
    )


# --- Gap Analysis ---
@app.post("/api/analytics/gap-analysis", response_model=GapAnalysisResponse)
def gap_analysis(request: GapAnalysisRequest, db: Session = Depends(get_db)):
    """Analyze skill gaps for a team, department, or set of projects."""
    # Determine employees in scope
    emp_query = db.query(Employee).filter(Employee.is_active == True)
    if request.team_id:
        # Would need team mapping - simplified
        pass
    if request.department:
        emp_query = emp_query.filter(Employee.department == request.department)
    employees = emp_query.all()

    # Determine required skills from projects
    proj_query = db.query(Project)
    if request.project_ids:
        proj_query = proj_query.filter(Project.id.in_(request.project_ids))
    elif request.department:
        proj_query = proj_query.filter(Project.department == request.department)
    projects = proj_query.filter(Project.status.in_(["planning", "active"])).all()

    # Aggregate required skills
    required_skills = {}
    for proj in projects:
        req_rows = db.execute(
            project_required_skills.select().where(project_required_skills.c.project_id == proj.id)
        ).fetchall()
        for row in req_rows:
            skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
            if skill:
                key = skill.name
                if key not in required_skills or row.required_level > required_skills[key]["level"]:
                    required_skills[key] = {
                        "skill": skill.name,
                        "category": skill.category,
                        "level": row.required_level,
                        "critical": row.is_critical,
                        "projects": [proj.name]
                    }
                else:
                    required_skills[key]["projects"].append(proj.name)

    # Aggregate available skills
    available_skills = {}
    for emp in employees:
        emp_skills_rows = db.execute(
            employee_skills.select().where(employee_skills.c.employee_id == emp.id)
        ).fetchall()
        for row in emp_skills_rows:
            skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
            if skill:
                key = skill.name
                if key not in available_skills:
                    available_skills[key] = {
                        "skill": skill.name,
                        "category": skill.category,
                        "employees": [],
                        "max_proficiency": 0
                    }
                available_skills[key]["employees"].append({
                    "id": emp.id,
                    "name": emp.name,
                    "title": emp.job_title,
                    "proficiency": row.proficiency,
                    "availability": emp.availability_status.value if emp.availability_status else "available"
                })
                available_skills[key]["max_proficiency"] = max(
                    available_skills[key]["max_proficiency"], row.proficiency
                )

    # Calculate gaps
    gaps = []
    all_missing = []
    for skill_name, req in required_skills.items():
        avail = available_skills.get(skill_name)
        if not avail:
            gaps.append({
                "skill": skill_name,
                "category": req["category"],
                "required_level": req["level"],
                "available_level": 0,
                "gap": req["level"],
                "critical": req["critical"],
                "projects": req["projects"],
                "candidates": []
            })
            all_missing.append(skill_name)
        else:
            gap = max(0, req["level"] - avail["max_proficiency"])
            if gap > 0.15:
                # Find candidates who could fill
                candidates = sorted(
                    [e for e in avail["employees"] if e["proficiency"] >= req["level"] * 0.7],
                    key=lambda e: e["proficiency"],
                    reverse=True
                )[:5]
                gaps.append({
                    "skill": skill_name,
                    "category": req["category"],
                    "required_level": req["level"],
                    "available_level": avail["max_proficiency"],
                    "gap": round(gap, 2),
                    "critical": req["critical"],
                    "projects": req["projects"],
                    "candidates": candidates
                })
                all_missing.append(skill_name)

    # Train/move/hire for all gaps
    # Use aggregate employee skills
    all_emp_skills = {}
    for emp in employees:
        emp_skills_rows = db.execute(
            employee_skills.select().where(employee_skills.c.employee_id == emp.id)
        ).fetchall()
        for row in emp_skills_rows:
            skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
            if skill:
                all_emp_skills[skill.name] = max(all_emp_skills.get(skill.name, 0), row.proficiency)

    train_move_hire = recommend_train_move_hire(list(set(all_missing)), all_emp_skills)

    # Metrics
    total_roles = len(required_skills)
    fillable = total_roles - len([g for g in gaps if g["gap"] > 0.5])
    internal_fill_rate = round(fillable / total_roles * 100, 1) if total_roles > 0 else 0

    # Hidden talent rate
    hidden_count = 0
    total_matched = 0
    for emp in employees:
        emp_skills_rows = db.execute(
            employee_skills.select().where(employee_skills.c.employee_id == emp.id)
        ).fetchall()
        for row in emp_skills_rows:
            skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
            if skill and row.proficiency >= 0.5:
                total_matched += 1
                title = (emp.job_title or "").lower()
                skill_words = skill.name.lower().split()
                if not any(w in title for w in skill_words if len(w) > 3):
                    hidden_count += 1

    hidden_talent_rate = round(hidden_count / total_matched * 100, 1) if total_matched > 0 else 0

    return GapAnalysisResponse(
        skills_needed=[{
            "skill": v["skill"],
            "category": v["category"],
            "required_level": v["level"],
            "critical": v["critical"],
            "projects": v["projects"]
        } for v in required_skills.values()],
        skills_available=[{
            "skill": v["skill"],
            "category": v["category"],
            "max_proficiency": v["max_proficiency"],
            "employee_count": len(v["employees"])
        } for v in available_skills.values()],
        gaps=gaps,
        train_move_hire=train_move_hire,
        internal_fill_rate=internal_fill_rate,
        hidden_talent_rate=hidden_talent_rate
    )


# --- Dashboard ---
@app.get("/api/dashboard/metrics", response_model=DashboardMetrics)
def dashboard_metrics(db: Session = Depends(get_db)):
    """Get dashboard summary metrics."""
    total_employees = db.query(Employee).filter(Employee.is_active == True).count()
    total_skills = db.query(Skill).count()
    total_projects = db.query(Project).count()
    active_projects = db.query(Project).filter(Project.status.in_(["planning", "active"])).count()
    available_employees = db.query(Employee).filter(
        Employee.is_active == True,
        Employee.availability_status == AvailabilityStatus.AVAILABLE
    ).count()

    # Skills per employee
    skills_count = db.query(func.count(employee_skills.c.skill_id)).scalar()
    skills_per_employee = round(skills_count / total_employees, 1) if total_employees > 0 else 0

    # Departments
    departments = [d[0] for d in db.query(Employee.department).distinct().filter(Employee.department.isnot(None)).all()]

    # Top skills
    top_skills_rows = db.execute(
        "SELECT skill_id, COUNT(*) as cnt FROM employee_skills GROUP BY skill_id ORDER BY cnt DESC LIMIT 10"
    ).fetchall()
    top_skills = []
    for row in top_skills_rows:
        skill = db.query(Skill).filter(Skill.id == row.skill_id).first()
        if skill:
            top_skills.append({"skill": skill.name, "category": skill.category, "employees": row.cnt})

    return DashboardMetrics(
        total_employees=total_employees,
        total_skills=total_skills,
        total_projects=total_projects,
        skills_per_employee=skills_per_employee,
        active_projects=active_projects,
        available_employees=available_employees,
        departments=departments,
        top_skills=top_skills
    )


# --- Employee Self-Service ---
@app.get("/api/me/profile", response_model=EmployeeResponse)
def get_my_profile(employee_id: int = Query(...), db: Session = Depends(get_db)):
    """Employee views their own profile."""
    return get_employee(employee_id, db)


@app.post("/api/me/skills/{skill_id}/update")
def update_my_skill(
    skill_id: int,
    proficiency: float = Body(..., ge=0, le=1),
    evidence: str = Body(...),
    employee_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Employee updates their own skill proficiency with evidence."""
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(404, "Employee not found")

    skill = db.query(Skill).filter(Skill.id == skill_id).first()
    if not skill:
        raise HTTPException(404, "Skill not found")

    # Update or insert
    existing = db.execute(
        employee_skills.select().where(
            and_(
                employee_skills.c.employee_id == employee_id,
                employee_skills.c.skill_id == skill_id
            )
        )
    ).first()

    if existing:
        db.execute(
            employee_skills.update().where(
                and_(
                    employee_skills.c.employee_id == employee_id,
                    employee_skills.c.skill_id == skill_id
                )
            ).values(
                proficiency=proficiency,
                source_type=SkillSourceType.SELF_REPORT,
                source_detail=evidence,
                verified=False,
                last_updated=datetime.utcnow()
            )
        )
    else:
        db.execute(employee_skills.insert().values(
            employee_id=employee_id,
            skill_id=skill_id,
            proficiency=proficiency,
            source_type=SkillSourceType.SELF_REPORT,
            source_detail=evidence,
            verified=False
        ))

    db.commit()
    return {"success": True, "message": "Skill updated"}


# ============================================================
# Run
# ============================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)