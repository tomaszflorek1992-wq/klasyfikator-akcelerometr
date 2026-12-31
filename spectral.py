import numpy as np


def estymuj_dt(czas: np.ndarray, domyslne_dt: float = 0.02) -> float:
    """Szacuje średni krok próbkowania dt na podstawie dodatnich różnic czasu."""
    if len(czas) < 2:
        return domyslne_dt
    dt_arr = np.diff(czas)
    dt_pos = dt_arr[dt_arr > 0]
    return float(np.mean(dt_pos)) if len(dt_pos) > 0 else domyslne_dt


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

    maska_kroki = (fft_czestotliwosci >= 1.0) & (fft_czestotliwosci <= 4.5)
    if np.any(maska_kroki):
        f_kroki = fft_czestotliwosci[maska_kroki]
        a_kroki = amplitudy[maska_kroki]
        czest_krokow = float(f_kroki[int(np.argmax(a_kroki))])
    else:
        czest_krokow = 0.0

    return fft_czestotliwosci, amplitudy, dominujaca_czest, czest_krokow