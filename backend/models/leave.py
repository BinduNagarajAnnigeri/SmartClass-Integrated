from database import db


class TeacherLeave(db.Model):
    __tablename__ = "teacher_leaves"

    leave_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.teacher_id", ondelete="RESTRICT"), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    status = db.Column(db.Enum("pending", "approved", "rejected"), nullable=False, default="pending")
    submitted_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())
    approved_by = db.Column(db.String(120), nullable=True)

    def to_dict(self):
        return {
            "leave_id": self.leave_id,
            "teacher_id": self.teacher_id,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "reason": self.reason,
            "status": self.status,
            "approved_by": self.approved_by,
        }
