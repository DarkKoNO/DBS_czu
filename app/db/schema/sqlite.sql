-- Structure of the sample database "cinema" (SQLite).
-- Same tables as schema/postgres.sql, with these SQLite differences:
--   * text columns use the collation "cs" (Czech alphabet), registered by the application,
--   * salary and price are REAL: SQLite has no exact DECIMAL type, and with INTEGER
--     values 32000 / 25 would be an integer division,
--   * dates are stored as text 'YYYY-MM-DD'.

CREATE TABLE cinema (
    name_c        VARCHAR(30) COLLATE cs PRIMARY KEY,
    address       VARCHAR(60) COLLATE cs NOT NULL,
    manager_name  VARCHAR(40) COLLATE cs
);

CREATE TABLE movie (
    name_m    VARCHAR(40) COLLATE cs PRIMARY KEY,
    director  VARCHAR(40) COLLATE cs NOT NULL,
    year      INTEGER     CHECK (year BETWEEN 1890 AND 2100)
);

CREATE TABLE customer (
    customer_n  INTEGER     PRIMARY KEY,
    name        VARCHAR(40) COLLATE cs NOT NULL,
    address     VARCHAR(60) COLLATE cs
);

CREATE TABLE employee (
    personal_n    INTEGER      PRIMARY KEY,
    birth_number  CHAR(10)     UNIQUE,          -- NULL = foreign employee
    address       VARCHAR(60)  COLLATE cs,
    name          VARCHAR(40)  COLLATE cs NOT NULL,
    salary        REAL                          -- monthly salary in CZK
);

CREATE TABLE actor (
    actor_n         INTEGER     PRIMARY KEY,
    name            VARCHAR(40) COLLATE cs NOT NULL,
    address         VARCHAR(60) COLLATE cs,
    specialization  VARCHAR(20) COLLATE cs
);

CREATE TABLE copy (
    copy_n  INTEGER     PRIMARY KEY,
    name_m  VARCHAR(40) COLLATE cs NOT NULL REFERENCES movie
);

CREATE TABLE rental (
    copy_n      INTEGER      REFERENCES copy,
    personal_n  INTEGER      REFERENCES employee,
    customer_n  INTEGER      REFERENCES customer,
    price       REAL,                           -- NULL = price not entered
    date_r      DATE,                           -- return date (NULL = not yet)
    PRIMARY KEY (copy_n, personal_n, customer_n)
);

CREATE TABLE reservation (
    name_m      VARCHAR(40) COLLATE cs REFERENCES movie,
    customer_n  INTEGER     REFERENCES customer,
    PRIMARY KEY (name_m, customer_n)
);

CREATE TABLE performance (
    name_c     VARCHAR(30) COLLATE cs REFERENCES cinema,
    name_m     VARCHAR(40) COLLATE cs REFERENCES movie,
    perf_date  DATE,
    PRIMARY KEY (name_c, name_m, perf_date)
);

CREATE TABLE movie_cast (
    name_m   VARCHAR(40) COLLATE cs REFERENCES movie,
    actor_n  INTEGER     REFERENCES actor,
    role     VARCHAR(20) COLLATE cs,
    PRIMARY KEY (name_m, actor_n)
);

-- ------------------------------------------------------------------
-- Database "hospital" used by the relational algebra pages (Lab 3, Lab 4).
-- Short names as in the course: PAT (patients), DOC (doctors), VIS (visits).
-- Values are case-sensitive ('SCOTT', 'Jones', 'orthoped'), so no Czech collation here.

CREATE TABLE pat (
    pid  INTEGER     PRIMARY KEY,      -- patient ID
    pna  VARCHAR(30) NOT NULL,         -- patient name
    pad  VARCHAR(40),                  -- address
    pte  VARCHAR(15),                  -- telephone
    pdb  DATE                          -- date of birth
);

CREATE TABLE doc (
    did  INTEGER     PRIMARY KEY,      -- doctor ID
    dna  VARCHAR(30) NOT NULL,         -- doctor name
    spe  VARCHAR(30)                   -- specialization
);

CREATE TABLE vis (
    pid  INTEGER     REFERENCES pat,   -- patient
    did  INTEGER     REFERENCES doc,   -- doctor
    dvi  DATE,                         -- date of visit
    dia  VARCHAR(5),                   -- diagnosis
    typ  CHAR(1),                      -- type of visit (H / O)
    pri  INTEGER,                      -- price
    PRIMARY KEY (pid, did, dvi)
);
