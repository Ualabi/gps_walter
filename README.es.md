# GPS familia

[English](README.md) · **Español** · [Deutsch](README.de.md) · [Polski](README.pl.md)

Rastreador GPS casero para los coches de la familia, hecho con un
[Walter 1.6](https://www.quickspot.io/) (ESP32-S3 + módem Sequans LTE-M/NB-IoT
con GPS) y **MicroPython**, montado en una PCB propia.

Se controla **por SMS**, avisa cuando la camioneta se enciende o se apaga,
puede **bloquear el arranque** con un relevador biestable y **se actualiza
solo** desde este repositorio cuando le mandas `ACTUALIZA` por SMS.

> Proyecto personal hecho para la seguridad de mi familia. Si lo usas en tu
> coche, revisa bien la parte eléctrica: un error en el bloqueo de arranque
> puede dejarte tirado.

## Qué hace

- **Ubicación por SMS:** mandas `UBICACION` y responde con un enlace de
  Google Maps (toma varias lecturas GPS y manda la más precisa).
- **Avisos de encendido / apagado:** detecta la ignición con un
  optoacoplador PC817 y avisa por SMS.
- **Bloqueo de arranque:** `BLOQUEA` / `DESBLOQUEA` mueven un relevador
  Omron G5RL-K1A-E de doble bobina. Por seguridad, **nunca corta con el motor
  andando**: espera a que la camioneta se apague.
- **Estado y batería:** `ESTADO` (encendido, bloqueo, batería, señal,
  saldo Telcel…) y `BATERIA`.
- **Botón en la PCB:** toque corto = manda la ubicación; mantener 13 s =
  desbloquea.
- **SMS que no salen se reintentan** cuando vuelve la señal.
- **Actualización por SMS (OTA)** con huella SHA-256, respaldo y regreso
  automático a la versión anterior si la nueva no arranca.
- 6 LEDs de estado (señal, trabajando, relevador, tablero…).

Lista completa: [Comandos por SMS](docs/comandos-sms.md).

## Cómo está hecho

```
 Camioneta                      PCB + Walter 1.6                     Tú
 ─────────                      ────────────────                     ──
 12 V ignición ─► PC817 ─────► IO10   ESP32-S3 con MicroPython        SMS ⇄ celular
 batería ─► divisor ─────────► IO9    módem: LTE + GPS + SMS
 relevador G5RL-K1A-E ◄─ 2N2222 ◄─ IO11 (SET) / IO13 (RESET)         HTTPS ◄─ GitHub
 Powerbank USB-C ───────────► alimentación                           (actualizaciones)
```

Pines, materiales y conexiones: [hardware/README.md](hardware/README.md).

## Qué hay en este repositorio

| Carpeta | Contenido | ¿Va dentro de Walter? |
|---|---|---|
| [`firmware/`](firmware/) | El código de Walter (MicroPython). | **Sí, solo esta carpeta** |
| [`docs/`](docs/) | Cómo funciona, instalación, comandos SMS y actualizaciones. | No |
| [`hardware/`](hardware/) | Diagrama, pines y lista de materiales. | No |
| [`hardware/pcb/`](hardware/pcb/) | Diseño de la PCB en KiCad, esquema en PDF y Gerbers. | No |
| [`herramientas/`](herramientas/) | `publicar.py`: prepara una versión nueva para la actualización por SMS. | No |
| [`web/`](web/) | Página para ver los coches y los AirTags (pendiente). | No |

Walter **solo descarga** los archivos que aparecen en
[`firmware/version.json`](firmware/version.json) (hoy `programa.py`,
`sms.py` y `ota.py`, unos 55 KB). Los PDF, KiCad, fotos y documentación
nunca se descargan. Ver [Repositorio y actualizaciones](docs/repositorio-y-actualizaciones.md).

## Empieza aquí

1. [Cómo funciona](docs/como-funciona.md)
2. [Instalación en Walter (por cable, una sola vez)](docs/instalacion.md)
3. [Comandos por SMS](docs/comandos-sms.md)
4. [Repositorio y actualizaciones: pasos a seguir](docs/repositorio-y-actualizaciones.md)
5. [Actualizar por SMS (detalle técnico)](docs/actualizar-por-sms.md)
6. [Hardware y PCB](hardware/README.md)

## Privacidad

El repositorio es **público**. Los números de teléfono y ajustes van en
`firmware/config.py`, que **no se sube a GitHub** (está en `.gitignore`) y
la actualización por SMS nunca lo toca. Usa
[`firmware/config.ejemplo.py`](firmware/config.ejemplo.py) como plantilla.

## Créditos

- Placa [Walter](https://www.quickspot.io/) y librería
  [walter-micropython](https://github.com/QuickSpot/walter-micropython) de QuickSpot / DPTechnics.
- [MicroPython](https://micropython.org/).
