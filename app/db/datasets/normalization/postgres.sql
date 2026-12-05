-- PostgreSQL: the same structure as sqlite.sql (COLLATE cs is removed by the engine when ICU is missing).
-- Database "normalization": small tables of the pages about functional dependencies and normal forms
-- (Lecture 9, Lab 8). Most of them are badly designed ON PURPOSE (redundancy, update anomalies);
-- the pages show how to find the problem and how to decompose the table.
-- The prefix nf_ keeps the names apart from the tables of the other datasets.

-- Lecture 9, slide 14: cinema program; the address repeats with every movie (violates 2NF).
CREATE TABLE nf_program (
    name_c     VARCHAR(30) COLLATE cs NOT NULL,   -- cinema
    name_m     VARCHAR(40) COLLATE cs NOT NULL,   -- movie
    address    VARCHAR(60) COLLATE cs,            -- address of the cinema
    show_date  DATE,
    PRIMARY KEY (name_c, name_m)
);

-- Lecture 9, slide 7: timetable TIMETABLE(C, T, R, H, S, G); key HS.
CREATE TABLE nf_timetable (
    course   VARCHAR(30) COLLATE cs NOT NULL,     -- C
    teacher  VARCHAR(30) COLLATE cs NOT NULL,     -- T
    room     VARCHAR(10) COLLATE cs NOT NULL,     -- R
    hour     VARCHAR(10) COLLATE cs NOT NULL,     -- H (day and hour)
    student  VARCHAR(30) COLLATE cs NOT NULL,     -- S
    grade    INTEGER,                             -- G
    PRIMARY KEY (hour, student)
);

-- Lecture 9, slide 16: movie and its main actor; actor -> nationality (violates 3NF).
CREATE TABLE nf_movie (
    name_m       VARCHAR(40) COLLATE cs PRIMARY KEY,
    actor        VARCHAR(40) COLLATE cs,
    nationality  VARCHAR(10) COLLATE cs,
    year         INTEGER
);

-- BCNF example: every teacher teaches one course, a student has one teacher in a course.
-- Keys (student, course) and (student, teacher); teacher -> course violates BCNF (but not 3NF).
CREATE TABLE nf_enrollment (
    student  VARCHAR(30) COLLATE cs NOT NULL,
    course   VARCHAR(30) COLLATE cs NOT NULL,
    teacher  VARCHAR(30) COLLATE cs NOT NULL,
    PRIMARY KEY (student, course)
);

-- 1NF example: a full name in one column and a list of phone numbers in one cell.
CREATE TABLE nf_person_raw (
    person_id  INTEGER     PRIMARY KEY,
    name       VARCHAR(60) COLLATE cs NOT NULL,   -- "first and last name" (not atomic)
    phones     VARCHAR(100)                       -- comma separated list (not atomic)
);

-- E-shop, step 0: orders exported from a spreadsheet, the items as text (not in 1NF).
CREATE TABLE nf_orders_raw (
    order_no       INTEGER      PRIMARY KEY,
    order_date     DATE         NOT NULL,
    customer_name  VARCHAR(60)  COLLATE cs NOT NULL,
    email          VARCHAR(60)  NOT NULL,
    city           VARCHAR(40)  COLLATE cs,
    items          VARCHAR(200) COLLATE cs        -- "product ×quantity; product ×quantity"
);

-- E-shop, step 1: one row per ordered product (1NF); key (order_no, product_code).
CREATE TABLE nf_orders_flat (
    order_no      INTEGER     NOT NULL,
    order_date    DATE        NOT NULL,
    email         VARCHAR(60) NOT NULL,
    first_name    VARCHAR(30) COLLATE cs NOT NULL,
    last_name     VARCHAR(30) COLLATE cs NOT NULL,
    city          VARCHAR(40) COLLATE cs,
    product_code  VARCHAR(10) NOT NULL,
    product_name  VARCHAR(40) COLLATE cs NOT NULL,
    category      VARCHAR(20) COLLATE cs NOT NULL,
    vat_rate      INTEGER     NOT NULL,           -- VAT in % (depends on the category)
    unit_price    INTEGER     NOT NULL,           -- CZK without VAT
    quantity      INTEGER     NOT NULL,
    PRIMARY KEY (order_no, product_code)
);

-- E-shop, the result in 3NF (and BCNF).
CREATE TABLE nf_customer (
    email       VARCHAR(60) PRIMARY KEY,
    first_name  VARCHAR(30) COLLATE cs NOT NULL,
    last_name   VARCHAR(30) COLLATE cs NOT NULL,
    city        VARCHAR(40) COLLATE cs
);

CREATE TABLE nf_order (
    order_no    INTEGER     PRIMARY KEY,
    order_date  DATE        NOT NULL,
    email       VARCHAR(60) NOT NULL REFERENCES nf_customer (email)
);

CREATE TABLE nf_category (
    category  VARCHAR(20) COLLATE cs PRIMARY KEY,
    vat_rate  INTEGER     NOT NULL
);

CREATE TABLE nf_product (
    product_code  VARCHAR(10) PRIMARY KEY,
    product_name  VARCHAR(40) COLLATE cs NOT NULL,
    unit_price    INTEGER     NOT NULL,
    category      VARCHAR(20) COLLATE cs NOT NULL REFERENCES nf_category (category)
);

CREATE TABLE nf_order_item (
    order_no      INTEGER     REFERENCES nf_order (order_no),
    product_code  VARCHAR(10) REFERENCES nf_product (product_code),
    quantity      INTEGER     NOT NULL,
    PRIMARY KEY (order_no, product_code)
);
