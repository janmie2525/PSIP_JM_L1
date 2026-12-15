from pathlib import Path
import shutil
import py_compile

p = Path("app/gui.py")
s = p.read_text(encoding="utf-8")
# Wczytujemy kod okna, w którym szukamy uszkodzonych napisów.

# Słownik przypisuje każdemu błędnemu napisowi właściwy tekst z polskimi znakami.
replacements = {
    "Brak po??czenia": "Brak połączenia",
    "Najpierw skonfiguruj po??czenie z baz? PostGIS.": "Najpierw skonfiguruj połączenie z bazą PostGIS.",
    "Rozdzielczo??": "Rozdzielczość",
    "Wybierz konkretn? warstw? z listy.": "Wybierz konkretną warstwę z listy.",
    "B??d odczytu rozdzielczo?ci": "Błąd odczytu rozdzielczości",
    "Wybierz warstw?": "Wybierz warstwę",
    "Zaznacz wiersz, kt?ry chcesz doda?.": "Zaznacz wiersz, który chcesz dodać.",
    "Nie uda?o si? wczyta? warstwy": "Nie udało się wczytać warstwy",
}

original = s
# items() przekazuje parę klucz–wartość. replace() zwraca tekst ze wszystkimi wystąpieniami klucza zamienionymi na wartość.
for old, new in replacements.items():
    s = s.replace(old, new)

if s != original:
    # with_suffix() wyznacza nazwę kopii zamiast rozszerzenia .py. Dopiero copy2() zapisuje kopię na dysku.
    backup = p.with_suffix(".gui_before_polish_fix.bak")
    shutil.copy2(p, backup)
    p.write_text(s, encoding="utf-8")
    print("Poprawiono teksty w gui.py.")
else:
    print("Nie znaleziono tekstów do podmiany.")

# doraise=True powoduje zgłoszenie wyjątku, jeśli nowa treść GUI nie jest poprawnym kodem Pythona.
py_compile.compile(str(p), doraise=True)
# Sprawdzamy, czy kod GUI po poprawkach ma prawidłową składnię.
print("Składnia Python: OK")

print("\nPozostałe linie ze znakami zapytania:")
# enumerate() zwraca numer oraz wiersz. Operator in sprawdza, czy pozostał w nim szukany fragment.
for i, line in enumerate(s.splitlines(), 1):
    if "??" in line:
        print(f"{i}: {line.strip()}")
# Pokazujemy wiersze, w których zostały podwójne znaki zapytania.
