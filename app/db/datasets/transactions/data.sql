-- Database "transactions": accounts, flights and bookings.

INSERT INTO tx_account VALUES
  (1, 'Novák',  1000),
  (2, 'Svoboda', 500),
  (3, 'Dvořák',  200);

INSERT INTO tx_flight VALUES
  ('OK100', 'Paříž', 80),
  ('OK200', 'Londýn', 12);

INSERT INTO tx_booking VALUES
  (1, 'OK200', 'Novák'),
  (2, 'OK200', 'Svoboda'),
  (3, 'OK100', 'Dvořák');
