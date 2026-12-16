from database import db


class Teacher(db.Model):
    __tablename__ = "teachers"

    teacher_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    teacher_name = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    experience_years = db.Column(db.Integer, nullable=False, default=0)
    weekly_teaching_capacity = db.Column(db.Integer, nullable=False, default=18)
    weekly_substitution_capacity = db.Column(db.Integer, nullable=False, default=6)
    status = db.Column(db.Enum("active", "inactive", "on_leave"), nullable=False, default="active")
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    subject_mappings = db.relationship("TeacherSubject", backref="teacher", lazy=True, cascade="all, delete-orphan")
    availability_slots = db.relationship("TeacherAvailability", backref="teacher", lazy=True, cascade="all, delete-orphan")
    leaves = db.relationship("TeacherLeave", backref="teacher", lazy=True)

    def to_dict(self):
        return {
            "teacher_id": self.teacher_id,
            "teacher_name": self.teacher_name,
            "department": self.department,
            "email": self.email,
            "experience_years": self.experience_years,
            "weekly_teaching_capacity": self.weekly_teaching_capacity,
            "weekly_substitution_capacity": self.weekly_substitution_capacity,
            "status": self.status,
        }


class TeacherSubject(db.Model):
    __tablename__ = "teacher_subjects"
    __table_args__ = (
        db.UniqueConstraint("teacher_id", "subject_id", name="uq_teacher_subject"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.teacher_id", ondelete="RESTRICT"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.subject_id", ondelete="RESTRICT"), nullable=False)
    expertise_level = db.Column(db.Enum("beginner", "intermediate", "expert"), nullable=False, default="intermediate")

    def to_dict(self):
        return {
            "id": self.id,
            "teacher_id": self.teacher_id,
            "subject_id": self.subject_id,
            "expertise_level": self.expertise_level,
        }


class TeacherAvailability(db.Model):
    __tablename__ = "teacher_availability"
    __table_args__ = (
        db.UniqueConstraint("teacher_id", "day", "period_number", name="uq_teacher_day_period"),
    )

    availability_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.teacher_id", ondelete="RESTRICT"), nullable=False)
    day = db.Column(db.Enum("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"), nullable=False)
    period_number = db.Column(db.Integer, nullable=False)
    is_available = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "availability_id": self.availability_id,
            "teacher_id": self.teacher_id,
            "day": self.day,
            "period_number": self.period_number,
            "is_available": bool(self.is_available),
        }
