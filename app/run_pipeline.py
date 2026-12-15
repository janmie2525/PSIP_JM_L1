
import subprocess
import sys
# Te moduły pozwalają uruchomić inne skrypty tym samym Pythonem.


# Każda krotka łączy ścieżkę skryptu z opisem dla użytkownika. Kolejność listy ustala kolejność etapów.
SCRIPTS = [
    ("/app/load.py", "Wczytywanie granicy powiatu"),
    ("/app/h3_generator.py", "Generowanie siatki H3"),
    ("/app/import_bdot.py", "Import warstw BDOT10k"),
    ("/app/h3_aggregation.py", "Agregacja danych do H3"),
]
# Najpierw wczytujemy powiat i tworzymy siatkę. Potem importujemy BDOT10K i liczymy wyniki dla pól siatki.


def main():
    print("=== ROZPOCZECIE PRZETWARZANIA DANYCH ===", flush=True)

    # Pętla rozpakowuje parę do dwóch nazw. flush=True wysyła komunikat do logu bez czekania na zapełnienie bufora.
    for script, description in SCRIPTS:
        print(f"\n=== {description} ===", flush=True)
        # Przed każdym etapem wypisujemy jego nazwę od razu w logach Dockera.

        # sys.executable wskazuje bieżący interpreter. run() czeka na proces potomny, więc etapy wykonują się kolejno.
        # check=True przerywa przetwarzanie wyjątkiem, jeśli któryś skrypt zwróci kod błędu.
        subprocess.run(
            [sys.executable, script],
            check=True,
        )
        # Uruchamiamy jeden skrypt i czekamy na koniec. Błąd zatrzymuje kolejne etapy.

    print("\n=== CALY PROCES ZAKONCZONY POPRAWNIE ===", flush=True)
    # Ten komunikat pojawia się dopiero po powodzeniu wszystkich czterech etapów.


# Warunek odróżnia uruchomienie skryptu od importu. Import samej listy SCRIPTS nie uruchomi obliczeń.
if __name__ == "__main__":
    main()
    # Startujemy po uruchomieniu pliku jako programu.
