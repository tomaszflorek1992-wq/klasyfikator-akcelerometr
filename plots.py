from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from spectral import estymuj_dt, oblicz_widmo_fft


def stworz_wykres_cech(
    doliczone_cechy: dict[str, pd.DataFrame],
    wybrana_cecha: str,
    okno_czasowe: float,
) -> plt.Figure:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    for stan, df_c in doliczone_cechy.items():
        if not df_c.empty and wybrana_cecha in df_c.columns:
            axes[0].plot(df_c.index, df_c[wybrana_cecha], marker="o", label=stan)
    axes[0].set_title(f"Porównanie cechy: {wybrana_cecha}")
    axes[0].set_xlabel(f"Numer okna ({okno_czasowe} s)")
    axes[0].set_ylabel(wybrana_cecha)
    axes[0].legend()
    axes[0].grid(True)

    for stan, df_c in doliczone_cechy.items():
        if not df_c.empty and "max" in df_c.columns:
            axes[1].plot(df_c.index, df_c["max"], marker="s", label=stan)
    axes[1].set_title("Porównanie maksymalnego przyspieszenia (max)")
    axes[1].set_xlabel(f"Numer okna ({okno_czasowe} s)")
    axes[1].set_ylabel("max [m/s²]")
    axes[1].legend()
    axes[1].grid(True)

    plt.tight_layout()
    return fig


def stworz_wykres_fft(
    pelne_sygnaly: dict[str, dict[str, np.ndarray]],
    max_freq_fft: float,
) -> plt.Figure:
    n_stanow = len(pelne_sygnaly)
    fig_fft, fft_axes = plt.subplots(1, max(1, n_stanow), figsize=(5 * max(1, n_stanow), 4.5))
    if n_stanow == 1:
        fft_axes = [fft_axes]

    for i, (stan, dane) in enumerate(pelne_sygnaly.items()):
        dt = estymuj_dt(dane["czas"])
        freqs, amps, dom_f, _ = oblicz_widmo_fft(dane["modul"], dt)
        fft_axes[i].plot(freqs, amps, color=f"C{i}")
        fft_axes[i].set_title(f"FFT — {stan.upper()} (f_dom: {dom_f:.2f} Hz)")
        fft_axes[i].set_xlabel("Częstotliwość [Hz]")
        fft_axes[i].set_ylabel("Amplituda")
        fft_axes[i].set_xlim(0, max_freq_fft)
        fft_axes[i].grid(True)

    plt.tight_layout()
    return fig_fft


def zapisz_wykres(fig: plt.Figure, sciezka: Path) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, dpi=150, bbox_inches="tight")
    plt.close(fig)