import csv
import io
from collections import defaultdict

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.models import Application, ApplicationStatus, RecruitmentDrive, StudentProfile, User, UserRole

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Reports"])


@router.get("/summary")
def placement_summary(
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    students = db.query(StudentProfile).all()
    drives = db.query(RecruitmentDrive).all()
    applications = db.query(Application).all()

    dept_stats = defaultdict(lambda: {"total": 0, "placed": 0})
    for s in students:
        dept_stats[s.department]["total"] += 1
        if s.is_placed:
            dept_stats[s.department]["placed"] += 1

    company_stats = defaultdict(lambda: {"company": "", "drives": 0, "applications": 0, "selected": 0})
    for d in drives:
        c_name = d.company.name if d.company else f"Company #{d.company_id}"
        entry = company_stats[d.company_id]
        entry["company"] = c_name
        entry["drives"] += 1

    for a in applications:
        d = a.drive
        if d:
            entry = company_stats[d.company_id]
            entry["applications"] += 1
            if a.status == ApplicationStatus.SELECTED:
                entry["selected"] += 1

    total_students = len(students)
    placed_students = sum(1 for s in students if s.is_placed)
    placement_rate = round((placed_students / total_students) * 100.0, 1) if total_students else 0.0

    return {
        "total_students": total_students,
        "placed_students": placed_students,
        "placement_rate_pct": placement_rate,
        "total_drives": len(drives),
        "total_applications": len(applications),
        "by_department": [
            {
                "department": dept,
                "total": vals["total"],
                "placed": vals["placed"],
                "rate_pct": round((vals["placed"] / vals["total"]) * 100.0, 1) if vals["total"] else 0.0,
            }
            for dept, vals in sorted(dept_stats.items())
        ],
        "by_company": sorted(company_stats.values(), key=lambda x: x["company"]),
    }


@router.get("/report.csv")
def download_applications_csv(
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    rows = db.query(Application).order_by(Application.applied_at.desc()).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "application_id",
            "usn",
            "student_name",
            "department",
            "cgpa",
            "company",
            "role_title",
            "status",
            "match_score",
            "missing_skills",
            "interview_panel",
            "slot_start",
        ]
    )

    for app in rows:
        student = app.student
        drive = app.drive
        slot = app.interview_slot
        writer.writerow(
            [
                app.id,
                student.usn if student else "",
                student.user.full_name if student and student.user else "",
                student.department if student else "",
                student.cgpa if student else "",
                drive.company.name if drive and drive.company else "",
                drive.role_title if drive else "",
                app.status.value,
                app.match_score,
                "; ".join(app.missing_skills or []),
                slot.panel_name if slot else "",
                slot.start_time.isoformat() if slot else "",
            ]
        )

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=placement_report.csv"},
    )