-- Sample database "cinema" used in all examples (PostgreSQL)
-- The data is invented for practice.

CREATE TABLE cinema (
    name_c        VARCHAR(30)  PRIMARY KEY,
    address       VARCHAR(60)  NOT NULL,
    manager_name  VARCHAR(40)
);

CREATE TABLE movie (
    name_m    VARCHAR(40) PRIMARY KEY,
    director  VARCHAR(40) NOT NULL,
    year      INTEGER     CHECK (year BETWEEN 1890 AND 2100)
);

CREATE TABLE customer (
    customer_n  INTEGER     PRIMARY KEY,
    name        VARCHAR(40) NOT NULL,
    address     VARCHAR(60)
);

CREATE TABLE employee (
    personal_n    INTEGER      PRIMARY KEY,
    birth_number  CHAR(10)     UNIQUE,          -- NULL = foreign employee
    address       VARCHAR(60),
    name          VARCHAR(40)  NOT NULL,
    salary        DECIMAL(8,2)                  -- monthly salary in CZK
);

CREATE TABLE actor (
    actor_n         INTEGER     PRIMARY KEY,
    name            VARCHAR(40) NOT NULL,
    address         VARCHAR(60),
    specialization  VARCHAR(20)
);

CREATE TABLE copy (
    copy_n  INTEGER     PRIMARY KEY,
    name_m  VARCHAR(40) NOT NULL REFERENCES movie
);

CREATE TABLE rental (
    copy_n      INTEGER      REFERENCES copy,
    personal_n  INTEGER      REFERENCES employee,
    customer_n  INTEGER      REFERENCES customer,
    price       DECIMAL(6,2),                   -- NULL = price not entered
    date_r      DATE,                           -- return date (NULL = not yet)
    PRIMARY KEY (copy_n, personal_n, customer_n)
);

CREATE TABLE reservation (
    name_m      VARCHAR(40) REFERENCES movie,
    customer_n  INTEGER     REFERENCES customer,
    PRIMARY KEY (name_m, customer_n)
);

CREATE TABLE performance (
    name_c     VARCHAR(30) REFERENCES cinema,
    name_m     VARCHAR(40) REFERENCES movie,
    perf_date  DATE,
    PRIMARY KEY (name_c, name_m, perf_date)
);

CREATE TABLE movie_cast (
    name_m   VARCHAR(40) REFERENCES movie,
    actor_n  INTEGER     REFERENCES actor,
    role     VARCHAR(20),
    PRIMARY KEY (name_m, actor_n)
);

INSERT INTO cinema VALUES
  ('Mir',      'Praha 2, Francouzská 4', 'Novák J.'),
  ('Lucerna',  'Praha 1, Vodičkova 36',  'Horák P.'),
  ('Aero',     'Praha 3, Biskupcova 31', 'Malá E.'),
  ('Světozor', 'Praha 1, Vodičkova 41',  'Dvořák K.');

INSERT INTO movie VALUES
  ('Nevinná',                        'Bínovec V.', 1939),
  ('Kristián',                       'Frič M.',    1939),
  ('Madla zpívá Evropě',             'Bínovec V.', 1940),
  ('Noční motýl',                    'Čáp F.',     1941),
  ('Ohnivé léto',                    'Čáp F.',     1939),
  ('Dceruška k pohledání',           'Bínovec V.', 1940),
  ('Eva tropí hlouposti',            'Frič M.',    1939),
  ('Cesta do hlubin študákovy duše', 'Frič M.',    1939),
  ('Městečko na dlani',              'Bínovec V.', 1942),
  ('Rozina sebranec',                'Vávra O.',   1945);

INSERT INTO customer VALUES
  (101, 'Novák J.',     'Praha 2, Lublaňská 10'),
  (102, 'Svobodová A.', 'Praha 4, Na Pankráci 5'),
  (103, 'Dvořák K.',    'Brno, Česká 12'),
  (104, 'Černá M.',     'Praha 4, Na Pankráci 5'),
  (105, 'Procházka T.', 'Kolín, Husova 3'),
  (106, 'Kučera R.',    'Brno, Česká 12');

INSERT INTO employee VALUES
  (1, '8001011234', 'Praha 5, Plzeňská 8',  'Malý P.',   32000),
  (2, '7505153456', 'Praha 6, Dejvická 2',  'Veselá L.', 41000),
  (3, NULL,         'Brno, Kounicova 9',    'Smith J.',  50800),
  (4, NULL,         'Ostrava, Nádražní 1',  'Müller H.', NULL),
  (5, '9002022222', 'Kladno, Hlavní 4',     'Bílá S.',   28500);

INSERT INTO actor VALUES
  (1, 'Nový O.',      'Praha', 'comedy'),
  (2, 'Mandlová A.',  'Praha', 'drama'),
  (3, 'Sulanová Z.',  'Brno',  'comedy'),
  (4, 'Boháč L.',     'Praha', 'drama'),
  (5, 'Marvan J.',    'Praha', 'comedy'),
  (6, 'Glázrová M.',  'Praha', 'drama'),
  (7, 'Štěpánek Z.',  'Praha', 'drama');

INSERT INTO copy VALUES
  (1, 'Nevinná'), (2, 'Kristián'), (3, 'Kristián'), (4, 'Ohnivé léto'),
  (5, 'Eva tropí hlouposti'), (6, 'Eva tropí hlouposti'),
  (7, 'Eva tropí hlouposti'), (8, 'Noční motýl');

INSERT INTO rental VALUES
  (1, 1, 101, 120, '2026-10-05'),
  (2, 1, 102,  80, NULL),
  (3, 2, 102,  80, '2026-10-12'),
  (5, 2, 104, 150, NULL),
  (6, 1, 101, NULL, NULL),
  (7, 5, 103, 150, '2026-10-20'),
  (4, 5, 105,  60, '2026-10-02');

INSERT INTO reservation VALUES
  ('Kristián', 102), ('Kristián', 105), ('Noční motýl', 101),
  ('Madla zpívá Evropě', 104), ('Eva tropí hlouposti', 102),
  ('Rozina sebranec', 106);

INSERT INTO performance VALUES
  ('Mir',     'Kristián',                       '2026-12-01'),
  ('Mir',     'Kristián',                       '2026-12-02'),
  ('Mir',     'Eva tropí hlouposti',            '2026-12-01'),
  ('Mir',     'Cesta do hlubin študákovy duše', '2026-12-03'),
  ('Mir',     'Nevinná',                        '2026-12-04'),
  ('Lucerna', 'Kristián',                       '2026-12-01'),
  ('Lucerna', 'Eva tropí hlouposti',            '2026-12-02'),
  ('Lucerna', 'Noční motýl',                    '2026-12-02'),
  ('Lucerna', 'Madla zpívá Evropě',             '2026-12-05'),
  ('Aero',    'Ohnivé léto',                    '2026-12-03'),
  ('Aero',    'Noční motýl',                    '2026-12-04');

INSERT INTO movie_cast VALUES
  ('Kristián',            1, 'lead'),
  ('Kristián',            2, 'lead'),
  ('Eva tropí hlouposti', 1, 'supporting'),
  ('Madla zpívá Evropě',  3, 'lead'),
  ('Městečko na dlani',   4, 'lead'),
  ('Městečko na dlani',   5, 'supporting'),
  ('Městečko na dlani',   7, 'supporting'),
  ('Rozina sebranec',     6, 'lead'),
  ('Rozina sebranec',     7, 'lead');
