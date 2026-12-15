
import os

import psycopg2
from psycopg2 import sql


DB_CONFIG = {
    # getenv() pobiera tekst ze środowiska lub wartość domyślną. int() zmienia tekst portu na liczbę.
    "host": os.getenv("PGHOST", "postgis"),
    "port": int(os.getenv("PGPORT", "5432")),
    "dbname": os.getenv("PGDATABASE", "psip"),
    "user": os.getenv("PGUSER", "psip"),
    "password": os.getenv("PGPASSWORD", "psip"),
}

TARGET_TABLE = "bdot_aggregation"
# Ustalamy połączenie z bazą i nazwę tabeli, do której trafią wyniki dla każdego pola H3.


def main():
    # **DB_CONFIG rozpakowuje słownik do nazwanych argumentów connect(), np. host i dbname.
    conn = psycopg2.connect(**DB_CONFIG)

    try:
        # with conn zatwierdzi transakcję po sukcesie lub ją wycofa po wyjątku. Samo połączenie zamykamy w finally.
        with conn:
            # cursor() tworzy kursor. execute() zleca mu wykonanie jednej instrukcji SQL w bieżącej transakcji.
            with conn.cursor() as cur:
                cur.execute("CREATE SCHEMA IF NOT EXISTS grid")

                # Odtworzenie tabeli wynikowej na podstawie siatki H3.
                # Identifier poprawnie cytuje nazwę tabeli. DROP TABLE IF EXISTS nie zgłosi błędu, gdy to pierwszy przebieg.
                cur.execute(
                    sql.SQL("DROP TABLE IF EXISTS grid.{}").format(
                        sql.Identifier(TARGET_TABLE)
                    )
                )
                # Usuwamy poprzednią tabelę wyników przed jej ponownym utworzeniem.

                # CREATE TABLE ... AS buduje tabelę z wyniku SELECT. Indeksy trzeba założyć osobno.
                cur.execute(
                    sql.SQL("""
                        CREATE TABLE grid.{} AS
                        SELECT h3_index, resolution, geom
                        FROM grid.hexagons
                    """).format(sql.Identifier(TARGET_TABLE))
                )
                # Zaczynamy od kopii pól siatki. Za chwilę dodamy do nich dane z kolejnych warstw.

                cur.execute(
                    sql.SQL("""
                        ALTER TABLE grid.{}
                        ADD PRIMARY KEY (h3_index, resolution)
                    """).format(sql.Identifier(TARGET_TABLE))
                )
                # Klucz główny pomaga rozpoznać każdy wiersz i zapobiega duplikatom.

                # USING GIST wybiera indeks przestrzenny. Pozwala odrzucić odległe obiekty przed dokładnym testem przecięcia.
                cur.execute(
                    sql.SQL("""
                        CREATE INDEX bdot_aggregation_geom_gix
                        ON grid.{} USING GIST (geom)
                    """).format(sql.Identifier(TARGET_TABLE))
                )
                # Indeks GiST przyspiesza szukanie obiektów według ich położenia.

                # Pobranie warstw BDOT10k.
                # geometry_columns zawiera metadane PostGIS. UPPER ujednolica pisownię typu przed porównaniem w Pythonie.
                cur.execute("""
                    SELECT f_table_name, f_geometry_column, UPPER(type)
                    FROM geometry_columns
                    WHERE f_table_schema = 'bdot'
                    ORDER BY f_table_name
                """)

                # fetchall() pobiera pozostałe wiersze. Poniżej każdy wiersz rozpakowujemy na tabelę, kolumnę i typ geometrii.
                layers = cur.fetchall()
                # Z katalogu PostGIS pobieramy nazwy tabel, kolumn geometrii oraz rodzaje obiektów.
                print(f"Liczba warstw BDOT10K: {len(layers)}")

                if not layers:
                    raise RuntimeError(
                        "Nie znaleziono warstw w schemacie bdot."
                    )

                for table_name, geom_column, geom_type in layers:

                    if geom_type in ("POLYGON", "MULTIPOLYGON"):
                        metric_column = f"area_{table_name}_m2"
                        # ST_Intersection wycina wspólną część pola i obiektu. ST_Area liczy jej powierzchnię, a SUM dodaje fragmenty.
                        # COALESCE zastępuje NULL zerem w istniejącej grupie. Samo nie tworzy brakującego wiersza.
                        expression = sql.SQL("""
                            COALESCE(
                                SUM(
                                    ST_Area(
                                        ST_Intersection(h.geom, b.{})
                                    )
                                ),
                                0
                            )
                        """).format(sql.Identifier(geom_column))

                        description = "powierzchnia [m2]"
                        column_type = "DOUBLE PRECISION"
                        # Dla obszarów sumujemy powierzchnie fragmentów leżących w polu H3, w metrach kwadratowych.

                    elif geom_type in ("LINESTRING", "MULTILINESTRING"):
                        metric_column = f"length_{table_name}_m"
                        # ST_Length mierzy tylko odcinek po przecięciu z polem. Jednostką układu EPSG:2180 jest metr.
                        expression = sql.SQL("""
                            COALESCE(
                                SUM(
                                    ST_Length(
                                        ST_Intersection(h.geom, b.{})
                                    )
                                ),
                                0
                            )
                        """).format(sql.Identifier(geom_column))

                        description = "dlugosc [m]"
                        column_type = "DOUBLE PRECISION"
                        # Dla linii sumujemy długości odcinków wewnątrz pola, w metrach.

                    elif geom_type in ("POINT", "MULTIPOINT"):
                        metric_column = f"count_{table_name}"
                        # COUNT(*) liczy pasujące rekordy, a ::bigint oznacza 64-bitową liczbę całkowitą. Jeden rekord może być wielopunktem.
                        expression = sql.SQL("COUNT(*)::bigint")

                        description = "liczba punktow"
                        column_type = "BIGINT"
                        # Dla warstwy punktowej liczymy pasujące rekordy.

                    else:
                        print(
                            f"Pominieto {table_name}: "
                            f"typ {geom_type}"
                        )
                        continue
                        # Pomijamy warstwę, której typu geometrii skrypt nie obsługuje.

                    # Dodanie kolumny z wynikiem.
                    # ALTER TABLE zmienia strukturę tabeli. Nazwy cytujemy przez Identifier, a typ pochodzi z wybranej wyżej gałęzi kodu.
                    cur.execute(
                        sql.SQL("""
                            ALTER TABLE grid.{}
                            ADD COLUMN {} {} NOT NULL DEFAULT 0
                        """).format(
                            sql.Identifier(TARGET_TABLE),
                            sql.Identifier(metric_column),
                            sql.SQL(column_type),
                        )
                    )
                    # Każda warstwa dostaje własną kolumnę z powierzchnią, długością albo liczbą punktów.

                    # Obliczenie wartosci dla kazdego heksagonu.
                    # ST_Intersects odpowiada tak lub nie, także dla dotknięcia granicy. ST_Intersection zwraca sam wspólny kształt.
                    # GROUP BY zbiera pary obiekt–pole w grupy według identyfikatora i poziomu H3.
                    aggregate_query = sql.SQL("""
                        SELECT
                            h.h3_index,
                            h.resolution,
                            {} AS metric
                        FROM grid.hexagons AS h
                        JOIN bdot.{} AS b
                            ON ST_Intersects(h.geom, b.{})
                        WHERE b.{} IS NOT NULL
                        GROUP BY h.h3_index, h.resolution
                    """).format(
                        expression,
                        sql.Identifier(table_name),
                        sql.Identifier(geom_column),
                        sql.Identifier(geom_column),
                    )
                    # ST_Intersects dobiera obiekty przecinające pole. GROUP BY daje osobny wynik dla każdego pola i rozdzielczości.

                    # UPDATE ... FROM bierze miarę z podzapytania. Oba warunki WHERE wskazują właściwy wiersz tabeli wynikowej.
                    update_query = sql.SQL("""
                        UPDATE grid.{} AS a
                        SET {} = agg.metric
                        FROM ({}) AS agg
                        WHERE a.h3_index = agg.h3_index
                          AND a.resolution = agg.resolution
                    """).format(
                        sql.Identifier(TARGET_TABLE),
                        sql.Identifier(metric_column),
                        aggregate_query,
                    )

                    cur.execute(update_query)
                    # Wpisujemy wynik do wiersza o pasującym indeksie H3 i rozdzielczości.

                    print(
                        f"OK: {table_name} -> "
                        f"{metric_column} ({description})",
                        flush=True,
                    )

                # Aktualizacja statystyk tabeli.
                # ANALYZE aktualizuje statystyki planisty PostgreSQL. Nie oblicza ponownie powierzchni.
                cur.execute(
                    sql.SQL("ANALYZE grid.{}").format(
                        sql.Identifier(TARGET_TABLE)
                    )
                )

                # Kontrola liczby heksagonow.
                cur.execute(
                    sql.SQL("SELECT COUNT(*) FROM grid.{}").format(
                        sql.Identifier(TARGET_TABLE)
                    )
                )

                print(
                    f"Liczba heksagonow: {cur.fetchone()[0]}"
                )

                # COUNT(*) z GROUP BY zwraca osobny licznik dla każdego poziomu. ORDER BY porządkuje poziomy rosnąco.
                cur.execute(sql.SQL("""
                    SELECT resolution, COUNT(*)
                    FROM grid.{}
                    GROUP BY resolution
                    ORDER BY resolution
                """).format(sql.Identifier(TARGET_TABLE)))

                for resolution, count in cur.fetchall():
                    print(
                        f"Rozdzielczosc {resolution}: {count}"
                    )
                    # Wypisujemy liczbę pól osobno dla każdego poziomu siatki.

                print("Agregacja zakonczona.")
                print("Tabela wynikowa: grid.bdot_aggregation")

    finally:
        conn.close()
        # Zwalniamy połączenie z bazą również po błędzie.


if __name__ == "__main__":
    main()
    # Uruchamiamy zbieranie danych BDOT10K dla siatki H3.
