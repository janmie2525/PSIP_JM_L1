
import os
import subprocess
from pathlib import Path

import psycopg2


DATA_DIR = Path("/data")

DB_HOST = os.getenv("PGHOST", "postgis")
DB_PORT = os.getenv("PGPORT", "5432")
DB_NAME = os.getenv("PGDATABASE", "psip")
DB_USER = os.getenv("PGUSER", "psip")
DB_PASSWORD = os.getenv("PGPASSWORD", "psip")
# Odczytujemy ustawienia bazy z otoczenia kontenera. Drugi argument podaje wartość domyślną.


def main():
    # glob("*.gpkg") wyszukuje pliki bez wchodzenia do podfolderów. sorted() ustala powtarzalną kolejność importu.
    files = sorted(DATA_DIR.glob("*.gpkg"))

    # Pusta lista jest fałszywa. raise przerywa import z informacją, którego katalogu dotyczy problem.
    if not files:
        raise FileNotFoundError(
            f"Nie znaleziono plikow GPKG w {DATA_DIR}"
        )
    # Szukamy plików GeoPackage w katalogu danych. Bez nich import nie może ruszyć.

    # Przygotowanie schematu na warstwy BDOT10k.
    # connect() otwiera sesję PostgreSQL. host i port wskazują serwer, dbname bazę, a user konto.
    connection = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    # Łączymy się z PostgreSQL, żeby przygotować miejsce na warstwy.

    try:
        # Zewnętrzny with obsługuje transakcję, a wewnętrzny zamyka kursor, którym tworzymy schemat.
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "CREATE SCHEMA IF NOT EXISTS bdot"
                )
    finally:
        connection.close()
    # Tworzymy schemat bdot, jeśli go brakuje, i zamykamy połączenie także po błędzie.

    pg_connection = (
        f"PG:host={DB_HOST} "
        f"port={DB_PORT} "
        f"dbname={DB_NAME} "
        f"user={DB_USER}"
    )

    # copy() daje osobny zestaw zmiennych dla procesu ogr2ogr. Nie zmieniamy środowiska bieżącego programu.
    environment = os.environ.copy()
    environment["PGPASSWORD"] = DB_PASSWORD
    # Hasło przekazujemy narzędziu ogr2ogr przez środowisko procesu.

    print(f"Liczba plikow do importu: {len(files)}")

    # enumerate(..., start=1) dołącza numer pliku od 1, żeby pokazać postęp importu.
    for number, file in enumerate(files, start=1):
        # stem usuwa rozszerzenie. split("__") dzieli nazwę, a [-1] wybiera ostatni fragment jako nazwę warstwy.
        layer = file.stem.split("__")[-1]
        # Za nazwę tabeli przyjmujemy końcówkę nazwy pliku po ostatnim podwójnym podkreśleniu.

        print(
            f"[{number}/{len(files)}] Importuje: {layer}",
            flush=True,
        )
        # Pokazujemy numer bieżącego pliku i nazwę importowanej warstwy.

        # -f wybiera format docelowy, -nln nazwę warstwy, a -lco przekazuje opcje tworzenia tabeli w schemacie bdot.
        command = [
            "ogr2ogr",
            "-f", "PostgreSQL",
            pg_connection,
            str(file),
            "-nln", layer,
            "-lco", "SCHEMA=bdot",
            "-lco", "OVERWRITE=YES",
        ]
        # Polecenie ogr2ogr wczyta plik do schematu bdot i zastąpi poprzednią tabelę tej warstwy.

        # run() czeka na zakończenie ogr2ogr. env przekazuje ustawienia, a check=True wywołuje wyjątek przy kodzie różnym od zera.
        subprocess.run(
            command,
            env=environment,
            check=True,
        )
        # Czekamy na zakończenie importu pliku. Błąd zatrzymuje pętlę.

    print("Import BDOT10k zakonczony.")
    print(f"Zaimportowano plikow: {len(files)}")


if __name__ == "__main__":
    main()
    # Uruchamiamy import po wywołaniu skryptu.
