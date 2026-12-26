CREATE UNIQUE INDEX one_period_per_year ON periods (year);
CREATE UNIQUE INDEX one_account_per_email ON users (lower(email));
CREATE UNIQUE INDEX one_student_per_code ON students (code);
