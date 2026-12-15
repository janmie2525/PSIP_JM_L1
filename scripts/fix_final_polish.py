from pathlib import Path
from datetime import datetime
import shutil
import py_compile

p = Path("app/gui.py")
# splitlines() rozdziela tekst GUI na wiersze. Każdy można później poprawić osobno.
lines = p.read_text(encoding="utf-8").splitlines()

backup = Path("app") / f"gui_backup_{datetime.now():%Y%m%d_%H%M%S}.bak"
shutil.copy2(p, backup)
# Robimy kopię okna przed poprawianiem napisów.

fixed = []

for line in lines:
    # lstrip() usuwa początkowe białe znaki. Różnica długości pozwala wyciąć i zachować oryginalne wcięcie.
    indent = line[:len(line)-len(line.lstrip())]
    stripped = line.strip()

    # startswith() bada początek wiersza bez wcięcia. elif wybiera tylko pierwszą pasującą regułę.
    if stripped.startswith("self.root.title("):
        line = indent + 'self.root.title("PSIP GIS \\u2014 mened\\u017cer danych przestrzennych")'

    elif stripped.startswith('self._set_status("Gotowy.'):
        line = indent + 'self._set_status("Gotowy. \\u0141\\u0105czenie z baz\\u0105 PostGIS...")'

    elif stripped.startswith("database_menu.add_command(label=") and "connection_dialog" in line:
        line = indent + 'database_menu.add_command(label="Po\\u0142\\u0105czenie z baz\\u0105...", command=self.connection_dialog)'

    elif "messagebox.showinfo(" in line and "version.splitlines()" in line:
        line = indent + 'messagebox.showinfo("Po\\u0142\\u0105czenie dzia\\u0142a", "Po\\u0142\\u0105czono z baz\\u0105 psip.\\\\n\\\\n" + version.splitlines()[0], parent=self.root)'

    elif stripped.startswith('"Mo\\u017cesz zmieni\\u0107 ustawienia'):
        line = indent + '"Mo\\u017cesz zmieni\\u0107 ustawienia w menu Baza danych > Po\\u0142\\u0105czenie z baz\\u0105.",'

    elif stripped.startswith('self._set_status(f"Po') and "Znaleziono" in line:
        line = indent + 'self._set_status(f"Po\\u0142\\u0105czono. Znaleziono {len(self.layer_infos)} tabel przestrzennych.")'

    elif stripped.startswith('self._set_status("Po') and "Kliknij" in line:
        line = indent + 'self._set_status("Po\\u0142\\u0105czono. Kliknij \\u201eDodaj dane\\u201d, aby wczyta\\u0107 warstwy.")'

    elif stripped.startswith("marker ="):
        line = indent + 'marker = "\\u25cf" if layer.visible else "\\u25cb"'

    elif "remove_selected_layer" in line and "ttk.Button(top" in line:
        line = indent + 'ttk.Button(top, text="Usu\\u0144 warstw\\u0119", command=self.remove_selected_layer).pack(side=tk.LEFT, padx=3)'

    elif '"Dane przestrzenne' in line:
        line = indent + '"Dane przestrzenne s\\u0105 odczytywane z PostGIS; aplikacja nie modyfikuje tabel \\u017ar\\u00f3d\\u0142owych.\\\\n"'

    elif 'Limit odczytu na' in line:
        line = indent + 'f"Limit odczytu na jedn\\u0105 warstw\\u0119: {MAX_FEATURES} obiekt\\u00f3w.",'

    fixed.append(line)

p.write_text("\n".join(fixed) + "\n", encoding="utf-8")
# Składamy poprawione linie w jeden plik GUI.

try:
    # doraise=True zgłasza wyjątek przy błędzie składni. copy2() przywraca wtedy plik razem z jego metadanymi.
    py_compile.compile(str(p), doraise=True)
except Exception:
    shutil.copy2(backup, p)
    raise
# Jeśli poprawki zepsuły składnię, przywracamy kopię.

print("NAPRAWA ZAKONCZONA")
print("Kopia zapasowa:", backup)
print("Składnia Python: OK")

print("\n=== POPRAWIONE ELEMENTY ===")
for i, line in enumerate(fixed, 1):
    # any() kończy szukanie, gdy znajdzie w linii choć jeden fragment z podanej krotki.
    if any(x in line for x in ("root.title", "marker =", "Dodaj dane", "Po\\u0142", "mened")):
        print(i, line.strip())
# Pokazujemy wybrane etykiety wraz z numerami linii.
