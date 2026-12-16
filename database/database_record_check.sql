
USE smartclass_db;

SELECT 'teachers' AS table_name, COUNT(*) AS total_records FROM teachers
UNION ALL
SELECT 'subjects', COUNT(*) FROM subjects
UNION ALL
SELECT 'classes', COUNT(*) FROM classes
UNION ALL
SELECT 'periods', COUNT(*) FROM periods
UNION ALL
SELECT 'timetable', COUNT(*) FROM timetable
UNION ALL
SELECT 'teacher_absence', COUNT(*) FROM teacher_absence
UNION ALL
SELECT 'teacher_subjects', COUNT(*) FROM teacher_subjects
UNION ALL
SELECT 'substitutions', COUNT(*) FROM substitutions;
