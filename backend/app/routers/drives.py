from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.models import Company, RecruitmentDrive, Resume, StudentProfile, User, UserRole
from app.schemas.schemas import (
    CompanyCreate,
    CompanyOut,
    DriveCreate,
    DriveOut,
    EligibilityResult,
)
from app.services.eligibility import evaluate_eligibility
from app.services.resume_parser import normalize_skill

router = APIRouter(prefix="/api", tags=["Companies & Drives"])


@router.post("/companies", response_model=CompanyOut, status_code=status.HTTP_201_CREATED)
def create_company(
    payload: CompanyCreate,
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    existing = db.query(Company).filter(Company.name.ilike(payload.name.strip())).first()
    if existing:
        raise HTTPException(status_code=400, detail="Company already exists")

    company = Company(
        name=payload.name.strip(),
        industry=payload.industry,
        website=payload.website,
        description=payload.description,
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


@router.get("/companies", response_model=list[CompanyOut])
def list_companies(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(Company).order_by(Company.name.asc()).all()


@router.post("/drives", response_model=DriveOut, status_code=status.HTTP_201_CREATED)
def create_drive(
    payload: DriveCreate,
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    company = db.query(Company).filter(Company.id == payload.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    drive = RecruitmentDrive(
        company_id=payload.company_id,
        role_title=payload.role_title.strip(),
        drive_type=payload.drive_type,
        package_lpa=payload.package_lpa,
        location=payload.location,
        min_cgpa=payload.min_cgpa,
        max_backlogs=payload.max_backlogs,
        allowed_departments=[d.strip().upper() for d in payload.allowed_departments],
        graduation_year=payload.graduation_year,
        required_skills=sorted({normalize_skill(s) for s in payload.required_skills if s}),
        deadline=payload.deadline,
    )
    db.add(drive)
    db.commit()
    db.refresh(drive)
    return drive


@router.get("/drives", response_model=list[DriveOut])
def list_drives(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(RecruitmentDrive).order_by(RecruitmentDrive.created_at.desc()).all()


@router.get("/drives/{drive_id}/eligibility", response_model=EligibilityResult)
def check_drive_eligibility(
    drive_id: int,
    resume_id: int | None = None,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    drive = db.query(RecruitmentDrive).filter(RecruitmentDrive.id == drive_id).first()
    if not drive:
        raise HTTPException(status_code=404, detail="Drive not found")

    student = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")

    resume = None
    if resume_id:
        resume = (
            db.query(Resume)
            .filter(Resume.id == resume_id, Resume.student_id == student.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found for this student")
    elif student.resumes:
        resume = sorted(student.resumes, key=lambda r: r.uploaded_at, reverse=True)[0]

    return evaluate_eligibility(student, drive, resume)