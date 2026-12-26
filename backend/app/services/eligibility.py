from datetime import datetime, timezone
from typing import List

from app.models.models import RecruitmentDrive, Resume, StudentProfile
from app.schemas.schemas import EligibilityResult
from app.services.resume_parser import compute_skill_gap


def evaluate_eligibility(
    student: StudentProfile,
    drive: RecruitmentDrive,
    resume: Resume | None = None,
) -> EligibilityResult:
    reasons: List[str] = []

    if not drive.is_active:
        reasons.append("Recruitment drive is closed")

    if drive.deadline:
        deadline = drive.deadline
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if deadline <= datetime.now(timezone.utc):
            reasons.append("Recruitment drive application deadline has passed")

    if not student.academic_records_verified:
        reasons.append("Student academic records have not been verified")

    if student.cgpa < drive.min_cgpa:
        reasons.append(f"CGPA {student.cgpa:.2f} is below cutoff {drive.min_cgpa:.2f}")

    if student.active_backlogs > drive.max_backlogs:
        reasons.append(
            f"Active backlogs ({student.active_backlogs}) exceed limit ({drive.max_backlogs})"
        )

    if student.graduation_year != drive.graduation_year:
        reasons.append(
            f"Graduation year {student.graduation_year} does not match {drive.graduation_year}"
        )

    allowed_depts = {d.strip().upper() for d in (drive.allowed_departments or [])}
    if allowed_depts and student.department.strip().upper() not in allowed_depts:
        reasons.append(
            f"Department {student.department.upper()} not in allowed list {sorted(allowed_depts)}"
        )

    combined_skills = set(student.skills or [])
    if resume and resume.extracted_skills:
        combined_skills.update(resume.extracted_skills)

    match_score, matched_skills, missing_skills = compute_skill_gap(
        combined_skills, drive.required_skills or []
    )

    return EligibilityResult(
        eligible=len(reasons) == 0,
        reasons=reasons,
        match_score=match_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
    )