import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from analiza import (
    domyslne_pliki_lokalne,
    oblicz_widmo_fft,
    przetworz_zrodla,
)

st.set_page_config(
    page_title="Klasyfikator Stanów Ruchu na podstawie Akcelerometru",
    layout="wide",
)
st.title("📱 Klasyfikator Stanów Ruchu na podstawie Akcelerometru")
st.write(
    "Analiza przyspieszenia w oknach czasowych, widmo **FFT** oraz klasyfikacja stanów "
    "(**spoczynek**, **chód**, **bieg**) z możliwością wgrania własnych plików `.xlsx` lub `.csv`."
)

# --- PANEL BOCZNY: WGRYWANIE DANYCH I PARAMETRY ---
st.sidebar.header("1. Wgraj własne pliki (XLSX / CSV)")
plik_spoczynek = st.sidebar.file_uploader("Plik — SPOCZYNEK", type=["xlsx", "csv"])
plik_chod = st.sidebar.file_uploader("Plik — CHÓD", type=["xlsx", "csv"])
plik_bieg = st.sidebar.file_uploader("Plik — BIEG", type=["xlsx", "csv"])
pliki_dodatkowe = st.sidebar.file_uploader(
    "Dodatkowe pliki (np. nowy plik testowy z kolumną label)",
    type=["xlsx", "csv"],
    accept_multiple_files=True,
)

st.sidebar.header("2. Parametry przetwarzania")
okno_czasowe = st.sidebar.slider(
    "Długość okna czasowego [s]",
    min_value=0.5,
    max_value=10.0,
    value=2.0,
    step=0.5,
)
k_srednia = st.sidebar.slider(
    "Liczba próbek k do uśredniania",
    min_value=1,
    max_value=25,
    value=5,
    step=1,
)
max_freq_fft = st.sidebar.slider(
    "Zakres osi X dla FFT [Hz]",
    min_value=2.0,
    max_value=25.0,
    value=10.0,
    step=1.0,
)
wybrana_cecha = st.sidebar.selectbox(
    "Cecha na wykresie porównawczym",
    options=[
        "std",
        "max",
        "min",
        "rms",
        "srednia",
        "rozstep",
        "srednia_k",
        "dom_czest_Hz",
        "czest_krokow_Hz",
    ],
    index=0,
)

# --- PROGI KLASYFIKATORA WARUNKOWEGO ---
with st.expander("⚙️ Wartości progowe klasyfikatora warunkowego (if / elif / else)", expanded=False):
    c1, c2, c3 = st.columns(3)
    with c1:
        spoczynek_std_max = st.number_input("Spoczynek: max std", min_value=0.01, max_value=10.0, value=0.25, step=0.05)
        spoczynek_rozstep_max = st.number_input("Spoczynek: max rozstęp", min_value=0.05, max_value=20.0, value=1.0, step=0.1)
    with c2:
        bieg_std_min = st.number_input("Bieg: min std", min_value=0.2, max_value=30.0, value=2.2, step=0.1)
    with c3:
        bieg_max_min = st.number_input("Bieg: min max [m/s²]", min_value=1.0, max_value=100.0, value=14.0, step=1.0)

progi = {
    "spoczynek_std_max": spoczynek_std_max,
    "spoczynek_rozstep_max": spoczynek_rozstep_max,
    "bieg_std_min": bieg_std_min,
    "bieg_max_min": bieg_max_min,
}

# --- ZBIÓR ŹRÓDEŁ DANYCH (WGRANE PLIKI LUB DOMYŚLNE W FOLDERZE) ---
zrodla_dane: list[tuple[str, object]] = []
if plik_spoczynek is not None:
    zrodla_dane.append(("spoczynek", plik_spoczynek))
if plik_chod is not None:
    zrodla_dane.append(("chod", plik_chod))
if plik_bieg is not None:
    zrodla_dane.append(("bieg", plik_bieg))
