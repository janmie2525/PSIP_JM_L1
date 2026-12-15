
# FROM wybiera system bazowy. bookworm-slim to odchudzony wariant Debiana.
FROM debian:bookworm-slim
# Zaczynamy od małego obrazu systemu Debian.

# RUN wykonuje polecenia przy budowaniu obrazu. && przechodzi dalej tylko po sukcesie poprzedniego polecenia.
# Ukośnik na końcu wiersza przedłuża polecenie. -y potwierdza instalację, a --no-install-recommends pomija dodatki.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 \
        python3-venv \
        python3-gdal \
        gdal-bin \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*
# Instalujemy Pythona i narzędzia GDAL, w tym ogr2ogr do importowania warstw.

# -m venv tworzy środowisko w /opt/venv. --system-site-packages udostępnia w nim systemową bibliotekę GDAL.
# pip z --no-cache-dir instaluje H3 oraz sterownik bazy bez pozostawiania pamięci podręcznej paczek.
RUN python3 -m venv --system-site-packages /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir h3 psycopg2-binary
# Środowisko widzi systemowy GDAL. Dodajemy H3 do siatki i sterownik PostgreSQL.

# ENV ustawia zmienną także w gotowym kontenerze. Pierwszy katalog w PATH ma pierwszeństwo przy szukaniu Pythona.
ENV PATH="/opt/venv/bin:$PATH"
# Polecenie python wybierze interpreter z przygotowanego środowiska.

# WORKDIR wskazuje katalog roboczy kolejnych poleceń i domyślny katalog startowy procesu.
WORKDIR /app

# COPY bierze źródło z kontekstu budowania, a drugą ścieżkę traktuje jako miejsce w obrazie.
COPY app/ /app/
COPY data/ /data/
# Do obrazu kopiujemy skrypty i dane. Polecenia startują w katalogu /app.
