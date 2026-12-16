from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from database import db
from models import Teacher, TeacherSubject, TeacherAvailability, Subject
from utils.validators import (
    VALID_DAYS,
    VALID_EXPERTISE,
    VALID_TEACHER_STATUS,
    is_valid_period,
    require_fields,
)

teachers_bp = Blueprint("teachers", __name__, url_prefix="/api/teachers")


@teachers_bp.route("", methods=["GET"])
def list_teachers():
    dept = request.args.get("department")
    status = request.args.get("status")

    query = Teacher.query
    if dept:
        query = query.filter(Teacher.department == dept)
    if status:
        query = query.filter(Teacher.status == status)

    teachers = query.order_by(Teacher.teacher_id.asc()).all()
    return jsonify([t.to_dict() for t in teachers]), 200


@teachers_bp.route("", methods=["POST"])
def create_teacher():
    data = request.get_json(silent=True) or {}
    errors = require_fields(data, ["teacher_name", "department", "email"])
    if errors:
        return jsonify({"errors": errors}), 400

    status = data.get("status", "active")
    if status not in VALID_TEACHER_STATUS:
        return jsonify({"error": f"Invalid status. Allowed: {sorted(VALID_TEACHER_STATUS)}"}), 400

    teacher = Teacher(
        teacher_name=data["teacher_name"].strip(),
        department=data["department"].strip(),
        email=data["email"].strip().lower(),
        experience_years=int(data.get("experience_years", 0)),
        weekly_teaching_capacity=int(data.get("weekly_teaching_capacity", 18)),
        weekly_substitution_capacity=int(data.get("weekly_substitution_capacity", 6)),
        status=status,
    )

    try:
        db.session.add(teacher)
        db.session.commit()
        return jsonify(teacher.to_dict()), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A teacher with this email already exists"}), 409


@teachers_bp.route("/<int:teacher_id>", methods=["GET"])
def get_teacher(teacher_id):
    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    payload = teacher.to_dict()
    payload["subjects"] = [
        {
            "subject_id": ts.subject_id,
            "subject_name": ts.subject.subject_name if ts.subject else None,
            "expertise_level": ts.expertise_level,
        }
        for ts in teacher.subject_mappings
    ]
    return jsonify(payload), 200


@teachers_bp.route("/<int:teacher_id>", methods=["PUT"])
def update_teacher(teacher_id):
    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    data = request.get_json(silent=True) or {}
    if "teacher_name" in data and data["teacher_name"]:
        teacher.teacher_name = data["teacher_name"].strip()
    if "department" in data and data["department"]:
        teacher.department = data["department"].strip()
    if "email" in data and data["email"]:
        teacher.email = data["email"].strip().lower()
    if "experience_years" in data:
        teacher.experience_years = int(data["experience_years"])
    if "weekly_teaching_capacity" in data:
        teacher.weekly_teaching_capacity = int(data["weekly_teaching_capacity"])
    if "weekly_substitution_capacity" in data:
        teacher.weekly_substitution_capacity = int(data["weekly_substitution_capacity"])
    if "status" in data:
        if data["status"] not in VALID_TEACHER_STATUS:
            return jsonify({"error": "Invalid teacher status"}), 400
        teacher.status = data["status"]

    try:
        db.session.commit()
        return jsonify(teacher.to_dict()), 200
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Email conflict while updating teacher"}), 409


@teachers_bp.route("/<int:teacher_id>", methods=["DELETE"])
def delete_teacher(teacher_id):
    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    teacher.status = "inactive"
    db.session.commit()
    return jsonify({"message": "Teacher marked as inactive", "teacher": teacher.to_dict()}), 200


@teachers_bp.route("/<int:teacher_id>/subjects", methods=["POST"])
def assign_teacher_subject(teacher_id):
    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    data = request.get_json(silent=True) or {}
    errors = require_fields(data, ["subject_id"])
    if errors:
        return jsonify({"errors": errors}), 400

    subject = Subject.query.get(int(data["subject_id"]))
    if not subject:
        return jsonify({"error": "Subject not found"}), 404

    level = data.get("expertise_level", "intermediate")
    if level not in VALID_EXPERTISE:
        return jsonify({"error": f"Invalid expertise_level. Allowed: {sorted(VALID_EXPERTISE)}"}), 400

    mapping = TeacherSubject.query.filter_by(
        teacher_id=teacher_id, subject_id=subject.subject_id
    ).first()

    if mapping:
        mapping.expertise_level = level
    else:
        mapping = TeacherSubject(
            teacher_id=teacher_id,
            subject_id=subject.subject_id,
            expertise_level=level,
        )
        db.session.add(mapping)

    db.session.commit()
    return jsonify(mapping.to_dict()), 201


@teachers_bp.route("/<int:teacher_id>/availability", methods=["PUT"])
def set_teacher_availability(teacher_id):
    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    data = request.get_json(silent=True) or {}
    errors = require_fields(data, ["day", "period_number", "is_available"])
    if errors:
        return jsonify({"errors": errors}), 400

    day = data["day"]
    period = data["period_number"]
    if day not in VALID_DAYS or not is_valid_period(period):
        return jsonify({"error": "Invalid day (Monday-Friday) or period_number (1-6)"}), 400

    slot = TeacherAvailability.query.filter_by(
        teacher_id=teacher_id, day=day, period_number=period
    ).first()
    if slot:
        slot.is_available = bool(data["is_available"])
    else:
        slot = TeacherAvailability(
            teacher_id=teacher_id,
            day=day,
            period_number=period,
            is_available=bool(data["is_available"]),
        )
        db.session.add(slot)

    db.session.commit()
    return jsonify(slot.to_dict()), 200
