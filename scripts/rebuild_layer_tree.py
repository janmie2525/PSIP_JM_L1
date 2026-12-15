from pathlib import Path
from datetime import datetime
import shutil
import py_compile

p = Path("app/gui.py")
s = p.read_text(encoding="utf-8")
# To narzędzie do przebudowy starszego GUI. Wczytuje kod okna jako tekst.

# Argumenty start i end to tekstowe znaczniki fragmentu, replacement to nowy kod, a name opisuje miejsce ewentualnego błędu.
def replace_section(text, start, end, replacement, name):
    # find() zwraca indeks pierwszego wystąpienia lub −1. Pozycja 0 też jest poprawnym dopasowaniem.
    a = text.find(start)
    if a < 0:
        raise RuntimeError(f"Nie znaleziono początku: {name}")
    # Drugi argument find() przesuwa początek szukania za pierwszy znacznik, aby nie wybrać wcześniejszego końca.
    b = text.find(end, a + len(start))
    if b < 0:
        raise RuntimeError(f"Nie znaleziono końca: {name}")
    # [:a] zachowuje początek bez znacznika start, a [b:] zachowuje koniec razem ze znacznikiem end.
    return text[:a] + replacement + text[b:]
    # Szukamy początku i końca fragmentu, żeby wymienić tylko wskazaną część pliku.

# not in chroni nowsze GUI przed zastosowaniem przeróbki przeznaczonej dla starej kontrolki Listbox.
if "self.layer_list = tk.Listbox(" not in s:
    raise RuntimeError("Nie znaleziono starego Listbox. Przerywam bez zmian.")
    # Jeżeli stara lista została już wymieniona, przerywamy bez zapisu.

panel = '''        list_frame = ttk.Frame(sidebar)
        list_frame.pack(fill=tk.BOTH, expand=True)

        tree_style = ttk.Style(self.root)
        tree_style.configure(
            "LayerTreeview",
            background="#303134",
            foreground="#e8eaed",
            fieldbackground="#303134",
            rowheight=23,
            borderwidth=0,
            font=("Segoe UI", 9)
        )
        tree_style.map(
            "LayerTreeview",
            background=[("selected", "#315b79")],
            foreground=[("selected", "#ffffff")]
        )

        self.layer_list = ttk.Treeview(
            list_frame,
            show="tree",
            selectmode="browse",
            style="LayerTreeview"
        )
        self.layer_list.column("#0", width=255, minwidth=180, stretch=True)

        scroll = ttk.Scrollbar(
            list_frame,
            orient=tk.VERTICAL,
            command=self.layer_list.yview
        )
        self.layer_list.configure(yscrollcommand=scroll.set)
        self.layer_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.layer_list.tag_configure("legend", foreground="#d2d5db")
        self.layer_list.bind(
            "<Double-Button-1>", self._on_layer_tree_double_click
        )
        self.layer_list.bind(
            "<Button-3>", self.show_layer_context_menu
        )

        row = ttk.Frame(sidebar)
        row.pack(fill=tk.X, pady=(7, 0))

        ttk.Button(
            row, text="Pokaż/ukryj",
            command=self.toggle_selected_layer
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))

        ttk.Button(
            row, text="Przybliż do",
            command=self.zoom_to_selected_layer
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        ttk.Button(
            row, text="Usuń",
            command=self.remove_selected_layer
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0))

'''
# Ten tekst zawiera kod nowego panelu z rozwijanymi warstwami.

