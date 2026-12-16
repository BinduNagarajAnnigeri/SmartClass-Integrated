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