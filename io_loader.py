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


def domyslne_pliki_lokalne(katalog: Path | None = None) -> dict[str, Path]:
    """Zwraca ścieżki do domyślnych plików .xlsx w katalogu projektu, jeśli istnieją."""
    baza = Path(katalog) if katalog is not None else Path(__file__).resolve().parent
    nazwy = {
        "spoczynek": baza / "spoczynek.xlsx",
        "chod": baza / "chod.xlsx",
        "bieg": baza / "bieg.xlsx",
    }
    return {stan: sciezka for stan, sciezka in nazwy.items() if sciezka.exists()}


def wczytaj_sygnal_akcelerometru(stan: str, zrodlo) -> dict[str, np.ndarray | pd.Series | None]:
    """Wczytuje i waliduje sygnał 3-osiowy oraz opcjonalną etykietę."""
    df = wczytaj_dataframe(zrodlo)

    col_t = znajdz_kolumne(df, ["Time (s)", "time", "t", "czas"])
    col_x = znajdz_kolumne(df, ["Linear Acceleration x (m/s^2)", "ax", "x"])
    col_y = znajdz_kolumne(df, ["Linear Acceleration y (m/s^2)", "ay", "y"])
    col_z = znajdz_kolumne(df, ["Linear Acceleration z (m/s^2)", "az", "z"])
    col_lbl = znajdz_kolumne(df, ["label", "stan", "state", "klasa", "aktywnosc", "aktywność"])

    if col_x is not None and col_y is not None and col_z is not None:
        ax_raw, ay_raw, az_raw = df[col_x], df[col_y], df[col_z]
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
    czas_arr = czas[valid].to_numpy(dtype=float)
    ax_arr = ax[valid].to_numpy(dtype=float)
    ay_arr = ay[valid].to_numpy(dtype=float)
    az_arr = az[valid].to_numpy(dtype=float)

    if len(czas_arr) < 2:
        raise ValueError(f"Za mało poprawnych danych liczbowych w pliku '{stan}'.")

    etykiety = None
    if col_lbl is not None:
        etykiety = df.loc[valid, col_lbl].astype(str).str.strip().reset_index(drop=True)

    modul = np.sqrt(ax_arr**2 + ay_arr**2 + az_arr**2)
    return {"czas": czas_arr, "modul": modul, "etykiety": etykiety}