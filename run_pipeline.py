import argparse
from pathlib import Path

from features import DOMYSLNE_PROGI
from io_loader import domyslne_pliki_lokalne
from pipeline import uruchom_potok_skryptowy


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Skryptowy potok analizy sygnałów z akcelerometru (CSV/XLSX)."
    )
    parser.add_argument("--data-dir", type=Path, default=Path("."), help="Folder z plikami .xlsx")
    parser.add_argument("--out-dir", type=Path, default=Path("outputs"), help="Folder wynikowy")
    parser.add_argument("--window", type=float, default=2.0, help="Długość okna czasowego [s]")
    parser.add_argument("--k-avg", type=int, default=5, help="Liczba próbek k do uśredniania")
    parser.add_argument("--max-freq", type=float, default=10.0, help="Górna granica FFT [Hz]")
    parser.add_argument("--feature", type=str, default="std", help="Cecha na wykresie porównawczym")
    parser.add_argument("--files", nargs="*", default=[], help="Dodatkowe pliki w formacie stan=sciezka")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    lokalne = domyslne_pliki_lokalne(args.data_dir)
    zrodla: list[tuple[str, object]] = list(lokalne.items())

    for wpis in args.files:
        if "=" in wpis:
            stan, sciezka = wpis.split("=", 1)
            zrodla.append((stan.strip(), Path(sciezka.strip())))
        else:
            p = Path(wpis)
            zrodla.append((p.stem, p))

    if not zrodla:
        raise FileNotFoundError(
            f"Nie znaleziono plików wejściowych w '{args.data_dir}' ani w --files."
        )

    cechy = uruchom_potok_skryptowy(
        zrodla_dane=zrodla,
        out_dir=args.out_dir,
        dlugosc_okna=args.window,
        k_probek=args.k_avg,
        max_freq_fft=args.max_freq,
        cecha_wykresu=args.feature,
        progi=DOMYSLNE_PROGI,
    )

    print(f"Zakończono. Wyniki zapisano w: {args.out_dir.resolve()}")
    for stan, df_c in cechy.items():
        print(f"  - {stan}: {len(df_c)} okien")


if __name__ == "__main__":
    main()