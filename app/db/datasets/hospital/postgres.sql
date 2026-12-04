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
