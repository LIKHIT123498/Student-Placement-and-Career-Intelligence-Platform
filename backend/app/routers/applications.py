from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.models import (
    Application,
    ApplicationStatus,
    RecruitmentDrive,
    Resume,
    StudentProfile,
    User,
    UserRole,
)
from app.schemas.schemas import (
    ApplicationCreate,
    ApplicationOut,
    ApplicationStatusUpdate,
    InterviewSlotOut,
    ScheduleRequest,
)
from app.services.eligibility import evaluate_eligibility
from app.services.scheduler import allocate_interview_slots

router = APIRouter(prefix="/api", tags=["Applications & Interviews"])

ALLOWED_STATUS_TRANSITIONS = {
    ApplicationStatus.APPLIED: {ApplicationStatus.SHORTLISTED, ApplicationStatus.REJECTED},
    ApplicationStatus.SHORTLISTED: {ApplicationStatus.REJECTED},
    ApplicationStatus.INTERVIEW_SCHEDULED: {ApplicationStatus.SELECTED, ApplicationStatus.REJECTED},
    ApplicationStatus.SELECTED: {ApplicationStatus.REJECTED},
    ApplicationStatus.REJECTED: set(),
}


@router.post("/applications", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def apply_to_drive(
    payload: ApplicationCreate,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    student = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")

    drive = db.query(RecruitmentDrive).filter(RecruitmentDrive.id == payload.drive_id).first()
    if not drive:
        raise HTTPException(status_code=404, detail="Recruitment drive not found")

    duplicate = (
        db.query(Application)
        .filter(Application.student_id == student.id, Application.drive_id == drive.id)
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate application detected: you have already applied to this drive",
        )

    resume = None
    if payload.resume_id:
        resume = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.student_id == student.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found for this student")
    elif student.resumes:
        resume = sorted(student.resumes, key=lambda r: r.uploaded_at, reverse=True)[0]

    eligibility = evaluate_eligibility(student, drive, resume)
    if not eligibility.eligible:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Not eligible for this drive", "reasons": eligibility.reasons},
        )

    application = Application(
        student_id=student.id,
        drive_id=drive.id,
        resume_id=resume.id if resume else None,
        match_score=eligibility.match_score,
        missing_skills=eligibility.missing_skills,
    )
    db.add(application)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate application blocked by database constraint",
        )

    db.refresh(application)
    return application


@router.get("/applications/me", response_model=list[ApplicationOut])
def my_applications(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    student = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")

    return (
        db.query(Application)
        .filter(Application.student_id == student.id)
        .order_by(Application.applied_at.desc())
        .all()
    )


@router.get("/drives/{drive_id}/applications", response_model=list[ApplicationOut])
def list_drive_applications(
    drive_id: int,
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    return (
        db.query(Application)
        .filter(Application.drive_id == drive_id)
        .order_by(Application.match_score.desc(), Application.applied_at.asc())
        .all()
    )


@router.patch("/applications/{application_id}/status", response_model=ApplicationOut)
def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found")

    if (
        payload.status != app_record.status
        and payload.status not in ALLOWED_STATUS_TRANSITIONS[app_record.status]
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot change application status from {app_record.status.value} to {payload.status.value}",
        )

    app_record.status = payload.status
    db.flush()
    app_record.student.is_placed = (
        db.query(Application.id)
        .filter(
            Application.student_id == app_record.student_id,
            Application.status == ApplicationStatus.SELECTED,
        )
        .first()
        is not None
    )

    db.commit()
    db.refresh(app_record)
    return app_record


@router.post("/interviews/auto-schedule", response_model=list[InterviewSlotOut])
def auto_schedule_interviews(
    payload: ScheduleRequest,
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    drive = db.query(RecruitmentDrive).filter(RecruitmentDrive.id == payload.drive_id).first()
    if not drive:
        raise HTTPException(status_code=404, detail="Drive not found")

    return allocate_interview_slots(
        db=db,
        drive_id=payload.drive_id,
        start_time=payload.start_time,
        slot_duration_minutes=payload.slot_duration_minutes,
        gap_minutes=payload.gap_minutes,
        panel_names=payload.panel_names,
        room_or_link_prefix=payload.room_or_link_prefix,
    )