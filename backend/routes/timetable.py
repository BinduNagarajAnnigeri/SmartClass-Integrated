from flask import Blueprint, jsonify, request
from database import db
from models import Timetable
from services.timetable_service import generate_semester_timetable

timetable_bp = Blueprint("timetable", __name__, url_prefix="/api/timetable")


@timetable_bp.route("/generate", methods=["POST"])
def generate_timetable():
    data = request.get_json(silent=True) or {}
    semester_id = data.get("semester_id")
    if semester_id is None:
        return jsonify({"error": "Missing required field: semester_id"}), 400

    try:
        sem_id = int(semester_id)
    except (TypeError, ValueError):
        return jsonify({"error": "semester_id must be an integer"}), 400

    use_rag = bool(data.get("use_rag", True))
    max_time = float(data.get("max_time_seconds", 10.0))

    outcome = generate_semester_timetable(
        semester_id=sem_id,
        use_rag=use_rag,
        max_time_seconds=max_time,
    )
    status_code = outcome.pop("status_code", 200 if outcome.get("ok") else 400)
    return jsonify(outcome), status_code


@timetable_bp.route("/<int:semester_id>", methods=["GET"])
def get_semester_timetable(semester_id):
    section_id = request.args.get("section_id", type=int)
    day = request.args.get("day")
    status = request.args.get("status")

    query = Timetable.query.filter_by(semester_id=semester_id)
    if section_id:
        query = query.filter_by(section_id=section_id)
    if day:
        query = query.filter_by(day=day)
    if status:
        query = query.filter_by(status=status)

    rows = query.order_by(Timetable.section_id.asc(), Timetable.timetable_id.asc()).all()
    return jsonify([r.to_dict() for r in rows]), 200


@timetable_bp.route("/<int:timetable_id>/approve", methods=["PUT"])
def approve_timetable_entry(timetable_id):
    entry = Timetable.query.get(timetable_id)
    if not entry:
        return jsonify({"error": "Timetable entry not found"}), 404

    entry.status = "approved"
    db.session.commit()
    return jsonify(entry.to_dict()), 200

@timetable_bp.route("/timetable/<int:timetable_id>/disapprove", methods=["PUT"])
def disapprove_timetable_slot(timetable_id):
    slot = Timetable.query.get(timetable_id)
    if not slot:
        return jsonify({"error": "Timetable slot not found"}), 404

    slot.status = "draft"
    db.session.commit()
    return jsonify({"message": "Timetable slot disapproved", "slot": slot.to_dict()}), 200
