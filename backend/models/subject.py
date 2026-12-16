from database import db


class Subject(db.Model):
    __tablename__ = "subjects"
    __table_args__ = (
        db.UniqueConstraint("subject_name", "department", name="uq_subject_name_dept"),
    )

    subject_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject_name = db.Column(db.String(150), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    teacher_mappings = db.relationship("TeacherSubject", backref="subject", lazy=True)
    curriculum_entries = db.relationship("Curriculum", backref="subject", lazy=True)

    def to_dict(self):
        return {
            "subject_id": self.subject_id,
            "subject_name": self.subject_name,
            "department": self.department,
        }


class Semester(db.Model):
    __tablename__ = "semesters"

    semester_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    semester_number = db.Column(db.Integer, nullable=False, unique=True)

    sections = db.relationship("Section", backref="semester", lazy=True)
    curriculum_entries = db.relationship("Curriculum", backref="semester", lazy=True)

    def to_dict(self):
        return {
            "semester_id": self.semester_id,
            "semester_number": self.semester_number,
        }


class Section(db.Model):
    __tablename__ = "sections"
    __table_args__ = (
        db.UniqueConstraint("semester_id", "section_name", name="uq_semester_section"),
    )

    section_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    semester_id = db.Column(db.Integer, db.ForeignKey("semesters.semester_id", ondelete="RESTRICT"), nullable=False)
    section_name = db.Column(db.String(20), nullable=False)

    def to_dict(self):
        return {
            "section_id": self.section_id,
            "semester_id": self.semester_id,
            "section_name": self.section_name,
        }


class Curriculum(db.Model):
    __tablename__ = "curriculum"
    __table_args__ = (
        db.UniqueConstraint("semester_id", "subject_id", name="uq_curriculum_sem_subj"),
    )

    curriculum_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    semester_id = db.Column(db.Integer, db.ForeignKey("semesters.semester_id", ondelete="RESTRICT"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.subject_id", ondelete="RESTRICT"), nullable=False)
    periods_per_week = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {
            "curriculum_id": self.curriculum_id,
            "semester_id": self.semester_id,
            "subject_id": self.subject_id,
            "periods_per_week": self.periods_per_week,
        }
