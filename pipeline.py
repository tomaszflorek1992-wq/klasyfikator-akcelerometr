from pathlib import Path
import numpy as np
import pandas as pd

from features import DOMYSLNE_PROGI, oblicz_cechy_w_oknach
from io_loader import wczytaj_sygnal_akcelerometru
from plots import stworz_wykres_cech, stworz_wykres_fft, zapisz_wykres


def przetworz_zrodla(
    zrodla_dane: list[tuple[str, object]],
    dlugosc_okna: float,
    k_probek: int,
    progi: dict | None = None,
) -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, np.ndarray]]]:
    """Przetwarza listę źródeł na tabele cech w oknach oraz pełne sygnały."""
    doliczone_cechy: dict[str, pd.DataFrame] = {}
    pelne_sygnaly: dict[str, dict[str, np.ndarray]] = {}

    for stan, zrodlo in zrodla_dane:
        pakiet = wczytaj_sygnal_akcelerometru(stan, zrodlo)
        czas_arr = pakiet["czas"]
        modul = pakiet["modul"]
        etykiety = pakiet["etykiety"]

        pelne_sygnaly[stan] = {"czas": czas_arr, "modul": modul}
        doliczone_cechy[stan] = oblicz_cechy_w_oknach(
            czas_arr=czas_arr,
            modul=modul,
            dlugosc_okna=dlugosc_okna,
            k_probek=k_probek,
            etykiety=etykiety,
            progi=progi,
        )

    return doliczone_cechy, pelne_sygnaly


def uruchom_potok_skryptowy(
    zrodla_dane: list[tuple[str, object]],
    out_dir: Path,
    dlugosc_okna: float = 2.0,
    k_probek: int = 5,
    max_freq_fft: float = 10.0,
    cecha_wykresu: str = "std",
    progi: dict | None = None,
) -> dict[str, pd.DataFrame]:
    """Uruchamia analizę wsadową i zapisuje tabele CSV, podsumowanie oraz wykresy PNG."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = DOMYSLNE_PROGI if progi is None else progi
    cechy, sygnaly = przetworz_zrodla(zrodla_dane, dlugosc_okna, k_probek, progi=cfg)

    wiersze_podsumowania = []
    for stan, df_c in cechy.items():
        csv_path = out_dir / f"cechy_{stan}.csv"
        df_c.to_csv(csv_path, index=False)

        wiersz = {"stan": stan, "liczba_okien": len(df_c)}
        if not df_c.empty:
            wiersz["predykcja_dominujaca"] = str(df_c["klasyfikacja"].mode().iloc[0])
            wiersz["std_srednie"] = round(float(df_c["std"].mean()), 3)
            wiersz["max_globalne"] = round(float(df_c["max"].max()), 3)
            wiersz["f_dom_srednia_Hz"] = round(float(df_c["dom_czest_Hz"].mean()), 2)
            if "stan_rzeczywisty" in df_c.columns:
                poprawne = int((df_c["klasyfikacja"] == df_c["stan_rzeczywisty"]).sum())
                wiersz["skutecznosc_pct"] = round(100.0 * poprawne / len(df_c), 1)
        wiersze_podsumowania.append(wiersz)

    pd.DataFrame(wiersze_podsumowania).to_csv(out_dir / "podsumowanie.csv", index=False)

    fig_cechy = stworz_wykres_cech(cechy, cecha_wykresu, dlugosc_okna)
    zapisz_wykres(fig_cechy, out_dir / "porownanie_cech.png")

    fig_fft = stworz_wykres_fft(sygnaly, max_freq_fft)
    zapisz_wykres(fig_fft, out_dir / "widma_fft.png")

    return cechy