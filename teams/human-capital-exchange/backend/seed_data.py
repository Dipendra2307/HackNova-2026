#!/usr/bin/env python
"""
Seed data for Human Capital Exchange - Nimbus Retail demo scenario.
Creates 60 fictional employees with diverse skills and a demo project.
"""
import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from database import engine, SessionLocal, init_db
from models import (
    Employee, Skill, Project, SkillSourceType, AvailabilityStatus,
    employee_skills, project_required_skills, employee_projects, Base
)
from skill_service import (
    normalize_skill_name, get_skill_category, SKILLS_TAXONOMY,
    calculate_proficiency_from_evidence
)

# Ensure tables exist
init_db()

db = SessionLocal()

try:
    # Clear existing data
    db.execute(employee_skills.delete())
    db.execute(project_required_skills.delete())
    db.execute(employee_projects.delete())
    db.execute(Employee.__table__.delete())
    db.execute(Project.__table__.delete())
    db.execute(Skill.__table__.delete())
    db.commit()
    print("Cleared existing data")

    # ============================================================
    # 1. Create Skills from Taxonomy
    # ============================================================
    skill_objects = {}
    for canonical_key, skill_def in SKILLS_TAXONOMY.items():
        skill = Skill(
            name=skill_def.canonical_name,
            category=skill_def.category,
            aliases=skill_def.aliases,
            description=f"Skill in {skill_def.category}",
            related_skills=skill_def.related_skills
        )
        db.add(skill)
        skill_objects[skill_def.canonical_name] = skill
    db.flush()
    print(f"Created {len(skill_objects)} skills")

    # ============================================================
    # 2. Create 60 Employees for Nimbus Retail
    # ============================================================

    # Employee templates with diverse backgrounds
    employee_templates = [
        # Engineering - Backend/Data
        {"employee_id": "EMP001", "name": "Sarah Chen", "job_title": "Senior Backend Engineer", "department": "Engineering", "team": "Platform", "location": "San Francisco",
         "bio": "8 years building scalable APIs and data pipelines. Expert in Python, FastAPI, PostgreSQL, and AWS. Led migration from monolith to microservices.",
         "cv_text": "Senior Backend Engineer with 8 years experience. Skills: Python, FastAPI, Django, PostgreSQL, SQL, AWS, Docker, Kubernetes, Redis, CI/CD, Microservices, System Design. Built real-time data processing pipeline handling 1M events/day. Migrated legacy monolith to microservices architecture.",
         "skills": ["Python", "FastAPI", "SQL", "PostgreSQL", "AWS", "Docker", "Kubernetes", "Redis", "Microservices", "System Design"]},

        {"employee_id": "EMP002", "name": "Marcus Johnson", "job_title": "Data Engineer", "department": "Engineering", "team": "Data Platform", "location": "New York",
         "bio": "Data engineer specializing in ETL pipelines, Airflow, Spark, and cloud data warehouses. Built the company's data lake.",
         "cv_text": "Data Engineer with 5 years experience. Skills: Data Engineering, Python, SQL, Apache Airflow, Apache Spark, Kafka, AWS, GCP, Snowflake, ETL, Data Pipelines, Data Modeling. Built enterprise data lake on AWS. Designed and maintained 200+ Airflow DAGs.",
         "skills": ["Data Engineering", "Python", "SQL", "Apache Airflow", "Apache Spark", "Kafka", "AWS", "Snowflake", "ETL", "Data Modeling"]},

        {"employee_id": "EMP003", "name": "Priya Patel", "job_title": "ML Engineer", "department": "Engineering", "team": "ML Platform", "location": "Seattle",
         "bio": "ML engineer with focus on production ML systems. Experience with TensorFlow, PyTorch, MLOps, and model deployment.",
         "cv_text": "ML Engineer with 4 years experience. Skills: Machine Learning, Python, TensorFlow, PyTorch, Scikit-learn, MLOps, MLflow, Docker, Kubernetes, AWS SageMaker, Time Series Forecasting, Prophet, ARIMA. Deployed forecasting models for demand prediction. Built feature store.",
         "skills": ["Machine Learning", "Python", "TensorFlow", "PyTorch", "MLOps", "Time Series Forecasting", "AWS", "Docker"]},

        {"employee_id": "EMP004", "name": "James Wilson", "job_title": "Backend Engineer", "department": "Engineering", "team": "Payments", "location": "Austin",
         "bio": "Backend engineer focused on payment systems, transaction processing, and financial integrations.",
         "cv_text": "Backend Engineer with 6 years experience. Skills: Java, Spring Boot, Python, SQL, PostgreSQL, Redis, Kafka, Docker, AWS, Microservices, Payment Systems, Stripe, Plaid. Built high-throughput payment processing system.",
         "skills": ["Java", "Spring Boot", "Python", "SQL", "PostgreSQL", "Redis", "Kafka", "Docker", "AWS", "Microservices"]},

        {"employee_id": "EMP005", "name": "Lisa Zhang", "job_title": "DevOps Engineer", "department": "Engineering", "team": "Infrastructure", "location": "Denver",
         "bio": "DevOps engineer automating infrastructure and CI/CD. Expert in Kubernetes, Terraform, and cloud platforms.",
         "cv_text": "DevOps Engineer with 5 years experience. Skills: Docker, Kubernetes, Terraform, AWS, GCP, CI/CD, Jenkins, GitLab CI, Prometheus, Grafana, Helm, Linux, Python, Bash. Manages 50+ Kubernetes clusters.",
         "skills": ["Docker", "Kubernetes", "Terraform", "AWS", "GCP", "CI/CD", "Prometheus", "Grafana", "Python", "Linux"]},

        # Engineering - Frontend
        {"employee_id": "EMP006", "name": "Alex Rivera", "job_title": "Senior Frontend Engineer", "department": "Engineering", "team": "Web", "location": "Los Angeles",
         "bio": "Frontend expert building responsive web apps. React, TypeScript, Next.js, and design systems advocate.",
         "cv_text": "Senior Frontend Engineer with 7 years experience. Skills: React, TypeScript, Next.js, JavaScript, HTML, CSS, Tailwind CSS, Redux, Jest, Cypress, Figma, Design Systems, Storybook. Led redesign of customer dashboard.",
         "skills": ["React", "TypeScript", "Next.js", "JavaScript", "Tailwind CSS", "Redux", "Figma", "Design Systems", "Jest", "Cypress"]},

        {"employee_id": "EMP007", "name": "Emma Thompson", "job_title": "Frontend Engineer", "department": "Engineering", "team": "Mobile", "location": "Chicago",
         "bio": "Frontend engineer with mobile and web experience. React Native, Expo, and cross-platform development.",
         "cv_text": "Frontend Engineer with 4 years experience. Skills: React, React Native, TypeScript, JavaScript, Expo, Redux, Jest, Detox, Figma, UI Design. Built iOS and Android apps with shared codebase.",
         "skills": ["React", "React Native", "TypeScript", "JavaScript", "Expo", "Redux", "Figma", "UI Design"]},

        {"employee_id": "EMP008", "name": "David Kim", "job_title": "Frontend Engineer", "department": "Engineering", "team": "Web", "location": "Boston",
         "bio": "Frontend engineer passionate about performance and accessibility. Vue.js, Nuxt, and web vitals expert.",
         "cv_text": "Frontend Engineer with 5 years experience. Skills: Vue.js, Nuxt.js, JavaScript, TypeScript, HTML, CSS, Vite, Pinia, Vitest, Playwright, Web Performance, Accessibility, Figma. Improved Lighthouse scores by 40%.",
         "skills": ["Vue.js", "Nuxt.js", "JavaScript", "TypeScript", "Vite", "Pinia", "Web Performance", "Accessibility", "Figma"]},

        # Data Science / Analytics
        {"employee_id": "EMP009", "name": "Rachel Green", "job_title": "Data Scientist", "department": "Data & Analytics", "team": "Consumer Insights", "location": "San Francisco",
         "bio": "Data scientist focused on customer analytics, segmentation, and predictive modeling. Python, SQL, and statistical modeling expert.",
         "cv_text": "Data Scientist with 5 years experience. Skills: Python, SQL, Pandas, NumPy, Scikit-learn, Machine Learning, Statistics, A/B Testing, Tableau, Power BI, Customer Analytics, Segmentation, Predictive Modeling. Built churn prediction model.",
         "skills": ["Python", "SQL", "Pandas", "Machine Learning", "Statistics", "A/B Testing", "Tableau", "Power BI", "Customer Analytics"]},

        {"employee_id": "EMP010", "name": "Michael Brown", "job_title": "Senior Data Analyst", "department": "Data & Analytics", "team": "Business Intelligence", "location": "New York",
         "bio": "Senior analyst building dashboards and reports. Expert in SQL, Tableau, Power BI, and business metrics.",
         "cv_text": "Senior Data Analyst with 6 years experience. Skills: SQL, Tableau, Power BI, Excel, Python, DAX, Data Modeling, Dashboarding, Business Intelligence, ETL. Built executive dashboards for 200+ users.",
         "skills": ["SQL", "Tableau", "Power BI", "Excel", "Python", "DAX", "Data Modeling", "Dashboarding", "Business Intelligence"]},

        # Finance - Hidden talent for forecasting
        {"employee_id": "EMP011", "name": "Jennifer Adams", "job_title": "Finance Analyst", "department": "Finance", "team": "FP&A", "location": "Chicago",
         "bio": "Finance analyst with strong quantitative background. Built forecasting models in Python for budget planning.",
         "cv_text": "Finance Analyst with 4 years experience. Skills: Finance, Financial Analysis, Financial Modeling, Excel, Python, Pandas, SQL, Time Series Forecasting, Prophet, Budgeting, Forecasting, Power BI. Built demand forecasting model for retail planning using Prophet. Automated monthly forecasting process.",
         "skills": ["Finance", "Excel", "Python", "Pandas", "SQL", "Time Series Forecasting", "Prophet", "Financial Modeling", "Power BI"]},

        {"employee_id": "EMP012", "name": "Robert Taylor", "job_title": "Senior Financial Analyst", "department": "Finance", "team": "Corporate Finance", "location": "New York",
         "bio": "Corporate finance expert with modeling and valuation experience. Uses Python for advanced analysis.",
         "cv_text": "Senior Financial Analyst with 7 years experience. Skills: Finance, Financial Modeling, Valuation, Excel, Python, SQL, Power BI, Forecasting, Budgeting, M&A Analysis. Built three-statement models and DCF valuations.",
         "skills": ["Finance", "Financial Modeling", "Excel", "Python", "SQL", "Power BI", "Forecasting"]},

        {"employee_id": "EMP013", "name": "Amanda White", "job_title": "Treasury Analyst", "department": "Finance", "team": "Treasury", "location": "San Francisco",
         "bio": "Treasury analyst managing cash forecasting and risk. Strong Excel and SQL skills.",
         "cv_text": "Treasury Analyst with 3 years experience. Skills: Finance, Cash Management, Forecasting, Excel, SQL, Python, Risk Management, Banking. Built 13-week cash flow forecasting model.",
         "skills": ["Finance", "Excel", "SQL", "Python", "Forecasting", "Risk Management"]},

        # Retail/Domain - Hidden talent for retail knowledge
        {"employee_id": "EMP014", "name": "Christopher Lee", "job_title": "Store Operations Manager", "department": "Retail Operations", "team": "West Region", "location": "Los Angeles",
         "bio": "Former store manager with deep retail domain knowledge. Understands merchandising, inventory, and customer behavior.",
         "cv_text": "Store Operations Manager with 8 years retail experience. Skills: Retail Domain Knowledge, Merchandising, Inventory Management, Supply Chain, POS Systems, Store Operations, Team Leadership, Customer Service, Sales Analysis. Managed 50+ person store with $10M annual revenue.",
         "skills": ["Retail Domain Knowledge", "Merchandising", "Inventory Management", "Supply Chain", "POS Systems", "Leadership", "Sales Analysis"]},

        {"employee_id": "EMP015", "name": "Nicole Harris", "job_title": "E-commerce Category Manager", "department": "Retail Operations", "team": "Digital", "location": "Seattle",
         "bio": "Category manager for online retail. Expert in product assortment, pricing, and digital merchandising.",
         "cv_text": "E-commerce Category Manager with 5 years experience. Skills: Retail Domain Knowledge, E-commerce, Merchandising, Pricing Strategy, Product Assortment, Digital Marketing, Google Analytics, SQL, A/B Testing, Customer Analytics. Grew category revenue 35% YoY.",
         "skills": ["Retail Domain Knowledge", "E-commerce", "Merchandising", "Pricing Strategy", "SQL", "A/B Testing", "Customer Analytics", "Google Analytics"]},

        {"employee_id": "EMP016", "name": "Daniel Clark", "job_title": "Supply Chain Analyst", "department": "Retail Operations", "team": "Supply Chain", "location": "Denver",
         "bio": "Supply chain analyst optimizing inventory and logistics. Experience with demand planning and forecasting.",
         "cv_text": "Supply Chain Analyst with 4 years experience. Skills: Supply Chain, Inventory Management, Demand Planning, Forecasting, SQL, Python, Excel, SAP, Logistics, Data Analysis. Reduced stockouts by 25% through better demand forecasting.",
         "skills": ["Supply Chain", "Inventory Management", "Demand Planning", "Forecasting", "SQL", "Python", "Excel", "SAP"]},

        # Product / Design
        {"employee_id": "EMP017", "name": "Michelle Lewis", "job_title": "Product Manager", "department": "Product", "team": "Consumer Products", "location": "San Francisco",
         "bio": "Product manager with technical background. Led data products and platform initiatives.",
         "cv_text": "Product Manager with 6 years experience. Skills: Product Management, Project Management, Agile, Scrum, Jira, SQL, Python, Data Analysis, User Research, Roadmapping, Stakeholder Management. Launched ML-powered recommendation engine.",
         "skills": ["Product Management", "Project Management", "Agile", "Scrum", "Jira", "SQL", "Python", "Data Analysis", "User Research"]},

        {"employee_id": "EMP018", "name": "Kevin Walker", "job_title": "Senior Product Designer", "department": "Product", "team": "Design", "location": "New York",
         "bio": "Product designer focusing on complex B2B tools. Figma, design systems, and prototyping expert.",
         "cv_text": "Senior Product Designer with 7 years experience. Skills: UI Design, UX Design, Figma, Prototyping, Design Systems, User Research, Usability Testing, HTML, CSS, Accessibility. Designed design system used by 50+ designers.",
         "skills": ["UI Design", "UX Design", "Figma", "Prototyping", "Design Systems", "User Research", "Usability Testing", "Accessibility"]},

        {"employee_id": "EMP019", "name": "Stephanie Hall", "job_title": "UX Researcher", "department": "Product", "team": "Design", "location": "Austin",
         "bio": "UX researcher specializing in quantitative and qualitative methods. Surveys, interviews, and usability testing.",
         "cv_text": "UX Researcher with 5 years experience. Skills: UX Design, User Research, Usability Testing, Surveys, Interviews, Quantitative Analysis, Qualitative Analysis, Statistics, Figma, Miro. Conducted 200+ user interviews.",
         "skills": ["UX Design", "User Research", "Usability Testing", "Statistics", "Figma", "Qualitative Analysis", "Quantitative Analysis"]},

        # Marketing / Sales
        {"employee_id": "EMP020", "name": "Ryan Allen", "job_title": "Marketing Analyst", "department": "Marketing", "team": "Growth", "location": "Chicago",
         "bio": "Marketing analyst with strong data skills. Attribution modeling, cohort analysis, and campaign optimization.",
         "cv_text": "Marketing Analyst with 4 years experience. Skills: Marketing Analytics, SQL, Python, Pandas, Tableau, Google Analytics, Attribution Modeling, Cohort Analysis, A/B Testing, Campaign Optimization. Improved CAC by 20%.",
         "skills": ["Marketing Analytics", "SQL", "Python", "Pandas", "Tableau", "Google Analytics", "Attribution Modeling", "A/B Testing"]},

        # More employees to reach 60...
        {"employee_id": "EMP021", "name": "Laura Young", "job_title": "Backend Engineer", "department": "Engineering", "team": "Platform", "location": "San Francisco",
         "bio": "Backend engineer with Go and Python experience. Cloud-native development.",
         "cv_text": "Backend Engineer with 4 years experience. Skills: Go, Python, SQL, PostgreSQL, Docker, Kubernetes, AWS, gRPC, Microservices, CI/CD. Built high-performance APIs in Go.",
         "skills": ["Go", "Python", "SQL", "PostgreSQL", "Docker", "Kubernetes", "AWS", "Microservices"]},

        {"employee_id": "EMP022", "name": "Thomas King", "job_title": "Data Engineer", "department": "Engineering", "team": "Data Platform", "location": "New York",
         "bio": "Data engineer focused on streaming data and real-time analytics. Kafka, Flink, and cloud platforms.",
         "cv_text": "Data Engineer with 5 years experience. Skills: Data Engineering, Java, Scala, Kafka, Flink, Spark, SQL, AWS, GCP, Real-time Analytics, Data Pipelines. Built real-time fraud detection pipeline.",
         "skills": ["Data Engineering", "Java", "Scala", "Kafka", "Flink", "Spark", "SQL", "AWS", "Real-time Analytics"]},

        {"employee_id": "EMP023", "name": "Patricia Wright", "job_title": "ML Engineer", "department": "Engineering", "team": "ML Platform", "location": "Seattle",
         "bio": "ML engineer specializing in NLP and recommendation systems. Production ML experience.",
         "cv_text": "ML Engineer with 4 years experience. Skills: Machine Learning, Python, PyTorch, Transformers, Hugging Face, NLP, Recommendation Systems, MLOps, Docker, Kubernetes, AWS. Deployed BERT-based classification models.",
         "skills": ["Machine Learning", "Python", "PyTorch", "NLP", "Recommendation Systems", "MLOps", "Docker", "Kubernetes", "AWS"]},

        {"employee_id": "EMP024", "name": "Gary Lopez", "job_title": "Frontend Engineer", "department": "Engineering", "team": "Web", "location": "Los Angeles",
         "bio": "Frontend engineer with Svelte and modern tooling experience. Performance focused.",
         "cv_text": "Frontend Engineer with 3 years experience. Skills: Svelte, SvelteKit, TypeScript, JavaScript, Vite, Vitest, Playwright, Tailwind CSS, Web Performance. Migrated legacy app to SvelteKit.",
         "skills": ["Svelte", "SvelteKit", "TypeScript", "JavaScript", "Vite", "Tailwind CSS", "Web Performance"]},

        {"employee_id": "EMP025", "name": "Karen Hill", "job_title": "DevOps Engineer", "department": "Engineering", "team": "Infrastructure", "location": "Denver",
         "bio": "DevOps engineer with GitOps and ArgoCD experience. Platform engineering focus.",
         "cv_text": "DevOps Engineer with 4 years experience. Skills: Docker, Kubernetes, ArgoCD, GitOps, Terraform, AWS, Helm, Prometheus, Grafana, Python, Go. Implemented GitOps workflow for 30 microservices.",
         "skills": ["Docker", "Kubernetes", "ArgoCD", "GitOps", "Terraform", "AWS", "Helm", "Prometheus", "Grafana", "Python", "Go"]},

        {"employee_id": "EMP026", "name": "Scott Green", "job_title": "Data Scientist", "department": "Data & Analytics", "team": "Consumer Insights", "location": "San Francisco",
         "bio": "Data scientist with experimentation and causal inference focus. Bayesian methods expert.",
         "cv_text": "Data Scientist with 5 years experience. Skills: Machine Learning, Python, Statistics, Bayesian Statistics, PyMC, Causal Inference, Experimentation, A/B Testing, SQL, Pandas. Designed 50+ experiments.",
         "skills": ["Machine Learning", "Python", "Statistics", "Bayesian Statistics", "Causal Inference", "Experimentation", "A/B Testing", "SQL"]},

        {"employee_id": "EMP027", "name": "Nancy Adams", "job_title": "Business Analyst", "department": "Data & Analytics", "team": "Business Intelligence", "location": "Chicago",
         "bio": "Business analyst bridging business and data. Requirements gathering and dashboard design.",
         "cv_text": "Business Analyst with 6 years experience. Skills: Business Analysis, SQL, Tableau, Power BI, Excel, Requirements Gathering, Process Modeling, Jira, Confluence, Stakeholder Management. Defined requirements for data platform.",
         "skills": ["Business Analysis", "SQL", "Tableau", "Power BI", "Excel", "Requirements Gathering", "Stakeholder Management"]},

        {"employee_id": "EMP028", "name": "Paul Baker", "job_title": "Finance Manager", "department": "Finance", "team": "FP&A", "location": "New York",
         "bio": "Finance manager leading FP&A team. Strategic planning and forecasting.",
         "cv_text": "Finance Manager with 8 years experience. Skills: Finance, Financial Planning, FP&A, Forecasting, Budgeting, Excel, Power BI, Python, SQL, Team Leadership, Strategic Planning. Manages $500M budget.",
         "skills": ["Finance", "Financial Planning", "Forecasting", "Budgeting", "Excel", "Power BI", "Python", "SQL", "Leadership", "Strategic Planning"]},

        {"employee_id": "EMP029", "name": "Linda Gonzalez", "job_title": "Accountant", "department": "Finance", "team": "Accounting", "location": "San Francisco",
         "bio": "Accountant with automation focus. Uses Python to automate reconciliations and reporting.",
         "cv_text": "Accountant with 5 years experience. Skills: Accounting, Excel, Python, SQL, Automation, Financial Reporting, Reconciliation, GAAP, NetSuite, Process Improvement. Automated month-end close reducing time by 40%.",
         "skills": ["Accounting", "Excel", "Python", "SQL", "Automation", "Financial Reporting", "NetSuite"]},

        {"employee_id": "EMP030", "name": "Mark Nelson", "job_title": "Retail Store Manager", "department": "Retail Operations", "team": "East Region", "location": "Boston",
         "bio": "Store manager with hands-on retail experience. Inventory, staffing, and customer experience.",
         "cv_text": "Retail Store Manager with 7 years experience. Skills: Retail Domain Knowledge, Store Operations, Team Leadership, Inventory Management, Customer Service, POS Systems, Sales Coaching, Loss Prevention, Scheduling. Top 5% store nationally.",
         "skills": ["Retail Domain Knowledge", "Store Operations", "Leadership", "Inventory Management", "Customer Service", "POS Systems", "Sales Coaching"]},

        {"employee_id": "EMP031", "name": "Elizabeth Carter", "job_title": "Merchandise Planner", "department": "Retail Operations", "team": "Planning", "location": "Seattle",
         "bio": "Merchandise planner optimizing assortment and inventory. Demand forecasting and allocation.",
         "cv_text": "Merchandise Planner with 4 years experience. Skills: Retail Domain Knowledge, Merchandising, Demand Planning, Inventory Allocation, Forecasting, Excel, SQL, Python, SAP, Assortment Planning. Improved sell-through by 15%.",
         "skills": ["Retail Domain Knowledge", "Merchandising", "Demand Planning", "Inventory Allocation", "Forecasting", "Excel", "SQL", "Python", "SAP"]},

        {"employee_id": "EMP032", "name": "Brian Mitchell", "job_title": "Logistics Coordinator", "department": "Retail Operations", "team": "Supply Chain", "location": "Denver",
         "bio": "Logistics coordinator managing distribution and fulfillment. Warehouse systems and transportation.",
         "cv_text": "Logistics Coordinator with 5 years experience. Skills: Supply Chain, Logistics, Warehouse Management, Transportation, Inventory Management, SAP, Excel, SQL, Process Improvement. Manages 200+ shipments/week.",
         "skills": ["Supply Chain", "Logistics", "Warehouse Management", "Transportation", "Inventory Management", "SAP", "Excel", "SQL"]},

        {"employee_id": "EMP033", "name": "Jennifer Perez", "job_title": "Product Manager", "department": "Product", "team": "Platform", "location": "San Francisco",
         "bio": "Technical product manager for developer platforms. APIs, SDKs, and developer experience.",
         "cv_text": "Product Manager with 5 years experience. Skills: Product Management, Project Management, Agile, APIs, SDKs, Developer Experience, SQL, Python, Technical Writing, Stakeholder Management. Launched public API program.",
         "skills": ["Product Management", "Project Management", "Agile", "APIs", "Developer Experience", "SQL", "Python", "Technical Writing"]},

        {"employee_id": "EMP034", "name": "William Roberts", "job_title": "Product Designer", "department": "Product", "team": "Design", "location": "New York",
         "bio": "Product designer with design systems and accessibility focus. Figma and prototyping.",
         "cv_text": "Product Designer with 4 years experience. Skills: UI Design, UX Design, Figma, Design Systems, Prototyping, Accessibility, HTML, CSS, User Research, Design Tokens. Contributed to open source design system.",
         "skills": ["UI Design", "UX Design", "Figma", "Design Systems", "Prototyping", "Accessibility", "HTML", "CSS"]},

        {"employee_id": "EMP035", "name": "Mary Turner", "job_title": "UX Writer", "department": "Product", "team": "Design", "location": "Austin",
         "bio": "UX writer creating clear product copy. Content strategy and design systems.",
         "cv_text": "UX Writer with 3 years experience. Skills: UX Writing, Content Strategy, Content Design, Design Systems, Figma, User Research, Information Architecture, Localization. Defined voice and tone guidelines.",
         "skills": ["UX Writing", "Content Strategy", "Content Design", "Design Systems", "Figma", "Information Architecture"]},

        {"employee_id": "EMP036", "name": "David Phillips", "job_title": "Growth Marketing Manager", "department": "Marketing", "team": "Growth", "location": "Chicago",
         "bio": "Growth marketer with experimentation and data-driven approach. Channel optimization.",
         "cv_text": "Growth Marketing Manager with 5 years experience. Skills: Growth Marketing, Digital Marketing, A/B Testing, SQL, Python, Google Analytics, Mixpanel, Attribution, Channel Optimization, Experimentation. Scaled paid acquisition 3x.",
         "skills": ["Growth Marketing", "Digital Marketing", "A/B Testing", "SQL", "Python", "Google Analytics", "Mixpanel", "Attribution"]},

        {"employee_id": "EMP037", "name": "Sarah Campbell", "job_title": "Brand Designer", "department": "Marketing", "team": "Creative", "location": "Los Angeles",
         "bio": "Brand designer creating visual identity and marketing assets. Figma, Illustrator, motion design.",
         "cv_text": "Brand Designer with 4 years experience. Skills: Brand Design, Graphic Design, Figma, Adobe Illustrator, Adobe Photoshop, Motion Design, After Effects, Typography, Design Systems. Rebranded company visual identity.",
         "skills": ["Brand Design", "Graphic Design", "Figma", "Adobe Illustrator", "Adobe Photoshop", "Motion Design", "Typography"]},

        {"employee_id": "EMP038", "name": "James Parker", "job_title": "Sales Engineer", "department": "Sales", "team": "Enterprise", "location": "San Francisco",
         "bio": "Sales engineer with technical background. Demos, POCs, and technical discovery.",
         "cv_text": "Sales Engineer with 5 years experience. Skills: Sales Engineering, Technical Demos, Proof of Concept, Python, SQL, APIs, Cloud Architecture, AWS, Presentation, Stakeholder Management. Closed $5M in ARR.",
         "skills": ["Sales Engineering", "Technical Demos", "Python", "SQL", "APIs", "AWS", "Presentation", "Stakeholder Management"]},

        {"employee_id": "EMP039", "name": "Linda Evans", "job_title": "Customer Success Manager", "department": "Customer Success", "team": "Enterprise", "location": "New York",
         "bio": "Customer success manager driving adoption and retention. Data-driven health scoring.",
         "cv_text": "Customer Success Manager with 6 years experience. Skills: Customer Success, Account Management, Health Scoring, SQL, Tableau, Python, Renewal Management, Upsell, Stakeholder Management, Onboarding. 95% gross retention.",
         "skills": ["Customer Success", "Account Management", "Health Scoring", "SQL", "Tableau", "Python", "Renewal Management", "Stakeholder Management"]},

        {"employee_id": "EMP040", "name": "Robert Edwards", "job_title": "Technical Writer", "department": "Engineering", "team": "Platform", "location": "Seattle",
         "bio": "Technical writer creating developer documentation. OpenAPI, markdown, and docs-as-code.",
         "cv_text": "Technical Writer with 4 years experience. Skills: Technical Writing, API Documentation, OpenAPI, Markdown, Git, CI/CD, Developer Experience, Python, JavaScript, Information Architecture. Maintains public API docs.",
         "skills": ["Technical Writing", "API Documentation", "OpenAPI", "Markdown", "Git", "CI/CD", "Developer Experience", "Python"]},

        # Additional employees to reach 60
        {"employee_id": "EMP041", "name": "Patricia Collins", "job_title": "QA Engineer", "department": "Engineering", "team": "Platform", "location": "Austin",
         "bio": "QA engineer with automation focus. Cypress, Playwright, and test strategy.",
         "cv_text": "QA Engineer with 5 years experience. Skills: QA Automation, Cypress, Playwright, Python, JavaScript, Test Strategy, CI/CD, GitHub Actions, API Testing, Performance Testing. Reduced regression bugs by 60%.",
         "skills": ["QA Automation", "Cypress", "Playwright", "Python", "JavaScript", "Test Strategy", "CI/CD", "API Testing"]},

        {"employee_id": "EMP042", "name": "Michael Stewart", "job_title": "Site Reliability Engineer", "department": "Engineering", "team": "Infrastructure", "location": "Denver",
         "bio": "SRE with incident response and observability focus. SLOs, error budgets, and chaos engineering.",
         "cv_text": "Site Reliability Engineer with 5 years experience. Skills: SRE, Observability, Prometheus, Grafana, Alerting, Incident Response, Chaos Engineering, Python, Go, Kubernetes, AWS, SLOs. Defined SLOs for 20 services.",
         "skills": ["SRE", "Observability", "Prometheus", "Grafana", "Alerting", "Incident Response", "Chaos Engineering", "Python", "Go", "Kubernetes", "AWS"]},

        {"employee_id": "EMP043", "name": "Barbara Sanchez", "job_title": "Data Governance Analyst", "department": "Data & Analytics", "team": "Data Platform", "location": "San Francisco",
         "bio": "Data governance analyst ensuring data quality and compliance. Data cataloging and lineage.",
         "cv_text": "Data Governance Analyst with 4 years experience. Skills: Data Governance, Data Quality, Data Catalog, Data Lineage, SQL, Python, Collibra, Atlan, Compliance, GDPR, Data Stewardship. Implemented data catalog for 500+ tables.",
         "skills": ["Data Governance", "Data Quality", "Data Catalog", "Data Lineage", "SQL", "Python", "Compliance", "GDPR"]},

        {"employee_id": "EMP044", "name": "Joseph Morris", "job_title": "Financial Planning Analyst", "department": "Finance", "team": "FP&A", "location": "Chicago",
         "bio": "FP&A analyst with driver-based planning and scenario modeling. Anaplan and Python.",
         "cv_text": "Financial Planning Analyst with 3 years experience. Skills: Finance, FP&A, Driver-based Planning, Scenario Modeling, Anaplan, Excel, Python, SQL, Forecasting, Budgeting. Built driver-based model for 10 business units.",
         "skills": ["Finance", "FP&A", "Driver-based Planning", "Scenario Modeling", "Anaplan", "Excel", "Python", "SQL", "Forecasting"]},

        {"employee_id": "EMP045", "name": "Jessica Rogers", "job_title": "Tax Analyst", "department": "Finance", "team": "Tax", "location": "New York",
         "bio": "Tax analyst with provision and compliance experience. Automation of tax workflows.",
         "cv_text": "Tax Analyst with 4 years experience. Skills: Tax, Tax Compliance, Tax Provision, Excel, Python, SQL, Automation, GAAP, ASC 740, International Tax. Automated tax provision workbook.",
         "skills": ["Tax", "Tax Compliance", "Excel", "Python", "SQL", "Automation", "GAAP"]},

        {"employee_id": "EMP046", "name": "Christopher Reed", "job_title": "Inventory Analyst", "department": "Retail Operations", "team": "Planning", "location": "Seattle",
         "bio": "Inventory analyst optimizing stock levels across channels. Safety stock and reorder points.",
         "cv_text": "Inventory Analyst with 3 years experience. Skills: Inventory Management, Demand Forecasting, Safety Stock, Reorder Points, Excel, SQL, Python, SAP, Statistical Analysis, Supply Chain. Reduced excess inventory by 20%.",
         "skills": ["Inventory Management", "Demand Forecasting", "Safety Stock", "Excel", "SQL", "Python", "SAP", "Statistical Analysis"]},

        {"employee_id": "EMP047", "name": "Amanda Cook", "job_title": "Visual Merchandiser", "department": "Retail Operations", "team": "Stores", "location": "Los Angeles",
         "bio": "Visual merchandiser creating in-store experiences. Planograms and fixture design.",
         "cv_text": "Visual Merchandiser with 5 years experience. Skills: Visual Merchandising, Planograms, Fixture Design, Retail Domain Knowledge, Adobe Creative Suite, Space Planning, Store Layout, Customer Experience. Designed 50+ store layouts.",
         "skills": ["Visual Merchandising", "Planograms", "Retail Domain Knowledge", "Adobe Creative Suite", "Space Planning", "Customer Experience"]},

        {"employee_id": "EMP048", "name": "Steven Morgan", "job_title": "Procurement Specialist", "department": "Retail Operations", "team": "Supply Chain", "location": "Denver",
         "bio": "Procurement specialist managing vendor relationships and sourcing. Contract negotiation.",
         "cv_text": "Procurement Specialist with 4 years experience. Skills: Procurement, Vendor Management, Sourcing, Contract Negotiation, SAP, Excel, SQL, Cost Analysis, Supplier Diversity, Risk Management. Saved $2M through renegotiation.",
         "skills": ["Procurement", "Vendor Management", "Sourcing", "Contract Negotiation", "SAP", "Excel", "SQL", "Cost Analysis"]},

        {"employee_id": "EMP049", "name": "Melissa Bell", "job_title": "Technical Program Manager", "department": "Engineering", "team": "Platform", "location": "San Francisco",
         "bio": "Technical PM managing cross-functional programs. Agile, risk management, and stakeholder communication.",
         "cv_text": "Technical Program Manager with 6 years experience. Skills: Program Management, Project Management, Agile, Scrum, Risk Management, Stakeholder Communication, Jira, Confluence, Technical Background, Python, SQL. Delivered $10M platform migration.",
         "skills": ["Program Management", "Project Management", "Agile", "Scrum", "Risk Management", "Stakeholder Communication", "Jira", "Python", "SQL"]},

        {"employee_id": "EMP050", "name": "Kevin Murphy", "job_title": "Engineering Manager", "department": "Engineering", "team": "Web", "location": "New York",
         "bio": "Engineering manager leading frontend and full-stack teams. People management and technical strategy.",
         "cv_text": "Engineering Manager with 8 years experience. Skills: Engineering Management, Leadership, Team Building, Technical Strategy, React, TypeScript, Python, System Design, Agile, Hiring, Performance Management. Manages 15 engineers.",
         "skills": ["Engineering Management", "Leadership", "React", "TypeScript", "Python", "System Design", "Agile", "Hiring", "Performance Management"]},

        {"employee_id": "EMP051", "name": "Kimberly Bailey", "job_title": "Data Science Manager", "department": "Data & Analytics", "team": "Consumer Insights", "location": "Chicago",
         "bio": "Data science manager building ML platform and team. MLOps and model governance.",
         "cv_text": "Data Science Manager with 7 years experience. Skills: Data Science Management, Machine Learning, MLOps, Model Governance, Python, Leadership, Team Building, Strategic Planning, AWS, Kubernetes. Built ML platform from scratch.",
         "skills": ["Data Science Management", "Machine Learning", "MLOps", "Model Governance", "Python", "Leadership", "Strategic Planning", "AWS", "Kubernetes"]},

        {"employee_id": "EMP052", "name": "Andrew Rivera", "job_title": "Analytics Engineer", "department": "Data & Analytics", "team": "Data Platform", "location": "San Francisco",
         "bio": "Analytics engineer building dbt models and data transformations. SQL, dbt, and data modeling.",
         "cv_text": "Analytics Engineer with 4 years experience. Skills: Analytics Engineering, dbt, SQL, Data Modeling, Data Testing, Snowflake, BigQuery, Git, CI/CD, Python, Documentation. Maintains 200+ dbt models.",
         "skills": ["Analytics Engineering", "dbt", "SQL", "Data Modeling", "Data Testing", "Snowflake", "BigQuery", "Git", "CI/CD", "Python"]},

        {"employee_id": "EMP053", "name": "Angela Cooper", "job_title": "People Analytics Analyst", "department": "HR", "team": "People Analytics", "location": "Seattle",
         "bio": "People analytics analyst measuring employee engagement and retention. Survey design and statistical analysis.",
         "cv_text": "People Analytics Analyst with 3 years experience. Skills: People Analytics, HR Analytics, Survey Design, Statistics, SQL, Python, Tableau, R, Employee Engagement, Retention Analysis, Predictive Modeling. Predicted attrition with 85% accuracy.",
         "skills": ["People Analytics", "HR Analytics", "Survey Design", "Statistics", "SQL", "Python", "Tableau", "R", "Predictive Modeling"]},

        {"employee_id": "EMP054", "name": "Matthew Richardson", "job_title": "Learning & Development Specialist", "department": "HR", "team": "L&D", "location": "Austin",
         "bio": "L&D specialist designing technical training programs. Curriculum design and e-learning.",
         "cv_text": "Learning & Development Specialist with 4 years experience. Skills: Learning & Development, Curriculum Design, E-learning, Instructional Design, Articulate, Training Delivery, Needs Assessment, Python, SQL, Program Evaluation. Designed data literacy program for 200 employees.",
         "skills": ["Learning & Development", "Curriculum Design", "E-learning", "Instructional Design", "Training Delivery", "Python", "SQL", "Program Evaluation"]},

        {"employee_id": "EMP055", "name": "Deborah Cox", "job_title": "Talent Acquisition Partner", "department": "HR", "team": "Recruiting", "location": "Denver",
         "bio": "Technical recruiter sourcing engineering and data talent. Full-cycle recruiting.",
         "cv_text": "Talent Acquisition Partner with 5 years experience. Skills: Talent Acquisition, Technical Recruiting, Sourcing, Boolean Search, LinkedIn Recruiter, ATS, Interviewing, Employer Branding, Stakeholder Management, Diversity Hiring. Hired 50+ engineers.",
         "skills": ["Talent Acquisition", "Technical Recruiting", "Sourcing", "Boolean Search", "Interviewing", "Stakeholder Management", "Diversity Hiring"]},

        {"employee_id": "EMP056", "name": "Gary Howard", "job_title": "Security Engineer", "department": "Engineering", "team": "Security", "location": "San Francisco",
         "bio": "Security engineer with application security and cloud security focus. Threat modeling and pen testing.",
         "cv_text": "Security Engineer with 5 years experience. Skills: Application Security, Cloud Security, Threat Modeling, Penetration Testing, Python, Go, AWS, Kubernetes, SAST, DAST, Compliance, SOC 2. Achieved SOC 2 Type II.",
         "skills": ["Application Security", "Cloud Security", "Threat Modeling", "Penetration Testing", "Python", "Go", "AWS", "Kubernetes", "SAST", "DAST"]},

        {"employee_id": "EMP057", "name": "Carolyn Ward", "job_title": "Solutions Architect", "department": "Engineering", "team": "Platform", "location": "New York",
         "bio": "Solutions architect designing system integrations and enterprise architecture. AWS and cloud-native.",
         "cv_text": "Solutions Architect with 7 years experience. Skills: Solutions Architecture, System Design, AWS, Cloud Architecture, Microservices, APIs, Integration Patterns, Kubernetes, Terraform, Python, Stakeholder Management. Designed multi-region architecture.",
         "skills": ["Solutions Architecture", "System Design", "AWS", "Cloud Architecture", "Microservices", "APIs", "Kubernetes", "Terraform", "Python"]},

        {"employee_id": "EMP058", "name": "Frank Torres", "job_title": "Platform Engineer", "department": "Engineering", "team": "Platform", "location": "Chicago",
         "bio": "Platform engineer building internal developer platforms. Backstage, Kubernetes, and self-service.",
         "cv_text": "Platform Engineer with 4 years experience. Skills: Platform Engineering, Internal Developer Platform, Backstage, Kubernetes, Docker, CI/CD, GitOps, Python, Go, AWS, Developer Experience. Built IDP serving 100 developers.",
         "skills": ["Platform Engineering", "Backstage", "Kubernetes", "Docker", "CI/CD", "GitOps", "Python", "Go", "AWS", "Developer Experience"]},

        {"employee_id": "EMP059", "name": "Heather Peterson", "job_title": "API Product Manager", "department": "Product", "team": "Platform", "location": "Seattle",
         "bio": "API product manager for external and internal APIs. Developer experience and API lifecycle.",
         "cv_text": "API Product Manager with 5 years experience. Skills: API Product Management, API Design, OpenAPI, Developer Experience, API Gateway, Rate Limiting, Authentication, Stakeholder Management, SQL, Python. Launched partner API program.",
         "skills": ["API Product Management", "API Design", "OpenAPI", "Developer Experience", "API Gateway", "Stakeholder Management", "SQL", "Python"]},

        {"employee_id": "EMP060", "name": "Jose Gray", "job_title": "Business Intelligence Developer", "department": "Data & Analytics", "team": "Business Intelligence", "location": "Los Angeles",
         "bio": "BI developer building semantic models and dashboards. Power BI, DAX, and data warehousing.",
         "cv_text": "Business Intelligence Developer with 5 years experience. Skills: Business Intelligence, Power BI, DAX, Data Modeling, SQL, Data Warehousing, ETL, Snowflake, Dashboarding, Python, Performance Tuning. Built semantic model for 500+ users.",
         "skills": ["Business Intelligence", "Power BI", "DAX", "Data Modeling", "SQL", "Data Warehousing", "ETL", "Snowflake", "Dashboarding", "Python"]},
    ]

    # Create employees
    hire_date_base = datetime(2020, 1, 1)
    for i, template in enumerate(employee_templates):
        hire_date = hire_date_base + timedelta(days=random.randint(0, 1800))

        # Determine availability
        avail_status = random.choices(
            [AvailabilityStatus.AVAILABLE, AvailabilityStatus.PARTIAL, AvailabilityStatus.BOOKED],
            weights=[0.5, 0.3, 0.2]
        )[0]
        avail_until = None
        if avail_status != AvailabilityStatus.AVAILABLE:
            avail_until = datetime.utcnow() + timedelta(days=random.randint(30, 180))

        emp = Employee(
            employee_id=template["employee_id"],
            name=template["name"],
            email=template["employee_id"].lower() + "@nimbusretail.com",
            job_title=template["job_title"],
            department=template["department"],
            team=template["team"],
            location=template["location"],
            hire_date=hire_date,
            bio=template["bio"],
            cv_text=template["cv_text"],
            availability_status=avail_status,
            availability_note="Currently on project" if avail_status != AvailabilityStatus.AVAILABLE else "Available for new projects",
            availability_until=avail_until,
            is_active=True
        )
        db.add(emp)
        db.flush()

        # Extract skills from CV and bio
        all_text = " ".join(filter(None, [template["cv_text"], template["bio"]]))
        extracted = extract_skills_from_text(all_text, "cv")

        skills_data = []
        for es in extracted:
            canonical, conf = normalize_skill_name(es.name)
            skills_data.append({
                "skill_name": canonical,
                "proficiency": min(0.85, conf + 0.1),  # Slight boost for known skills
                "evidence": [{"source_type": "cv", "source_detail": es.evidence, "proficiency": conf}],
                "category": get_skill_category(canonical)
            })

        # Also add explicitly listed skills with higher proficiency
        for skill_name in template.get("skills", []):
            canonical, _ = normalize_skill_name(skill_name)
            # Check if already added
            if not any(s["skill_name"] == canonical for s in skills_data):
                skills_data.append({
                    "skill_name": canonical,
                    "proficiency": round(random.uniform(0.6, 0.9), 2),
                    "evidence": [{"source_type": "cv", "source_detail": f"Listed in CV: {skill_name}", "proficiency": 0.8}],
                    "category": get_skill_category(canonical)
                })

        # Update employee skills
        for sd in skills_data:
            skill = db.query(Skill).filter(Skill.name == sd["skill_name"]).first()
            if skill:
                db.execute(employee_skills.insert().values(
                    employee_id=emp.id,
                    skill_id=skill.id,
                    proficiency=sd["proficiency"],
                    source_type=SkillSourceType.CV,
                    source_detail=sd["evidence"][0]["source_detail"],
                    verified=False
                ))

        if (i + 1) % 10 == 0:
            print(f"Created {i + 1} employees...")

    db.commit()
    print(f"Created {len(employee_templates)} employees with skills")

    # ============================================================
    # 3. Create Demo Project: Demand Forecasting Dashboard
    # ============================================================
    demo_project = Project(
        project_id="PROJ-2024-001",
        name="Demand Forecasting Dashboard",
        description="""Build a demand-forecasting dashboard for retail planning teams.
        The dashboard will ingest historical sales data, apply time-series forecasting models
        (Prophet/ARIMA), and visualize predictions with confidence intervals.
        Needs: data engineering for pipeline, ML for forecasting models,
        frontend for interactive dashboard, and retail domain knowledge for feature engineering
        and business validation.""",
        status="planning",
        start_date=datetime.utcnow() + timedelta(days=14),
        end_date=datetime.utcnow() + timedelta(days=120),
        department="Engineering",
        lead_id=1  # Sarah Chen
    )
    db.add(demo_project)
    db.flush()

    # Required skills for the project
    project_skills = [
        {"skill": "Data Engineering", "level": 0.7, "critical": True},
        {"skill": "Time Series Forecasting", "level": 0.7, "critical": True},
        {"skill": "React", "level": 0.6, "critical": True},
        {"skill": "Retail Domain Knowledge", "level": 0.6, "critical": True},
        {"skill": "Python", "level": 0.7, "critical": True},
        {"skill": "SQL", "level": 0.6, "critical": False},
        {"skill": "AWS", "level": 0.5, "critical": False},
        {"skill": "Dashboarding", "level": 0.5, "critical": False},
    ]

    for ps in project_skills:
        skill = db.query(Skill).filter(Skill.name == ps["skill"]).first()
        if skill:
            db.execute(project_required_skills.insert().values(
                project_id=demo_project.id,
                skill_id=skill.id,
                required_level=ps["level"],
                is_critical=ps["critical"]
            ))

    db.commit()
    print("Created demo project: Demand Forecasting Dashboard")

    # ============================================================
    # 4. Add some project history for employees
    # ============================================================
    # Assign some past projects to employees
    past_projects = [
        {"name": "E-commerce Redesign", "status": "completed", "team": [1, 6, 17, 18]},
        {"name": "Real-time Analytics Platform", "status": "completed", "team": [2, 3, 9, 22]},
        {"name": "Mobile App Launch", "status": "completed", "team": [7, 8, 18, 34]},
        {"name": "Payment System Upgrade", "status": "completed", "team": [4, 5, 21, 25]},
        {"name": "Customer Churn Prediction", "status": "completed", "team": [3, 9, 11, 26]},
        {"name": "Inventory Optimization", "status": "active", "team": [14, 16, 30, 31, 46]},
    ]

    for pp in past_projects:
        proj = Project(
            project_id=f"PROJ-{random.randint(2020,2023)}-{random.randint(100,999)}",
            name=pp["name"],
            description=f"Past project: {pp['name']}",
            status=pp["status"],
            start_date=datetime.utcnow() - timedelta(days=random.randint(180, 720)),
            end_date=datetime.utcnow() - timedelta(days=random.randint(1, 180)) if pp["status"] == "completed" else None,
            department="Engineering"
        )
        db.add(proj)
        db.flush()

        for emp_id in pp["team"]:
            db.execute(employee_projects.insert().values(
                employee_id=emp_id,
                project_id=proj.id,
                role="Team Member",
                start_date=proj.start_date,
                end_date=proj.end_date
            ))

    db.commit()
    print("Added project history")

    # ============================================================
    # Summary
    # ============================================================
    emp_count = db.query(Employee).filter(Employee.is_active == True).count()
    skill_count = db.query(Skill).count()
    proj_count = db.query(Project).count()

    print("\n=== Seed Data Summary ===")
    print(f"Employees: {emp_count}")
    print(f"Skills: {skill_count}")
    print(f"Projects: {proj_count}")
    print("\nDemo Scenario Ready:")
    print("- Company: Nimbus Retail (60 employees)")
    print("- Project: Demand Forecasting Dashboard")
    print("- Required: Data Engineer, Time Series Forecasting, Frontend (React), Retail Domain")
    print("- Hidden talent example: Jennifer Adams (Finance Analyst) has Time Series Forecasting")
    print("- Hidden talent example: Christopher Lee (Store Ops Manager) has Retail Domain Knowledge")

finally:
    db.close()