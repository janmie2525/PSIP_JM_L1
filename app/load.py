import os
import subprocess
from pathlib import Path
# Ten blok wczytuje biblioteki potrzebne w dalszej części pliku.

shapefile = Path("/data/powiat.shp")
# Ten blok przygotowuje shapefile do dalszej pracy.

if not shapefile.exists():
    raise FileNotFoundError(f"Nie znaleziono pliku: {shapefile}")
# Ten blok sprawdza warunek „not shapefile.exists()” i zgłasza błąd, gdy dane nie pasują.

connection = "PG:host=postgis port=5432 dbname=psip user=psip"
# Ten blok przygotowuje connection do dalszej pracy.

command = [
    "ogr2ogr",
    "-f", "PostgreSQL",
    connection,
    str(shapefile),
    "-nln", "powiat",
    "-lco", "GEOMETRY_NAME=geom",
    "-overwrite",
]
# Ten blok przygotowuje command do dalszej pracy.

environment = os.environ.copy()
environment["PGPASSWORD"] = "psip"
# Ten blok przygotowuje environment['PGPASSWORD'] do dalszej pracy.

subprocess.run(command, env=environment, check=True)
print("Załadowano powiat.shp do tabeli powiat w bazie psip.")
# Ten blok uruchamia potrzebny skrypt jako osobny proces.
