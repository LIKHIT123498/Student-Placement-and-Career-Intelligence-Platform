import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class UserRole(str, enum.Enum):
    STUDENT = "student"
    ADMIN = "admin"
    RECRUITER = "recruiter"


class ApplicationStatus(str, enum.Enum):
    APPLIED = "applied"
    SHORTLISTED = "shortlisted"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    SELECTED = "selected"
    REJECTED = "rejected"


class DriveType(str, enum.Enum):
    INTERNSHIP = "internship"
    FULL_TIME = "full_time"
    INTERNSHIP_PPO = "internship_ppo"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.STUDENT, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    student_profile = relationship("StudentProfile", back_populates="user", uselist=False)


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    usn = Column(String(30), unique=True, index=True, nullable=False)
    department = Column(String(50), nullable=False)  # e.g., CSE, ISE, ECE, AIML
    graduation_year = Column(Integer, nullable=False)
    cgpa = Column(Float, nullable=False)
    active_backlogs = Column(Integer, default=0, nullable=False)
    phone = Column(String(20), nullable=True)
    skills = Column(JSON, default=list)  # canonical lowercase skill strings
    is_placed = Column(Boolean, default=False)
    academic_records_verified = Column(Boolean, default=False, nullable=False)

    user = relationship("User", back_populates="student_profile")
    resumes = relationship("Resume", back_populates="student", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="student", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    raw_text = Column(Text, nullable=True)
    extracted_skills = Column(JSON, default=list)
    uploaded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    student = relationship("StudentProfile", back_populates="resumes")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False)
    industry = Column(String(120), nullable=True)
    website = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    drives = relationship("RecruitmentDrive", back_populates="company", cascade="all, delete-orphan")


class RecruitmentDrive(Base):
    __tablename__ = "recruitment_drives"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    role_title = Column(String(150), nullable=False)
    drive_type = Column(Enum(DriveType), default=DriveType.FULL_TIME, nullable=False)
    package_lpa = Column(Float, nullable=True)
    location = Column(String(150), nullable=True)
    min_cgpa = Column(Float, default=0.0, nullable=False)
    max_backlogs = Column(Integer, default=0, nullable=False)
    allowed_departments = Column(JSON, default=list)  # e.g., ["CSE", "ISE", "AIML"]
    graduation_year = Column(Integer, nullable=False)
    required_skills = Column(JSON, default=list)  # e.g., ["python", "fastapi", "sql"]
    deadline = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    company = relationship("Company", back_populates="drives")
    applications = relationship("Application", back_populates="drive", cascade="all, delete-orphan")
    interview_slots = relationship("InterviewSlot", back_populates="drive", cascade="all, delete-orphan")


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("student_id", "drive_id", name="uq_student_drive_application"),
    )

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False)
    drive_id = Column(Integer, ForeignKey("recruitment_drives.id", ondelete="CASCADE"), nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(ApplicationStatus), default=ApplicationStatus.APPLIED, nullable=False)
    match_score = Column(Float, default=0.0)
    missing_skills = Column(JSON, default=list)
    applied_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    student = relationship("StudentProfile", back_populates="applications")
    drive = relationship("RecruitmentDrive", back_populates="applications")
    interview_slot = relationship("InterviewSlot", back_populates="application", uselist=False)


class InterviewSlot(Base):
    __tablename__ = "interview_slots"

    id = Column(Integer, primary_key=True, index=True)
    drive_id = Column(Integer, ForeignKey("recruitment_drives.id", ondelete="CASCADE"), nullable=False)
    application_id = Column(
        Integer, ForeignKey("applications.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    panel_name = Column(String(100), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    meeting_link_or_room = Column(String(255), nullable=True)

    drive = relationship("RecruitmentDrive", back_populates="interview_slots")
    application = relationship("Application", back_populates="interview_slot")