from datetime import date, timedelta
from sqlalchemy.exc import IntegrityError
from database import db
from models import (
    Section,
    Subject,
    SubstitutionHistory,
    Teacher,
    TeacherAvailability,
    TeacherSubject,
    TeacherWorkload,
    Timetable,
)

EXPERTISE_RANK = {"expert": 0, "intermediate": 1, "beginner": 2}
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def week_start_for(target_date: date) -> date:
    return target_date - timedelta(days=target_date.weekday())


def recommend_substitutes(
    absent_teacher_id: int,
    subject_id: int,
    section_id: int,
    target_date: date,
    period_number: int,
    limit: int = 5,
) -> dict:
    absent_teacher = Teacher.query.get(absent_teacher_id)
    if not absent_teacher:
        return {"ok": False, "status_code": 404, "error": "Absent teacher not found"}

    subject = Subject.query.get(subject_id)
    if not subject:
        return {"ok": False, "status_code": 404, "error": "Subject not found"}

    section = Section.query.get(section_id)
    if not section:
        return {"ok": False, "status_code": 404, "error": "Section not found"}

    day_name = DAY_NAMES[target_date.weekday()]
    if day_name not in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"):
        return {"ok": True, "status_code": 200, "candidates": [], "note": "Selected date is a weekend"}

    # Teachers mapped to this subject (excluding absent teacher)
    mapped_rows = (
        db.session.query(TeacherSubject, Teacher)
        .join(Teacher, TeacherSubject.teacher_id == Teacher.teacher_id)
        .filter(
            TeacherSubject.subject_id == subject_id,
            Teacher.teacher_id != absent_teacher_id,
            Teacher.status == "active",
        )
        .all()
    )

    # Teachers busy in regular timetable on this weekday & period
    busy_tt_ids = {
        row.teacher_id
        for row in Timetable.query.filter_by(day=day_name, period_number=period_number).all()
    }

    # Teachers already assigned an approved substitution on this exact date & period
    busy_sub_ids = {
        row.substitute_teacher_id
        for row in SubstitutionHistory.query.filter_by(
            date=target_date, period_number=period_number, status="approved"
        ).all()
    }

    wk_start = week_start_for(target_date)
    candidates = []

    for ts, teacher in mapped_rows:
        if teacher.teacher_id in busy_tt_ids or teacher.teacher_id in busy_sub_ids:
            continue

        avail = TeacherAvailability.query.filter_by(
            teacher_id=teacher.teacher_id, day=day_name, period_number=period_number
        ).first()
        if avail and not avail.is_available:
            continue

        workload = TeacherWorkload.query.filter_by(
            teacher_id=teacher.teacher_id, week_start_date=wk_start
        ).first()
        assigned_count = workload.substitution_periods_assigned if workload else 0
        sub_cap = (
            workload.substitution_capacity
            if workload
            else teacher.weekly_substitution_capacity
        )
        if assigned_count >= sub_cap:
            continue

        candidates.append({
            "teacher_id": teacher.teacher_id,
            "teacher_name": teacher.teacher_name,
            "department": teacher.department,
            "expertise_level": ts.expertise_level,
            "substitution_periods_assigned": assigned_count,
            "substitution_capacity": sub_cap,
            "workload_percentage": round((assigned_count / sub_cap) * 100.0, 2) if sub_cap > 0 else 0.0,
            "_exp_rank": EXPERTISE_RANK.get(ts.expertise_level, 2),
        })

    candidates.sort(
        key=lambda c: (
            c["_exp_rank"],
            c["substitution_periods_assigned"],
            -c["substitution_capacity"],
            c["teacher_id"],
        )
    )

    for c in candidates:
        c.pop("_exp_rank", None)

    return {
        "ok": True,
        "status_code": 200,
        "date": target_date.isoformat(),
        "day": day_name,
        "period_number": period_number,
        "candidates": candidates[:limit],
    }


def approve_substitution(
    absent_teacher_id: int,
    substitute_teacher_id: int,
    subject_id: int,
    section_id: int,
    target_date: date,
    period_number: int,
    approved_by: str = "admin",
) -> dict:
    if absent_teacher_id == substitute_teacher_id:
        return {"ok": False, "status_code": 400, "error": "Substitute teacher must differ from absent teacher"}

    wk_start = week_start_for(target_date)

    try:
        # Lock existing approved substitution for this slot if one exists
        existing_slot = (
            db.session.query(SubstitutionHistory)
            .filter_by(section_id=section_id, date=target_date, period_number=period_number, status="approved")
            .with_for_update()
            .first()
        )
        if existing_slot:
            db.session.rollback()
            return {"ok": False, "status_code": 409, "error": "An approved substitution already exists for this slot"}

        sub_teacher = (
            db.session.query(Teacher)
            .filter_by(teacher_id=substitute_teacher_id, status="active")
            .with_for_update()
            .first()
        )
        if not sub_teacher:
            db.session.rollback()
            return {"ok": False, "status_code": 404, "error": "Active substitute teacher not found"}

        workload = (
            db.session.query(TeacherWorkload)
            .filter_by(teacher_id=substitute_teacher_id, week_start_date=wk_start)
            .with_for_update()
            .first()
        )
        if not workload:
            workload = TeacherWorkload(
                teacher_id=substitute_teacher_id,
                week_start_date=wk_start,
                substitution_periods_assigned=0,
                substitution_capacity=sub_teacher.weekly_substitution_capacity,
            )
            db.session.add(workload)
            db.session.flush()

        if workload.substitution_periods_assigned >= workload.substitution_capacity:
            db.session.rollback()
            return {"ok": False, "status_code": 409, "error": "Substitute teacher has reached weekly substitution capacity"}

        record = SubstitutionHistory(
            absent_teacher_id=absent_teacher_id,
            substitute_teacher_id=substitute_teacher_id,
            subject_id=subject_id,
            section_id=section_id,
            date=target_date,
            period_number=period_number,
            status="approved",
            approved_by=approved_by,
        )
        workload.substitution_periods_assigned += 1
        db.session.add(record)
        db.session.commit()

        return {
            "ok": True,
            "status_code": 201,
            "substitution": record.to_dict(),
            "workload": workload.to_dict(),
        }
    except IntegrityError:
        db.session.rollback()
        return {"ok": False, "status_code": 409, "error": "Conflict while recording substitution"}
