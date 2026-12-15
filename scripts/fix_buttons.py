from pathlib import Path
import re
import shutil
import py_compile
from datetime import datetime

p = Path("app/gui.py")
s = p.read_text(encoding="utf-8")

# now() pobiera lokalny czas. Format daty i godziny odróżnia kopie GUI wykonane w różnych sekundach.
backup = Path("app") / f"gui_buttons_backup_{datetime.now():%Y%m%d_%H%M%S}.bak"
shutil.copy2(p, backup)
# Zachowujemy kopię GUI przed zmianą przycisków.

# splitlines() oddziela wiersze bez końców linii, żeby wzorzec działał na jednym przycisku naraz.
lines = s.splitlines()
fixed = []
changes = 0

for line in lines:
    if "ttk.Button" in line and "remove_selected_layer" in line:
        # re.sub() zamienia dopasowanie. Grupa zapamiętuje rodzaj cudzysłowu, a odwołanie do grupy szuka takiego samego końca.
        # lambda otrzymuje dopasowanie i zwraca nową etykietę. count=1 ogranicza zmianę do pierwszego trafienia.
        line = re.sub(
            r'text\s*=\s*(["\']).*?\1',
            lambda m: 'text="Usuń"',
            line,
            count=1
        )
        changes += 1

    elif "ttk.Button" in line and "toggle_selected_layer" in line:
        line = re.sub(
            r'text\s*=\s*(["\']).*?\1',
            lambda m: 'text="Pokaż/ukryj"',
            line,
            count=1
        )
        changes += 1

    fixed.append(line)

# join() skleja poprawione wiersze znakami końca linii. write_text() zastępuje zawartość pliku GUI.
p.write_text("\n".join(fixed) + "\n", encoding="utf-8")
# compile() sprawdza składnię bez uruchamiania okna. doraise=True zgłasza błąd jako wyjątek.
py_compile.compile(str(p), doraise=True)
# Zapisujemy poprawione wiersze i sprawdzamy składnię GUI.

print("POPRAWIONO PRZYCISKI:", changes)
print("SKŁADNIA PYTHON: OK")
print("KOPIA ZAPASOWA:", backup)

for line in fixed:
    if "ttk.Button" in line and (
        "remove_selected_layer" in line or
        "toggle_selected_layer" in line
    ):
        print(line.strip())
# Wypisujemy znalezione przyciski widoczności i usuwania warstwy.
