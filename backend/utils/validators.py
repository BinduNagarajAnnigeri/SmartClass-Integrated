from datetime import datetime

VALID_DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday"}
VALID_TEACHER_STATUS = {"active", "inactive", "on_leave"}
VALID_EXPERTISE = {"beginner", "intermediate", "expert"}


def require_fields(data, required):
    if not isinstance(data, dict):
        return ["Request body must be a JSON object"]
    missing = [field for field in required if data.get(field) in (None, "")]
    return [f"Missing required field: {field}" for field in missing]


def parse_iso_date(date_str):
    if not isinstance(date_str, str):
        return None
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def is_valid_period(period):
    return isinstance(period, int) and not isinstance(period, bool) and 1 <= period <= 6
