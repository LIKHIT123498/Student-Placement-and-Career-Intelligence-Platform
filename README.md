# Student Placement & Career Intelligence Platform

A full-stack campus placement automation and career intelligence system built for the **RNSIT Software Automation Internship** evaluation (Problem Statement #3). It streamlines student profiles, resume parsing, company recruitment drives, automated eligibility verification, skill-gap analysis, interview slot scheduling, and placement analytics.

## Key Features & Automated Workflows

1. **Automated Eligibility Engine**
   Automatically evaluates every student against drive-specific criteria (minimum CGPA, allowed branches, maximum active backlogs, and graduation year) and blocks ineligible applications at the API level.
2. **Resume Parsing & Skill-Gap Analysis**
   Extracts text and canonical technical skills from uploaded PDF resumes and computes a deterministic match score and missing-skills list against target job descriptions.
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
| **Document Parsing** | **pypdf** | Lightweight, reliable, offline-capable PDF resume text extraction without external API flakiness. |

### Existing PostgreSQL databases

`Base.metadata.create_all()` does not update existing tables. For a database created with an earlier schema, run the SQL scripts in `backend/migrations/` in numeric order in pgAdmin's Query Tool connected to the same database configured for the backend. The scripts backfill legacy resume, drive, and application fields, align foreign keys, widen columns, and add academic verification without deleting legacy columns. The drive migration stops if an old drive has no eligible graduation year to map; set the correct year before rerunning it. The application migration stops if old interview slots are unassigned; link them to applications before rerunning it.

### Staff accounts and signing key

Public registration is student-only. Provision trusted staff accounts locally from the `backend` directory with `python create_staff_user.py --role admin` or `--role recruiter`; the script prompts for account details and a password.

New student profiles start with unverified academic records and cannot apply until an admin reviews them. Use `PATCH /api/students/{student_id}/academic-verification` with `{"verified": true}` to confirm the submitted values, or include corrected `department`, `graduation_year`, `cgpa`, and `active_backlogs` in the same request. Students can update contact details and skills; only admins can set or correct academic records.

Set `SECRET_KEY` in `backend/.env` to a unique random value of at least 32 UTF-8 bytes before starting the API. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Do not use the example file's blank value. Rotating the key invalidates existing access tokens, so users must sign in again.

Set `CORS_ORIGINS` to a JSON array containing the exact frontend origins allowed to call the API (for example, `["https://placement.example.edu"]` in production). Do not use a wildcard with credentialed requests.

### Backend tests

From the `backend` directory, install development dependencies with `pip install -r requirements-dev.txt`, then run `pytest`.

## Project Structure

```text
Student-Placement-and-Career-Intelligence-Platform/
├── backend/
│   ├── migrations/          # PostgreSQL compatibility migrations
│   ├── app/
│   │   ├── api/v1/          # REST API routers
│   │   ├── core/            # Config, database session, JWT security
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Automation engines (eligibility, parser, skill-gap, scheduler)
│   │   └── main.py
│   ├── env.example
│   ├── create_staff_user.py
│   ├── requirements-dev.txt
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   └── package.json
├── .gitignore
└── README.md