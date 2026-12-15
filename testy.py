# def definiuje funkcję bez parametrów. Obliczenia zaczną się dopiero przy jej wywołaniu.
def suma_co_druga_liczba():
    suma = 0
    # range(3, 10, 2) zaczyna od 3, pomija granicę 10 i robi krok 2. Pętla dostaje 3, 5, 7 i 9.
    for i in range(3, 10, 2):
        # += dodaje bieżące i do dotychczasowej sumy i zapisuje wynik w tej samej zmiennej.
        suma += i
    # return oddaje sumę 24 do miejsca wywołania. Dopiero print() poniżej pokazuje ją w konsoli.
    return suma

wynik = suma_co_druga_liczba()
print(wynik)