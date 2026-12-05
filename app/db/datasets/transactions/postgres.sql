-- PostgreSQL: the same structure as sqlite.sql (COLLATE cs is removed by the engine when ICU is missing).
-- Database "transactions": small tables of the pages about transactions (Lecture 10).
-- The prefix tx_ keeps the names apart from the tables of the other datasets.

-- Bank accounts: a transfer between two accounts is the classic example of a transaction.
CREATE TABLE tx_account (
    account_no  INTEGER PRIMARY KEY,
    owner       VARCHAR(30) COLLATE cs NOT NULL,
    balance     NUMERIC(10, 2) NOT NULL CHECK (balance >= 0)   -- consistency: no overdraft
);

-- Flights and their free seats (Lecture 10, slide 13: X = 80 reservations).
CREATE TABLE tx_flight (
    flight_no   VARCHAR(10) COLLATE cs PRIMARY KEY,
    destination VARCHAR(30) COLLATE cs NOT NULL,
    free_seats  INTEGER NOT NULL CHECK (free_seats >= 0)
);

-- Seat bookings of a flight (used to show a phantom: new rows appear).
CREATE TABLE tx_booking (
    booking_id  INTEGER PRIMARY KEY,
    flight_no   VARCHAR(10) COLLATE cs NOT NULL REFERENCES tx_flight (flight_no),
    passenger   VARCHAR(30) COLLATE cs NOT NULL
);
