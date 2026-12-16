from database import db
from models import (
    Curriculum,
    Section,
    Semester,
    Teacher,
    TeacherAvailability,
    TeacherSubject,
    Timetable,
)
from rag.qwen_retriever import QwenRuleRetriever
from scheduling.timetable_solver import TimetableSolver


def generate_semester_timetable(semester_id: int, use_rag: bool = True, max_time_seconds: float = 10.0) -> dict:
    semester = Semester.query.get(semester_id)
    if not semester:
        return {"ok": False, "status_code": 404, "error": "Semester not found"}

    sections = Section.query.filter_by(semester_id=semester_id).all()
    if not sections:
        return {"ok": False, "status_code": 400, "error": "No sections configured for this semester"}

    curriculum_rows = Curriculum.query.filter_by(semester_id=semester_id).all()
    if not curriculum_rows:
        return {"ok": False, "status_code": 400, "error": "No curriculum configured for this semester"}

    teachers = Teacher.query.filter_by(status="active").all()
    teacher_dicts = [t.to_dict() for t in teachers]

    ts_rows = TeacherSubject.query.all()
    ts_dicts = [ts.to_dict() for ts in ts_rows]

    avail_rows = TeacherAvailability.query.filter_by(is_available=True).all()
    availability_set = {(a.teacher_id, a.day, a.period_number) for a in avail_rows}

    rag_info = None
    if use_rag:
        retriever = QwenRuleRetriever()
        rag_info = retriever.extract_constraints(semester_id=semester_id)

    solver = TimetableSolver(
        sections=[{"section_id": s.section_id} for s in sections],
        curriculum=[c.to_dict() for c in curriculum_rows],
        teachers=teacher_dicts,
        teacher_subjects=ts_dicts,
        availability=availability_set,
        max_time_seconds=max_time_seconds,
    )
    result = solver.solve()

    if result["status"] not in ("OPTIMAL", "FEASIBLE"):
        return {
            "ok": False,
            "status_code": 422,
            "error": result.get("reason", "Unable to generate valid timetable"),
            "solver_status": result["status"],
        }

    # Replace existing draft timetable entries for this semester
    Timetable.query.filter_by(semester_id=semester_id).delete()
    db.session.flush()


    created_entries = []
    for item in result["assignments"]:
        entry = Timetable(
            semester_id=semester_id,
            section_id=item["section_id"],
            subject_id=item["subject_id"],
            teacher_id=item["teacher_id"],
            day=item["day"],
            period_number=item["period_number"],
            status="draft",
        )
        db.session.add(entry)
        created_entries.append(entry)

    db.session.commit()

    return {
        "ok": True,
        "status_code": 201,
        "semester_id": semester_id,
        "solver_status": result["status"],
        "objective_value": result.get("objective_value", 0),
        "generated_count": len(created_entries),
        "rag_policy_source": rag_info["source"] if rag_info else "disabled",
        "entries": [e.to_dict() for e in created_entries],
    }
