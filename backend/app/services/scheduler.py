from datetime import datetime, timedelta
from typing import List

from sqlalchemy.orm import Session

from app.models.models import Application, ApplicationStatus, InterviewSlot


def allocate_interview_slots(
    db: Session,
    drive_id: int,
    start_time: datetime,
    slot_duration_minutes: int = 30,
    gap_minutes: int = 10,
    panel_names: List[str] | None = None,
    room_or_link_prefix: str = "Placement Room",
) -> List[InterviewSlot]:
    panels = panel_names or ["Panel A", "Panel B"]
    step = timedelta(minutes=slot_duration_minutes + gap_minutes)
    duration = timedelta(minutes=slot_duration_minutes)

    shortlisted_apps = (
        db.query(Application)
        .filter(
            Application.drive_id == drive_id,
            Application.status == ApplicationStatus.SHORTLISTED,
            Application.interview_slot == None,  # noqa: E711
        )
        .order_by(Application.match_score.desc(), Application.applied_at.asc())
        .all()
    )

    existing_slots = (
        db.query(InterviewSlot)
        .filter(InterviewSlot.drive_id == drive_id)
        .all()
    )
    panel_next_start = {panel: start_time for panel in panels}
    for slot in existing_slots:
        if slot.panel_name in panel_next_start and slot.end_time > panel_next_start[slot.panel_name]:
            panel_next_start[slot.panel_name] = slot.end_time + timedelta(minutes=gap_minutes)

    created_slots: List[InterviewSlot] = []
    for idx, app in enumerate(shortlisted_apps):
        panel = panels[idx % len(panels)]
        slot_start = panel_next_start[panel]
        slot_end = slot_start + duration

        new_slot = InterviewSlot(
            drive_id=drive_id,
            application_id=app.id,
            panel_name=panel,
            start_time=slot_start,
            end_time=slot_end,
            meeting_link_or_room=f"{room_or_link_prefix} - {panel} (Slot {idx + 1})",
        )
        app.status = ApplicationStatus.INTERVIEW_SCHEDULED
        panel_next_start[panel] = slot_start + step
        db.add(new_slot)
        created_slots.append(new_slot)

    db.commit()
    for slot in created_slots:
        db.refresh(slot)
    return created_slots