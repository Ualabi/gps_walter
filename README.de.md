# GPS familia

[English](README.md) · [Español](README.es.md) · **Deutsch** · [Polski](README.pl.md)

Ein selbstgebauter GPS-Tracker für die Autos der Familie, aufgebaut auf einem
[Walter 1.6](https://www.quickspot.io/) (ESP32-S3 + Sequans-LTE-M/NB-IoT-Modem
mit GPS) mit **MicroPython**, auf einer eigenen Platine.

Er wird **per SMS** gesteuert, meldet, wenn der Wagen ein- oder ausgeschaltet
wird, kann **das Starten des Motors sperren** (bistabiles Relais) und
**aktualisiert sich selbst** aus diesem Repository, wenn man ihm `ACTUALIZA`
per SMS schickt.

> Ein privates Projekt für die Sicherheit meiner Familie. Wer es im eigenen
> Auto einsetzt, sollte die Verkabelung sorgfältig prüfen: Ein Fehler in der
> Startsperre kann einen liegen lassen.

## Funktionen

- **Standort per SMS:** `UBICACION` schicken, die Antwort ist ein
  Google-Maps-Link (mehrere GPS-Messungen, die genaueste wird gesendet).
- **Meldung bei Zündung an/aus:** erkennt die Zündung über einen
  PC817-Optokoppler und meldet sie per SMS.
- **Startsperre:** `BLOQUEA` / `DESBLOQUEA` schalten ein bistabiles Omron
  G5RL-K1A-E mit zwei Spulen. Aus Sicherheitsgründen **wird nie bei laufendem
  Motor getrennt**: Die Sperre wartet, bis der Wagen ausgeschaltet ist.
- **Status und Batterie:** `ESTADO` (Zündung, Sperre, Batterie, Empfang,
  Telcel-Guthaben…) und `BATERIA`.
- **Taster auf der Platine:** kurz drücken = Standort senden; 13 s halten =
  entsperren.
- **SMS, die nicht gesendet werden konnten, werden wiederholt**, sobald es
  wieder Empfang gibt.
- **Update per SMS (OTA)** mit SHA-256-Prüfung, Sicherung und automatischer
  Rückkehr zur alten Version, falls die neue nicht startet.
- 6 Status-LEDs (Empfang, beschäftigt, Relais, Armaturenbrett…).

Die SMS-Befehle sind auf Spanisch, weil die Nutzer Spanisch sprechen.
Vollständige Liste: [SMS-Befehle](docs/comandos-sms.md).

## Aufbau

```
 Fahrzeug                       Platine + Walter 1.6                 Du
 ────────                       ────────────────────                 ──
 12 V Zündung ─► PC817 ──────► IO10   ESP32-S3 mit MicroPython        SMS ⇄ Handy
 Batterie ─► Spannungsteiler ► IO9    Modem: LTE + GPS + SMS
 Relais G5RL-K1A-E ◄─ 2N2222 ◄─ IO11 (SET) / IO13 (RESET)            HTTPS ◄─ GitHub
 USB-C-Powerbank ───────────► Versorgung                             (Updates)
```

Pins, Bauteile und Verkabelung: [hardware/README.md](hardware/README.md).

## Inhalt des Repositorys

| Ordner | Inhalt | Kommt auf den Walter? |
|---|---|---|
| [`firmware/`](firmware/) | Der Code für den Walter (MicroPython). | **Ja, nur dieser Ordner** |
| [`docs/`](docs/) | Funktionsweise, Installation, SMS-Befehle und Updates. | Nein |
| [`hardware/`](hardware/) | Schaltplan der Verkabelung, Pins und Stückliste. | Nein |
| [`hardware/pcb/`](hardware/pcb/) | KiCad-Platinenentwurf, Schaltplan als PDF und Gerber-Dateien. | Nein |
| [`herramientas/`](herramientas/) | `publicar.py`: bereitet eine neue Version für das SMS-Update vor. | Nein |
| [`web/`](web/) | Webseite für die Autos und die AirTags (folgt). | Nein |

Der Walter **lädt nur** die Dateien herunter, die in
[`firmware/version.json`](firmware/version.json) stehen (derzeit
`programa.py`, `sms.py` und `ota.py`, etwa 55 KB). PDFs, KiCad-Dateien,
Fotos und Dokumentation werden nie heruntergeladen. Siehe
[Repository und Updates](docs/repositorio-y-actualizaciones.md).

## Erste Schritte

Die ausführliche Dokumentation ist auf Spanisch.

1. [Funktionsweise](docs/como-funciona.md)
2. [Installation auf dem Walter (per Kabel, einmalig)](docs/instalacion.md)
3. [SMS-Befehle](docs/comandos-sms.md)
4. [Repository und Updates: Schritt für Schritt](docs/repositorio-y-actualizaciones.md)
5. [Update per SMS (technische Details)](docs/actualizar-por-sms.md)
6. [Hardware und Platine](hardware/README.md)

## Datenschutz

Das Repository ist **öffentlich**. Telefonnummern und Einstellungen stehen in
`firmware/config.py`. Diese Datei wird **nie auf GitHub hochgeladen** (sie
steht in `.gitignore`) und vom SMS-Update nie verändert. Als Vorlage dient
[`firmware/config.ejemplo.py`](firmware/config.ejemplo.py).

## Danksagung

- [Walter](https://www.quickspot.io/)-Board und
  [walter-micropython](https://github.com/QuickSpot/walter-micropython)-Bibliothek von QuickSpot / DPTechnics.
- [MicroPython](https://micropython.org/).
