from qgis.core import (
    QgsDataSourceUri, QgsVectorLayer,
    QgsGraduatedSymbolRenderer, QgsRendererRange,
    QgsFillSymbol
)
from qgis.PyQt.QtGui import QColor
from pathlib import Path
from qgis.utils import iface
# QGIS udostępnia warstwy, symbole i obiekt iface do obsługi otwartej mapy.

log = Path(r"C:\Users\janmi\PycharmProjects\PSIP_JM_L1\outputs\iop_style_log.txt")
# Tu zapiszemy informację o wyniku nadawania stylu.

try:
    # QgsDataSourceUri gromadzi parametry źródła. setConnection() przyjmuje kolejno host, port, bazę, użytkownika i hasło.
    uri = QgsDataSourceUri()
    uri.setConnection("localhost", "5434", "psip", "psip", "psip")
    # setDataSource() wybiera schemat, tabelę, geometrię, filtr i klucz. Pusty filtr dopuszcza wszystkie rekordy.
    uri.setDataSource("grid", "iop_test", "geom", "", "h3_id")
    # Otwieramy grid.iop_test. Kształt jest w geom, a identyfikator pola w h3_id.

    # QgsVectorLayer przyjmuje opis źródła, nazwę do legendy i nazwę dostawcy danych. postgres wybiera PostGIS.
    layer = QgsVectorLayer(uri.uri(False), "IOP â€“ przejezdnoĹ›Ä‡", "postgres")
    # Tworzymy warstwę QGIS połączoną z tabelą wyników.

    # isValid() sprawdza poprawność źródła. Samo utworzenie obiektu warstwy nie gwarantuje dostępu do danych.
    if not layer.isValid():
        raise Exception("Nie udaĹ‚o siÄ™ otworzyÄ‡ grid.iop_test")
    # Zatrzymujemy skrypt, jeśli QGIS nie może odczytać warstwy.

    # indexFromName() wyszukuje numer pola po nazwie. Wynik −1 oznacza, że pole nie istnieje.
    idx = layer.fields().indexFromName("iop")
    # Ten blok przygotowuje idx do dalszej pracy.
    if idx < 0:
        raise Exception("Brak kolumny iop")
    # Bez kolumny iop nie da się dobrać kolorów.

    # minimumValue() i maximumValue() przyjmują numer kolumny. float() przygotowuje granice do dzielenia.
    minimum = float(layer.minimumValue(idx))
    maximum = float(layer.maximumValue(idx))
    # Szukamy najniższego i najwyższego wyniku.

    if minimum >= 0 or maximum <= 0:
        raise Exception("Zakres IOP nie obejmuje zera")
    # Ten podział wymaga wyników po obu stronach zera.

    bounds = [
        minimum,
        minimum * 2 / 3,
        minimum / 3,
        0.0,
        maximum / 3,
        maximum * 2 / 3,
        maximum
    ]
    # Dzielimy wartości ujemne na trzy przedziały i dodatnie na kolejne trzy.

    colors = [
        "#D73027",
        "#EF9A91",
        "#F8D8D5",
        "#FFFFFF",
        "#D8EBDD",
        "#91C9A0",
        "#1A9850"
    ]
    # Pętla poniżej wykorzystuje pierwszych sześć kolorów z listy.

    ranges = []
    # Ten blok przygotowuje ranges do dalszej pracy.
    # range(6) daje indeksy od 0 do 5. Każda para granic i oraz i+1 wyznacza jeden z sześciu przedziałów.
    for i in range(6):
        # createSimple() przyjmuje słownik właściwości symbolu. Kolor wnętrza i obrysu ustalamy oddzielnie.
        symbol = QgsFillSymbol.createSimple({
            "color": colors[i],
            "outline_color": "75,75,75,180",
            "outline_width": "0.15"
        })
        # QgsRendererRange łączy dół, górę, symbol i etykietę. Format .4f pokazuje cztery cyfry po przecinku dziesiętnym.
        ranges.append(QgsRendererRange(
            bounds[i], bounds[i+1], symbol,
            f"{bounds[i]:.4f} â€“ {bounds[i+1]:.4f}"
        ))
    # Każdej klasie przypisujemy wypełnienie, obrys i etykietę z granicami przedziału.

    # QgsGraduatedSymbolRenderer przypisuje klasy na podstawie wskazanego pola. setRenderer() podpina tę regułę do warstwy.
    renderer = QgsGraduatedSymbolRenderer("iop", ranges)
    layer.setRenderer(renderer)
    # QGIS dobierze symbol każdego pola według wartości iop.

    # Kolejne argumenty to nazwa stylu, opis, flaga stylu domyślnego i opcjonalna treść formularza interfejsu.
    result = layer.saveStyleToDatabase(
        "IOP przejezdnoĹ›Ä‡",
        "DomyĹ›lny styl IOP czerwony-biaĹ‚y-zielony",
        True,
        ""
    )
    # Zapisujemy styl w bazie jako domyślny dla warstwy.

    iface.addMapLayer(layer)
    # Dodajemy pokolorowaną warstwę do projektu QGIS.

    log.write_text(
        f"Zapis stylu: {result}\n"
        f"Zakres: {minimum} do {maximum}\n"
        f"Liczba klas: {len(ranges)}\n",
        encoding="utf-8"
    )
    # Zapisujemy wynik operacji, zakres IOP i liczbę klas w dzienniku.

# as e udostępnia wyjątek do zapisania w dzienniku. Samo raise przekazuje oryginalny błąd dalej.
except Exception as e:
    log.write_text("BLAD: " + str(e), encoding="utf-8")
    # Ten blok wykonuje tę część przygotowania programu.
    raise
    # Zapisujemy komunikat i przekazujemy błąd do QGIS.
