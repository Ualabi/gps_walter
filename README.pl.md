# GPS familia

[English](README.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Polski**

Domowej roboty lokalizator GPS do rodzinnych samochodów, zbudowany na płytce
[Walter 1.6](https://www.quickspot.io/) (ESP32-S3 + modem Sequans
LTE-M/NB-IoT z GPS) z **MicroPythonem**, zamontowanej na własnej płytce PCB.

Sterowany jest **SMS-ami**, informuje o włączeniu i wyłączeniu auta, potrafi
**zablokować uruchomienie silnika** przekaźnikiem bistabilnym i **sam się
aktualizuje** z tego repozytorium po wysłaniu SMS-a `ACTUALIZA`.

> Prywatny projekt zrobiony dla bezpieczeństwa mojej rodziny. Jeśli używasz
> go we własnym aucie, dokładnie sprawdź okablowanie: błąd w blokadzie
> rozruchu może unieruchomić samochód.

## Co potrafi

- **Lokalizacja przez SMS:** wysyłasz `UBICACION`, a w odpowiedzi
  przychodzi link do Map Google (kilka odczytów GPS, wysyłany jest
  najdokładniejszy).
- **Powiadomienia o zapłonie:** wykrywa zapłon przez transoptor PC817 i
  wysyła SMS.
- **Blokada rozruchu:** `BLOQUEA` / `DESBLOQUEA` przełączają bistabilny
  przekaźnik Omron G5RL-K1A-E z dwiema cewkami. Ze względów bezpieczeństwa
  **nigdy nie odcina przy pracującym silniku**: czeka, aż auto zostanie
  wyłączone.
- **Stan i akumulator:** `ESTADO` (zapłon, blokada, akumulator, zasięg,
  saldo Telcel…) oraz `BATERIA`.
- **Przycisk na płytce:** krótkie naciśnięcie = wysyła lokalizację;
  przytrzymanie 13 s = odblokowuje.
- **SMS-y, których nie udało się wysłać, są ponawiane**, gdy wróci zasięg.
- **Aktualizacja przez SMS (OTA)** z kontrolą SHA-256, kopią zapasową i
  automatycznym powrotem do poprzedniej wersji, jeśli nowa się nie uruchomi.
- 6 diod LED stanu (zasięg, praca, przekaźnik, deska rozdzielcza…).

Komendy SMS są po hiszpańsku, bo po hiszpańsku mówią użytkownicy.
Pełna lista: [komendy SMS](docs/comandos-sms.md).

## Jak to jest zbudowane

```
 Samochód                       PCB + Walter 1.6                     Ty
 ────────                       ────────────────                     ──
 12 V zapłon ─► PC817 ───────► IO10   ESP32-S3 z MicroPythonem        SMS ⇄ telefon
 akumulator ─► dzielnik ─────► IO9    modem: LTE + GPS + SMS
 przekaźnik G5RL-K1A-E ◄─ 2N2222 ◄─ IO11 (SET) / IO13 (RESET)        HTTPS ◄─ GitHub
 Powerbank USB-C ───────────► zasilanie                              (aktualizacje)
```

Piny, części i okablowanie: [hardware/README.md](hardware/README.md).

## Zawartość repozytorium

| Folder | Zawartość | Trafia na Waltera? |
|---|---|---|
| [`firmware/`](firmware/) | Kod Waltera (MicroPython). | **Tak, tylko ten folder** |
| [`docs/`](docs/) | Jak działa, instalacja, komendy SMS i aktualizacje. | Nie |
| [`hardware/`](hardware/) | Schemat podłączenia, piny i lista części. | Nie |
| [`hardware/pcb/`](hardware/pcb/) | Projekt PCB w KiCadzie, schemat w PDF i pliki Gerber. | Nie |
| [`herramientas/`](herramientas/) | `publicar.py`: przygotowuje nową wersję do aktualizacji przez SMS. | Nie |
| [`web/`](web/) | Strona do podglądu aut i AirTagów (w przygotowaniu). | Nie |

Walter **pobiera tylko** pliki wymienione w
[`firmware/version.json`](firmware/version.json) (obecnie `programa.py`,
`sms.py` i `ota.py`, około 55 KB). Pliki PDF, KiCad, zdjęcia i dokumentacja
nigdy nie są pobierane. Zobacz
[Repozytorium i aktualizacje](docs/repositorio-y-actualizaciones.md).

## Od czego zacząć

Szczegółowa dokumentacja jest po hiszpańsku.

1. [Jak to działa](docs/como-funciona.md)
2. [Instalacja na Walterze (kablem, jeden raz)](docs/instalacion.md)
3. [Komendy SMS](docs/comandos-sms.md)
4. [Repozytorium i aktualizacje: krok po kroku](docs/repositorio-y-actualizaciones.md)
5. [Aktualizacja przez SMS (szczegóły techniczne)](docs/actualizar-por-sms.md)
6. [Hardware i PCB](hardware/README.md)

## Prywatność

Repozytorium jest **publiczne**. Numery telefonów i ustawienia są w pliku
`firmware/config.py`, który **nigdy nie trafia na GitHuba** (jest w
`.gitignore`) i nie jest zmieniany przez aktualizację SMS. Jako szablonu użyj
[`firmware/config.ejemplo.py`](firmware/config.ejemplo.py).

## Podziękowania

- Płytka [Walter](https://www.quickspot.io/) i biblioteka
  [walter-micropython](https://github.com/QuickSpot/walter-micropython) od QuickSpot / DPTechnics.
- [MicroPython](https://micropython.org/).
