import os
import subprocess
from pathlib import Path
# Ten blok wczytuje biblioteki potrzebne w dalszej części pliku.

# Path reprezentuje ścieżkę wewnątrz kontenera. Utworzenie obiektu nie odczytuje jeszcze danych.
shapefile = Path("/data/powiat.shp")
# W kontenerze szukamy pliku z granicą powiatu w katalogu /data.

# exists() sprawdza obecność ścieżki. not odwraca odpowiedź, więc wyjątek pojawi się przy braku pliku.
if not shapefile.exists():
    raise FileNotFoundError(f"Nie znaleziono pliku: {shapefile}")
# Jeśli brakuje granicy powiatu, zatrzymujemy import i pokazujemy ścieżkę.

# getenv() szuka nazwy w środowisku procesu. Gdy jej nie ma, drugi argument wskazuje usługę Compose.
db_host = os.getenv("PGHOST", "postgis")
db_port = os.getenv("PGPORT", "5432")
db_name = os.getenv("PGDATABASE", "psip")
db_user = os.getenv("PGUSER", "psip")
# Ten blok pobiera ustawienia bazy wybranego środowiska.
connection = (
    f"PG:host={db_host} port={db_port} "
    f"dbname={db_name} user={db_user}"
)
# Składamy adres połączenia dla ogr2ogr z ustawień PostgreSQL.

# Lista przekazuje każdy argument osobno. -nln nadaje nazwę tabeli, a -lco ustawia nazwę kolumny geometrii.
command = [
    "ogr2ogr",
    "-f", "PostgreSQL",
    connection,
    str(shapefile),
    "-nln", "powiat",
    "-lco", "GEOMETRY_NAME=geom",
    "-overwrite",
]
# Wczytujemy granicę do tabeli powiat. Opcja -overwrite zastępuje starą tabelę, a geom to kolumna z kształtem.

# copy() pozwala dodać PGPASSWORD wyłącznie do środowiska uruchamianego narzędzia.
environment = os.environ.copy()
environment["PGPASSWORD"] = os.getenv("PGPASSWORD", "psip")
# Przekazujemy hasło w środowisku procesu ogr2ogr.

# check=True zamienia niezerowy kod zakończenia ogr2ogr na CalledProcessError. Potwierdzenie pojawi się tylko po sukcesie.
subprocess.run(command, env=environment, check=True)
print("Załadowano powiat.shp do tabeli powiat w bazie psip.")
# Po udanym imporcie wypisujemy potwierdzenie. Błąd polecenia przerywa skrypt.
