BEGIN;
-- Ten blok rozpoczyna wspólną operację na bazie.

CREATE TABLE IF NOT EXISTS grid.iop_color_6 (
    h3_id text PRIMARY KEY,
    resolution integer NOT NULL,
    iop double precision,
    geom geometry(Polygon, 2180) NOT NULL
);
-- Ten blok tworzy tabelę na wyniki IOP dla tej rozdzielczości H3.

CREATE TABLE IF NOT EXISTS grid.iop_color_7 (
    h3_id text PRIMARY KEY,
    resolution integer NOT NULL,
    iop double precision,
    geom geometry(Polygon, 2180) NOT NULL
);
-- Ten blok tworzy tabelę na wyniki IOP dla tej rozdzielczości H3.

CREATE TABLE IF NOT EXISTS grid.iop_color_8 (
    h3_id text PRIMARY KEY,
    resolution integer NOT NULL,
    iop double precision,
    geom geometry(Polygon, 2180) NOT NULL
);
-- Ten blok tworzy tabelę na wyniki IOP dla tej rozdzielczości H3.

TRUNCATE grid.iop_color_6;
-- Ten blok usuwa stare wyniki z tej tabeli, żeby można było wstawić nowe.
TRUNCATE grid.iop_color_7;
-- Ten blok usuwa stare wyniki z tej tabeli, żeby można było wstawić nowe.
TRUNCATE grid.iop_color_8;
-- Ten blok usuwa stare wyniki z tej tabeli, żeby można było wstawić nowe.

INSERT INTO grid.iop_color_6
SELECT h3_id, resolution, iop, geom
FROM grid.iop_test WHERE resolution = 6;
-- Ten blok przepisuje wyniki IOP tylko dla wskazanej rozdzielczości H3.

INSERT INTO grid.iop_color_7
SELECT h3_id, resolution, iop, geom
FROM grid.iop_test WHERE resolution = 7;
-- Ten blok przepisuje wyniki IOP tylko dla wskazanej rozdzielczości H3.

INSERT INTO grid.iop_color_8
SELECT h3_id, resolution, iop, geom
FROM grid.iop_test WHERE resolution = 8;
-- Ten blok przepisuje wyniki IOP tylko dla wskazanej rozdzielczości H3.

CREATE INDEX IF NOT EXISTS iop_color_6_geom_gix
ON grid.iop_color_6 USING GIST (geom);
-- Ten blok dodaje indeks, żeby baza szybciej wyszukiwała obiekty na mapie.

CREATE INDEX IF NOT EXISTS iop_color_7_geom_gix
ON grid.iop_color_7 USING GIST (geom);
-- Ten blok dodaje indeks, żeby baza szybciej wyszukiwała obiekty na mapie.

CREATE INDEX IF NOT EXISTS iop_color_8_geom_gix
ON grid.iop_color_8 USING GIST (geom);
-- Ten blok dodaje indeks, żeby baza szybciej wyszukiwała obiekty na mapie.

COMMIT;
-- Ten blok zatwierdza przygotowane zmiany w bazie.
