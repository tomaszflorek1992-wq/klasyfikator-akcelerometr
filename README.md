# Rozpoznawanie sposobu przemieszczania telefonu na podstawie akcelerometru

Projekt z przedmiotu **Sygnały i systemy dynamiczne**. Celem aplikacji jest analiza danych z akcelerometru liniowego telefonu (eksportowanych np. z aplikacji **phyphox**) w stanach **spoczynku**, **chodzenia** oraz **biegu**, wyznaczenie cech czasowych i częstotliwościowych (**FFT**), klasyfikacja stanów na podstawie reguł progowych oraz wizualizacja wyników.

Projekt ma **charakter skryptowy** (powtarzalny potok CLI zapisujący tabele i wykresy do folderu `outputs/`) oraz opcjonalny interfejs webowy w **Streamlit**.

## Uruchomienie (tryb skryptowy — główny)

W PowerShellu w folderze projektu:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run_pipeline.py --window 2.0 --k-avg 5 --max-freq 10 --out-dir outputs
```

Po zakończeniu w katalogu `outputs/` pojawiają się:
- `podsumowanie.csv` — zbiorcze statystyki i skuteczność dla każdego stanu,
- `cechy_<stan>.csv` — tabela cech i predykcji dla kolejnych okien czasowych,
- `porownanie_cech.png` — wykres porównawczy wybranej cechy oraz maksymalnego przyspieszenia,
- `widma_fft.png` — widma amplitudowe FFT dla całych sygnałów.

### Opcjonalny podgląd interaktywny (Streamlit)

```powershell
python -m streamlit run app.py
```

## Struktura projektu

- `run_pipeline.py` — punkt wejścia CLI (`argparse`) uruchamiający potok wsadowy.
- `pipeline.py` — orkiestracja przetwarzania źródeł i eksport wyników (`CSV`, `PNG`).
- `io_loader.py` — wczytywanie plików `.xlsx`/`.csv`, dopasowywanie nazw kolumn i walidacja sygnału.
- `features.py` — wyznaczanie cech statystycznych w oknach, uśrednianie blokowe `k` oraz klasyfikator warunkowy.
- `spectral.py` — estymacja kroku próbkowania `dt` oraz widmo amplitudowe `rFFT`.
- `plots.py` — generowanie i zapisywanie wykresów (wspólne dla CLI i Streamlit).
- `analiza.py` — fasada zachowująca zgodność ze starszymi importami.
- `app.py` — cienka nakładka webowa w Streamlit.

## Technologie
- **Python**
- **Streamlit** (opcjonalny interfejs webowy)
- **Pandas / NumPy** (przetwarzanie sygnałów i obliczenia numeryczne)
- **Matplotlib** (wykresy porównawcze i widma FFT)
- **OpenPyXL** (obsługa plików `.xlsx`)

## Funkcjonalności
1. Wczytywanie własnych plików pomiarowych (`.xlsx` lub `.csv`) z wiersza poleceń lub panelu bocznego Streamlit (z obsługą domyślnych plików lokalnych).
2. Automatyczne obliczanie modułu przyspieszenia liniowego ($a_{\text{mod}} = \sqrt{a_x^2 + a_y^2 + a_z^2}$).
3. Podział sygnału na okna czasowe (konfigurowalna długość okna, domyślnie `2.0 s`).
4. Wyznaczanie cech w oknach: średnia, minimum (`min`), maksimum (`max`), rozstęp (`max - min`), odchylenie standardowe (`std`), wartość skuteczna (`rms`), uśrednianie `k` próbek (`srednia_k`), dominująca częstotliwość (`dom_czest_Hz`) oraz szacowana częstotliwość kroków (`czest_krokow_Hz`).
5. Prosty klasyfikator oparty na instrukcjach warunkowych (`if / elif / else`) oraz opcjonalne wyliczanie procentu poprawnych klasyfikacji, gdy w pliku znajduje się kolumna z etykietą stanu.
6. Wykresy porównawcze wybranych cech oraz widma amplitudowe **FFT**.

---

## 1. Jak zarejestrować dane (phyphox)

Do zebrania pomiarów użyj darmowej aplikacji **phyphox** (Android / iOS):
1. Otwórz **phyphox** i wybierz eksperyment **Acceleration (without g)**.
2. Ułóż lub trzymaj telefon w powtarzalny sposób dla każdego stanu osobno (po minimum **30 s** na stan):
  - **Spoczynek** — telefon nieruchomy (np. na stole lub trzymany bez ruchu),
  - **Chód** — spokojny, równy marsz,
  - **Bieg** — trucht lub bieg.
3. Naciśnij **Play**, odczekaj min. 30 sekund na każdy stan i kliknij **Pause / Stop**.
4. Kliknij ikonę menu (trzy kropki) → **Export data** i wybierz format **Excel** (`.xlsx`) lub **CSV**.
5. Nazwij pliki przejrzyście, np. `spoczynek.xlsx`, `chod.xlsx`, `bieg.xlsx`.

---

## 2. Wymagany format danych i testowanie własnych plików

- Arkusz / plik powinien zawierać kolumnę czasu (`Time (s)` lub `time`) oraz składowe przyspieszenia (`Linear Acceleration x (m/s^2)`, `Linear Acceleration y (m/s^2)`, `Linear Acceleration z (m/s^2)` — skrypt dopasowuje też popularne warianty nazw kolumn).
- Opcjonalnie możesz dodać kolumnę etykiety (np. `label` / `stan`) z wartościami `spoczynek`, `chód`, `bieg`, aby potok i aplikacja automatycznie policzyły procent poprawnych klasyfikacji.
- W trybie skryptowym możesz przekazać dodatkowe pliki przez `--files stan=sciezka.xlsx`, a w Streamlit wgrać je w panelu bocznym.

---

## 3. Opis cech i obserwacje z wykresów porównawczych

- **srednia** — średnia wartość modułu przyspieszenia w oknie.
- **min / max** — minimalna i maksymalna wartość modułu przyspieszenia w oknie (`max` wyłapuje pojedyncze uderzenia / kroki).
- **rozstep** — różnica `max - min` pokazująca pełną amplitudę wahań w oknie.
- **std** — odchylenie standardowe; mierzy zmienność przyspieszenia wokół średniej (im bardziej dynamiczny ruch, tym wyższe `std`).
- **rms** — wartość skuteczna przyspieszenia; oddaje „energię” sygnału w oknie.
- **srednia_k** — średnia po uśrednieniu blokowym co `k` próbek (parametr `k` regulowany przez `--k-avg` lub suwak).
- **dom_czest_Hz / czest_krokow_Hz** — dominująca częstotliwość z widma **FFT** (bez składowej stałej) oraz najsilniejszy pik w paśmie kroków (`1.0–4.5 Hz`).

**Przykładowe obserwacje z wykresów porównawczych:**
- **Odchylenie standardowe (`std`)** dobrze rozdziela stany: **spoczynek** ma wartości bardzo niskie (bliskie `0`), **chód** — umiarkowane (ok. `0.6–1.2`), a **bieg** — znacznie wyższe (ok. `5–10+`), wynikające z silnych przeciążeń przy odbiciach i lądowaniach.
- **Maksimum przyspieszenia (`max`)** potwierdza ten sam porządek: najniższe wartości w **spoczynku**, wyraźnie wyższe w **chodzie** (ok. `3.4–5.5 m/s²`) i najwyższe w **biegu** (ok. `38–60+ m/s²`).

---

## 4. Rozwiązywanie typowych problemów

- Jeśli plik nie chce się wgrać lub pojawia się błąd wczytywania, upewnij się, że używasz rozpakowanego pliku `.xlsx` lub `.csv` (a nie archiwum `.zip` z eksportu phyphox) oraz że plik nie jest otwarty w innym programie.
- Sprawdź, czy w pliku są kolumny czasu i osi `X`, `Y`, `Z` oraz czy zawierają wartości liczbowe.
- W PowerShellu w razie braku komendy `streamlit` w `PATH` używaj `python -m streamlit run app.py` przy aktywnym `.venv`.