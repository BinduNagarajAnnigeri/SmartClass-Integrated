from pathlib import Path
from flask import Blueprint, jsonify, request
from database import db
from models import Teacher, TeacherLeave
from rag.vector_store import PolicyVectorStore
from services.substitution_service import approve_substitution, recommend_substitutes
from utils.validators import is_valid_period, parse_iso_date, require_fields

leaves_bp = Blueprint("leaves_and_subs", __name__, url_prefix="/api")


@leaves_bp.route("/leaves", methods=["GET"])
def list_leaves():
    status = request.args.get("status")
    query = TeacherLeave.query
    if status:
        query = query.filter(TeacherLeave.status == status)
    rows = query.order_by(TeacherLeave.leave_id.desc()).all()
    return jsonify([r.to_dict() for r in rows]), 200


@leaves_bp.route("/leaves", methods=["POST"])
def create_leave():
    data = request.get_json(silent=True) or {}
    errors = require_fields(data, ["teacher_id", "start_date", "end_date", "reason"])
    if errors:
        return jsonify({"errors": errors}), 400

    teacher = Teacher.query.get(int(data["teacher_id"]))
    if not teacher:
        return jsonify({"error": "Teacher not found"}), 404

    start_dt = parse_iso_date(data["start_date"])
    end_dt = parse_iso_date(data["end_date"])
    if not start_dt or not end_dt or end_dt < start_dt:
        return jsonify({"error": "Valid start_date and end_date (YYYY-MM-DD, end >= start) are required"}), 400

    leave = TeacherLeave(
        teacher_id=teacher.teacher_id,
        start_date=start_dt,
        end_date=end_dt,
        reason=data["reason"].strip(),
        status="pending",
    )
    db.session.add(leave)
    db.session.commit()
    return jsonify(leave.to_dict()), 201


@leaves_bp.route("/leaves/<int:leave_id>/approve", methods=["PUT"])
def approve_leave(leave_id):
    leave = TeacherLeave.query.get(leave_id)
    if not leave:
        return jsonify({"error": "Leave request not found"}), 404

    data = request.get_json(silent=True) or {}
    leave.status = "approved"
    leave.approved_by = data.get("approved_by", "hod")
    db.session.commit()
    return jsonify(leave.to_dict()), 200


@leaves_bp.route("/leaves/<int:leave_id>/reject", methods=["PUT"])
def reject_leave(leave_id):
    leave = TeacherLeave.query.get(leave_id)
    if not leave:
        return jsonify({"error": "Leave request not found"}), 404

    data = request.get_json(silent=True) or {}
    leave.status = "rejected"
    leave.approved_by = data.get("approved_by", "hod")
    db.session.commit()
    return jsonify(leave.to_dict()), 200


@leaves_bp.route("/substitutions/recommend", methods=["GET"])
def get_substitution_recommendations():
    absent_teacher_id = request.args.get("absent_teacher_id", type=int)
    subject_id = request.args.get("subject_id", type=int)
    section_id = request.args.get("section_id", type=int)
    date_str = request.args.get("date")
    period_number = request.args.get("period_number", type=int)

    if not all([absent_teacher_id, subject_id, section_id, date_str, period_number]):
        return jsonify({
            "error": "Query params required: absent_teacher_id, subject_id, section_id, date, period_number"
        }), 400

    target_dt = parse_iso_date(date_str)
    if not target_dt or not is_valid_period(period_number):
        return jsonify({"error": "Invalid date (YYYY-MM-DD) or period_number (1-6)"}), 400

    outcome = recommend_substitutes(
        absent_teacher_id=absent_teacher_id,
        subject_id=subject_id,
        section_id=section_id,
        target_date=target_dt,
        period_number=period_number,
    )
    code = outcome.pop("status_code", 200)
    return jsonify(outcome), code


@leaves_bp.route("/substitutions/approve", methods=["POST"])
def post_approve_substitution():
    data = request.get_json(silent=True) or {}
    errors = require_fields(
        data,
        ["absent_teacher_id", "substitute_teacher_id", "subject_id", "section_id", "date", "period_number"],
    )
    if errors:
        return jsonify({"errors": errors}), 400

    target_dt = parse_iso_date(data["date"])
    period_num = int(data["period_number"])
    if not target_dt or not is_valid_period(period_num):
        return jsonify({"error": "Invalid date (YYYY-MM-DD) or period_number (1-6)"}), 400

    outcome = approve_substitution(
        absent_teacher_id=int(data["absent_teacher_id"]),
        substitute_teacher_id=int(data["substitute_teacher_id"]),
        subject_id=int(data["subject_id"]),
        section_id=int(data["section_id"]),
        target_date=target_dt,
        period_number=period_num,
        approved_by=data.get("approved_by", "hod"),
    )
    code = outcome.pop("status_code", 200)
    return jsonify(outcome), code

from models import Teacher, TeacherLeave, SubstitutionHistory, Subject, Section

@leaves_bp.route("/substitutions", methods=["GET"])
def list_substitutions():
    rows = SubstitutionHistory.query.order_by(SubstitutionHistory.substitution_id.desc()).all()
    results = []
    for r in rows:
        item = r.to_dict() if hasattr(r, "to_dict") else {}
        absent_t = Teacher.query.get(r.absent_teacher_id)
        sub_t = Teacher.query.get(r.substitute_teacher_id)
        subj = Subject.query.get(r.subject_id)
        sec = Section.query.get(r.section_id)
        item.update({
            "substitution_id": getattr(r, "substitution_id", None),
            "absent_teacher_id": r.absent_teacher_id,
            "absent_teacher_name": absent_t.teacher_name if absent_t else f"Teacher #{r.absent_teacher_id}",
            "substitute_teacher_id": r.substitute_teacher_id,
            "substitute_teacher_name": sub_t.teacher_name if sub_t else f"Teacher #{r.substitute_teacher_id}",
            "subject_name": subj.subject_name if subj else f"Subject #{r.subject_id}",
            "section_name": sec.section_name if sec else f"Section #{r.section_id}",
            "date": str(getattr(r, "date", getattr(r, "substitution_date", ""))),
            "period_number": r.period_number,
        })
        results.append(item)
    return jsonify(results), 200


@leaves_bp.route("/rules/index", methods=["POST"])
def index_policy_rules():
    docs_dir = Path(__file__).resolve().parents[2] / "documents"
    store = PolicyVectorStore()
    indexed = store.index_folder(docs_dir)
    return jsonify({"indexed_chunks": indexed, "documents_dir": str(docs_dir)}), 200
