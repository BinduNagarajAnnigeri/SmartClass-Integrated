
USE smartclass_db;

-- Display complete substitution details

SELECT
    sub.substitution_id,
    t.teacher_name AS absent_teacher,
    st.teacher_name AS substitute_teacher,
    s.subject_name,
    c.class_name,
    p.period_number,
    sub.allocation_date,
    sub.status

FROM substitutions sub

JOIN teacher_absence ta
    ON sub.absence_id = ta.absence_id

JOIN teachers t
    ON ta.teacher_id = t.teacher_id

JOIN teachers st
    ON sub.substitute_teacher_id = st.teacher_id

JOIN timetable tt
    ON sub.timetable_id = tt.timetable_id

JOIN subjects s
    ON tt.subject_id = s.subject_id

JOIN classes c
    ON tt.class_id = c.class_id

JOIN periods p
    ON tt.period_id = p.period_id;



USE smartclass_db;

-- Test whether an absent teacher is assigned as their own substitute

SELECT
    sub.substitution_id,
    t.teacher_name AS absent_teacher,
    st.teacher_name AS substitute_teacher

FROM substitutions sub

JOIN teacher_absence ta
    ON sub.absence_id = ta.absence_id

JOIN teachers t
    ON ta.teacher_id = t.teacher_id

JOIN teachers st
    ON sub.substitute_teacher_id = st.teacher_id

WHERE ta.teacher_id = sub.substitute_teacher_id;

USE smartclass_db;

-- Test whether substitute teachers are qualified
-- to teach the allocated subject

SELECT
    sub.substitution_id,
    st.teacher_name AS substitute_teacher,
    s.subject_name

FROM substitutions sub

JOIN teacher_absence ta
    ON sub.absence_id = ta.absence_id

JOIN teachers st
    ON sub.substitute_teacher_id = st.teacher_id

JOIN timetable tt
    ON sub.timetable_id = tt.timetable_id

JOIN subjects s
    ON tt.subject_id = s.subject_id

WHERE NOT EXISTS (
    SELECT 1
    FROM teacher_subjects ts
    WHERE ts.teacher_id = st.teacher_id
    AND ts.subject_id = tt.subject_id
);



USE smartclass_db;

-- Check whether substitute teacher has another class
-- during the allocated period

SELECT
    sub.substitution_id,
    st.teacher_name AS substitute_teacher,
    sub.allocation_date,
    p.period_number,
    'Timetable Conflict' AS issue

FROM substitutions sub

JOIN teachers st
    ON sub.substitute_teacher_id = st.teacher_id

JOIN timetable original_tt
    ON sub.timetable_id = original_tt.timetable_id

JOIN timetable substitute_tt
    ON substitute_tt.teacher_id = sub.substitute_teacher_id
    AND substitute_tt.period_id = original_tt.period_id
    AND substitute_tt.day_of_week = DAYNAME(sub.allocation_date)

JOIN periods p
    ON original_tt.period_id = p.period_id;



USE smartclass_db;

SELECT
    sub.substitution_id,
    t.teacher_name AS absent_teacher,
    st.teacher_name AS substitute_teacher,
    s.subject_name,
    c.class_name,
    p.period_number,
    sub.allocation_date,
    sub.status

FROM substitutions sub

JOIN teacher_absence ta
    ON sub.absence_id = ta.absence_id

JOIN teachers t
    ON ta.teacher_id = t.teacher_id

JOIN teachers st
    ON sub.substitute_teacher_id = st.teacher_id

JOIN timetable tt
    ON sub.timetable_id = tt.timetable_id

JOIN subjects s
    ON tt.subject_id = s.subject_id

JOIN classes c
    ON tt.class_id = c.class_id

JOIN periods p
    ON tt.period_id = p.period_id;