if pliki_dodatkowe:
    for f in pliki_dodatkowe:
        zrodla_dane.append((f.name, f))

if not zrodla_dane:
    lokalne = domyslne_pliki_lokalne()
    if lokalne:
        zrodla_dane = list(lokalne.items())
        st.caption("Użyto domyślnych plików lokalnych z folderu projektu. Możesz wgrać własne pliki w panelu bocznym.")

if not zrodla_dane:
    st.info("👈 Wgraj w panelu bocznym pliki z pomiarami (.xlsx lub .csv), aby uruchomić analizę.")
    st.stop()


@st.cache_data(show_spinner="Przetwarzanie sygnałów...")
def uruchom_analize(opis_zrodel: tuple[str, ...], _zrodla: list[tuple[str, object]], win_s: float, k_val: int, _progi: dict):
    return przetworz_zrodla(_zrodla, dlugosc_okna=win_s, k_probek=k_val, progi=_progi)


opis = tuple(f"{stan}:{getattr(z, 'name', z)}" for stan, z in zrodla_dane)

try:
    doliczone_cechy, pelne_sygnaly = uruchom_analize(opis, zrodla_dane, okno_czasowe, k_srednia, progi)
except Exception as e:
    st.error(f"Nie udało się wczytać lub przetworzyć plików: {e}")
    st.stop()

st.success("Dane zostały pomyślnie przetworzone!")

# --- 1. TABELE CECH I SKUTECZNOŚĆ ---
st.header(f"1. Tabele cech i klasyfikacja w oknach ({okno_czasowe} s)")
zakladki = st.tabs([stan.upper() for stan in doliczone_cechy.keys()])

for tab, (stan, df_c) in zip(zakladki, doliczone_cechy.items()):
    with tab:
        if df_c.empty:
            st.warning("Brak okien o wystarczającej liczbie próbek (> 10). Zmniejsz długość okna.")
            continue

        if "stan_rzeczywisty" in df_c.columns:
            poprawne = int((df_c["klasyfikacja"] == df_c["stan_rzeczywisty"]).sum())
            procent = (poprawne / len(df_c)) * 100.0
            st.metric("Procent poprawnych klasyfikacji", f"{procent:.1f}% ({poprawne}/{len(df_c)})")

        st.dataframe(df_c, use_container_width=True)

# --- 2. WYKRESY PORÓWNAWCZE CECH ---
st.header("2. Porównanie cech między stanami")
fig_cechy, axes = plt.subplots(1, 2, figsize=(12, 4.5))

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
st.pyplot(fig_cechy)
plt.close(fig_cechy)

# --- 3. WIDMA AMPLITUDOWE FFT ---
st.header("3. Szybka Transformata Fouriera (FFT) dla całych sygnałów")
n_stanow = len(pelne_sygnaly)
fig_fft, fft_axes = plt.subplots(1, max(1, n_stanow), figsize=(5 * max(1, n_stanow), 4.5))
if n_stanow == 1:
    fft_axes = [fft_axes]

for i, (stan, dane) in enumerate(pelne_sygnaly.items()):
    czas = dane["czas"]
    modul = dane["modul"]
    dt_arr = np.diff(czas)
    dt_pos = dt_arr[dt_arr > 0]
    dt = float(np.mean(dt_pos)) if len(dt_pos) > 0 else 0.02

    freqs, amps, dom_f, _ = oblicz_widmo_fft(modul, dt)
    fft_axes[i].plot(freqs, amps, color=f"C{i}")
    fft_axes[i].set_title(f"FFT — {stan.upper()} (f_dom: {dom_f:.2f} Hz)")
    fft_axes[i].set_xlabel("Częstotliwość [Hz]")
    fft_axes[i].set_ylabel("Amplituda")
    fft_axes[i].set_xlim(0, max_freq_fft)
    fft_axes[i].grid(True)

plt.tight_layout()
st.pyplot(fig_fft)
plt.close(fig_fft)