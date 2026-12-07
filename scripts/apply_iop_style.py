from qgis.core import (
    QgsDataSourceUri, QgsVectorLayer,
    QgsGraduatedSymbolRenderer, QgsRendererRange,
    QgsFillSymbol
)
from qgis.PyQt.QtGui import QColor
from pathlib import Path
from qgis.utils import iface
# Ten blok wczytuje biblioteki potrzebne w dalszej części pliku.

log = Path(r"C:\Users\janmi\PycharmProjects\PSIP_JM_L1\outputs\iop_style_log.txt")
# Ten blok wykonuje tę część przygotowania programu.

try:
    uri = QgsDataSourceUri()
    uri.setConnection("localhost", "5434", "psip", "psip", "psip")
    uri.setDataSource("grid", "iop_test", "geom", "", "h3_id")
    # Ten blok wykonuje tę część przygotowania programu.

    layer = QgsVectorLayer(uri.uri(False), "IOP â€“ przejezdnoĹ›Ä‡", "postgres")
    # Ten blok przygotowuje layer do dalszej pracy.

    if not layer.isValid():
        raise Exception("Nie udaĹ‚o siÄ™ otworzyÄ‡ grid.iop_test")
    # Ten blok sprawdza warunek „not layer.isValid()” i zgłasza błąd, gdy dane nie pasują.

    idx = layer.fields().indexFromName("iop")
    # Ten blok przygotowuje idx do dalszej pracy.
    if idx < 0:
        raise Exception("Brak kolumny iop")
    # Ten blok sprawdza warunek „idx < 0” i zgłasza błąd, gdy dane nie pasują.

    minimum = float(layer.minimumValue(idx))
    maximum = float(layer.maximumValue(idx))
    # Ten blok przygotowuje maximum do dalszej pracy.

    if minimum >= 0 or maximum <= 0:
        raise Exception("Zakres IOP nie obejmuje zera")
    # Ten blok sprawdza warunek „minimum >= 0 or maximum <= 0” i zgłasza błąd, gdy dane nie pasują.

    bounds = [
        minimum,
        minimum * 2 / 3,
        minimum / 3,
        0.0,
        maximum / 3,
        maximum * 2 / 3,
        maximum
    ]
    # Ten blok przygotowuje bounds do dalszej pracy.

    colors = [
        "#D73027",
        "#EF9A91",
        "#F8D8D5",
        "#FFFFFF",
        "#D8EBDD",
        "#91C9A0",
        "#1A9850"
    ]
    # Ten blok przygotowuje colors do dalszej pracy.

    ranges = []
    # Ten blok przygotowuje ranges do dalszej pracy.
    for i in range(6):
        symbol = QgsFillSymbol.createSimple({
            "color": colors[i],
            "outline_color": "75,75,75,180",
            "outline_width": "0.15"
        })
        ranges.append(QgsRendererRange(
            bounds[i], bounds[i+1], symbol,
            f"{bounds[i]:.4f} â€“ {bounds[i+1]:.4f}"
        ))
    # Ten blok powtarza powyższe czynności dla kolejnych elementów.

    renderer = QgsGraduatedSymbolRenderer("iop", ranges)
    layer.setRenderer(renderer)
    # Ten blok wykonuje tę część przygotowania programu.

    result = layer.saveStyleToDatabase(
        "IOP przejezdnoĹ›Ä‡",
        "DomyĹ›lny styl IOP czerwony-biaĹ‚y-zielony",
        True,
        ""
    )
    # Ten blok przygotowuje result do dalszej pracy.

    iface.addMapLayer(layer)
    # Ten blok wykonuje tę część przygotowania programu.

    log.write_text(
        f"Zapis stylu: {result}\n"
        f"Zakres: {minimum} do {maximum}\n"
        f"Liczba klas: {len(ranges)}\n",
        encoding="utf-8"
    )
    # Ten blok wykonuje tę część przygotowania programu.

except Exception as e:
    log.write_text("BLAD: " + str(e), encoding="utf-8")
    # Ten blok wykonuje tę część przygotowania programu.
    raise
    # Ten blok przerywa tę czynność i przekazuje informację o błędzie.
