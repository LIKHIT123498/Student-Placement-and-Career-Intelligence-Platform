import enum
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import(Boolean, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

def utcnow()->datetime:
    return datetime.now(timezone.utc)

class Base(DeclarativeBase):
    pass

#---------Enums----------
class UserRole(str,enum.Enum):
    STUDENT="student"
    COORDINATOR="coordinator"
    RECRUITER="recruiter"

class DriveType(str,enum.Enum):
    INTERNSHIP="internship"
    FULL_TIME="full_time"
    INTERN_TO_FTE="intern_to_fte"

class ApplicationStatus(str,enum.Enum):
    APPLIED="applied"
    SHORTLISTED="shortlisted"
    INTERVIEW_SCHEDULED="interview_scheduled"
    SELECTED="selected"
    REJECTED="rejected"
    WITHDRAWN="withdrawn"

#------- Users & Auth ---------
class User(Base):
    __tablename__="users"

    id:Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    email: Mapped[str]=mapped_column(String(255),unique=True,index=True, nullable=False)
    hashed_password: Mapped[str]=mapped_column(String(255),nullable=False)
    full_name: Mapped[str]=mapped_column(String(150),nullable=False)
    role: Mapped[UserRole]=mapped_column(Enum(UserRole), nullable=False, index=True)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

    student_profile: Mapped[Optional["StudentProfile"]]=relationship(back_populates="user",uselist=False,cascade="all, delete-orphan")

    company: Mapped[Optional["Company"]]=relationship(back_populates="recruiter",uselist=False)

# ------- Student Profile & Resumes ------
class StudentProfile(Base):
    __tablename__="student_profile"
    
    id: Mapped[int]=mapped_column(Integer, primary_key=True,index=True)
    user_id: Mapped[int]= mapped_column(ForeignKey("users.id",ondelete="CASCADE"), unique=True, nullable=False)
    usn: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    department: Mapped[str] = mapped_column(String(20), index=True, nullable=False)  # e.g., CSE, ISE, ECE
    graduation_year: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    cgpa: Mapped[float] = mapped_column(Float, nullable=False)
    active_backlogs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    github_url: Mapped[Optional[str]] = mapped_column(String(255))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(255))
    skills: Mapped[List[str]] = mapped_column(JSON, default=list)  # Canonical skill tags
    is_placed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship(back_populates="student_profile")
    resumes: Mapped[List["Resume"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )

class Resume(Base):
    __tablename__="resumes"

    id: Mapped[int]=mapped_column(Integer, primary_key=True,index=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("student_profile.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text)
    parsed_skills: Mapped[List[str]] = mapped_column(JSON, default=list)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    student: Mapped["StudentProfile"] = relationship(back_populates="resumes")

#--------- Companies and Recruitment Drives ------

class Company(Base):
    __tablename__="companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    industry: Mapped[Optional[str]] = mapped_column(String(100))
    website: Mapped[Optional[str]] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    recruiter_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    recruiter: Mapped[Optional["User"]] = relationship(back_populates="company")
    drives: Mapped[List["RecruitmentDrive"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )

class RecruitmentDrive(Base):
    __tablename__ = "recruitment_drives"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_title: Mapped[str] = mapped_column(String(150), nullable=False)
    drive_type: Mapped[DriveType] = mapped_column(Enum(DriveType), nullable=False)
    ctc_lpa: Mapped[Optional[float]] = mapped_column(Float)
    stipend_monthly: Mapped[Optional[int]] = mapped_column(Integer)
    location: Mapped[Optional[str]] = mapped_column(String(150))
    job_description: Mapped[str] = mapped_column(Text, nullable=False)

    # Automated eligibility rules
    min_cgpa: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_active_backlogs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    allowed_departments: Mapped[List[str]] = mapped_column(JSON, default=list)  # e.g., ["CSE", "ISE"]
    eligible_graduation_years: Mapped[List[int]] = mapped_column(JSON, default=list)  # e.g., [2027, 2028]
    required_skills: Mapped[List[str]] = mapped_column(JSON, default=list)

    application_deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    company: Mapped["Company"] = relationship(back_populates="drives")
    applications: Mapped[List["Application"]] = relationship(
        back_populates="drive", cascade="all, delete-orphan"
    )
    interview_slots: Mapped[List["InterviewSlot"]] = relationship(
        back_populates="drive", cascade="all, delete-orphan"
    )

# ---------- Applications (Duplicate-Safe) ----------
class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("student_id", "drive_id", name="uq_student_drive_application"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("student_profile.id", ondelete="CASCADE"), nullable=False, index=True
    )
    drive_id: Mapped[int] = mapped_column(
        ForeignKey("recruitment_drives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL")
    )
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus), default=ApplicationStatus.APPLIED, nullable=False, index=True
    )
    # Cached automation outputs
    skill_match_score: Mapped[Optional[float]] = mapped_column(Float)
    missing_skills: Mapped[List[str]] = mapped_column(JSON, default=list)
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    student: Mapped["StudentProfile"] = relationship(back_populates="applications")
    drive: Mapped["RecruitmentDrive"] = relationship(back_populates="applications")
    interview_slot: Mapped[Optional["InterviewSlot"]] = relationship(
        back_populates="application", uselist=False
    )

# ---------- Automated Interview Scheduling ----------
class InterviewSlot(Base):
    __tablename__ = "interview_slots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    drive_id: Mapped[int] = mapped_column(
        ForeignKey("recruitment_drives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("applications.id", ondelete="SET NULL"), unique=True
    )
    panel_name: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., "Panel A"
    room_or_link: Mapped[Optional[str]] = mapped_column(String(255))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_booked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    drive: Mapped["RecruitmentDrive"] = relationship(back_populates="interview_slots")
    application: Mapped[Optional["Application"]] = relationship(back_populates="interview_slot")
