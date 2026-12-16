from database import db


class SubstitutionHistory(db.Model):
    __tablename__ = "substitution_history"
    __table_args__ = (
        db.UniqueConstraint("section_id", "date", "period_number", "status", name="uq_sub_slot"),
    )

    substitution_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    absent_teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.teacher_id", ondelete="RESTRICT"), nullable=False)
    substitute_teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.teacher_id", ondelete="RESTRICT"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.subject_id", ondelete="RESTRICT"), nullable=False)
    section_id = db.Column(db.Integer, db.ForeignKey("sections.section_id", ondelete="RESTRICT"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    period_number = db.Column(db.Integer, nullable=False)
    status = db.Column(db.Enum("recommended", "approved", "cancelled"), nullable=False, default="recommended")
    approved_by = db.Column(db.String(120), nullable=True)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    absent_teacher = db.relationship("Teacher", foreign_keys=[absent_teacher_id], lazy=True)
    substitute_teacher = db.relationship("Teacher", foreign_keys=[substitute_teacher_id], lazy=True)
    subject = db.relationship("Subject", lazy=True)
    section = db.relationship("Section", lazy=True)

    def to_dict(self):
        return {
            "substitution_id": self.substitution_id,
            "absent_teacher_id": self.absent_teacher_id,
            "substitute_teacher_id": self.substitute_teacher_id,
            "subject_id": self.subject_id,
            "section_id": self.section_id,
            "date": self.date.isoformat() if self.date else None,
            "period_number": self.period_number,
            "status": self.status,
            "approved_by": self.approved_by,
        }


class TeacherWorkload(db.Model):
    __tablename__ = "teacher_workload"
    __table_args__ = (
        db.UniqueConstraint("teacher_id", "week_start_date", name="uq_teacher_week"),
    )

    workload_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.teacher_id", ondelete="RESTRICT"), nullable=False)
    week_start_date = db.Column(db.Date, nullable=False)
    substitution_periods_assigned = db.Column(db.Integer, nullable=False, default=0)
    substitution_capacity = db.Column(db.Integer, nullable=False, default=6)

    teacher = db.relationship("Teacher", backref="workloads", lazy=True)

    @property
    def workload_percentage(self):
        if not self.substitution_capacity or self.substitution_capacity <= 0:
            return 0.0
        return round((self.substitution_periods_assigned / self.substitution_capacity) * 100.0, 2)

    def to_dict(self):
        return {
            "workload_id": self.workload_id,
            "teacher_id": self.teacher_id,
            "week_start_date": self.week_start_date.isoformat() if self.week_start_date else None,
            "substitution_periods_assigned": self.substitution_periods_assigned,
            "substitution_capacity": self.substitution_capacity,
            "workload_percentage": self.workload_percentage,
        }
