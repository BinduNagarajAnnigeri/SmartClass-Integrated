from database import db


class Timetable(db.Model):
    __tablename__ = "timetable"
    __table_args__ = (
        db.UniqueConstraint("section_id", "day", "period_number", name="uq_section_slot"),
        db.UniqueConstraint("teacher_id", "day", "period_number", name="uq_teacher_slot"),
    )

    timetable_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    semester_id = db.Column(db.Integer, db.ForeignKey("semesters.semester_id", ondelete="RESTRICT"), nullable=False)
    section_id = db.Column(db.Integer, db.ForeignKey("sections.section_id", ondelete="RESTRICT"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.subject_id", ondelete="RESTRICT"), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.teacher_id", ondelete="RESTRICT"), nullable=False)
    day = db.Column(db.Enum("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"), nullable=False)
    period_number = db.Column(db.Integer, nullable=False)
    status = db.Column(db.Enum("draft", "approved", "substituted"), nullable=False, default="draft")
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    semester = db.relationship("Semester", backref="timetable_entries", lazy=True)
    section = db.relationship("Section", backref="timetable_entries", lazy=True)
    subject = db.relationship("Subject", backref="timetable_entries", lazy=True)
    teacher = db.relationship("Teacher", backref="timetable_entries", lazy=True)

    def to_dict(self):
        return {
            "timetable_id": self.timetable_id,
            "semester_id": self.semester_id,
            "section_id": self.section_id,
            "subject_id": self.subject_id,
            "teacher_id": self.teacher_id,
            "day": self.day,
            "period_number": self.period_number,
            "status": self.status,
        }
