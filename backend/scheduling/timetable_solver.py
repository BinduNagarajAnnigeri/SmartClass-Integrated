from ortools.sat.python import cp_model
from models.timetable import Timetable

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
PERIODS = [1, 2, 3, 4, 5, 6]
EXPERTISE_PENALTY = {"expert": 0, "intermediate": 2, "beginner": 5}


class TimetableSolver:
    def __init__(
        self,
        sections: list[dict],
        curriculum: list[dict],
        teachers: list[dict],
        teacher_subjects: list[dict],
        availability: set[tuple[int, str, int]],
        max_time_seconds: float = 10.0,
    ):
        self.sections = sections
        self.curriculum = curriculum
        self.teachers = [t for t in teachers if t.get("status", "active") == "active"]
        self.teacher_subjects = teacher_subjects
        self.max_time_seconds = max_time_seconds

        # Identify target semester_id(s) being generated so we don't block our own old draft slots
        target_sem_ids = {s["semester_id"] for s in sections if "semester_id" in s}

        # Fetch all existing timetable bookings from OTHER semesters across the entire institution
        global_busy_slots: set[tuple[int, str, int]] = set()
        self.global_teacher_load: dict[int, int] = {}

        query = Timetable.query
        if target_sem_ids:
            query = query.filter(~Timetable.semester_id.in_(target_sem_ids))

        for entry in query.all():
            global_busy_slots.add((entry.teacher_id, entry.day, entry.period_number))
            self.global_teacher_load[entry.teacher_id] = (
                self.global_teacher_load.get(entry.teacher_id, 0) + 1
            )

        # Remove globally occupied teacher slots from available slots
        self.availability = availability - global_busy_slots

    def solve(self) -> dict:
        model = cp_model.CpModel()

        active_teacher_ids = {t["teacher_id"] for t in self.teachers}
        # Subtract existing teaching periods in other semesters from each teacher's weekly capacity
        teacher_cap = {
            t["teacher_id"]: max(
                0,
                int(t.get("weekly_teaching_capacity", 18))
                - self.global_teacher_load.get(t["teacher_id"], 0),
            )
            for t in self.teachers
        }

        # Map subject_id -> list of (teacher_id, penalty)
        subj_to_teachers: dict[int, list[tuple[int, int]]] = {}
        for ts in self.teacher_subjects:
            tid = ts["teacher_id"]
            if tid not in active_teacher_ids:
                continue
            sid = ts["subject_id"]
            penalty = EXPERTISE_PENALTY.get(ts.get("expertise_level", "intermediate"), 2)
            subj_to_teachers.setdefault(sid, []).append((tid, penalty))

        # Decision variables: x[(section_id, subject_id, teacher_id, day_idx, period)] -> BoolVar
        x: dict[tuple[int, int, int, int, int], cp_model.IntVar] = {}
        objective_terms = []

        sec_subj_vars: dict[tuple[int, int], list[cp_model.IntVar]] = {}
        sec_slot_vars: dict[tuple[int, int, int], list[cp_model.IntVar]] = {}
        teach_slot_vars: dict[tuple[int, int, int], list[cp_model.IntVar]] = {}
        sec_subj_day_vars: dict[tuple[int, int, int], list[cp_model.IntVar]] = {}

        for sec in self.sections:
            sec_id = sec["section_id"]
            for curr in self.curriculum:
                subj_id = curr["subject_id"]
                candidates = subj_to_teachers.get(subj_id, [])
                for tid, exp_penalty in candidates:
                    for d_idx, day in enumerate(DAYS):
                        for p in PERIODS:
                            if (tid, day, p) not in self.availability:
                                continue
                            var = model.NewBoolVar(f"x_s{sec_id}_sub{subj_id}_t{tid}_d{d_idx}_p{p}")
                            key = (sec_id, subj_id, tid, d_idx, p)
                            x[key] = var

                            sec_subj_vars.setdefault((sec_id, subj_id), []).append(var)
                            sec_slot_vars.setdefault((sec_id, d_idx, p), []).append(var)
                            teach_slot_vars.setdefault((tid, d_idx, p), []).append(var)
                            sec_subj_day_vars.setdefault((sec_id, subj_id, d_idx), []).append(var)

                            if exp_penalty > 0:
                                objective_terms.append(exp_penalty * var)

        # Hard constraint 1: Exact weekly periods per (section, subject)
        for sec in self.sections:
            sec_id = sec["section_id"]
            for curr in self.curriculum:
                subj_id = curr["subject_id"]
                req_periods = int(curr["periods_per_week"])
                vars_for_pair = sec_subj_vars.get((sec_id, subj_id), [])
                if len(vars_for_pair) < req_periods:
                    return {
                        "status": "INFEASIBLE",
                        "reason": f"Not enough available teacher slots for section {sec_id}, subject {subj_id} (need {req_periods}, found {len(vars_for_pair)})",
                        "assignments": [],
                    }
                model.Add(sum(vars_for_pair) == req_periods)

        # Hard constraint 2: At most 1 class per (section, day, period)
        for slot_vars in sec_slot_vars.values():
            model.Add(sum(slot_vars) <= 1)

        # Hard constraint 3: At most 1 class per (teacher, day, period)
        for slot_vars in teach_slot_vars.values():
            model.Add(sum(slot_vars) <= 1)

        # Hard constraint 4: Remaining weekly teaching capacity per teacher
        for tid, cap in teacher_cap.items():
            t_vars = [
                var
                for (_, _, t_id, _, _), var in x.items()
                if t_id == tid
            ]
            if t_vars:
                model.Add(sum(t_vars) <= cap)

        # Soft constraint: Penalize more than 2 periods of the same subject in one section on one day
        for (sec_id, subj_id, d_idx), day_vars in sec_subj_day_vars.items():
            if len(day_vars) > 2:
                excess = model.NewIntVar(0, len(day_vars), f"excess_s{sec_id}_sub{subj_id}_d{d_idx}")
                model.Add(excess >= sum(day_vars) - 2)
                objective_terms.append(4 * excess)

        if objective_terms:
            model.Minimize(sum(objective_terms))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.max_time_seconds
        status_code = solver.Solve(model)

        status_name = solver.StatusName(status_code)
        if status_code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return {
                "status": status_name,
                "reason": "No valid timetable found under current global constraints",
                "assignments": [],
            }

        assignments = []
        for (sec_id, subj_id, tid, d_idx, p), var in x.items():
            if solver.Value(var) == 1:
                assignments.append({
                    "section_id": sec_id,
                    "subject_id": subj_id,
                    "teacher_id": tid,
                    "day": DAYS[d_idx],
                    "period_number": p,
                })

        assignments.sort(key=lambda r: (r["section_id"], DAYS.index(r["day"]), r["period_number"]))
        return {
            "status": status_name,
            "objective_value": solver.ObjectiveValue() if objective_terms else 0,
            "assignments": assignments,
        }
