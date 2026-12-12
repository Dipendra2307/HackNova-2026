from sqlalchemy import (
    Column, Integer, String, Text, Float, ForeignKey, Table,
    DateTime, Boolean, Enum as SQLEnum, JSON
)
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import enum

Base = declarative_base()


class SkillSourceType(enum.Enum):
    CV = "cv"
    PROJECT = "project"
    CERTIFICATE = "certificate"
    SELF_REPORT = "self_report"
    MANAGER_REVIEW = "manager_review"
    EXTRACTED = "extracted"


class AvailabilityStatus(enum.Enum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    BOOKED = "booked"


# Association tables
employee_skills = Table(
    'employee_skills',
    Base.metadata,
    Column('employee_id', Integer, ForeignKey('employees.id'), primary_key=True),
    Column('skill_id', Integer, ForeignKey('skills.id'), primary_key=True),
    Column('proficiency', Float, default=0.0),  # 0.0 to 1.0
    Column('source_type', SQLEnum(SkillSourceType), default=SkillSourceType.SELF_REPORT),
    Column('source_detail', String(500)),  # e.g., "Project: E-commerce redesign", "Certificate: AWS Solutions Architect"
    Column('verified', Boolean, default=False),
    Column('last_updated', DateTime, default=datetime.utcnow),
)

project_required_skills = Table(
    'project_required_skills',
    Base.metadata,
    Column('project_id', Integer, ForeignKey('projects.id'), primary_key=True),
    Column('skill_id', Integer, ForeignKey('skills.id'), primary_key=True),
    Column('required_level', Float, default=0.7),  # Minimum proficiency needed
    Column('is_critical', Boolean, default=True),
)

employee_projects = Table(
    'employee_projects',
    Base.metadata,
    Column('employee_id', Integer, ForeignKey('employees.id'), primary_key=True),
    Column('project_id', Integer, ForeignKey('projects.id'), primary_key=True),
    Column('role', String(100)),
    Column('start_date', DateTime),
    Column('end_date', DateTime, nullable=True),
)


class Skill(Base):
    __tablename__ = 'skills'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, index=True, nullable=False)
    category = Column(String(100), index=True)  # e.g., "Programming", "Data Science", "Domain"
    aliases = Column(JSON, default=list)  # Alternative names: ["ReactJS", "React.js"]
    description = Column(Text, nullable=True)
    related_skills = Column(JSON, default=list)  # For adjacent skills feature
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    employees = relationship("Employee", secondary=employee_skills, back_populates="skills")
    projects = relationship("Project", secondary=project_required_skills, back_populates="required_skills")


class Employee(Base):
    __tablename__ = 'employees'

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String(50), unique=True, index=True, nullable=False)  # Company ID
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, index=True)
    job_title = Column(String(200))
    department = Column(String(100), index=True)
    team = Column(String(100), index=True)
    location = Column(String(100))
    hire_date = Column(DateTime)
    bio = Column(Text)  # Self-written summary
    cv_text = Column(Text)  # Raw CV/Resume text
    availability_status = Column(SQLEnum(AvailabilityStatus), default=AvailabilityStatus.AVAILABLE)
    availability_note = Column(String(500))
    availability_until = Column(DateTime, nullable=True)  # When current assignment ends
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    skills = relationship("Skill", secondary=employee_skills, back_populates="employees")
    project_history = relationship("Project", secondary=employee_projects, back_populates="team_members")


class Project(Base):
    __tablename__ = 'projects'

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(300), nullable=False)
    description = Column(Text)
    status = Column(String(50), default="planning")  # planning, active, completed, on_hold
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    department = Column(String(100))
    lead_id = Column(Integer, ForeignKey('employees.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    required_skills = relationship("Skill", secondary=project_required_skills, back_populates="projects")
    team_members = relationship("Employee", secondary=employee_projects, back_populates="project_history")
    lead = relationship("Employee", foreign_keys=[lead_id])


class SkillExtractionLog(Base):
    __tablename__ = 'skill_extraction_logs'

    id = Column(Integer, primary_key=True, index=True)
    source_type = Column(String(50))  # cv, project_description, work_summary
    source_text = Column(Text)
    extracted_skills = Column(JSON)  # List of {skill_name, confidence, evidence}
    normalized_skills = Column(JSON)  # After normalization
    created_at = Column(DateTime, default=datetime.utcnow)


class MatchResult(Base):
    __tablename__ = 'match_results'

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey('projects.id'))
    employee_id = Column(Integer, ForeignKey('employees.id'))
    skill_id = Column(Integer, ForeignKey('skills.id'))
    match_score = Column(Float)  # Overall match for this skill
    proficiency = Column(Float)
    required_level = Column(Float)
    gap = Column(Float)  # required - proficiency
    evidence = Column(JSON)  # List of evidence sources
    is_hidden_talent = Column(Boolean, default=False)  # Job title doesn't suggest this skill
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project")
    employee = relationship("Employee")
    skill = relationship("Skill")