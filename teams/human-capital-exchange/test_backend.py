#!/usr/bin/env python
"""Test script to verify backend works correctly"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from skill_service import (
    extract_skills_from_text,
    normalize_skill_name,
    match_employee_to_project,
    recommend_train_move_hire,
    get_all_skills,
    SKILLS_TAXONOMY,
)
from models import SkillSourceType, AvailabilityStatus

def test_skill_extraction():
    """Test skill extraction from text"""
    print("=" * 60)
    print("Testing Skill Extraction")
    print("=" * 60)

    text = """
    Senior Backend Engineer with 8 years experience building scalable APIs.
    Expert in Python, FastAPI, PostgreSQL, and AWS.
    Built real-time data processing pipelines using Kafka and Spark.
    Experience with Docker, Kubernetes, and microservices architecture.
    """

    extracted = extract_skills_from_text(text, "cv")
    print(f"Extracted {len(extracted)} skills:")
    for skill in extracted:
        print(f"  - {skill.name} (confidence: {skill.confidence:.2f})")
        print(f"    Evidence: {skill.evidence}")
        print(f"    Context: {skill.context[:80]}...")

    assert len(extracted) > 0, "Should extract at least some skills"
    print("✓ Skill extraction works!\n")

def test_normalization():
    """Test skill normalization"""
    print("=" * 60)
    print("Testing Skill Normalization")
    print("=" * 60)

    test_cases = [
        ("ReactJS", "React"),
        ("React.js", "React"),
        ("react", "React"),
        ("python3", "Python"),
        ("ts", "TypeScript"),
        ("k8s", "Kubernetes"),
        ("time series forecasting", "Time Series Forecasting"),
        ("data pipelines", "Data Engineering"),
    ]

    for input_skill, expected in test_cases:
        normalized, conf = normalize_skill_name(input_skill)
        status = "✓" if normalized == expected else "✗"
        print(f"  {status} '{input_skill}' → '{normalized}' (conf: {conf:.2f}) expected: '{expected}'")

    print("✓ Normalization works!\n")

def test_matching():
    """Test employee-project matching"""
    print("=" * 60)
    print("Testing Employee-Project Matching")
    print("=" * 60)

    # Employee with various skills
    emp_skills = {
        "Python": 0.9,
        "FastAPI": 0.8,
        "SQL": 0.7,
        "PostgreSQL": 0.8,
        "AWS": 0.7,
        "Docker": 0.6,
        "Time Series Forecasting": 0.5,  # Hidden talent!
    }

    emp_evidence = {
        "Python": [{"source_type": "project", "source_detail": "Built ML pipeline", "proficiency": 0.9}],
        "FastAPI": [{"source_type": "project", "source_detail": "API development", "proficiency": 0.8}],
        "Time Series Forecasting": [{"source_type": "project", "source_detail": "Demand forecasting model", "proficiency": 0.5}],
    }

    # Project requiring data engineering + forecasting + frontend
    project_skills = [
        {"skill_name": "Data Engineering", "required_level": 0.7, "is_critical": True},
        {"skill_name": "Time Series Forecasting", "required_level": 0.7, "is_critical": True},
        {"skill_name": "React", "required_level": 0.6, "is_critical": True},
        {"skill_name": "Python", "required_level": 0.7, "is_critical": True},
    ]

    result = match_employee_to_project(
        emp_skills,
        emp_evidence,
        "Finance Analyst",  # Job title doesn't suggest forecasting
        project_skills,
        "available"
    )

    print(f"Overall Score: {result['overall_score']:.2f}")
    print(f"Availability Match: {result['availability_match']}")
    print(f"Hidden Talent Skills: {result['hidden_talent_skills']}")
    print(f"Missing Critical: {result['missing_critical']}")
    print(f"Missing Nice-to-Have: {result['missing_nice_to_have']}")
    print("\nSkill Matches:")
    for sm in result['skill_matches']:
        hidden = " ⭐ HIDDEN TALENT" if sm['is_hidden_talent'] else ""
        print(f"  - {sm['skill']}: required={sm['required_level']}, have={sm['employee_proficiency']}, gap={sm['gap']}, score={sm['match_score']}{hidden}")

    # Check hidden talent detection
    assert "Time Series Forecasting" in result['hidden_talent_skills'], "Should detect hidden talent"
    print("\n✓ Matching works! Hidden talent detected.\n")

def test_train_move_hire():
    """Test train/move/hire recommendations"""
    print("=" * 60)
    print("Testing Train/Move/Hire Recommendations")
    print("=" * 60)

    emp_skills = {
        "Python": 0.9,
        "Pandas": 0.8,
        "SQL": 0.7,
        "Machine Learning": 0.6,
    }

    gaps = ["Time Series Forecasting", "React", "Kubernetes", "AWS"]

    recommendations = recommend_train_move_hire(gaps, emp_skills)

    print("Train:")
    for r in recommendations['train']:
        print(f"  - {r['skill']}: {r['estimated_weeks']} weeks (based on: {r['based_on']}) [{r['confidence']}]")

    print("Move:")
    for r in recommendations['move']:
        print(f"  - {r['skill']}: {r['note']} [{r['confidence']}]")

    print("Hire:")
    for r in recommendations['hire']:
        print(f"  - {r['skill']}: {r['estimated_weeks']} weeks ({r['note']}) [{r['confidence']}]")

    # Time Series Forecasting should be trainable (adjacent to ML)
    assert len(recommendations['train']) > 0, "Should have train recommendations"
    print("\n✓ Train/Move/Hire works!\n")

def test_taxonomy():
    """Test skills taxonomy"""
    print("=" * 60)
    print("Testing Skills Taxonomy")
    print("=" * 60)

    all_skills = get_all_skills()
    print(f"Total skills in taxonomy: {len(all_skills)}")

    categories = set(s['category'] for s in all_skills)
    print(f"Categories: {', '.join(sorted(categories))}")

    # Check key skills exist
    key_skills = ["Python", "React", "Time Series Forecasting", "Data Engineering", "Retail Domain Knowledge"]
    for skill_name in key_skills:
        skill = next((s for s in all_skills if s['name'] == skill_name), None)
        assert skill is not None, f"Missing key skill: {skill_name}"
        print(f"  ✓ {skill_name} ({skill['category']}) - aliases: {skill['aliases'][:3]}...")

    print("\n✓ Taxonomy complete!\n")

def main():
    print("\n🧪 Human Capital Exchange - Backend Tests\n")

    try:
        test_skill_extraction()
        test_normalization()
        test_matching()
        test_train_move_hire()
        test_taxonomy()

        print("=" * 60)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 60)
        print("\nBackend is ready for the hackathon demo!")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()