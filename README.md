# Rozpoznawanie sposobu przemieszczania telefonu na podstawie akcelerometru

Projekt z przedmiotu **Sygnały i systemy dynamiczne**. Celem aplikacji jest analiza danych z akcelerometru liniowego telefonu (eksportowanych np. z aplikacji **phyphox**) w stanach **spoczynku**, **chodzenia** oraz **biegu**, wyznaczenie cech czasowych i częstotliwościowych (**FFT**), klasyfikacja stanów na podstawie reguł progowych oraz wizualizacja wyników.

## Technologie
- **Python**
- **Streamlit** (interfejs webowy)
- **Pandas / NumPy** (przetwarzanie sygnałów i obliczenia numeryczne)
- **Matplotlib** (wykresy porównawcze i widma FFT)
- **OpenPyXL** (obsługa plików `.xlsx`)

## Funkcjonalności
1. Wczytywanie własnych plików pomiarowych (`.xlsx` lub `.csv`) przez panel boczny (lub użycie domyślnych plików lokalnych).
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
- Opcjonalnie możesz dodać kolumnę etykiety (np. `label` / `stan`) z wartościami `spoczynek`, `chód`, `bieg`, aby aplikacja automatycznie policzyła procent poprawnych klasyfikacji.
- W panelu bocznym w sekcji **Własne dane (opcjonalnie)** możesz wgrać swoje pliki `.xlsx` lub `.csv`, aby sprawdzić działanie analizy i klasyfikatora na własnych pomiarach.

---

## 3. Opis cech i obserwacje z wykresów porównawczych

- **srednia** — średnia wartość modułu przyspieszenia w oknie.
- **min / max** — minimalna i maksymalna wartość modułu przyspieszenia w oknie (`max` wyłapuje pojedyncze uderzenia / kroki).
- **rozstep** — różnica `max - min` pokazująca pełną amplitudę wahań w oknie.
- **std** — odchylenie standardowe; mierzy zmienność przyspieszenia wokół średniej (im bardziej dynamiczny ruch, tym wyższe `std`).
- **rms** — wartość skuteczna przyspieszenia; oddaje „energię” sygnału w oknie.
- **srednia_k** — średnia po uśrednieniu blokowym co `k` próbek (parametr `k` regulowany suwakiem).
- **dom_czest_Hz / czest_krokow_Hz** — dominująca częstotliwość z widma **FFT** (bez składowej stałej) oraz najsilniejszy pik w paśmie kroków (`1.0–4.5 Hz`).

**Przykładowe obserwacje z wykresów porównawczych:**
- **Odchylenie standardowe (`std`)** dobrze rozdziela stany: **spoczynek** ma wartości bardzo niskie (bliskie `0`), **chód** — umiarkowane (ok. `0.6–1.2`), a **bieg** — znacznie wyższe (ok. `5–10+`), wynikające z silnych przeciążeń przy odbiciach i lądowaniach.
- **Maksimum przyspieszenia (`max`)** potwierdza ten sam porządek: najniższe wartości w **spoczynku**, wyraźnie wyższe w **chodzie** (ok. `3.4–5.5 m/s²`) i najwyższe w **biegu** (ok. `38–60+ m/s²`).

---

## 4. Rozwiązywanie typowych problemów

- Jeśli plik nie chce się wgrać lub pojawia się błąd wczytywania, upewnij się, że wgrywasz rozpakowany plik `.xlsx` lub `.csv` (a nie archiwum `.zip` z eksportu phyphox) oraz że plik nie jest otwarty w innym programie.
- Sprawdź, czy w pliku są kolumny czasu i osi `X`, `Y`, `Z` oraz czy zawierają wartości liczbowe.

---

## 5. Uruchomienie lokalne i publikacja online

### Uruchomienie lokalne
```bash
pip install -r requirements.txt
streamlit run app.py