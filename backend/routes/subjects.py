from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from database import db
from models import Subject, Semester, Section, Curriculum
from utils.validators import require_fields
from models.substitution import SubstitutionHistory  # adjust class name if needed in models/substitution.py
from models.teacher import Teacher, TeacherSubject

# Add inside subjects_bp (or register in app.py):

subjects_bp = Blueprint("subjects", __name__, url_prefix="/api")


@subjects_bp.route("/subjects", methods=["GET"])
def list_subjects():
    dept = request.args.get("department")
    query = Subject.query
    if dept:
        query = query.filter(Subject.department == dept)
    subjects = query.order_by(Subject.subject_id.asc()).all()
    return jsonify([s.to_dict() for s in subjects]), 200


 

from models.teacher import Teacher, TeacherSubject

@subjects_bp.route("/subjects", methods=["POST"])
def create_subject():
    data = request.get_json(silent=True) or {}
    name = (data.get("subject_name") or "").strip()
    dept = (data.get("department") or "CSE").strip()
    semester_id = data.get("semester_id")
    periods_per_week = int(data.get("credits") or data.get("periods_per_week", 4))

    if not name:
        return jsonify({"error": "subject_name is required"}), 400

    subject = Subject.query.filter_by(subject_name=name, department=dept).first()
    if not subject:
        subject = Subject(subject_name=name, department=dept)
        db.session.add(subject)
        db.session.flush()

        eligible_teachers = Teacher.query.filter_by(department=dept, status="active").limit(2).all()
        for t in eligible_teachers:
            db.session.add(TeacherSubject(
                teacher_id=t.teacher_id,
                subject_id=subject.subject_id,
                expertise_level="expert",
            ))

    if semester_id:
        curr = Curriculum.query.filter_by(
            semester_id=int(semester_id),
            subject_id=subject.subject_id,
        ).first()
        if curr:
            curr.periods_per_week = periods_per_week
        else:
            db.session.add(Curriculum(
                semester_id=int(semester_id),
                subject_id=subject.subject_id,
                periods_per_week=periods_per_week,
            ))

    db.session.commit()
    return jsonify(subject.to_dict()), 201



@subjects_bp.route("/semesters", methods=["GET"])
def list_semesters():
    semesters = Semester.query.order_by(Semester.semester_number.asc()).all()
    result = []
    for sem in semesters:
        item = sem.to_dict()
        item["sections"] = [sec.to_dict() for sec in sem.sections]
        item["curriculum"] = [curr.to_dict() for curr in sem.curriculum_entries]
        result.append(item)
    return jsonify(result), 200


@subjects_bp.route("/semesters", methods=["POST"])
def create_semester_and_sections():
    data = request.get_json(silent=True) or {}
    sem_num = data.get("semester_number")
    sections_list = data.get("sections", ["A", "B"])
    use_default_subjects = data.get("use_default_subjects", False)

    if not sem_num:
        return jsonify({"error": "semester_number is required"}), 400

    semester = Semester.query.filter_by(semester_number=int(sem_num)).first()
    if not semester:
        semester = Semester(semester_number=int(sem_num))
        db.session.add(semester)
        db.session.flush()

    created_sections = []
    for sec_name in sections_list:
        clean_name = str(sec_name).strip().upper()
        if not clean_name:
            continue
        existing = Section.query.filter_by(semester_id=semester.semester_id, section_name=clean_name).first()
        if not existing:
            sec = Section(semester_id=semester.semester_id, section_name=clean_name)
            db.session.add(sec)
            created_sections.append(clean_name)

    # Reset curriculum for this semester so only the newly entered subjects/credits are scheduled
    Curriculum.query.filter_by(semester_id=semester.semester_id).delete()

    if use_default_subjects:
        for subj in Subject.query.limit(3).all():
            db.session.add(Curriculum(semester_id=semester.semester_id, subject_id=subj.subject_id, periods_per_week=4))

    db.session.commit()
    return jsonify({
        "message": f"Semester {sem_num} configured",
        "semester": semester.to_dict(),
        "sections_added": created_sections
    }), 201



@subjects_bp.route("/curriculum", methods=["POST"])
def upsert_curriculum():
    data = request.get_json(silent=True) or {}
    errors = require_fields(data, ["semester_id", "subject_id", "periods_per_week"])
    if errors:
        return jsonify({"errors": errors}), 400

    periods = int(data["periods_per_week"])
    if periods <= 0 or periods > 30:
        return jsonify({"error": "periods_per_week must be between 1 and 30"}), 400

    semester = Semester.query.get(int(data["semester_id"]))
    if not semester:
        return jsonify({"error": "Semester not found"}), 404

    subject = Subject.query.get(int(data["subject_id"]))
    if not subject:
        return jsonify({"error": "Subject not found"}), 404

    entry = Curriculum.query.filter_by(
        semester_id=semester.semester_id, subject_id=subject.subject_id
    ).first()
    if entry:
        entry.periods_per_week = periods
    else:
        entry = Curriculum(
            semester_id=semester.semester_id,
            subject_id=subject.subject_id,
            periods_per_week=periods,
        )
        db.session.add(entry)

    db.session.commit()
    return jsonify(entry.to_dict()), 201
