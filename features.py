import numpy as np
import pandas as pd

from spectral import estymuj_dt, oblicz_widmo_fft

DOMYSLNE_PROGI: dict[str, float] = {
    "spoczynek_std_max": 0.25,
    "spoczynek_rozstep_max": 1.0,
    "bieg_std_min": 2.2,
    "bieg_max_min": 14.0,
}


def klasyfikuj_okno(
    std_val: float,
    rozstep_val: float,
    max_val: float,
    dom_freq: float,
    progi: dict | None = None,
) -> str:
    """Prosty klasyfikator oparty na instrukcjach warunkowych (if / elif / else)."""
    cfg = DOMYSLNE_PROGI if progi is None else progi

    if std_val < cfg["spoczynek_std_max"] and rozstep_val < cfg["spoczynek_rozstep_max"]:
        return "spoczynek"
    if std_val >= cfg["bieg_std_min"] or max_val >= cfg["bieg_max_min"]:
        return "bieg"
    return "chód"


def oblicz_cechy_w_oknach(
    czas_arr: np.ndarray,
    modul: np.ndarray,
    dlugosc_okna: float,
    k_probek: int,
    etykiety: pd.Series | None = None,
    progi: dict | None = None,
) -> pd.DataFrame:
    """Liczy cechy statystyczne, FFT i predykcję w kolejnych oknach czasowych."""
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
            rms = float(np.sqrt(np.mean(dane_w_oknie**2)))
            std_dev = float(np.std(dane_w_oknie))

            k_eff = max(1, min(int(k_probek), len(dane_w_oknie)))
            n_blokow = len(dane_w_oknie) // k_eff
            if n_blokow > 0:
                bloki = dane_w_oknie[: n_blokow * k_eff].reshape(n_blokow, k_eff)
                srednia_k = float(np.mean(np.mean(bloki, axis=1)))
            else:
                srednia_k = srednia

            dt = estymuj_dt(czas_w_oknie)
            _, _, dom_freq, czest_krokow = oblicz_widmo_fft(dane_w_oknie, dt)
            predykcja = klasyfikuj_okno(std_dev, rozstep, maksimum, dom_freq, progi=progi)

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

    return pd.DataFrame(wyniki_okna)