methods = '''    def _layer_tree_key(self, layer):
        return f"{layer.info.full_name}|{layer.resolution}"

    def _make_legend_swatch(self, color):
        image = tk.PhotoImage(
            master=self.root, width=12, height=12
        )
        image.put("#777777", to=(0, 0, 12, 12))
        image.put(color, to=(1, 1, 11, 11))
        return image

    def _iop_legend_entries(self, layer):
        if not layer.info.has_iop:
            geom_type = layer.info.geom_type.upper()
            labels = {
                "POLYGON": "Poligony",
                "MULTIPOLYGON": "Poligony",
                "LINESTRING": "Linie",
                "MULTILINESTRING": "Linie",
                "POINT": "Punkty",
                "MULTIPOINT": "Punkty",
            }
            return [(layer.color, labels.get(geom_type, "Styl warstwy"))]

        minimum = layer.iop_min
        maximum = layer.iop_max

        if minimum is None or maximum is None:
            return [(IOP_MISSING_COLOR, "Brak danych IOP")]

        if math.isclose(minimum, maximum):
            entries = [
                (IOP_COLORS[3], f"Stała wartość IOP: {minimum:.4f}")
            ]
        else:
            if minimum < 0 < maximum:
                bounds = [
                    minimum,
                    minimum * 2.0 / 3.0,
                    minimum / 3.0,
                    0.0,
                    maximum / 3.0,
                    maximum * 2.0 / 3.0,
                    maximum,
                ]
            else:
                step = (maximum - minimum) / 6.0
                bounds = [minimum + step * i for i in range(7)]

            entries = []
            for index in range(6):
                lower = bounds[index]
                upper = bounds[index + 1]

                if index == 5:
                    label = (
                        f"{lower:.4f} ≤ IOP ≤ {upper:.4f}"
                    )
                else:
                    label = (
                        f"{lower:.4f} ≤ IOP < {upper:.4f}"
                    )

                entries.append((IOP_COLORS[index], label))

        if (
            layer.feature_colors is not None
            and any(
                str(c).upper() == IOP_MISSING_COLOR.upper()
                for c in layer.feature_colors
            )
        ):
            entries.append((IOP_MISSING_COLOR, "Brak wartości IOP"))

        return entries

    def _refresh_layer_list(self):
        selected_index = self._selected_layer_index()
        expanded_keys = set()

        for item in self.layer_list.get_children(""):
            index = self._layer_index_for_tree_item(item)
            if (
                index is not None
                and index < len(self.layers)
                and self.layer_list.item(item, "open")
            ):
                expanded_keys.add(self._layer_tree_key(self.layers[index]))

        known = getattr(self, "_layer_tree_known", set())

        children = self.layer_list.get_children("")
        if children:
            self.layer_list.delete(*children)

        self._legend_images = []

        for index, layer in enumerate(self.layers):
            key = self._layer_tree_key(layer)
            iid = f"layer_{index}"

            if key in known:
                open_state = key in expanded_keys
            else:
                open_state = True
                known.add(key)

            marker = "●" if layer.visible else "○"

            self.layer_list.insert(
                "", tk.END,
                iid=iid,
                text=f"{marker}  {layer.display_name}",
                open=open_state
            )

            for legend_index, (color, label) in enumerate(
                self._iop_legend_entries(layer)
            ):
                image = self._make_legend_swatch(color)
                self._legend_images.append(image)

                self.layer_list.insert(
                    iid, tk.END,
                    iid=f"legend_{index}_{legend_index}",
                    text=label,
                    image=image,
                    tags=("legend",)
                )

        self._layer_tree_known = known

        if selected_index is not None and selected_index < len(self.layers):
            iid = f"layer_{selected_index}"
            self.layer_list.selection_set(iid)
            self.layer_list.focus(iid)

    def _layer_index_for_tree_item(self, iid):
        current = iid
        while current:
            if current.startswith("layer_"):
                try:
                    return int(current.split("_", 1)[1])
                except ValueError:
                    return None
            current = self.layer_list.parent(current)
        return None

    def _selected_layer_index(self):
        selection = self.layer_list.selection()
        if not selection:
            return None
        return self._layer_index_for_tree_item(selection[0])

    def _on_layer_tree_double_click(self, event):
        iid = self.layer_list.identify_row(event.y)
        if not iid:
            return "break"

        index = self._layer_index_for_tree_item(iid)
        if index is None or iid != f"layer_{index}":
            return "break"

        self.layer_list.selection_set(iid)
        self.toggle_selected_layer()
        return "break"

    def show_layer_context_menu(self, event):
        iid = self.layer_list.identify_row(event.y)
        if not iid:
            return "break"

        index = self._layer_index_for_tree_item(iid)
        if index is None:
            return "break"

        self.layer_list.selection_set(iid)
        self.layer_list.focus(iid)

        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(
            label="Przybliż do warstwy",
            command=self.zoom_to_selected_layer
        )
        menu.add_command(
            label="Właściwości",
            command=self.show_selected_layer_properties
        )

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

        return "break"

'''
# Tu kończy się szablon obsługi drzewa warstw, kolorów legendy i prawego przycisku myszy.

toggle = '''    def toggle_selected_layer(self, _event=None):
        idx = self._selected_layer_index()
        if idx is None or idx >= len(self.layers):
            return

        self.layers[idx].visible = not self.layers[idx].visible
        self._refresh_layer_list()

        iid = f"layer_{idx}"
        self.layer_list.selection_set(iid)
        self.layer_list.focus(iid)
        self.draw_map(fit=False)

'''
# Ten szablon włącza lub ukrywa wybraną warstwę.

# Przygotowanie zmian w pamięci przed zapisem
# Teksty w potrójnych cudzysłowach są szablonami. Wywołanie replace_section() składa z nich nowy kod w pamięci.
new_s = replace_section(
    s,
    "        list_frame = ttk.Frame(sidebar)\n",
    "        self.map_title = ttk.Label(map_frame",
    panel,
    "panel warstw"
)
# Podmieniamy panel w kopii kodu trzymanej w pamięci.

new_s = replace_section(
    new_s,
    "    def _refresh_layer_list(self):\n",
    "    def zoom_to_selected_layer(self):\n",
    methods,
    "obsługa drzewa i legendy"
)
# Wstawiamy obsługę drzewa i legendy.

new_s = replace_section(
    new_s,
    "    def toggle_selected_layer(self, _event=None):\n",
    "    def remove_selected_layer(self):\n",
    toggle,
    "przełączanie widoczności"
)
# Zastępujemy funkcję zmiany widoczności warstwy.

backup = Path("app") / (
    f"gui_before_layer_tree_{datetime.now():%Y%m%d_%H%M%S}.bak"
)
# copy2() zachowuje kopię przed zapisem. write_text() zastępuje kod GUI dopiero po przygotowaniu wszystkich podmian.
shutil.copy2(p, backup)
p.write_text(new_s, encoding="utf-8")
# Przed zapisaniem nowego GUI robimy kopię starego pliku z datą w nazwie.

try:
    # compile() z doraise=True zgłasza błąd składni, dzięki czemu except może przywrócić kopię.
    py_compile.compile(str(p), doraise=True)
except Exception:
    shutil.copy2(backup, p)
    raise
# Sprawdzamy składnię. Jeśli się nie zgadza, przywracamy poprzedni plik.

print("=== PRZEBUDOWA ZAKOŃCZONA ===")
print("Panel warstw: ttk.Treeview")
print("Legenda IOP: 6 klas zgodnych z algorytmem")
print("Brakujące wartości: szary symbol")
print("Przyciski: zachowane")
print("Menu podręczne: zachowane")
print("Składnia Python: OK")
print("Kopia zapasowa:", backup)