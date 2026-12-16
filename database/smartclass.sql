
USE smartclass_db;

-- 1. Teachers Table
CREATE TABLE teachers (
    teacher_id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_name VARCHAR(100) NOT NULL,
    department VARCHAR(50),
    email VARCHAR(100) UNIQUE,
    status VARCHAR(20) DEFAULT 'Active'
);

-- 2. Subjects Table
CREATE TABLE subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    subject_name VARCHAR(100) NOT NULL UNIQUE,
    department VARCHAR(50)
);

-- 3. Teacher Subject Expertise Table
CREATE TABLE teacher_subjects (
    teacher_id INT,
    subject_id INT,
    PRIMARY KEY (teacher_id, subject_id),
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id),
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
);

-- 4. Classes Table
CREATE TABLE classes (
    class_id INT AUTO_INCREMENT PRIMARY KEY,
    class_name VARCHAR(50) NOT NULL,
    department VARCHAR(50),
    semester INT,
    section VARCHAR(10)
);

-- 5. Periods Table
CREATE TABLE periods (
    period_id INT AUTO_INCREMENT PRIMARY KEY,
    period_number INT NOT NULL UNIQUE,
    start_time TIME,
    end_time TIME
);

-- 6. Timetable Table
CREATE TABLE timetable (
    timetable_id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_id INT,
    subject_id INT,
    class_id INT,
    period_id INT,
    day_of_week VARCHAR(15),
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id),
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
    FOREIGN KEY (class_id) REFERENCES classes(class_id),
    FOREIGN KEY (period_id) REFERENCES periods(period_id),
    UNIQUE (class_id, day_of_week, period_id),
    UNIQUE (teacher_id, day_of_week, period_id)
);

-- 7. Teacher Absence Table
CREATE TABLE teacher_absence (
    absence_id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_id INT,
    absence_date DATE NOT NULL,
    reason VARCHAR(255),
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id),
    UNIQUE (teacher_id, absence_date)
);

-- 8. Substitutions Table
CREATE TABLE substitutions (
    substitution_id INT AUTO_INCREMENT PRIMARY KEY,
    absence_id INT,
    timetable_id INT,
    substitute_teacher_id INT,
    allocation_date DATE,
    status VARCHAR(20) DEFAULT 'Allocated',
    FOREIGN KEY (absence_id) REFERENCES teacher_absence(absence_id),
    FOREIGN KEY (timetable_id) REFERENCES timetable(timetable_id),
    FOREIGN KEY (substitute_teacher_id) REFERENCES teachers(teacher_id),
    UNIQUE (absence_id, timetable_id)
);

-- Display all tables
SHOW TABLES;
