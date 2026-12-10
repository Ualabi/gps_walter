# GPS familia

**English** · [Español](README.es.md) · [Deutsch](README.de.md) · [Polski](README.pl.md)

A home-made GPS tracker for the family cars, built on a
[Walter 1.6](https://www.quickspot.io/) board (ESP32-S3 + Sequans LTE-M/NB-IoT
modem with GPS) running **MicroPython**, mounted on a custom PCB.

It is controlled **by SMS**, reports when the truck is switched on or off,
can **block the engine from starting** with a latching relay, and **updates
itself** from this repository when you text it `ACTUALIZA`.

> A personal project built for my family's safety. If you use it in your own
> car, double-check the wiring: a mistake in the starter-block circuit can
> leave you stranded.

## Features

- **Location by SMS:** text `UBICACION` and it replies with a Google Maps link
  (it takes several GPS readings and sends the most accurate one).
- **Ignition on/off alerts:** detects the ignition through a PC817
  optocoupler and notifies by SMS.
- **Starter block:** `BLOQUEA` / `DESBLOQUEA` switch an Omron G5RL-K1A-E
  double-coil latching relay. For safety it **never cuts while the engine is
  running**: it waits until the truck is switched off.
- **Status and battery:** `ESTADO` (ignition, block, battery, signal,
  Telcel balance…) and `BATERIA`.
- **Push button on the PCB:** short press = sends the location; hold 13 s =
  unblocks.
- **SMS that fail to send are retried** when the signal comes back.
- **Over-the-air update by SMS** with SHA-256 checks, a backup, and automatic
  rollback to the previous version if the new one fails to start.
- 6 status LEDs (signal, busy, relay, dashboard…).

SMS commands are in Spanish because the users are. Full list:
[SMS commands](docs/comandos-sms.md).

## How it is built

```
 Truck                          PCB + Walter 1.6                     You
 ─────                          ────────────────                     ───
 12 V ignition ─► PC817 ─────► IO10   ESP32-S3 running MicroPython    SMS ⇄ phone
 battery ─► divider ─────────► IO9    modem: LTE + GPS + SMS
 relay G5RL-K1A-E ◄─ 2N2222 ◄─ IO11 (SET) / IO13 (RESET)             HTTPS ◄─ GitHub
 USB-C power bank ──────────► power                                  (updates)
```

Pins, parts and wiring: [hardware/README.md](hardware/README.md).

## What is in this repository

| Folder | Contents | Goes on the Walter? |
|---|---|---|
| [`firmware/`](firmware/) | The Walter code (MicroPython). | **Yes, only this folder** |
| [`docs/`](docs/) | How it works, installation, SMS commands and updates. | No |
| [`hardware/`](hardware/) | Wiring diagram, pins and bill of materials. | No |
| [`hardware/pcb/`](hardware/pcb/) | KiCad PCB design, PDF schematic and Gerbers. | No |
| [`herramientas/`](herramientas/) | `publicar.py`: prepares a new version for the SMS update. | No |
| [`web/`](web/) | Web page to see the cars and the AirTags (coming later). | No |

The Walter **only downloads** the files listed in
[`firmware/version.json`](firmware/version.json) (currently `programa.py`,
`sms.py` and `ota.py`, about 55 KB). PDFs, KiCad files, photos and
documentation are never downloaded. See
[Repository and updates](docs/repositorio-y-actualizaciones.md).

## Start here

The detailed documentation is in Spanish.

1. [How it works](docs/como-funciona.md)
2. [Installing on the Walter (by cable, once)](docs/instalacion.md)
3. [SMS commands](docs/comandos-sms.md)
4. [Repository and updates: step by step](docs/repositorio-y-actualizaciones.md)
5. [SMS update (technical details)](docs/actualizar-por-sms.md)
6. [Hardware and PCB](hardware/README.md)

## Privacy

This repository is **public**. Phone numbers and settings go in
`firmware/config.py`, which is **never uploaded to GitHub** (it is in
`.gitignore`) and is never touched by the SMS update. Use
[`firmware/config.ejemplo.py`](firmware/config.ejemplo.py) as a template.

## Credits

- [Walter](https://www.quickspot.io/) board and
  [walter-micropython](https://github.com/QuickSpot/walter-micropython) library by QuickSpot / DPTechnics.
- [MicroPython](https://micropython.org/).
