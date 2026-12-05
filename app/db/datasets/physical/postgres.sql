-- PostgreSQL: the same structure as sqlite.sql (COLLATE cs is removed by the engine when ICU is missing).
-- Database "physical": the tables of Lecture 11 (Titul, Kopie) with enough rows for indexes and plans.
-- The prefix ph_ keeps the names apart from the tables of the other datasets.

-- Titles (Lecture 11: TITUL_ID, NAZEV, ROK_VYROBY); year_made and genre have few distinct values
-- (low selectivity: a candidate for a bitmap index in Oracle).
CREATE TABLE ph_title (
    title_id   INTEGER PRIMARY KEY,
    name       VARCHAR(40) COLLATE cs NOT NULL,
    year_made  INTEGER NOT NULL,
    genre      VARCHAR(20) COLLATE cs NOT NULL
);

-- Copies of a title (Lecture 11, slide 17: a cluster with the key TITUL_ID).
CREATE TABLE ph_copy (
    title_id   INTEGER NOT NULL REFERENCES ph_title (title_id),
    copy_id    INTEGER NOT NULL,
    acquired   DATE NOT NULL,
    PRIMARY KEY (title_id, copy_id)
);
