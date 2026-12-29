import pandas as pd
import requests
import geopandas as gpd
from datetime import datetime

URL_IMGW = "https://danepubliczne.imgw.pl/api/data/hydro/"


DORZECZE_ODRY = [
    "Odra",
    "Nysa Łużycka",
    "Nysa Kłodzka",
    "Bóbr",
    "Bystrzyca",
    "Ślęza",
    "Oława",
    "Kaczawa",
    "Kłodnica",
    "Widawa",
    "Mała Panew",
    "Ina",
    "Barycz",
    "Warta",
    "Obrzyca",
    "Stobrawa",
    "Olza",
    "Ruda",
]


def lowca_hydro():
    teraz = datetime.now()
    znacznik_pliku = teraz.strftime("%Y_%m_%d_%H%M")  
    czas_czytelny = teraz.strftime("%Y-%m-%d %H:%M:%S")

    PLIK_GEOJSON = f"odra_ostrzegawcze_{znacznik_pliku}.geojson"
    PLIK_GPKG = f"odra_ostrzegawcze_{znacznik_pliku}.gpkg"
    
    print("Łączenie z API IMGW...")
    odpowiedz = requests.get(URL_IMGW)

    if odpowiedz.status_code != 200:
        print(f"Błąd pobierania danych! Kod: {odpowiedz.status_code}")
        return

    df = pd.DataFrame(odpowiedz.json())
    print(f"Pobrano łącznie {len(df)} stacji w Polsce.")

    # Czyszczenie i konwersja tekstu na liczby
    kolumny_liczbowe = ["stan_wody", "stan_ostrzegawczy", "lon", "lat"]
    for kolumna in kolumny_liczbowe:
        df[kolumna] = pd.to_numeric(df[kolumna], errors="coerce") #coerce zamienia puste na NaN

    df = df.dropna(subset = kolumny_liczbowe)  # usuwa wersze z pustymi wartościami

    # Filtrowanie stacji w dorzeczu Odry
    dorzecze = "|".join(DORZECZE_ODRY)
    df_odra = df[
        df["rzeka"].str.contains(dorzecze, case=False, na=False)
    ].copy() # dzięki .copy tworzy się kopia w df_odra
    
    print(f"Znaleziono {len(df_odra)} kompletnych stacji w dorzeczu Odry.")

    df_ostrzegawcze = df_odra[
        df_odra["stan_wody"] < df_odra["stan_ostrzegawczy"]
    ].copy()

    print(f"Stacje z przekroczonym stanem ostrzegawczym: {len(df_ostrzegawcze)}")

    if len(df_ostrzegawcze) == 0:
        print("Obecnie żadna stacja nie osiągnęła stanu ostrzegawczego.")
        return

    df_ostrzegawcze["czas_pobrania"] = czas_czytelny

    # geometria punktów i zmiana układu współrzędnych na nadające się w GISie
    gdf_wgs84 = gpd.GeoDataFrame(
        df_ostrzegawcze,
        geometry = gpd.points_from_xy(
            df_ostrzegawcze["lon"], df_ostrzegawcze["lat"]
        ),
        crs = "EPSG:4326",
    )
    # przeliczenie do polskiego układu współrzędnych PUWG 1992
    gdf_2180 = gdf_wgs84.to_crs("EPSG:2180")

    # zapis do plików geojson (EPSG 4326) i gpkg (EPSG 2180)
    gdf_wgs84.to_file(PLIK_GEOJSON, driver = "GeoJSON")
    gdf_2180.to_file(PLIK_GPKG, layer= "stacje_ostrzegawcze", driver = "GPKG")

    print("Operacja wykonana. Pliki gotowe.")

if __name__ == "__main__":
    lowca_hydro()