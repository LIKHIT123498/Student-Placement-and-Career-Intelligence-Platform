from datetime import datetime
from typing import List , Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.models import ApplicationStatus , DriveType , UserRole


# --- Auth & Users ---
class UserRegiser(BaseModel):
    email: EmailStr
    full_name: str=Field(...,min_length=2, max_length=150)
    password: str=Field(...,min_length=8,max_length=128)
    role: UserRole=UserRole.STUDENT
    usn: Optional[str]=None
    department: Optional[str]=None
    graduation_year: Optional[int]=None
    cgpa: Optional[float]=Field(default=0.0,ge=0.0,le=0.0)
    active_backlogs:int=Field(default=0,ge=0)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str="bearer"
    role: UserRole
    full_name: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool


# --- Student Profile & Resume ---
class StudentProfileUpdate(BaseModel):
    department: Optional[str] = None
    graduation_year: Optional[int] = None
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    active_backlogs: Optional[int] = Field(default=None, ge=0)
    phone: Optional[str] = None
    skills: Optional[List[str]] = None


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_name: str
    extracted_skills: List[str]
    uploaded_at: datetime


class StudentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    usn: str
    department: str
    graduation_year: int
    cgpa: float
    active_backlogs: int
    phone: Optional[str]
    skills: List[str]
    is_placed: bool
    resumes: List[ResumeOut] = []


# --- Companies & Drives ---
class CompanyCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    industry: Optional[str] = None
    website: Optional[str] = None
    description: Optional[str] = None


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    industry: Optional[str]
    website: Optional[str]
    description: Optional[str]


class DriveCreate(BaseModel):
    company_id: int
    role_title: str = Field(..., min_length=2, max_length=150)
    drive_type: DriveType = DriveType.FULL_TIME
    package_lpa: Optional[float] = Field(default=None, ge=0.0)
    location: Optional[str] = None
    min_cgpa: float = Field(default=0.0, ge=0.0, le=10.0)
    max_backlogs: int = Field(default=0, ge=0)
    allowed_departments: List[str] = Field(default_factory=lambda: ["CSE", "ISE", "AIML"])
    graduation_year: int = 2028
    required_skills: List[str] = Field(default_factory=list)
    deadline: Optional[datetime] = None


class DriveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    role_title: str
    drive_type: DriveType
    package_lpa: Optional[float]
    location: Optional[str]
    min_cgpa: float
    max_backlogs: int
    allowed_departments: List[str]
    graduation_year: int
    required_skills: List[str]
    deadline: Optional[datetime]
    is_active: bool


class EligibilityResult(BaseModel):
    eligible: bool
    reasons: List[str]
    match_score: float
    matched_skills: List[str]
    missing_skills: List[str]


# --- Applications & Interviews ---
class ApplicationCreate(BaseModel):
    drive_id: int
    resume_id: Optional[int] = None


class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatus


class InterviewSlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    drive_id: int
    application_id: int
    panel_name: str
    start_time: datetime
    end_time: datetime
    meeting_link_or_room: Optional[str]


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    drive_id: int
    resume_id: Optional[int]
    status: ApplicationStatus
    match_score: float
    missing_skills: List[str]
    applied_at: datetime
    interview_slot: Optional[InterviewSlotOut] = None


class ScheduleRequest(BaseModel):
    drive_id: int
    start_time: datetime
    slot_duration_minutes: int = Field(default=30, ge=15, le=120)
    gap_minutes: int = Field(default=10, ge=0, le=60)
    panel_names: List[str] = Field(default_factory=lambda: ["Panel A", "Panel B"])
    room_or_link_prefix: str = "Placement Room"