from pathlib import Path
from datetime import datetime
import shutil
import py_compile

p = Path("app/gui.py")
s = p.read_text(encoding="utf-8")

backup = Path("app") / f"gui_before_encoding_fix_{datetime.now():%Y%m%d_%H%M%S}.bak"
# copy2() tworzy kopię pliku GUI i próbuje zachować jego metadane, np. czas modyfikacji.
shutil.copy2(p, backup)
# Kopiujemy GUI przed naprawą kodowania napisów.

# Lista par łączy błędne napisy z zamiennikami. Kolejność ma znaczenie, bo każda zamiana korzysta z poprzedniego wyniku.
fixes = [
    ("\u2014 mened\u0139\u013der", "\u2014 mened\u017cer"),
    ("\u0139\xc4\u2026czenie", "\u0141\u0105czenie"),
    ("Po\u0139\u201a\xc4\u2026czenie", "Po\u0142\u0105czenie"),
    ("po\u0139\u201a\xc4\u2026czenie", "po\u0142\u0105czenie"),
    ("Od\u0139\u203awie\u0139\u013d", "Od\u015bwie\u017c"),
    ("list\xc4\u2122", "list\u0119"),
    ("warstw\xc4\u2122", "warstw\u0119"),
    ("warstw\xc4\u2122", "warstw\u0119"),
    ("poka\u0139\u013d", "poka\u017c"),
    ("Poka\u0139\u013d", "Poka\u017c"),
    ("u\u0139\u013dytkownika", "u\u017cytkownika"),
    ("Uzupe\u0139\u201anij", "Uzupe\u0142nij"),
    ("baz\xc4\u2122", "baz\u0119"),
    ("baz\xc4\u2026", "baz\u0105"),
    ("B\u0139\u201a\xc4\u2026d", "B\u0142\u0105d"),
    ("b\u0139\u201a\xc4\u2026d", "b\u0142\u0105d"),
    ("po\u0139\u201a\xc4\u2026czono", "po\u0142\u0105czono"),
    ("dzia\u0139\u201aa", "dzia\u0142a"),
    ("Nie uda\u0139\u201ao", "Nie uda\u0142o"),
    ("si\xc4\u2122", "si\u0119"),
    ("czy\xc4\u2021", "czy\u0107"),
    ("Sprawd\u0139\u015f", "Sprawd\u017a"),
    ("s\xc4\u2026", "s\u0105"),
    ("Mo\u0139\u013desz", "Mo\u017cesz"),
    ("zmieni\xc4\u2021", "zmieni\u0107"),
    ("\u0139\u015fr\u0102\u0142d\u0139\u201aowych", "\u017ar\u00f3d\u0142owych"),
    ("jedn\xc4\u2026", "jedn\u0105"),
    ("obiekt\u0102\u0142w", "obiekt\u00f3w"),
    ("\u010f\u013d\u2039 Dodaj dane", "\uff0b Dodaj dane"),
    ("Usu\u0139\u201e warstw\xc4\u2122", "Usu\u0144 warstw\u0119"),
    ("Wsp\u0102\u0142\u0139\u201arz\xc4\u2122dne", "Wsp\u00f3\u0142rz\u0119dne"),
    ("\xe2\u20ac\u017e", "\u201e"),
    ("\xe2\u20ac\u0165", "\u201d"),
    ("\xe2\u20ac\u2019", "\u2019"),
    ("\xe2\u20ac\xa6", "\u2026"),
]

# Rozpakowujemy parę do old i new. replace() zwraca nowy tekst, więc wynik ponownie przypisujemy do s.
for old, new in fixes:
    s = s.replace(old, new)

s = s.replace(
    'marker = "\xe2\u2018" if layer.visible else "\xe2"',
    'marker = "\u25cf" if layer.visible else "\u25cb"'
)

p.write_text(s, encoding="utf-8")
# Zapisujemy zmienione napisy w kodowaniu UTF-8.

try:
    # py_compile sprawdza składnię zapisanego pliku bez otwierania GUI. Wyjątek kieruje wykonanie do przywracania kopii.
    py_compile.compile(str(p), doraise=True)
except Exception:
    shutil.copy2(backup, p)
    raise
# Po błędzie składni wracamy do kopii GUI.

print("NAPRAWA ZAKONCZONA")
print("Kopia:", backup)
print("Składnia Python: OK")

print("\n=== KONTROLA MENU I PRZYCISKOW ===")
# enumerate(..., 1) numeruje linie tak jak edytor. ascii() pokaże znaki spoza ASCII jako sekwencje kodowe.
for nr, line in enumerate(s.splitlines(), 1):
    if any(x in line for x in (
        "root.title", "Dodaj dane", "Połączenie",
        "Odśwież", "Usuń warstwę", "Warstwy mapy",
        "Dwuklik", "Pokaż/ukryj", "Współrzędne kursora"
    )):
        print(nr, ascii(line.strip()))
# Wypisujemy napisy menu, aby sprawdzić znaki specjalne.
