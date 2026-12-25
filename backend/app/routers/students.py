from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.models import Resume, StudentProfile, User, UserRole
from app.schemas.schemas import ResumeOut, StudentProfileOut, StudentProfileUpdate
from app.services.resume_parser import extract_skills_from_text, extract_text_from_pdf, normalize_skill

router = APIRouter(prefix="/api/students", tags=["Students"])

UPLOAD_DIR = Path("uploads/resumes")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/me", response_model=StudentProfileOut)
def get_my_profile(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return profile


@router.patch("/me", response_model=StudentProfileOut)
def update_my_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")

    data = payload.model_dump(exclude_unset=True)
    if "department" in data and data["department"]:
        data["department"] = data["department"].upper().strip()
    if "skills" in data and data["skills"] is not None:
        data["skills"] = sorted({normalize_skill(s) for s in data["skills"] if s})

    for key, value in data.items():
        setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return profile


@router.post("/me/resume", response_model=ResumeOut)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF resumes are supported")

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    stored_name = f"{profile.usn}_{uuid4().hex[:8]}.pdf"
    stored_path = UPLOAD_DIR / stored_name
    stored_path.write_bytes(content)

    raw_text = extract_text_from_pdf(content)
    extracted_skills = extract_skills_from_text(raw_text)

    resume = Resume(
        student_id=profile.id,
        file_name=file.filename,
        file_path=str(stored_path),
        raw_text=raw_text,
        extracted_skills=extracted_skills,
    )
    db.add(resume)

    merged_skills = sorted(set(profile.skills or []).union(extracted_skills))
    profile.skills = merged_skills

    db.commit()
    db.refresh(resume)
    return resume


@router.get("/", response_model=list[StudentProfileOut])
def list_students(
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    return db.query(StudentProfile).order_by(StudentProfile.usn.asc()).all()


@router.get("/me/check-auth")
def auth_probe(current_user: User = Depends(get_current_user)):
    return {"user_id": current_user.id, "role": current_user.role}