-- Database "hospital" (relational algebra). Same data as the database hospital
-- on the DBS portal (study document Relacni_algebra_vyklad_hospital_v2.0.docx, chapter 2).

INSERT INTO pat VALUES
  (1, 'ALLEN',  'Wall Street 112',   '123456', '1942-02-20'),
  (2, 'WARD',   'Baker Street 62',   '654321', '1925-02-22'),
  (3, 'MARTIN', 'Butcher Street 77', '456789', '1919-09-28'),
  (4, 'SCOTT',  'Picadili 12',       '987654', '1936-12-09'),
  (5, 'TURNER', 'Wall Street 56',    '123789', '1989-09-08'),
  (6, 'ADAMS',  'Baker Street 47',   '987321', '1983-01-12'),
  (7, 'JAMES',  'Picadili 56',       '963852', '1971-12-03'),
  (8, 'CLARK',  'Wall Street 56',    '852741', '1963-06-09'),
  (9, 'MILLER', 'Wall Street 112',   '147258', '1948-01-23');

INSERT INTO doc VALUES
  (1, 'King',  'orthoped'),
  (2, 'Jones', 'dentist'),
  (3, 'Ford',  'internist'),
  (4, 'Smith', 'internist'),
  (5, 'Blake', 'orthoped'),
  (6, 'Simon', 'face-lifter');

INSERT INTO vis VALUES
  (1, 1, '1996-03-09', 'D4', 'O', NULL),
  (1, 1, '1997-01-18', 'D2', 'H', 52),
  (1, 2, '1996-01-08', 'D2', 'H', 52),
  (1, 2, '1999-01-27', 'D2', 'O', 28),
  (1, 3, '1993-01-01', 'D1', 'H', 2),
  (1, 4, '1993-01-18', 'D2', 'H', 5),
  (1, 5, '1997-01-18', 'D2', 'H', 52),
  (2, 2, '1999-03-26', 'D1', 'O', 23),
  (3, 1, '1989-02-23', 'D3', 'O', 45),
  (3, 3, '1989-06-01', 'D1', NULL, NULL),
  (4, 2, '1997-03-24', 'D1', 'H', 99),
  (4, 4, '1987-12-23', 'D3', 'H', 85),
  (4, 4, '1998-01-23', 'D1', NULL, NULL),
  (4, 5, '1999-10-23', 'D3', 'O', 78),
  (5, 3, '1987-01-03', 'D2', 'H', NULL),
  (5, 3, '1995-06-12', 'D2', 'H', 54),
  (5, 5, '1987-12-15', 'D2', 'H', 65),
  (6, 4, '1988-01-30', 'D2', 'H', 89),
  (7, 1, '1990-01-01', 'D2', 'H', 12),
  (7, 1, '1999-03-24', 'D1', 'O', 23),
  (7, 5, '1996-10-14', 'D4', 'O', 63),
  (9, 1, '1994-11-13', 'D1', 'O', 45),
  (9, 1, '1999-01-01', 'D2', 'H', 15),
  (9, 3, '1999-11-04', 'D1', 'O', NULL);
