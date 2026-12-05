-- Database "normalization": data of Lecture 9 (cinema program, timetable, movies) and of the e-shop example.

INSERT INTO nf_program VALUES
  ('Blaník', 'Top gun',  'Václavské nám. 4',  '1994-03-29'),
  ('Blaník', 'Kmotr',    'Václavské nám. 4',  '1994-03-08'),
  ('Mír',    'Nováček',  'Starostrašnická 3', '1994-03-10'),
  ('Mír',    'Top gun',  'Starostrašnická 3', '1994-03-09'),
  ('Mír',    'Kmotr',    'Starostrašnická 3', '1994-03-08');

INSERT INTO nf_timetable VALUES
  ('Programming', 'Kryl', 'S7', 'Mo9',  'Novák', 2),
  ('Programming', 'Kryl', 'S3', 'Tue3', 'Novák', 2),
  ('Programming', 'Kryl', 'S7', 'Mo9',  'Volák', 3),
  ('Programming', 'Kryl', 'S3', 'Tue3', 'Volák', 3),
  ('Systems',     'Král', 'S4', 'Mo7',  'Zíka',  1),
  ('Systems',     'Král', 'S4', 'Mo7',  'Tupý',  2),
  ('Systems',     'Král', 'S4', 'Mo7',  'Novák', 2),
  ('Systems',     'Král', 'S4', 'Mo7',  'Bílý',  1);

INSERT INTO nf_movie VALUES
  ('Černí baroni', 'Landovský', 'CZ',  1994),
  ('Top gun',      'Cruise',    'USA', 1986),
  ('Kmotr',        'Brando',    'USA', 1972),
  ('Nováček',      'Brando',    'USA', 1990),
  ('Vzorec',       'Brando',    'USA', 1980);

INSERT INTO nf_enrollment VALUES
  ('Novák', 'Databáze',     'Král'),
  ('Novák', 'Programování', 'Kryl'),
  ('Volák', 'Databáze',     'Malá'),
  ('Volák', 'Programování', 'Kryl'),
  ('Zíka',  'Databáze',     'Král'),
  ('Tupý',  'Databáze',     'Malá');

INSERT INTO nf_person_raw VALUES
  (1, 'Jan Novák',    '777 111 222, 602 333 444'),
  (2, 'Eva Malá',     '731 555 666'),
  (3, 'Petr Svoboda', '603 777 888, 222 000 111, 776 999 000');

INSERT INTO nf_orders_raw VALUES
  (1001, '2026-11-02', 'Jan Novák',    'jan.novak@example.cz',    'Praha',   'Myš ×2; Klávesnice ×1'),
  (1002, '2026-11-03', 'Eva Malá',     'eva.mala@example.cz',     'Brno',    'Káva zrnková ×3'),
  (1003, '2026-11-05', 'Jan Novák',    'jan.novak@example.cz',    'Praha',   'Káva zrnková ×1; Myš ×1; Čaj zelený ×2'),
  (1004, '2026-11-07', 'Petr Svoboda', 'petr.svoboda@example.cz', 'Ostrava', 'Klávesnice ×1'),
  (1005, '2026-11-08', 'Eva Malá',     'eva.mala@example.cz',     'Brno',    'Čaj zelený ×1; Myš ×1');

INSERT INTO nf_orders_flat VALUES
  (1001, '2026-11-02', 'jan.novak@example.cz',    'Jan',  'Novák',   'Praha',   'MYS01', 'Myš',          'elektronika', 21, 350, 2),
  (1001, '2026-11-02', 'jan.novak@example.cz',    'Jan',  'Novák',   'Praha',   'KLV02', 'Klávesnice',   'elektronika', 21, 890, 1),
  (1002, '2026-11-03', 'eva.mala@example.cz',     'Eva',  'Malá',    'Brno',    'KAV01', 'Káva zrnková', 'potraviny',   12, 290, 3),
  (1003, '2026-11-05', 'jan.novak@example.cz',    'Jan',  'Novák',   'Praha',   'KAV01', 'Káva zrnková', 'potraviny',   12, 290, 1),
  (1003, '2026-11-05', 'jan.novak@example.cz',    'Jan',  'Novák',   'Praha',   'MYS01', 'Myš',          'elektronika', 21, 350, 1),
  (1003, '2026-11-05', 'jan.novak@example.cz',    'Jan',  'Novák',   'Praha',   'CAJ01', 'Čaj zelený',   'potraviny',   12, 120, 2),
  (1004, '2026-11-07', 'petr.svoboda@example.cz', 'Petr', 'Svoboda', 'Ostrava', 'KLV02', 'Klávesnice',   'elektronika', 21, 890, 1),
  (1005, '2026-11-08', 'eva.mala@example.cz',     'Eva',  'Malá',    'Brno',    'CAJ01', 'Čaj zelený',   'potraviny',   12, 120, 1),
  (1005, '2026-11-08', 'eva.mala@example.cz',     'Eva',  'Malá',    'Brno',    'MYS01', 'Myš',          'elektronika', 21, 350, 1);

INSERT INTO nf_customer VALUES
  ('jan.novak@example.cz',    'Jan',  'Novák',   'Praha'),
  ('eva.mala@example.cz',     'Eva',  'Malá',    'Brno'),
  ('petr.svoboda@example.cz', 'Petr', 'Svoboda', 'Ostrava');

INSERT INTO nf_order VALUES
  (1001, '2026-11-02', 'jan.novak@example.cz'),
  (1002, '2026-11-03', 'eva.mala@example.cz'),
  (1003, '2026-11-05', 'jan.novak@example.cz'),
  (1004, '2026-11-07', 'petr.svoboda@example.cz'),
  (1005, '2026-11-08', 'eva.mala@example.cz');

INSERT INTO nf_category VALUES
  ('elektronika', 21),
  ('potraviny',   12);

INSERT INTO nf_product VALUES
  ('MYS01', 'Myš',          350, 'elektronika'),
  ('KLV02', 'Klávesnice',   890, 'elektronika'),
  ('KAV01', 'Káva zrnková', 290, 'potraviny'),
  ('CAJ01', 'Čaj zelený',   120, 'potraviny');

INSERT INTO nf_order_item VALUES
  (1001, 'MYS01', 2),
  (1001, 'KLV02', 1),
  (1002, 'KAV01', 3),
  (1003, 'KAV01', 1),
  (1003, 'MYS01', 1),
  (1003, 'CAJ01', 2),
  (1004, 'KLV02', 1),
  (1005, 'CAJ01', 1),
  (1005, 'MYS01', 1);
