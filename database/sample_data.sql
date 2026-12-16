
USE smartclass_db;

-- 1. Insert Teachers
INSERT INTO teachers
(teacher_name, department, email, status)
VALUES
('Ananya', 'CSE', 'ananya@gmail.com', 'Active'),
('Rahul', 'CSE', 'rahul@gmail.com', 'Active'),
('Meera', 'AIML', 'meera@gmail.com', 'Active'),
('Arjun', 'AIML', 'arjun@gmail.com', 'Active');

-- 2. Insert Subjects
INSERT INTO subjects
(subject_name, department)
VALUES
('DBMS', 'CSE'),
('Artificial Intelligence', 'AIML'),
('Python', 'AIML');

-- 3. Assign Subject Expertise
INSERT INTO teacher_subjects
(teacher_id, subject_id)
VALUES
(1, 1),
(2, 2),
(3, 1),
(3, 3),
(4, 3);

-- 4. Insert Classes
INSERT INTO classes
(class_name, department, semester, section)
VALUES
('AIML', 'AIML', 3, 'A'),
('CSE', 'CSE', 3, 'A');

-- 5. Insert Periods
INSERT INTO periods
(period_number, start_time, end_time)
VALUES
(1, '09:00:00', '10:00:00'),
(2, '10:00:00', '11:00:00'),
(3, '11:00:00', '12:00:00');

-- 6. Insert Timetable
INSERT INTO timetable
(teacher_id, subject_id, class_id, period_id, day_of_week)
VALUES
(1, 1, 1, 1, 'Monday'),
(2, 2, 2, 1, 'Monday'),
(3, 1, 1, 2, 'Monday'),
(4, 3, 2, 2, 'Monday');

-- 7. Insert Teacher Absence
INSERT INTO teacher_absence
(teacher_id, absence_date, reason)
VALUES
(1, '2026-12-14', 'Personal Leave');

-- 8. Verify Records
SELECT * FROM teachers;
SELECT * FROM subjects;
SELECT * FROM teacher_subjects;
SELECT * FROM classes;
SELECT * FROM periods;
SELECT * FROM timetable;
SELECT * FROM teacher_absence;
