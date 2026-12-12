from pathlib import Path
import numpy as np
import pandas as pd


def znajdz_kolumne(df: pd.DataFrame, kandydaci: list[str]) -> str | None:
    """Dopasowuje nazwę kolumny niezależnie od wielkości liter lub drobnych różnic."""
    kolumny_map = {str(c).strip().lower(): c for c in df.columns}
    for kand in kandydaci:
        if kand.lower() in kolumny_map:
            return kolumny_map[kand.lower()]
    for c in df.columns:
        lc = str(c).strip().lower()
        if any(kand.lower() in lc for kand in kandydaci):
            return c
    return None


def wczytaj_dataframe(zrodlo) -> pd.DataFrame:
    """Wczytuje plik ze ścieżki (str / Path) lub z obiektu wgranego w Streamlit."""
    if isinstance(zrodlo, (str, Path)):
        sciezka = Path(zrodlo)
        if sciezka.suffix.lower() == ".csv":
            return pd.read_csv(sciezka, sep=None, engine="python")
        return pd.read_excel(sciezka)

    nazwa = getattr(zrodlo, "name", "").lower()
    if nazwa.endswith(".csv"):
        return pd.read_csv(zrodlo, sep=None, engine="python")
    return pd.read_excel(zrodlo)


def domyslne_pliki_lokalne() -> dict[str, Path]:
    """Zwraca ścieżki do domyślnych plików .xlsx w katalogu projektu, jeśli istnieją."""
    katalog = Path(__file__).resolve().parent
    nazwy = {
        "spoczynek": katalog / "spoczynek.xlsx",
        "chod": katalog / "chod.xlsx",
        "bieg": katalog / "bieg.xlsx",
    }
    return {stan: sciezka for stan, sciezka in nazwy.items() if sciezka.exists()}


def klasyfikuj_okno(
    std_val: float,
    rozstep_val: float,
    max_val: float,
    dom_freq: float,
    progi: dict | None = None,
) -> str:
    """Prosty klasyfikator oparty na instrukcjach warunkowych (if / elif / else)."""
    if progi is None:
        progi = {
            "spoczynek_std_max": 0.25,
            "spoczynek_rozstep_max": 1.0,
            "bieg_std_min": 2.2,
            "bieg_max_min": 14.0,
        }

    if std_val < progi["spoczynek_std_max"] and rozstep_val < progi["spoczynek_rozstep_max"]:
        return "spoczynek"
    elif std_val >= progi["bieg_std_min"] or max_val >= progi["bieg_max_min"]:
        return "bieg"
    else:
        return "chód"


