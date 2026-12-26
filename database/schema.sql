-- Cấu trúc cơ sở dữ liệu của hệ thống, chạy trên PostgreSQL 16.
-- Tên tiếng Việt của từng bảng, từng cột ghi ở comments.sql.

CREATE TABLE users (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(100) NOT NULL,
    email varchar(255) NOT NULL,
    phone varchar(20),
    address varchar(255),
    password_hash varchar(255) NOT NULL,
    status varchar(30) NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE roles (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(50) NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE students (
    id integer,
    code varchar(20) NOT NULL,
    birthday date,
    birthplace varchar(100),
    course varchar(10) NOT NULL,
    class_name varchar(20) NOT NULL,
    program varchar(50) NOT NULL,
    major_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE lecturers (
    id integer,
    title varchar(30),
    degree varchar(30),
    workplace varchar(255),
    department_id integer,
    PRIMARY KEY (id)
);

CREATE TABLE majors (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(100) NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE departments (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(150) NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE emails (
    id integer GENERATED ALWAYS AS IDENTITY,
    subject varchar(255) NOT NULL,
    body text NOT NULL,
    sent_at timestamp NOT NULL,
    status varchar(20) NOT NULL,
    recipient_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE activity_logs (
    id integer GENERATED ALWAYS AS IDENTITY,
    at timestamp NOT NULL,
    action varchar(50) NOT NULL,
    content text NOT NULL,
    user_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE user_guides (
    id integer GENERATED ALWAYS AS IDENTITY,
    feature varchar(150) NOT NULL,
    content text NOT NULL,
    role_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE release_notes (
    id integer GENERATED ALWAYS AS IDENTITY,
    released_on date NOT NULL,
    content text NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE feedbacks (
    id integer GENERATED ALWAYS AS IDENTITY,
    kind varchar(50) NOT NULL,
    content text NOT NULL,
    sent_at timestamp NOT NULL,
    sender_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE feedback_replies (
    id integer GENERATED ALWAYS AS IDENTITY,
    content text NOT NULL,
    sent_at timestamp NOT NULL,
    feedback_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE user_roles (
    user_id integer,
    role_id integer,
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE seen_release_notes (
    user_id integer,
    release_note_id integer,
    PRIMARY KEY (user_id, release_note_id)
);

CREATE TABLE periods (
    id integer GENERATED ALWAYS AS IDENTITY,
    year varchar(20) NOT NULL,
    extension_months smallint,
    extension_until date,
    remind_days smallint,
    max_file_mb integer,
    ended_on date,
    PRIMARY KEY (id)
);

CREATE TABLE rounds (
    id integer GENERATED ALWAYS AS IDENTITY,
    number smallint NOT NULL,
    period_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE deadlines (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(100) NOT NULL,
    due_at timestamp,
    required boolean NOT NULL,
    period_id integer NOT NULL,
    round_id integer,
    PRIMARY KEY (id)
);

CREATE TABLE enrollments (
    id integer GENERATED ALWAYS AS IDENTITY,
    student_id integer NOT NULL,
    period_id integer NOT NULL,
    round_id integer,
    PRIMARY KEY (id),
    UNIQUE (student_id, period_id)
);

CREATE TABLE announcements (
    id integer GENERATED ALWAYS AS IDENTITY,
    title varchar(255) NOT NULL,
    content text NOT NULL,
    posted_on date NOT NULL,
    period_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE form_templates (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(255) NOT NULL,
    file varchar(500) NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE decisions (
    id integer GENERATED ALWAYS AS IDENTITY,
    kind varchar(50) NOT NULL,
    file varchar(500) NOT NULL,
    uploaded_on date NOT NULL,
    period_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE exported_files (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(255) NOT NULL,
    kind varchar(50) NOT NULL,
    exported_at timestamp NOT NULL,
    period_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE regulations (
    id integer GENERATED ALWAYS AS IDENTITY,
    max_paid_topics smallint NOT NULL,
    pass_score numeric(3,1) NOT NULL,
    effective_on date NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE remunerations (
    id integer GENERATED ALWAYS AS IDENTITY,
    supervised smallint NOT NULL,
    paid smallint NOT NULL,
    chair smallint NOT NULL,
    secretary smallint NOT NULL,
    reviewer smallint NOT NULL,
    round_id integer NOT NULL,
    lecturer_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (round_id, lecturer_id)
);

CREATE TABLE regulation_quotas (
    regulation_id integer,
    degree varchar(30),
    max_students smallint NOT NULL,
    PRIMARY KEY (regulation_id, degree)
);

CREATE TABLE forms (
    id integer GENERATED ALWAYS AS IDENTITY,
    created_on date NOT NULL,
    status varchar(30) NOT NULL,
    completed_file varchar(500),
    author_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE approval_forms (
    id integer,
    PRIMARY KEY (id)
);

CREATE TABLE approvals (
    id integer GENERATED ALWAYS AS IDENTITY,
    level smallint NOT NULL,
    result varchar(20) NOT NULL,
    comment text,
    at timestamp NOT NULL,
    form_id integer NOT NULL,
    person_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE signatures (
    id integer GENERATED ALWAYS AS IDENTITY,
    image varchar(500) NOT NULL,
    signed_at timestamp NOT NULL,
    form_id integer NOT NULL,
    person_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE topics (
    id integer GENERATED ALWAYS AS IDENTITY,
    title varchar(500) NOT NULL,
    description text NOT NULL,
    status varchar(30) NOT NULL,
    comment text,
    period_id integer NOT NULL,
    lecturer_id integer NOT NULL,
    department_id integer NOT NULL,
    student_id integer,
    PRIMARY KEY (id)
);

CREATE TABLE registrations (
    id integer,
    transcript varchar(500),
    capable boolean,
    enrollment_id integer NOT NULL,
    topic_id integer NOT NULL,
    invited_lecturer_id integer,
    PRIMARY KEY (id),
    UNIQUE (enrollment_id)
);

CREATE TABLE supervisors (
    id integer GENERATED ALWAYS AS IDENTITY,
    role varchar(20) NOT NULL,
    paid boolean,
    enrollment_id integer NOT NULL,
    lecturer_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (enrollment_id, lecturer_id)
);

CREATE TABLE topic_changes (
    id integer,
    new_title varchar(500),
    new_description text,
    enrollment_id integer NOT NULL,
    topic_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE extension_requests (
    id integer,
    reason text,
    extension_months smallint NOT NULL,
    extension_until date NOT NULL,
    enrollment_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (enrollment_id)
);

CREATE TABLE outlines (
    id integer,
    docx varchar(500),
    pdf varchar(500),
    revised_docx varchar(500),
    revised_pdf varchar(500),
    weeks smallint,
    enrollment_id integer NOT NULL,
    council_id integer,
    PRIMARY KEY (id),
    UNIQUE (enrollment_id)
);

CREATE TABLE planned_tasks (
    id integer GENERATED ALWAYS AS IDENTITY,
    week varchar(20) NOT NULL,
    task text NOT NULL,
    note text,
    outline_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE progress_reports (
    id integer GENERATED ALWAYS AS IDENTITY,
    sent_on date NOT NULL,
    work_done text NOT NULL,
    problems text,
    percent smallint,
    comment text,
    enrollment_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE completed_tasks (
    report_id integer,
    task_id integer,
    PRIMARY KEY (report_id, task_id)
);

CREATE TABLE report_files (
    id integer GENERATED ALWAYS AS IDENTITY,
    name varchar(255) NOT NULL,
    file varchar(500) NOT NULL,
    report_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE councils (
    id integer GENERATED ALWAYS AS IDENTITY,
    meets_at timestamp,
    place varchar(255),
    period_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE outline_councils (
    id integer,
    PRIMARY KEY (id)
);

CREATE TABLE grading_councils (
    id integer,
    thesis_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (thesis_id)
);

CREATE TABLE council_members (
    id integer GENERATED ALWAYS AS IDENTITY,
    duty varchar(30) NOT NULL,
    ballot_duty varchar(30),
    council_id integer NOT NULL,
    lecturer_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (council_id, lecturer_id)
);

CREATE TABLE outline_reviews (
    id integer,
    remarks text,
    other text,
    title_opinion text,
    conclusion text,
    outline_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE outline_minutes (
    id integer,
    progress text,
    title_opinion text,
    content_opinion text,
    conclusion varchar(100),
    allow_resubmit boolean,
    outline_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE theses (
    id integer GENERATED ALWAYS AS IDENTITY,
    docx varchar(500) NOT NULL,
    pdf varchar(500) NOT NULL,
    submitted_at timestamp NOT NULL,
    enrollment_id integer NOT NULL,
    round_id integer NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE scan_results (
    id integer GENERATED ALWAYS AS IDENTITY,
    file varchar(500) NOT NULL,
    percent smallint NOT NULL,
    result varchar(20) NOT NULL,
    thesis_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (thesis_id)
);

CREATE TABLE supervisor_reviews (
    id integer,
    attitude text,
    criteria text,
    overall text,
    conclusion varchar(100),
    thesis_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (thesis_id)
);

CREATE TABLE defence_requests (
    id integer,
    thesis_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (thesis_id)
);

CREATE TABLE reviewer_reviews (
    id integer,
    presentation text,
    content text,
    other text,
    questions text,
    recommends_defence boolean,
    council_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (council_id)
);

CREATE TABLE defence_minutes (
    id integer,
    present_count smallint,
    absent_members text,
    progress text,
    contributions text,
    other text,
    council_id integer NOT NULL,
    delegate_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (council_id),
    UNIQUE (delegate_id)
);

CREATE TABLE ballot_minutes (
    id integer,
    issued smallint,
    unused smallint,
    valid_count smallint,
    invalid_count smallint,
    average numeric(3,1),
    council_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (council_id)
);

CREATE TABLE ballots (
    id integer GENERATED ALWAYS AS IDENTITY,
    score numeric(3,1),
    valid boolean NOT NULL,
    minutes_id integer NOT NULL,
    member_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (member_id)
);

CREATE TABLE revision_confirmations (
    id integer,
    changes text,
    thesis_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (thesis_id)
);

CREATE TABLE final_versions (
    id integer GENERATED ALWAYS AS IDENTITY,
    docx varchar(500) NOT NULL,
    pdf varchar(500) NOT NULL,
    source_file varchar(500),
    source_url varchar(500),
    submitted_at timestamp NOT NULL,
    thesis_id integer NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (thesis_id)
);

CREATE TABLE student_snapshots (
    period_id integer,
    student_id integer,
    name varchar(100) NOT NULL,
    email varchar(255) NOT NULL,
    phone varchar(20),
    address varchar(255),
    code varchar(20) NOT NULL,
    birthday date,
    birthplace varchar(100),
    course varchar(10) NOT NULL,
    class_name varchar(20) NOT NULL,
    program varchar(50) NOT NULL,
    major_id integer NOT NULL,
    PRIMARY KEY (period_id, student_id)
);

CREATE TABLE lecturer_snapshots (
    period_id integer,
    lecturer_id integer,
    name varchar(100) NOT NULL,
    email varchar(255) NOT NULL,
    phone varchar(20),
    address varchar(255),
    title varchar(30),
    degree varchar(30),
    workplace varchar(255),
    department_id integer,
    PRIMARY KEY (period_id, lecturer_id)
);

CREATE TABLE major_snapshots (
    period_id integer,
    major_id integer,
    name varchar(100) NOT NULL,
    PRIMARY KEY (period_id, major_id)
);

CREATE TABLE department_snapshots (
    period_id integer,
    department_id integer,
    name varchar(150) NOT NULL,
    PRIMARY KEY (period_id, department_id)
);

ALTER TABLE students ADD FOREIGN KEY (id) REFERENCES users (id);
ALTER TABLE students ADD FOREIGN KEY (major_id) REFERENCES majors (id);
ALTER TABLE lecturers ADD FOREIGN KEY (id) REFERENCES users (id);
ALTER TABLE lecturers ADD FOREIGN KEY (department_id) REFERENCES departments (id);
ALTER TABLE emails ADD FOREIGN KEY (recipient_id) REFERENCES users (id);
ALTER TABLE activity_logs ADD FOREIGN KEY (user_id) REFERENCES users (id);
ALTER TABLE user_guides ADD FOREIGN KEY (role_id) REFERENCES roles (id);
ALTER TABLE feedbacks ADD FOREIGN KEY (sender_id) REFERENCES users (id);
ALTER TABLE feedback_replies ADD FOREIGN KEY (feedback_id) REFERENCES feedbacks (id);
ALTER TABLE user_roles ADD FOREIGN KEY (user_id) REFERENCES users (id);
ALTER TABLE user_roles ADD FOREIGN KEY (role_id) REFERENCES roles (id);
ALTER TABLE seen_release_notes ADD FOREIGN KEY (user_id) REFERENCES users (id);
ALTER TABLE seen_release_notes ADD FOREIGN KEY (release_note_id) REFERENCES release_notes (id);
ALTER TABLE rounds ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE deadlines ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE deadlines ADD FOREIGN KEY (round_id) REFERENCES rounds (id);
ALTER TABLE enrollments ADD FOREIGN KEY (student_id) REFERENCES students (id);
ALTER TABLE enrollments ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE enrollments ADD FOREIGN KEY (round_id) REFERENCES rounds (id);
ALTER TABLE announcements ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE decisions ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE exported_files ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE remunerations ADD FOREIGN KEY (round_id) REFERENCES rounds (id);
ALTER TABLE remunerations ADD FOREIGN KEY (lecturer_id) REFERENCES lecturers (id);
ALTER TABLE regulation_quotas ADD FOREIGN KEY (regulation_id) REFERENCES regulations (id);
ALTER TABLE forms ADD FOREIGN KEY (author_id) REFERENCES users (id);
ALTER TABLE approval_forms ADD FOREIGN KEY (id) REFERENCES forms (id);
ALTER TABLE approvals ADD FOREIGN KEY (form_id) REFERENCES approval_forms (id);
ALTER TABLE approvals ADD FOREIGN KEY (person_id) REFERENCES users (id);
ALTER TABLE signatures ADD FOREIGN KEY (form_id) REFERENCES forms (id);
ALTER TABLE signatures ADD FOREIGN KEY (person_id) REFERENCES users (id);
ALTER TABLE topics ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE topics ADD FOREIGN KEY (lecturer_id) REFERENCES lecturers (id);
ALTER TABLE topics ADD FOREIGN KEY (department_id) REFERENCES departments (id);
ALTER TABLE topics ADD FOREIGN KEY (student_id) REFERENCES students (id);
ALTER TABLE registrations ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE registrations ADD FOREIGN KEY (enrollment_id) REFERENCES enrollments (id);
ALTER TABLE registrations ADD FOREIGN KEY (topic_id) REFERENCES topics (id);
ALTER TABLE registrations ADD FOREIGN KEY (invited_lecturer_id) REFERENCES lecturers (id);
ALTER TABLE supervisors ADD FOREIGN KEY (enrollment_id) REFERENCES enrollments (id);
ALTER TABLE supervisors ADD FOREIGN KEY (lecturer_id) REFERENCES lecturers (id);
ALTER TABLE topic_changes ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE topic_changes ADD FOREIGN KEY (enrollment_id) REFERENCES enrollments (id);
ALTER TABLE topic_changes ADD FOREIGN KEY (topic_id) REFERENCES topics (id);
ALTER TABLE extension_requests ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE extension_requests ADD FOREIGN KEY (enrollment_id) REFERENCES enrollments (id);
ALTER TABLE outlines ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE outlines ADD FOREIGN KEY (enrollment_id) REFERENCES enrollments (id);
ALTER TABLE outlines ADD FOREIGN KEY (council_id) REFERENCES outline_councils (id);
ALTER TABLE planned_tasks ADD FOREIGN KEY (outline_id) REFERENCES outlines (id);
ALTER TABLE progress_reports ADD FOREIGN KEY (enrollment_id) REFERENCES enrollments (id);
ALTER TABLE completed_tasks ADD FOREIGN KEY (report_id) REFERENCES progress_reports (id);
ALTER TABLE completed_tasks ADD FOREIGN KEY (task_id) REFERENCES planned_tasks (id);
ALTER TABLE report_files ADD FOREIGN KEY (report_id) REFERENCES progress_reports (id);
ALTER TABLE councils ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE outline_councils ADD FOREIGN KEY (id) REFERENCES councils (id);
ALTER TABLE grading_councils ADD FOREIGN KEY (id) REFERENCES councils (id);
ALTER TABLE grading_councils ADD FOREIGN KEY (thesis_id) REFERENCES theses (id);
ALTER TABLE council_members ADD FOREIGN KEY (council_id) REFERENCES councils (id);
ALTER TABLE council_members ADD FOREIGN KEY (lecturer_id) REFERENCES lecturers (id);
ALTER TABLE outline_reviews ADD FOREIGN KEY (id) REFERENCES forms (id);
ALTER TABLE outline_reviews ADD FOREIGN KEY (outline_id) REFERENCES outlines (id);
ALTER TABLE outline_minutes ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE outline_minutes ADD FOREIGN KEY (outline_id) REFERENCES outlines (id);
ALTER TABLE theses ADD FOREIGN KEY (enrollment_id) REFERENCES enrollments (id);
ALTER TABLE theses ADD FOREIGN KEY (round_id) REFERENCES rounds (id);
ALTER TABLE scan_results ADD FOREIGN KEY (thesis_id) REFERENCES theses (id);
ALTER TABLE supervisor_reviews ADD FOREIGN KEY (id) REFERENCES forms (id);
ALTER TABLE supervisor_reviews ADD FOREIGN KEY (thesis_id) REFERENCES theses (id);
ALTER TABLE defence_requests ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE defence_requests ADD FOREIGN KEY (thesis_id) REFERENCES theses (id);
ALTER TABLE reviewer_reviews ADD FOREIGN KEY (id) REFERENCES forms (id);
ALTER TABLE reviewer_reviews ADD FOREIGN KEY (council_id) REFERENCES grading_councils (id);
ALTER TABLE defence_minutes ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE defence_minutes ADD FOREIGN KEY (council_id) REFERENCES grading_councils (id);
ALTER TABLE defence_minutes ADD FOREIGN KEY (delegate_id) REFERENCES council_members (id);
ALTER TABLE ballot_minutes ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE ballot_minutes ADD FOREIGN KEY (council_id) REFERENCES grading_councils (id);
ALTER TABLE ballots ADD FOREIGN KEY (minutes_id) REFERENCES ballot_minutes (id);
ALTER TABLE ballots ADD FOREIGN KEY (member_id) REFERENCES council_members (id);
ALTER TABLE revision_confirmations ADD FOREIGN KEY (id) REFERENCES approval_forms (id);
ALTER TABLE revision_confirmations ADD FOREIGN KEY (thesis_id) REFERENCES theses (id);
ALTER TABLE final_versions ADD FOREIGN KEY (thesis_id) REFERENCES theses (id);
ALTER TABLE student_snapshots ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE student_snapshots ADD FOREIGN KEY (period_id, major_id) REFERENCES major_snapshots (period_id, major_id);
ALTER TABLE student_snapshots ADD FOREIGN KEY (student_id) REFERENCES students (id);
ALTER TABLE lecturer_snapshots ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE lecturer_snapshots ADD FOREIGN KEY (period_id, department_id) REFERENCES department_snapshots (period_id, department_id);
ALTER TABLE lecturer_snapshots ADD FOREIGN KEY (lecturer_id) REFERENCES lecturers (id);
ALTER TABLE major_snapshots ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE major_snapshots ADD FOREIGN KEY (major_id) REFERENCES majors (id);
ALTER TABLE department_snapshots ADD FOREIGN KEY (period_id) REFERENCES periods (id);
ALTER TABLE department_snapshots ADD FOREIGN KEY (department_id) REFERENCES departments (id);
