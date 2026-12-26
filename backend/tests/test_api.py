import os
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-only-secret-key-with-at-least-32-bytes"

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.database import Base
from app.core.security import create_access_token, hash_password
from app.models.models import (
    Application,
    ApplicationStatus,
    Company,
    DriveType,
    RecruitmentDrive,
    StudentProfile,
    User,
    UserRole,
)
from app.routers import analytics, applications, auth, drives, students
from app.services.resume_parser import compute_skill_gap


@pytest.fixture
def api(tmp_path: Path):
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(
        engine,
        "connect",
        lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"),
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    app = FastAPI()
    app.include_router(auth.router)
    app.include_router(students.router)
    app.include_router(drives.router)
    app.include_router(applications.router)
    app.include_router(analytics.router)

    def override_get_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    upload_dir = tmp_path / "resumes"
    upload_dir.mkdir()
    students.UPLOAD_DIR = upload_dir

    with TestClient(app) as client:
        yield client, session_factory

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_student(session_factory, suffix: str | None = None) -> tuple[int, int]:
    suffix = suffix or uuid4().hex[:10]
    with session_factory() as db:
        user = User(
            email=f"student-{suffix}@example.com",
            full_name="Test Student",
            hashed_password=hash_password("TestPass123!"),
            role=UserRole.STUDENT,
        )
        db.add(user)
        db.flush()
        profile = StudentProfile(
            user_id=user.id,
            usn=f"TEST{suffix.upper()}",
            department="CSE",
            graduation_year=2030,
            cgpa=8.5,
            active_backlogs=0,
            skills=["python", "sql"],
        )
        db.add(profile)
        db.commit()
        return user.id, profile.id


def create_staff_user(session_factory) -> int:
    with session_factory() as db:
        user = User(
            email=f"admin-{uuid4().hex[:10]}@example.com",
            full_name="Test Admin",
            hashed_password=hash_password("TestPass123!"),
            role=UserRole.ADMIN,
        )
        db.add(user)
        db.commit()
        return user.id


def create_drive(
    session_factory,
    *,
    graduation_year: int = 2030,
    deadline: datetime | None = None,
) -> int:
    with session_factory() as db:
        company = Company(name=f"Company {uuid4().hex[:10]}")
        db.add(company)
        db.flush()
        drive = RecruitmentDrive(
            company_id=company.id,
            role_title="Software Intern",
            drive_type=DriveType.INTERNSHIP,
            min_cgpa=7.0,
            max_backlogs=0,
            allowed_departments=["CSE"],
            graduation_year=graduation_year,
            required_skills=["python", "sql"],
            deadline=deadline,
        )
        db.add(drive)
        db.commit()
        return drive.id


def auth_headers(user_id: int, role: UserRole) -> dict[str, str]:
    token = create_access_token({"sub": str(user_id), "role": role.value})
    return {"Authorization": f"Bearer {token}"}


def test_public_registration_rejects_privileged_roles(api):
    client, _ = api
    for role in ("admin", "recruiter"):
        response = client.post(
            "/api/auth/register",
            json={
                "email": f"self-appointed-{role}@example.com",
                "full_name": "Unauthorized Staff",
                "password": "TestPass123!",
                "role": role,
            },
        )
        assert response.status_code == 403


def test_student_can_register_and_log_in(api):
    client, _ = api
    registration = client.post(
        "/api/auth/register",
        json={
            "email": "valid-student@example.com",
            "full_name": "Valid Student",
            "password": "TestPass123!",
            "usn": "VALIDSTUDENT1",
            "department": "CSE",
            "graduation_year": 2030,
            "cgpa": 8.5,
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login/json",
        json={"email": "valid-student@example.com", "password": "TestPass123!"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]


def test_registration_rejects_passwords_over_bcrypt_byte_limit(api):
    client, _ = api
    response = client.post(
        "/api/auth/register",
        json={
            "email": "long-password@example.com",
            "full_name": "Long Password",
            "password": "é" * 40,
            "role": "student",
            "usn": "LONGPASSWORD1",
            "department": "CSE",
            "graduation_year": 2030,
        },
    )
    assert response.status_code == 422


def test_expired_drive_rejects_application_and_invalid_resume_id(api):
    client, session_factory = api
    user_id, _ = create_student(session_factory)
    expired_drive_id = create_drive(
        session_factory,
        deadline=datetime.now(timezone.utc) - timedelta(minutes=1),
    )
    headers = auth_headers(user_id, UserRole.STUDENT)

    response = client.post(
        "/api/applications",
        headers=headers,
        json={"drive_id": expired_drive_id},
    )
    assert response.status_code == 422
    assert "deadline has passed" in str(response.json()["detail"])

    response = client.get(
        f"/api/drives/{expired_drive_id}/eligibility?resume_id=999999",
        headers=headers,
    )
    assert response.status_code == 404


def test_application_requires_admin_verified_academics(api):
    client, session_factory = api
    user_id, profile_id = create_student(session_factory)
    drive_id = create_drive(session_factory)
    student_headers = auth_headers(user_id, UserRole.STUDENT)
    eligibility_url = f"/api/drives/{drive_id}/eligibility"

    profile = client.get("/api/students/me", headers=student_headers)
    assert profile.status_code == 200
    assert profile.json()["academic_records_verified"] is False
    assert client.get(eligibility_url, headers=student_headers).json()["eligible"] is False
    assert client.post(
        "/api/applications",
        headers=student_headers,
        json={"drive_id": drive_id},
    ).status_code == 422
    assert client.patch(
        f"/api/students/{profile_id}/academic-verification",
        headers=student_headers,
        json={"verified": True},
    ).status_code == 403

    admin_headers = auth_headers(create_staff_user(session_factory), UserRole.ADMIN)
    verified = client.patch(
        f"/api/students/{profile_id}/academic-verification",
        headers=admin_headers,
        json={
            "verified": True,
            "department": "cse",
            "graduation_year": 2030,
            "cgpa": 8.5,
            "active_backlogs": 0,
        },
    )
    assert verified.status_code == 200
    assert verified.json()["academic_records_verified"] is True
    assert client.get(eligibility_url, headers=student_headers).json()["eligible"] is True
    assert client.post(
        "/api/applications",
        headers=student_headers,
        json={"drive_id": drive_id},
    ).status_code == 201

    academic_edit = client.patch(
        "/api/students/me",
        headers=student_headers,
        json={"cgpa": 10.0},
    )
    assert academic_edit.status_code == 422


def test_placed_flag_tracks_all_selected_applications(api):
    client, session_factory = api
    user_id, profile_id = create_student(session_factory)
    first_drive_id = create_drive(session_factory)
    second_drive_id = create_drive(session_factory)

    with session_factory() as db:
        db.add_all(
            [
                Application(
                    student_id=profile_id,
                    drive_id=first_drive_id,
                    status=ApplicationStatus.INTERVIEW_SCHEDULED,
                ),
                Application(
                    student_id=profile_id,
                    drive_id=second_drive_id,
                    status=ApplicationStatus.SELECTED,
                ),
            ]
        )
        db.commit()
        first_app_id = (
            db.query(Application)
            .filter(Application.drive_id == first_drive_id)
            .one()
            .id
        )
        second_app_id = (
            db.query(Application)
            .filter(Application.drive_id == second_drive_id)
            .one()
            .id
        )

    student_headers = auth_headers(user_id, UserRole.STUDENT)
    staff_headers = auth_headers(create_staff_user(session_factory), UserRole.ADMIN)
    response = client.patch(
        f"/api/applications/{first_app_id}/status",
        headers=staff_headers,
        json={"status": "selected"},
    )
    assert response.status_code == 200

    response = client.patch(
        f"/api/applications/{first_app_id}/status",
        headers=staff_headers,
        json={"status": "rejected"},
    )
    assert response.status_code == 200
    assert client.get("/api/students/me", headers=student_headers).json()["is_placed"] is True

    response = client.patch(
        f"/api/applications/{second_app_id}/status",
        headers=staff_headers,
        json={"status": "rejected"},
    )
    assert response.status_code == 200
    assert client.get("/api/students/me", headers=student_headers).json()["is_placed"] is False


def test_status_cannot_skip_shortlisting_and_interview(api):
    client, session_factory = api
    _, profile_id = create_student(session_factory)
    drive_id = create_drive(session_factory)
    with session_factory() as db:
        application = Application(
            student_id=profile_id,
            drive_id=drive_id,
            status=ApplicationStatus.APPLIED,
        )
        db.add(application)
        db.commit()
        application_id = application.id

    headers = auth_headers(create_staff_user(session_factory), UserRole.ADMIN)
    response = client.patch(
        f"/api/applications/{application_id}/status",
        headers=headers,
        json={"status": "selected"},
    )
    assert response.status_code == 409


def test_resume_upload_rejects_corrupt_and_oversized_files(api):
    client, session_factory = api
    user_id, _ = create_student(session_factory)
    headers = auth_headers(user_id, UserRole.STUDENT)

    corrupt = client.post(
        "/api/students/me/resume",
        headers=headers,
        files={"file": ("corrupt.pdf", b"not a PDF", "application/pdf")},
    )
    assert corrupt.status_code == 400

    pdf_buffer = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.write(pdf_buffer)
    valid = client.post(
        "/api/students/me/resume",
        headers=headers,
        files={"file": ("valid.pdf", pdf_buffer.getvalue(), "application/pdf")},
    )
    assert valid.status_code == 200

    oversized = client.post(
        "/api/students/me/resume",
        headers=headers,
        files={
            "file": (
                "large.pdf",
                b"x" * (students.MAX_RESUME_SIZE_BYTES + 1),
                "application/pdf",
            )
        },
    )
    assert oversized.status_code == 413


def test_skill_gap_normalizes_aliases_and_reports_missing_skills():
    score, matched, missing = compute_skill_gap(
        ["Python"], ["python", "PostgreSQL", "Docker"]
    )
    assert score == 33.3
    assert matched == ["python"]
    assert missing == ["docker", "sql"]