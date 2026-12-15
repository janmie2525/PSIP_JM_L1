#!/usr/bin/env python3
"""
IOP – indeks oceny przejezdności terenu dla danych BDOT10k/H3.

Domyślnie łączy się wyłącznie z testowym PostGIS na localhost:5434.
Źródło: grid.bdot_aggregation
Wynik:  grid.iop_test

Uruchomienie:
  py -3.12 ./scripts/run_iop.py --dry-run
  py -3.12 ./scripts/run_iop.py
  py -3.12 ./scripts/run_iop.py --replace
  py -3.12 ./scripts/run_iop.py --test
"""
from __future__ import annotations
# Ten blok wczytuje biblioteki potrzebne w dalszej części pliku.

import argparse
import csv
import json
import math
import sys
import unittest
from pathlib import Path
from typing import Any
# Ten blok wczytuje biblioteki potrzebne w dalszej części pliku.

# __file__ wskazuje ten skrypt. resolve() tworzy pełną ścieżkę, a parents[1] wybiera katalog nad scripts.
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "iop_config.json"
OUTPUT_DIR = ROOT / "outputs"
# Ten blok przygotowuje OUTPUT_DIR do dalszej pracy.

# Adnotacja po strzałce opisuje wynik. Klucz słownika to tekst, a Any pozwala przechowywać wartości różnych typów.
def load_config(path: Path) -> dict[str, Any]:
    # Tryb r otwiera plik do odczytu. with zamknie go również po błędzie, a json.load() odczyta dane ze strumienia.
    with path.open("r", encoding="utf-8") as f:
        cfg = json.load(f)
    # Ten blok otwiera plik, wykonuje zapis lub odczyt i potem go zamyka.

    weights = cfg["weights"]
    # Ten blok odczytuje konfigurację IOP i weryfikuje wagi.
    # set(słownik) zbiera same klucze. Równość zbiorów wymaga dokładnie tych samych nazw niezależnie od kolejności.
    if set(weights) != {"k_land", "k_hydro", "k_roads", "k_buildings"}:
        raise ValueError("Konfiguracja musi zawiera? dok?adnie cztery wagi Ki.")
    # Ten blok sprawdza warunek „set(weights) != {'k_land', 'k_hydro', 'k_roads', 'k_buildings'}” i zgłasza błąd, gdy dane nie pasują.
    # values() udostępnia same wagi. Wyrażenie listowe wywołuje float() dla każdej z nich.
    numeric_weights = [float(v) for v in weights.values()]
    # Ten blok odczytuje konfigurację IOP i weryfikuje wagi.
    # any() kończy na pierwszej błędnej wadze. isfinite() wyklucza NaN oraz obie nieskończoności.
    if any(not math.isfinite(v) or v < 0 for v in numeric_weights):
        raise ValueError("Wagi musz? by? nieujemne i sko?czone.")
    # Ten blok sprawdza warunek „any((not math.isfinite(v) or v < 0 for v in numeric_weights))” i zgłasza błąd, gdy dane nie pasują.
    if sum(numeric_weights) <= 0:
        raise ValueError("Suma wag musi by? wi?ksza od zera.")
    # Ten blok sprawdza warunek „sum(numeric_weights) <= 0” i zgłasza błąd, gdy dane nie pasują.

    return cfg
    # Ten blok oddaje gotowy wynik do miejsca, które wywołało tę funkcję.

# Parametr po samotnej gwiazdce trzeba podać po nazwie. null_as_zero rozstrzyga, czy brak miary można uznać za zero.
def number(value: Any, field: str, h3_id: str, *, null_as_zero: bool = True) -> float:
    if value is None:
        if null_as_zero:
            return 0.0
        raise ValueError(f"{h3_id}: brak wymaganej wartości {field}.")
    # Ten blok sprawdza warunek „value is None” i zgłasza błąd, gdy dane nie pasują.
    try:
        result = float(value)
    # TypeError oznacza np. nieobsługiwany typ, a ValueError niepoprawny zapis liczby w tekście.
    except (TypeError, ValueError):
        raise ValueError(f"{h3_id}: niepoprawna wartość {field}={value!r}.")
    # Ten blok próbuje wykonać operację, a w razie błędu obsługuje problem w części except.
    if not math.isfinite(result):
        raise ValueError(f"{h3_id}: wartość {field} nie jest skończona: {result}.")
    # Ten blok sprawdza warunek „not math.isfinite(result)” i zgłasza błąd, gdy dane nie pasują.
    if result < 0:
        raise ValueError(f"{h3_id}: wartość {field} jest ujemna: {result}.")
    # Ten blok sprawdza warunek „result < 0” i zgłasza błąd, gdy dane nie pasują.
    return result
    # Ten blok oddaje gotowy wynik do miejsca, które wywołało tę funkcję.

def clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
    # min() obcina wynik od góry, potem max() od dołu. Przykładowo 1,3 przy domyślnych granicach staje się 1.
    return max(low, min(high, value))
    # Ten blok oddaje gotowy wynik do miejsca, które wywołało tę funkcję.

def calculate_one(row: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    h3_id = str(row["h3_id"])
    # get() pobiera miarę według nazwy z konfiguracji. Brak klucza zwraca None, które dla mianownika jest błędem.
    A = number(row.get(cfg["coverage"]["analysis_area_column"]), 
               cfg["coverage"]["analysis_area_column"], h3_id, null_as_zero=False)
    hex_area = number(row.get("hex_area_m2"), "hex_area_m2", h3_id, null_as_zero=False)
    # Pobieramy identyfikator pola, powierzchnię analizy A i powierzchnię całego heksagonu.
    if A <= 0 or hex_area <= 0:
        raise ValueError(f"{h3_id}: powierzchnia A i powierzchnia heksagonu muszą być dodatnie.")
    # Odrzucamy niedodatnie powierzchnie przed dzieleniem.

    land_sum = 0.0
    land_area_sum = 0.0
    # Ten blok oblicza składowe K1–K4 i ważony IOP dla jednego heksagonu.
    # items() zwraca pary nazwa kolumny–ocena. Pętla od razu rozdziela parę na dwie zmienne.
    for column, score in cfg["land_classes"].items():
        area = number(row.get(column), column, h3_id)
        land_area_sum += area
        # += dodaje kolejny wkład do dotychczasowej sumy. Dwa razy większy obszar daje dwa razy większy wkład przy tej samej ocenie.
        land_sum += area * float(score)
    # Mnożymy powierzchnię każdej klasy terenu przez jej ocenę i dodajemy do sumy.
    k_land = clamp(land_sum / A)
    # Dzielimy sumę przez A i ograniczamy ocenę terenu do skali od −1 do 1.

    hydro = cfg["hydro"]
    water = number(row.get(hydro["water_area_column"]), hydro["water_area_column"], h3_id)
    # Generator przekazuje sum() po jednej powierzchni mokradeł. Nie potrzebujemy dodatkowej listy wyników.
    wetlands = sum(number(row.get(c), c, h3_id) for c in hydro["wetland_area_columns"])
    reeds = sum(number(row.get(c), c, h3_id) for c in hydro["reed_area_columns"])
    rivers = number(row.get(hydro["river_length_column"]), hydro["river_length_column"], h3_id)
    channels = number(row.get(hydro["channel_length_column"]), hydro["channel_length_column"], h3_id)
    ditches = number(row.get(hydro["ditch_length_column"]), hydro["ditch_length_column"], h3_id)
    # Zbieramy powierzchnie wód, mokradeł i szuwarów oraz długości cieków.

    h1 = (water / A) / float(hydro["water_area_threshold"])
    h2 = (wetlands / A) / float(hydro["wetland_area_threshold"])
    h3 = (reeds / A) / float(hydro["reed_area_threshold"])
    # Długość w m podzieloną przez powierzchnię w m² mnożymy przez 1000, aby dostać km/km². ditch_factor waży tylko rowy.
    stream_density = (
        rivers + channels + float(hydro["ditch_factor"]) * ditches
    ) * 1000.0 / A
    h4 = stream_density / float(hydro["stream_density_threshold_km_per_km2"])
    # max() wybiera najsilniejszą przeszkodę, min() ogranicza ją do 1, a minus zmienia ją w karę.
    k_hydro = -min(1.0, max(h1, h2, h3, h4, 0.0))
    # Największy z czterech wskaźników wodnych wyznacza karę od 0 do −1.

    roads = number(row.get(cfg["roads"]["length_column"]),
                   cfg["roads"]["length_column"], h3_id)
    # Dla 1000 m dróg na 1 000 000 m² otrzymamy 1 km drogi na km². Potem dzielimy tę gęstość przez próg.
    road_density = roads * 1000.0 / A
    k_roads = min(1.0, max(0.0, road_density /
                           float(cfg["roads"]["saturation_density_km_per_km2"])))
    # Większa gęstość dróg zwiększa premię do maksymalnie 1.

    buildings = number(row.get(cfg["buildings"]["area_column"]),
                       cfg["buildings"]["area_column"], h3_id)
    # Najpierw liczymy udział zabudowy, potem dzielimy go przez próg. Po jego osiągnięciu kara już nie rośnie.
    k_buildings = -min(
        1.0,
        max(0.0, (buildings / A) /
            float(cfg["buildings"]["saturation_area_share"]))
    )
    # Im większy udział budynków, tym większa kara, do −1.

    weights = cfg["weights"]
    weight_sum = sum(float(v) for v in weights.values())
    # Sumujemy wagi czterech składników.
    if weight_sum <= 0:
        raise ValueError("Suma wag musi by? wi?ksza od zera.")
    # Bez dodatniej sumy wag nie liczymy średniej.

    # Nawiasy obejmują całą sumę iloczynów. Podzielenie przez sumę wag zachowuje wynik przy proporcjonalnej zmianie wszystkich wag.
    iop = (
        float(weights["k_land"]) * k_land
        + float(weights["k_hydro"]) * k_hydro
        + float(weights["k_roads"]) * k_roads
        + float(weights["k_buildings"]) * k_buildings
    ) / weight_sum
    # Liczymy IOP jako średnią ważoną ocen terenu, wody, dróg i zabudowy.

    coverage = A / hex_area
    low_coverage = coverage < float(cfg["coverage"]["low_coverage_threshold"])
    # Sprawdzamy, czy analizowana część pola nie jest zbyt mała.

    land_area_ratio = land_area_sum / A
    # abs() usuwa znak różnicy. Zarówno niedobór, jak i nadmiar powierzchni klas może wywołać ostrzeżenie.
    land_area_warning = abs(land_area_ratio - 1.0) > float(
        cfg["coverage"]["land_area_tolerance_fraction"]
    )
    coverage_warning = coverage > 1.0 + float(
        cfg["coverage"]["coverage_overflow_tolerance_fraction"]
    )
    # Porównujemy sumę klas z A, a następnie A z powierzchnią całego pola.

    values = {
        "k_land": k_land,
        "k_hydro": k_hydro,
        "k_roads": k_roads,
        "k_buildings": k_buildings,
        "iop": iop
    }
    # Ten blok oblicza składowe K1–K4 i ważony IOP dla jednego heksagonu.
    for name, value in values.items():
        # Niewielki zapas przy ±1 pozwala pominąć drobne błędy reprezentacji liczb zmiennoprzecinkowych.
        if not math.isfinite(value) or value < -1.000000001 or value > 1.000000001:
            raise ValueError(f"{h3_id}: {name} poza zakresem [-1,1]: {value}")
    # Odrzucamy liczby spoza skali, nieskończoność i wartości nieokreślone.

    warnings = []
    # Ten blok oblicza składowe K1–K4 i ważony IOP dla jednego heksagonu.
    if low_coverage:
        # append() dopisuje jeden kod. Niezależne instrukcje if pozwalają zgłosić kilka ostrzeżeń dla tego samego pola.
        warnings.append("LOW_COVERAGE")
    # Ostrzegamy o małym pokryciu pola.
    if land_area_warning:
        warnings.append("LAND_CLASSES_SUM_DIFFERS_FROM_A")
    # Zgłaszamy rozbieżność między sumą klas a obszarem analizy.
    if coverage_warning:
        warnings.append("COVERAGE_EXCEEDS_HEX_AREA")
    # Zaznaczamy przekroczenie powierzchni pola ponad tolerancję.

    return {
        "h3_id": h3_id,
        "resolution": int(row["resolution"]),
        "k_land": k_land,
        "k_hydro": k_hydro,
        "k_roads": k_roads,
        "k_buildings": k_buildings,
        "iop": clamp(iop),
        "coverage": coverage,
        "low_coverage": low_coverage,
        "land_area_sum_m2": land_area_sum,
        "land_area_ratio": land_area_ratio,
        "land_area_warning": land_area_warning,
        "coverage_warning": coverage_warning,
        # join() łączy kody średnikami w jedno pole tekstowe. Przy pustej liście zwróci pusty napis.
        "warnings": ";".join(warnings),
        "geom_ewkb": row["geom_ewkb"]
    }
    # Zwracamy ocenę jednego pola wraz z geometrią i ostrzeżeniami.

def source_columns(cfg: dict[str, Any]) -> list[str]:
    # Zbiór przechowuje tylko unikalne nazwy kolumn. add() dodaje jedną nazwę, a update() pobiera wiele z kolekcji.
    cols = set(cfg["land_classes"].keys())
    cols.add(cfg["coverage"]["analysis_area_column"])
    h = cfg["hydro"]
    cols.update([
        h["water_area_column"], h["river_length_column"],
        h["channel_length_column"], h["ditch_length_column"]
    ])
    cols.update(h["wetland_area_columns"])
    cols.update(h["reed_area_columns"])
    cols.add(cfg["roads"]["length_column"])
    cols.add(cfg["buildings"]["area_column"])
    # Ten blok wyznacza pola BDOT potrzebne do obliczeń.
    # sorted() zwraca nową listę w ustalonej kolejności, dzięki czemu zapytanie ma powtarzalny układ kolumn.
    return sorted(cols)
    # Ten blok oddaje gotowy wynik do miejsca, które wywołało tę funkcję.

def fetch_source_rows(conn, cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    columns = source_columns(cfg)
    from psycopg2 import sql
    # Identifier cytuje nazwę kolumny. format() wstawia ją do szablonu SQL, a join() rozdziela kolejne kolumny przecinkiem.
    metric_select = [
        sql.SQL("{}").format(sql.Identifier(c)) for c in columns
    ]
    # ST_Transform przelicza kształt do układu równopolowego. ST_Area mierzy w nim powierzchnię w m².
    # ST_AsEWKB koduje geometrię razem z informacją o układzie. AS nadaje nazwę kolumnie wyniku.
    query = sql.SQL("""
        SELECT
            h3_index AS h3_id,
            resolution,
            ST_Area(ST_Transform(geom, %s)) AS hex_area_m2,
            ST_AsEWKB(geom) AS geom_ewkb,
            {}
        FROM grid.bdot_aggregation
        ORDER BY resolution, h3_index
    """).format(sql.SQL(", ").join(metric_select))
    # Pytamy bazę o miary BDOT10K, powierzchnię pola i jego geometrię.

    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM grid.bdot_aggregation;")
        # fetchone() pobiera jeden wiersz. [0] wyjmuje z niego liczbę rekordów zwróconą przez COUNT(*).
        expected_count = cur.fetchone()[0]
        # Drugi argument execute() dostarcza wartość dla %s. Sterownik przesyła numer układu jako parametr zapytania.
        cur.execute(query, [int(cfg["equal_area_srid"])])
        # description opisuje kolumny ostatniego zapytania. Pozycja 0 każdego opisu to nazwa kolumny.
        names = [d[0] for d in cur.description]
        # fetchall() pobiera wiersze. zip() zestawia nazwę z wartością, a dict() tworzy z par słownik jednego pola H3.
        rows = [dict(zip(names, r)) for r in cur.fetchall()]
    # Każdy wiersz zamieniamy na słownik, aby szukać wartości po nazwie kolumny.
    if not rows:
        raise RuntimeError("Tabela grid.bdot_aggregation nie zawiera heksagonów.")
    # Pusta tabela oznacza, że brakuje danych do obliczeń.
    return rows, expected_count
    # Oddajemy wiersze i liczbę rekordów oczekiwaną według COUNT(*).

def export_outputs(results: list[dict[str, Any]], out_dir: Path) -> tuple[Path, Path]:
    # parents=True tworzy brakujące katalogi nadrzędne. exist_ok=True pozwala użyć istniejącego katalogu wyników.
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "iop_results.csv"
    json_path = out_dir / "iop_results.json"
    export_fields = [
        "h3_id", "resolution", "k_land", "k_hydro", "k_roads",
        "k_buildings", "iop", "coverage", "low_coverage",
        "land_area_sum_m2", "land_area_ratio", "land_area_warning",
        "coverage_warning", "warnings"
    ]
    # Wybieramy kolumny do eksportu. Obrys pola pozostaje w bazie.
    # newline="" zostawia modułowi csv obsługę końców linii. utf-8-sig dodaje znacznik ułatwiający rozpoznanie kodowania.
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        # DictWriter pobiera dane ze słowników. fieldnames ustala kolejność kolumn, a writeheader() zapisuje ich nazwy.
        writer = csv.DictWriter(f, fieldnames=export_fields)
        writer.writeheader()
        for r in results:
            # Wyrażenie słownikowe wybiera tylko wskazane klucze z wyniku. writerow() zapisuje je w jednym wierszu CSV.
            writer.writerow({k: r[k] for k in export_fields})
    # W CSV zapisujemy nagłówek i po jednym wierszu na pole H3.
    with json_path.open("w", encoding="utf-8") as f:
        # dump() zapisuje listę do pliku. indent ustala wcięcia, ensure_ascii=False zachowuje litery, allow_nan=False odrzuca NaN.
        json.dump([{k: r[k] for k in export_fields} for r in results],
                  f, ensure_ascii=False, indent=2, allow_nan=False)
    # Te same dane zapisujemy jako listę obiektów JSON.
    return csv_path, json_path
    # Zwracamy ścieżki obu plików do pokazania w konsoli.

def write_result_table(conn, results: list[dict[str, Any]], cfg: dict[str, Any], replace: bool) -> None:
    import psycopg2
    from psycopg2.extras import execute_values
    table = cfg["database"]["result_table"]
    # Ten blok tworzy wynikową tabelę IOP i zapisuje wyniki w transakcji.
    if table != "grid.iop_test":
        raise ValueError("Por bezpieczeństwo wynik może być zapisany wyłącznie do grid.iop_test.")
    # Ten blok sprawdza warunek „table != 'grid.iop_test'” i zgłasza błąd, gdy dane nie pasują.
    with conn.cursor() as cur:
        # ST_SRID odczytuje identyfikator układu. NULLIF zamienia 0 na NULL, a COALESCE wybiera pierwszą wartość różną od NULL.
        cur.execute("SELECT COALESCE(NULLIF(ST_SRID(geom),0),0) FROM grid.bdot_aggregation LIMIT 1;")
        srid = int(cur.fetchone()[0])
        # Ten blok wysyła zapytanie do bazy danych.
        if srid <= 0:
            raise RuntimeError("Nie udało się ustalić SRID geometrii źródłowej.")
        # Ten blok sprawdza warunek „srid <= 0” i zgłasza błąd, gdy dane nie pasują.
        # EXISTS zwraca prawdę, gdy katalog tabel ma pasujący wpis. SELECT 1 wystarczy, bo interesuje nas samo istnienie.
        cur.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_schema='grid' AND table_name='iop_test'
            );
        """)
        exists = cur.fetchone()[0]
        # Ten blok wysyła zapytanie do bazy danych.
        if exists and not replace:
            raise RuntimeError(
                "Tabela grid.iop_test już istnieje. Jeśli chcesz ją zastąpić, "
                "uruchom ponownie z parametrem --replace."
            )
        # Ten blok sprawdza warunek „exists and (not replace)” i zgłasza błąd, gdy dane nie pasują.
        if exists and replace:
            # DROP TABLE usuwa również strukturę tabeli. Dlatego wymaga wcześniejszego sprawdzenia flagi replace.
            cur.execute("DROP TABLE grid.iop_test;")
        # Ten blok wykonuje tę część tylko wtedy, gdy exists and replace.

        # NOT NULL wymaga wartości. Złożony PRIMARY KEY zakazuje dwóch wierszy z tą samą parą rozdzielczość–identyfikator.
        cur.execute(f"""
            CREATE TABLE grid.iop_test (
                h3_id text NOT NULL,
                resolution integer NOT NULL,
                k_land double precision NOT NULL,
                k_hydro double precision NOT NULL,
                k_roads double precision NOT NULL,
                k_buildings double precision NOT NULL,
                iop double precision NOT NULL,
                coverage double precision NOT NULL,
                low_coverage boolean NOT NULL,
                land_area_sum_m2 double precision NOT NULL,
                land_area_ratio double precision NOT NULL,
                land_area_warning boolean NOT NULL,
                coverage_warning boolean NOT NULL,
                warnings text,
                geom geometry(Geometry, {srid}) NOT NULL,
                PRIMARY KEY (resolution, h3_id)
            );
        """)
        values = [
            (
                r["h3_id"], r["resolution"], r["k_land"], r["k_hydro"],
                r["k_roads"], r["k_buildings"], r["iop"], r["coverage"],
                r["low_coverage"], r["land_area_sum_m2"], r["land_area_ratio"],
                r["land_area_warning"], r["coverage_warning"], r["warnings"],
                # Binary oznacza bajty dla sterownika PostgreSQL. ST_GeomFromEWKB w szablonie odtworzy z nich kształt.
                psycopg2.Binary(r["geom_ewkb"])
            )
            for r in results
        ]
        # execute_values() wysyła wiele rekordów jednym poleceniem. template opisuje jeden wiersz, a page_size=500 ogranicza partię.
        execute_values(
            cur,
            """
            INSERT INTO grid.iop_test (
                h3_id,resolution,k_land,k_hydro,k_roads,k_buildings,iop,
                coverage,low_coverage,land_area_sum_m2,land_area_ratio,
                land_area_warning,coverage_warning,warnings,geom
            ) VALUES %s
            """,
            values,
            template="(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,ST_GeomFromEWKB(%s))",
            page_size=500
        )
        # GiST indeksuje położenie geometrii. ANALYZE zbiera statystyki przydatne przy wyborze planu zapytania.
        cur.execute("CREATE INDEX iop_test_geom_gix ON grid.iop_test USING GIST (geom);")
        cur.execute("ANALYZE grid.iop_test;")
        # Ten blok wysyła zapytanie do bazy danych.

# Dziedziczenie po TestCase daje metody assert... . Moduł unittest rozpoznaje metody o nazwach zaczynających się od test.
class IOPUnitTests(unittest.TestCase):
    # setUp() uruchamia się przed każdym testem i przygotowuje niezależne przykładowe dane bez bazy.
    def setUp(self):
        # dumps() zamienia strukturę na napis JSON, a loads() odtwarza z niego słowniki i listy w pamięci.
        self.cfg = json.loads(json.dumps({
            "weights": {"k_land": 1.6, "k_hydro": 1.2, "k_roads": 0.8, "k_buildings": 0.4},
            "land_classes": {
                "area_ot_ptgn_a_m2": -0.2, "area_ot_ptkm_a_m2": 0.0,
                "area_ot_ptlz_a_m2": -0.8, "area_ot_ptnz_a_m2": -0.5,
                "area_ot_ptpl_a_m2": 0.0, "area_ot_ptrk_a_m2": -0.6,
                "area_ot_ptso_a_m2": -0.5, "area_ot_pttr_a_m2": 0.6,
                "area_ot_ptut_a_m2": -0.3, "area_ot_ptwp_a_m2": 0.0,
                "area_ot_ptwz_a_m2": -0.7, "area_ot_ptzb_a_m2": 0.0
            },
            "hydro": {
                "water_area_column": "area_ot_ptwp_a_m2",
                "wetland_area_columns": ["area_ot_oimk_a_m2"],
                "reed_area_columns": ["area_ot_oisz_a_m2"],
                "river_length_column": "length_ot_swrs_l_m",
                "channel_length_column": "length_ot_swkn_l_m",
                "ditch_length_column": "length_ot_swrm_l_m",
                "water_area_threshold": 0.2, "wetland_area_threshold": 0.2,
                "reed_area_threshold": 0.2, "stream_density_threshold_km_per_km2": 5.0,
                "ditch_factor": 0.25
            },
            "roads": {"length_column": "length_ot_skdr_l_m", "saturation_density_km_per_km2": 10.0},
            "buildings": {"area_column": "area_ot_bubd_a_m2", "saturation_area_share": 0.2},
            "coverage": {
                "analysis_area_column": "area_ot_adja_a_m2",
                "low_coverage_threshold": 0.1,
                "land_area_tolerance_fraction": 0.05,
                "coverage_overflow_tolerance_fraction": 0.02
            }
        }))
        self.row = {
            "h3_id": "testhex", "resolution": 7, "hex_area_m2": 10000.0,
            "area_ot_adja_a_m2": 10000.0,
            "area_ot_ptgn_a_m2": 0.0, "area_ot_ptkm_a_m2": 0.0,
            "area_ot_ptlz_a_m2": 0.0, "area_ot_ptnz_a_m2": 0.0,
            "area_ot_ptpl_a_m2": 0.0, "area_ot_ptrk_a_m2": 0.0,
            "area_ot_ptso_a_m2": 0.0, "area_ot_pttr_a_m2": 10000.0,
            "area_ot_ptut_a_m2": 0.0, "area_ot_ptwp_a_m2": 0.0,
            "area_ot_ptwz_a_m2": 0.0, "area_ot_ptzb_a_m2": 0.0,
            "area_ot_oimk_a_m2": 0.0, "area_ot_oisz_a_m2": 0.0,
            "length_ot_swrs_l_m": 0.0, "length_ot_swkn_l_m": 0.0,
            "length_ot_swrm_l_m": 0.0, "length_ot_skdr_l_m": 100.0,
            "area_ot_bubd_a_m2": 0.0, "geom_ewkb": b""
        }
        # Ten blok przygotowuje przykładowy heksagon i konfigurację do testów.

    def test_open_land_and_road(self):
        result = calculate_one(self.row, self.cfg)
        # assertAlmostEqual() porównuje w przybliżeniu. Wynik obliczeń na float może się minimalnie różnić od 0,6.
        self.assertAlmostEqual(result["k_land"], 0.6)
        self.assertAlmostEqual(result["k_hydro"], 0.0)
        self.assertAlmostEqual(result["k_roads"], 1.0)
        self.assertAlmostEqual(result["k_buildings"], 0.0)
        # assertGreaterEqual i assertLessEqual dopuszczają także równość, więc oba końce skali IOP są poprawne.
        self.assertGreaterEqual(result["iop"], -1.0)
        self.assertLessEqual(result["iop"], 1.0)
        # Ten blok sprawdza wynik dla otwartego terenu z drogą.

    def test_water_reduces_hydro_score(self):
        # dict() tworzy płytką kopię rekordu. Podmiana wartości w kopii nie zmienia pola w self.row.
        row = dict(self.row)
        row["area_ot_ptwp_a_m2"] = 2000.0
        result = calculate_one(row, self.cfg)
        self.assertAlmostEqual(result["k_hydro"], -1.0)
        # Ten blok sprawdza obniżenie składowej hydrologicznej przez wodę.

    def test_low_coverage_flag(self):
        row = dict(self.row)
        row["area_ot_adja_a_m2"] = 500.0
        result = calculate_one(row, self.cfg)
        # assertTrue() wymaga prawdziwej flagi. Tu sprawdzamy, czy małe pokrycie zostało zgłoszone.
        self.assertTrue(result["low_coverage"])
        # Ten blok sprawdza flagę zbyt małego pokrycia heksagonu danymi.

    def test_invalid_zero_area(self):
        row = dict(self.row)
        row["area_ot_adja_a_m2"] = 0
        # Ten blok sprawdza odrzucenie zerowej powierzchni odniesienia.
        # assertRaises() oczekuje wskazanego wyjątku wewnątrz with. Brak błędu dla zerowej powierzchni oznacza nieudany test.
        with self.assertRaises(ValueError):
            calculate_one(row, self.cfg)
        # Ten blok korzysta z potrzebnego zasobu i sprząta po zakończeniu tej części.

    def test_null_non_denominator_metric_is_zero(self):
        row = dict(self.row)
        row["length_ot_skdr_l_m"] = None
        result = calculate_one(row, self.cfg)
        # assertEqual() sprawdza dokładną równość. Brak długości drogi ma dawać dokładnie zerowy składnik.
        self.assertEqual(result["k_roads"], 0.0)
        # Ten blok sprawdza zastępowanie brakującej miary zerem.

def run_tests() -> bool:
    # loadTestsFromTestCase() zbiera testy klasy w zestaw. TextTestRunner z verbosity=2 wypisuje wynik każdego testu.
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(IOPUnitTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    # Ten blok uruchamia wbudowane testy IOP.
    # wasSuccessful() zwraca wartość logiczną informującą, czy zestaw zakończył się bez błędów i niepowodzeń.
    return result.wasSuccessful()
    # Ten blok oddaje gotowy wynik do miejsca, które wywołało tę funkcję.

def main() -> int:
    # ArgumentParser opisuje polecenie. type=Path zamienia podany tekst na ścieżkę, a default działa przy braku opcji.
    parser = argparse.ArgumentParser(description="Obliczanie IOP dla heksagonów H3.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    # action="store_true" tworzy przełącznik. Samo podanie --dry-run ustawia args.dry_run na True.
    parser.add_argument("--dry-run", action="store_true",
                        help="oblicza i eksportuje CSV/JSON bez zapisu tabeli w bazie")
    parser.add_argument("--replace", action="store_true",
                        help="zastępuje istniejącą tabelę grid.iop_test")
    parser.add_argument("--test", action="store_true",
                        help="uruchamia testy jednostkowe bez łączenia z bazą")
    # parse_args() czyta argumenty polecenia. W nazwach pól zamienia łączniki na podkreślenia.
    args = parser.parse_args()
    # Odczytujemy wybrany plik konfiguracji i opcje uruchomienia.

    if args.test:
        return 0 if run_tests() else 1
    # Testy kończą program przed połączeniem z bazą. Kod 0 oznacza sukces.

    cfg = load_config(args.config)
    db = cfg["database"]
    # Ten blok uruchamia program i pilnuje jego zakończenia.
    if int(db["port"]) != 5434:
        raise RuntimeError("Zabezpieczenie: ten skrypt może łączyć się tylko z testowym portem 5434.")
    # Skrypt dopuszcza wyłącznie port testowy 5434.

    import psycopg2
    conn = psycopg2.connect(
        host=db["host"], port=db["port"], dbname=db["dbname"],
        user=db["user"], password=db["password"], connect_timeout=10,
        application_name="PSIP_IОP_ENV_TEST"
    )
    # Na połączenie z bazą czekamy do 10 sekund.
    try:
        with conn.cursor() as cur:
            # Funkcje SQL zwracają nazwę bieżącej bazy, użytkownika i wersje składników PostGIS w jednym wierszu.
            cur.execute("SELECT current_database(), current_user, PostGIS_Full_Version();")
            db_info = cur.fetchone()
        # Ten blok otwiera połączenie z bazą i wykonuje w nim zapytania.
        print(f"Baza: {db_info[0]} | użytkownik: {db_info[1]} | TEST localhost:{db['port']}")
        rows, expected_count = fetch_source_rows(conn, cfg)
        # Ten blok uruchamia program i pilnuje jego zakończenia.
        if len(rows) != expected_count:
            raise RuntimeError(f"Pobrano {len(rows)} z {expected_count} heksagonów.")
        # Ten blok sprawdza warunek „len(rows) != expected_count” i zgłasza błąd, gdy dane nie pasują.
        # Wyrażenie listowe wywołuje calculate_one dla każdego rekordu i zachowuje kolejność pobranych pól.
        results = [calculate_one(r, cfg) for r in rows]
        # Po sprawdzeniu liczby pól liczymy IOP osobno dla każdego z nich.

        csv_path, json_path = export_outputs(results, OUTPUT_DIR)
        print(f"Obliczono heksagonów: {len(results)}")
        print(f"Zakres IOP: {min(r['iop'] for r in results):.6f} .. {max(r['iop'] for r in results):.6f}")
        print(f"CSV:  {csv_path}")
        print(f"JSON: {json_path}")
        print(f"Ostrzeżenia low_coverage: {sum(r['low_coverage'] for r in results)}")
        print(f"Ostrzeżenia sumy klas PT: {sum(r['land_area_warning'] for r in results)}")
        # Pokazujemy ścieżki plików, zakres IOP i liczbę ostrzeżeń.

        if args.dry_run:
            # rollback() wycofuje transakcję PostgreSQL. Nie usuwa plików zapisanych wcześniej przez Pythona.
            conn.rollback()
            print("DRY-RUN: nie zapisano niczego do bazy.")
        else:
            write_result_table(conn, results, cfg, args.replace)
            # commit() zatwierdza zmiany w bazie po pomyślnym wykonaniu wszystkich operacji zapisu.
            conn.commit()
            print("ZAPISANO: grid.iop_test (wyłącznie baza testowa localhost:5434).")
        # W trybie próbnym zostają tylko pliki. W zwykłym zatwierdzamy też zapis tabeli.
    # Po wycofaniu transakcji samo raise przekazuje ten sam wyjątek dalej wraz z informacją, gdzie powstał.
    except Exception:
        conn.rollback()
        # Ten blok uruchamia program i pilnuje jego zakończenia.
        raise
        # Po błędzie cofamy zmiany w bazie i przekazujemy błąd dalej.
    finally:
        # Kod w finally wykona się również po wyjątku. close() zwalnia połączenie z serwerem.
        conn.close()
        # Zamykamy połączenie niezależnie od wyniku obliczeń.
    return 0
    # Ten blok oddaje gotowy wynik do miejsca, które wywołało tę funkcję.

# SystemExit przekazuje kod zwrócony przez main() do systemu. Zero oznacza prawidłowe zakończenie.
if __name__ == "__main__":
    raise SystemExit(main())
# Ten blok włącza program, gdy uruchomisz właśnie ten plik.
