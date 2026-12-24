# Student Placement & Career Intelligence Platform

A full-stack campus placement automation and career intelligence system built for the **RNSIT Software Automation Internship** evaluation (Problem Statement #3). It streamlines student profiles, resume parsing, company recruitment drives, automated eligibility verification, skill-gap analysis, interview slot scheduling, and placement analytics.

## Key Features & Automated Workflows

1. **Automated Eligibility Engine**
   Automatically evaluates every student against drive-specific criteria (minimum CGPA, allowed branches, maximum active backlogs, and graduation year) and blocks ineligible applications at the API level.
2. **Resume Parsing & Skill-Gap Analysis**
   Extracts structured text and canonical technical skills from uploaded PDF/DOCX resumes and computes a deterministic match score and missing-skills list against target job descriptions.
3. **Duplicate Application Prevention**
   Prevents duplicate submissions for the same student and recruitment drive via both a pre-check workflow and a database-level `UNIQUE(student_id, drive_id)` constraint.
4. **Automated Interview Slot Allocation**
   Deterministically assigns shortlisted candidates to non-overlapping interview panels and time slots based on panel availability.
5. **Placement Analytics & Reporting**
   Provides company-wise and department-wise placement dashboards with downloadable CSV/report exports.

## Tech Stack & Justification

| Layer | Technology | Why It Was Chosen |
| :--- | :--- | :--- |
| **Backend** | **FastAPI (Python)** | High-performance async REST APIs, automatic OpenAPI/Swagger documentation for testing and demos, and strict request/response validation via Pydantic v2. |
| **Frontend** | **React + TypeScript** | Responsive, component-driven role dashboards (`Student`, `Placement Coordinator`, `Recruiter`) with type-safe API integration. |
| **Database** | **PostgreSQL + SQLAlchemy 2.0** | Strong relational integrity, foreign-key constraints, composite unique constraints for duplicate prevention, and efficient aggregation queries for analytics. |
| **Auth & Security** | **JWT + Password Hashing (bcrypt)** | Stateless role-based access control (RBAC) across student, recruiter, and coordinator endpoints. |
| **Document Parsing** | **pypdf / OpenXML** | Lightweight, reliable, offline-capable PDF and DOCX resume text extraction without external API flakiness. |

## Project Structure

```text
Student-Placement-and-Career-Intelligence-Platform/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # REST API routers
│   │   ├── core/            # Config, database session, JWT security
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Automation engines (eligibility, parser, skill-gap, scheduler)
│   │   └── main.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   └── package.json
├── .gitignore
└── README.md