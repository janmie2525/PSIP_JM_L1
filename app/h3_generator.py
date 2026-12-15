
import os
import json

import h3
import psycopg2
from psycopg2.extras import execute_values


# Rozdzielczosci H3: wieksza liczba oznacza mniejsze heksagony
RESOLUTIONS = [6, 7, 8]

DB_HOST = os.getenv("PGHOST", "postgis")
DB_PORT = os.getenv("PGPORT", "5432")
DB_NAME = os.getenv("PGDATABASE", "psip")
DB_USER = os.getenv("PGUSER", "psip")
DB_PASSWORD = os.getenv("PGPASSWORD", "psip")
# Pobieramy parametry połączenia z bazą, w której jest granica powiatu.


def get_cells(geometry, resolution):
    # W miare mozliwosci uwzgledniamy tez komorki
    # przecinajace granice powiatu.
    # hasattr() sprawdza dostępność funkcji po nazwie. and wymaga obecności obu metod eksperymentalnej ścieżki.
    if (
        hasattr(h3, "geo_to_h3shape")
        and hasattr(h3, "h3shape_to_cells_experimental")
    ):
        try:
            # geo_to_h3shape() przekształca opis granicy w obiekt obsługiwany przez bibliotekę H3.
            shape = h3.geo_to_h3shape(geometry)
            # resolution wybiera gęstość siatki. contain="overlap" dopuszcza pole tylko częściowo zachodzące na powiat.
            return h3.h3shape_to_cells_experimental(
                shape, resolution, contain="overlap"
            )
            # Jeśli biblioteka obsługuje tryb overlap, bierzemy też pola częściowo zachodzące na powiat.
        # Po błędzie typu lub wartości pass pozwala przejść do standardowej metody poniżej.
        except (TypeError, ValueError):
            pass

    return h3.geo_to_cells(geometry, resolution)
    # Gdy tryb overlap jest niedostępny, wybieramy pola ze środkiem w granicach powiatu.


def cell_to_wkt(cell):
    # H3 zwraca wspolrzedne w kolejnosci: szerokosc, dlugosc.
    # cell_to_boundary() zwraca pary szerokość–długość. Przy tworzeniu WKT zapisujemy je w odwrotnej kolejności X Y.
    boundary = h3.cell_to_boundary(cell)

    # Wyrażenie listowe rozpakowuje każdą parę współrzędnych i tworzy jeden napis na wierzchołek.
    coordinates = [
        f"{lng:.10f} {lat:.10f}"
        for lat, lng in boundary
    ]
    # Zmieniamy kolejność współrzędnych na długość i szerokość geograficzną, jak wymaga zapis WKT.

    # Indeks 0 oznacza pierwszy punkt. append() dopisuje ten sam punkt na końcu, aby domknąć pierścień.
    coordinates.append(coordinates[0])
    # Powtarzamy pierwszy wierzchołek na końcu, aby zamknąć obrys pola.

    # join() łączy punkty przecinkiem i spacją. Podwójne nawiasy oznaczają wielokąt i jego zewnętrzny pierścień.
    return "POLYGON((" + ", ".join(coordinates) + "))"
    # Zapisujemy obrys jako tekst POLYGON, który odczyta PostGIS.


def main():
    connection = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    # Otwieramy połączenie do odczytu powiatu i zapisu siatki.

    try:
        with connection:
            with connection.cursor() as cursor:

                # Pobranie granicy powiatu i transformacja do WGS84.
                # ST_Union scala części powiatu. ST_Transform przelicza je do EPSG:4326, a ST_AsGeoJSON zwraca opis tekstowy.
                cursor.execute("""
                    SELECT ST_AsGeoJSON(
                        ST_Transform(ST_Union(geom), 4326)
                    )
                    FROM public.powiat
                    WHERE geom IS NOT NULL;
                """)

                result = cursor.fetchone()
                # Łączymy części powiatu, przeliczamy współrzędne na WGS84 i pobieramy granicę jako GeoJSON.

                # or sprawdza drugi warunek tylko wtedy, gdy jest wiersz. Unikamy odczytu result[0] z None.
                if not result or not result[0]:
                    raise RuntimeError(
                        "Tabela public.powiat jest pusta "
                        "lub nie zawiera geometrii."
                    )

                # loads() czyta tekst GeoJSON z pierwszej kolumny i zamienia go na strukturę Pythona.
                county_geometry = json.loads(result[0])
                # Zamieniamy tekst GeoJSON na strukturę danych dla biblioteki H3.

                # Przygotowanie schematu i tabeli na siatki.
                # geometry(Polygon, 2180) wymaga wielokątów w polskim układzie metrycznym. NOT NULL zabrania braku geometrii.
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS grid;

                    CREATE TABLE IF NOT EXISTS grid.hexagons (
                        h3_index TEXT PRIMARY KEY,
                        resolution INTEGER NOT NULL,
                        geom geometry(Polygon, 2180) NOT NULL
                    );
                """)
                # Przygotowujemy tabelę na identyfikator pola, jego rozdzielczość i kształt.

                # Ponowne uruchomienie odtwarza cala siatke.
                # DELETE bez WHERE kasuje wszystkie rekordy, ale zachowuje pustą tabelę wraz z jej definicją.
                cursor.execute("DELETE FROM grid.hexagons;")
                # Czyścimy starą siatkę przed zapisaniem nowej.

                for resolution in RESOLUTIONS:
                    # sorted() zwraca nową listę indeksów w stałej kolejności. Nie wpływa na przestrzenne położenie pól.
                    cells = sorted(
                        get_cells(county_geometry, resolution)
                    )
                    # Dla bieżącej rozdzielczości wyznaczamy i porządkujemy identyfikatory pól H3.

                    # Wyrażenie listowe przygotowuje po jednej krotce parametrów SQL na pole siatki.
                    rows = [
                        (
                            cell,
                            resolution,
                            cell_to_wkt(cell),
                        )
                        for cell in cells
                    ]
                    # Do każdego identyfikatora dopisujemy rozdzielczość i obrys pola.

                    if rows:
                        # execute_values() wstawia wiele wierszy według wspólnego szablonu. ST_GeomFromText odczytuje obrys WKT.
                        # ST_SetSRID nadaje opis 4326 bez przesuwania punktów. Dopiero ST_Transform przelicza ich współrzędne na 2180.
                        execute_values(
                            cursor,
                            """
                            INSERT INTO grid.hexagons
                                (h3_index, resolution, geom)
                            VALUES %s
                            """,
                            rows,
                            template="""
                                (
                                    %s,
                                    %s,
                                    ST_Transform(
                                        ST_SetSRID(
                                            ST_GeomFromText(%s), 4326
                                        ),
                                        2180
                                    )
                                )
                            """,
                        )
                        # Wstawiamy wiele pól naraz. PostGIS przelicza stopnie z układu 4326 na metry w układzie 2180.

                    print(
                        f"Rozdzielczosc {resolution}: "
                        f"{len(cells)} heksagonow"
                    )

                # CREATE INDEX IF NOT EXISTS zakłada indeks GiST tylko przy braku indeksu o tej nazwie.
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS hexagons_geom_gix
                    ON grid.hexagons USING GIST (geom);
                """)
                # Indeks przestrzenny przyspiesza wyszukiwanie pól przecinających obiekty BDOT10K.

        print("Siatka H3 zostala zapisana w grid.hexagons.")

    finally:
        connection.close()
        # Zamykamy połączenie również wtedy, gdy generowanie siatki się nie uda.


if __name__ == "__main__":
    main()
    # Uruchamiamy tworzenie siatki dla wszystkich podanych rozdzielczości.
