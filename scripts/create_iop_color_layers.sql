-- BEGIN rozpoczyna transakcję. Błąd przed zatwierdzeniem pozwala wycofać cały zestaw operacji.
BEGIN;
-- Ten blok rozpoczyna wspólną operację na bazie.

-- IF NOT EXISTS pomija tworzenie istniejącej tabeli. Nie poprawia jej kolumn, jeśli wcześniej miały inny typ.
CREATE TABLE IF NOT EXISTS grid.iop_color_6 (
    -- PRIMARY KEY wymaga unikalnego identyfikatora i nie dopuszcza NULL. Pusty napis w SQL różni się od NULL.
    h3_id text PRIMARY KEY,
    resolution integer NOT NULL,
    -- double precision przechowuje ułamki. Bez NOT NULL wynik może być nieznany, co różni się od oceny zero.
    iop double precision,
    -- Polygon określa rodzaj geometrii, a 2180 jej układ. Deklaracja nie przelicza współrzędnych.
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

-- TRUNCATE usuwa wszystkie rekordy, zachowując kolumny i indeksy. Dotyczy tylko trzech tabel do wyświetlania.
TRUNCATE grid.iop_color_6;
-- Ten blok usuwa stare wyniki z tej tabeli, żeby można było wstawić nowe.
TRUNCATE grid.iop_color_7;
-- Ten blok usuwa stare wyniki z tej tabeli, żeby można było wstawić nowe.
TRUNCATE grid.iop_color_8;
-- Ten blok usuwa stare wyniki z tej tabeli, żeby można było wstawić nowe.

-- INSERT INTO ... SELECT kopiuje wiersze bezpośrednio w bazie. Bez listy kolumn liczy się ich kolejność.
INSERT INTO grid.iop_color_6
SELECT h3_id, resolution, iop, geom
FROM grid.iop_test WHERE resolution = 6;
-- Ten blok przepisuje wyniki IOP tylko dla wskazanej rozdzielczości H3.

-- WHERE wybiera wyłącznie poziom 7. Każde pole trafia do tabeli swojej rozdzielczości.
INSERT INTO grid.iop_color_7
SELECT h3_id, resolution, iop, geom
FROM grid.iop_test WHERE resolution = 7;
-- Ten blok przepisuje wyniki IOP tylko dla wskazanej rozdzielczości H3.

INSERT INTO grid.iop_color_8
SELECT h3_id, resolution, iop, geom
FROM grid.iop_test WHERE resolution = 8;
-- Ten blok przepisuje wyniki IOP tylko dla wskazanej rozdzielczości H3.

-- USING GIST tworzy indeks przestrzenny na geom. Baza może zawęzić wyszukiwanie do pasujących prostokątów ograniczających.
CREATE INDEX IF NOT EXISTS iop_color_6_geom_gix
ON grid.iop_color_6 USING GIST (geom);
-- Ten blok dodaje indeks, żeby baza szybciej wyszukiwała obiekty na mapie.

CREATE INDEX IF NOT EXISTS iop_color_7_geom_gix
ON grid.iop_color_7 USING GIST (geom);
-- Ten blok dodaje indeks, żeby baza szybciej wyszukiwała obiekty na mapie.

CREATE INDEX IF NOT EXISTS iop_color_8_geom_gix
ON grid.iop_color_8 USING GIST (geom);
-- Ten blok dodaje indeks, żeby baza szybciej wyszukiwała obiekty na mapie.

-- COMMIT zatwierdza całą udaną transakcję, łącznie z opróżnieniem tabel i wstawieniem nowych wyników.
COMMIT;
-- Ten blok zatwierdza przygotowane zmiany w bazie.