def oblicz_widmo_fft(sygnal: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Wyznacza widmo amplitudowe rFFT, dominującą częstotliwość oraz częstotliwość kroków."""
    n = len(sygnal)
    if n < 4 or dt <= 0 or not np.isfinite(dt):
        return np.array([0.0]), np.array([0.0]), 0.0, 0.0

    sygnal_centrowany = sygnal - np.mean(sygnal)
    fft_wartosci = np.fft.rfft(sygnal_centrowany)
    fft_czestotliwosci = np.fft.rfftfreq(n, d=dt)
    amplitudy = np.abs(fft_wartosci) * 2.0 / n

    if len(amplitudy) > 1:
        indeks_max = int(np.argmax(amplitudy[1:])) + 1
        dominujaca_czest = float(fft_czestotliwosci[indeks_max])
    else:
        dominujaca_czest = 0.0

    # Szacowana częstotliwość kroków: najsilniejszy pik w paśmie 1.0 - 4.5 Hz
    maska_kroki = (fft_czestotliwosci >= 1.0) & (fft_czestotliwosci <= 4.5)
    if np.any(maska_kroki):
        f_kroki = fft_czestotliwosci[maska_kroki]
        a_kroki = amplitudy[maska_kroki]
        czest_krokow = float(f_kroki[int(np.argmax(a_kroki))])
    else:
        czest_krokow = 0.0

    return fft_czestotliwosci, amplitudy, dominujaca_czest, czest_krokow


def przetworz_zrodla(
    zrodla_dane: list[tuple[str, object]],
    dlugosc_okna: float,
    k_probek: int,
    progi: dict | None = None,
) -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, np.ndarray]]]:
    """Przetwarza listę źródeł (nazwa_stanu, plik/ścieżka) na tabele cech w oknach oraz pełne sygnały."""
    doliczone_cechy: dict[str, pd.DataFrame] = {}
    pelne_sygnaly: dict[str, dict[str, np.ndarray]] = {}

    for stan, zrodlo in zrodla_dane:
        df = wczytaj_dataframe(zrodlo)

        col_t = znajdz_kolumne(df, ["Time (s)", "time", "t", "czas"])
        col_x = znajdz_kolumne(df, ["Linear Acceleration x (m/s^2)", "ax", "x"])
        col_y = znajdz_kolumne(df, ["Linear Acceleration y (m/s^2)", "ay", "y"])
        col_z = znajdz_kolumne(df, ["Linear Acceleration z (m/s^2)", "az", "z"])
        col_lbl = znajdz_kolumne(df, ["label", "stan", "state", "klasa", "aktywnosc", "aktywność"])

        if col_x is not None and col_y is not None and col_z is not None:
            ax_raw = df[col_x]
            ay_raw = df[col_y]
            az_raw = df[col_z]
        elif df.shape[1] >= 4:
            ax_raw, ay_raw, az_raw = df.iloc[:, 1], df.iloc[:, 2], df.iloc[:, 3]
        else:
            raise ValueError(
                f"W pliku '{stan}' brakuje wymaganych kolumn osi X, Y, Z. Dostępne kolumny: {list(df.columns)}"
            )

        ax = pd.to_numeric(ax_raw, errors="coerce")
        ay = pd.to_numeric(ay_raw, errors="coerce")
        az = pd.to_numeric(az_raw, errors="coerce")

        if col_t is not None:
            czas = pd.to_numeric(df[col_t], errors="coerce")
        else:
            czas = pd.Series(np.arange(len(df), dtype=float) * 0.02, index=df.index)

        valid = czas.notna() & ax.notna() & ay.notna() & az.notna()
        czas = czas[valid].reset_index(drop=True)
        ax = ax[valid].reset_index(drop=True)
        ay = ay[valid].reset_index(drop=True)
        az = az[valid].reset_index(drop=True)

        if len(czas) < 2:
            raise ValueError(f"Za mało poprawnych danych liczbowych w pliku '{stan}'.")

        etykiety = None
        if col_lbl is not None:
            etykiety = df.loc[valid, col_lbl].astype(str).str.strip().reset_index(drop=True)

        modul = np.sqrt(ax.to_numpy() ** 2 + ay.to_numpy() ** 2 + az.to_numpy() ** 2)
        czas_arr = czas.to_numpy()

        pelne_sygnaly[stan] = {
            "czas": czas_arr,
            "modul": modul,
        }

        czas_start = float(czas_arr[0])
        czas_koniec = float(czas_arr[-1])
        wyniki_okna = []
        akt_start = czas_start

        while akt_start < czas_koniec:
            akt_koniec = akt_start + dlugosc_okna
            maska = (czas_arr >= akt_start) & (czas_arr < akt_koniec)
            dane_w_oknie = modul[maska]
            czas_w_oknie = czas_arr[maska]

            if len(dane_w_oknie) > 10:
                srednia = float(np.mean(dane_w_oknie))
                minimum = float(np.min(dane_w_oknie))
                maksimum = float(np.max(dane_w_oknie))
                rozstep = float(maksimum - minimum)
                rms = float(np.sqrt(np.mean(dane_w_oknie ** 2)))
                std_dev = float(np.std(dane_w_oknie))

                # Uśrednianie k próbek (średnia blokowa co k pomiarów)
                k_eff = max(1, min(int(k_probek), len(dane_w_oknie)))
                n_blokow = len(dane_w_oknie) // k_eff
                if n_blokow > 0:
                    bloki = dane_w_oknie[: n_blokow * k_eff].reshape(n_blokow, k_eff)
                    srednia_k = float(np.mean(np.mean(bloki, axis=1)))
                else:
                    srednia_k = srednia

                dt_arr = np.diff(czas_w_oknie)
                dt_pos = dt_arr[dt_arr > 0]
                dt = float(np.mean(dt_pos)) if len(dt_pos) > 0 else 0.02

                _, _, dom_freq, czest_krokow = oblicz_widmo_fft(dane_w_oknie, dt)
                predykcja = klasyfikuj_okno(
                    std_val=std_dev,
                    rozstep_val=rozstep,
                    max_val=maksimum,
                    dom_freq=dom_freq,
                    progi=progi,
                )

                wiersz = {
                    "t_start_s": round(akt_start, 2),
                    "t_koniec_s": round(float(min(akt_koniec, czas_koniec)), 2),
                    "srednia": round(srednia, 3),
                    "min": round(minimum, 3),
                    "max": round(maksimum, 3),
                    "rozstep": round(rozstep, 3),
                    "rms": round(rms, 3),
                    "std": round(std_dev, 3),
                    "srednia_k": round(srednia_k, 3),
                    "dom_czest_Hz": round(dom_freq, 2),
                    "czest_krokow_Hz": round(czest_krokow, 2),
                    "klasyfikacja": predykcja,
                }

                if etykiety is not None:
                    et_w_oknie = etykiety[maska]
                    if len(et_w_oknie) > 0:
                        wiersz["stan_rzeczywisty"] = str(et_w_oknie.mode().iloc[0])

                wyniki_okna.append(wiersz)

            akt_start = akt_koniec

        doliczone_cechy[stan] = pd.DataFrame(wyniki_okna)

    return doliczone_cechy, pelne_sygnaly