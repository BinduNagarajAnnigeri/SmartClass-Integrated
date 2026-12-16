
USE smartclass_db;

-- 1. Find classes of the absent teacher

SELECT
    ta.absence_id,
    ta.absence_date,
    t.teacher_name AS absent_teacher,
    tt.timetable_id,
    tt.day_of_week,
    p.period_number,
    s.subject_name,
    c.class_name

FROM teacher_absence ta

JOIN teachers t
    ON ta.teacher_id = t.teacher_id

JOIN timetable tt
    ON ta.teacher_id = tt.teacher_id

JOIN periods p
    ON tt.period_id = p.period_id

JOIN subjects s
    ON tt.subject_id = s.subject_id

JOIN classes c
    ON tt.class_id = c.class_id

WHERE ta.absence_date = '2026-12-14'
AND tt.day_of_week = DAYNAME(ta.absence_date);



USE smartclass_db;

-- Find available substitute teachers

SELECT
    ta.absence_id,
    absent.teacher_name AS absent_teacher,
    s.subject_name,
    tt.day_of_week,
    tt.period_id,
    substitute.teacher_id AS substitute_teacher_id,
    substitute.teacher_name AS substitute_teacher

FROM teacher_absence ta

JOIN teachers absent
    ON ta.teacher_id = absent.teacher_id

JOIN timetable tt
    ON ta.teacher_id = tt.teacher_id

JOIN subjects s
    ON tt.subject_id = s.subject_id

JOIN teachers substitute
    ON substitute.teacher_id != ta.teacher_id
    AND substitute.status = 'Active'

JOIN teacher_subjects ts
    ON ts.teacher_id = substitute.teacher_id
    AND ts.subject_id = tt.subject_id

LEFT JOIN timetable busy
    ON busy.teacher_id = substitute.teacher_id
    AND busy.day_of_week = tt.day_of_week
    AND busy.period_id = tt.period_id

WHERE ta.absence_date = '2026-12-14'
AND tt.day_of_week = DAYNAME(ta.absence_date)
AND busy.teacher_id IS NULL;



-- Step 3: Allocate substitute teacher

INSERT INTO substitutions
(absence_id, timetable_id, substitute_teacher_id,
 allocation_date, status)

SELECT
    ta.absence_id,
    tt.timetable_id,
    substitute.teacher_id,
    ta.absence_date,
    'Allocated'

FROM teacher_absence ta

JOIN timetable tt
    ON ta.teacher_id = tt.teacher_id

JOIN teachers substitute
    ON substitute.teacher_id = 3

WHERE ta.absence_id = 1
AND tt.period_id = 1
AND tt.day_of_week = 'Monday'
AND NOT EXISTS (
    SELECT 1
    FROM substitutions sub
    WHERE sub.absence_id = ta.absence_id
    AND sub.timetable_id = tt.timetable_id
);
