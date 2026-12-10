# Instalación en Walter (por cable)

Esto se hace **una sola vez**. Después, las actualizaciones pueden llegar por SMS.

## 1. Herramientas en tu computadora

Instala Python 3 desde <https://www.python.org/downloads/> (en Windows marca
**"Add Python to PATH"**). Abre una terminal **dentro de la carpeta del
repositorio** y ejecuta:

```shell
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install esptool mpremote
```

## 2. Conectar Walter

1. **Nunca uses USB-C de la computadora y el powerbank al mismo tiempo.**
2. Conecta Walter a la computadora y busca el puerto con `mpremote connect list`
   (por ejemplo `COM4`). En los comandos de abajo cambia `PUERTO` por el tuyo.

## 3. MicroPython y la librería (si Walter ya tiene el programa base, salta al paso 4)

```shell
esptool --chip esp32s3 --port PUERTO erase_flash
esptool --chip esp32s3 --port PUERTO write_flash -z 0 ESP32_GENERIC_S3-XXXXXXXX.bin
mpremote connect PUERTO mip install github:QuickSpot/walter-micropython
mpremote connect PUERTO cp firmware/parche/core.py :lib/walter_modem/core.py
```

El `.bin` se baja de <https://micropython.org/download/ESP32_GENERIC_S3/>.
El último comando aplica el **parche** que necesita la versión nueva de
MicroPython; hay que repetirlo cada vez que reinstales la librería con `mip`.

## 4. Tus datos

Copia `firmware/config.ejemplo.py` como `firmware/config.py` y llénalo:
`NUMERO_AVISO`, `AUTORIZADOS`, `ADMINISTRADORES` y `GITHUB_REPO`
(por ejemplo `'tu-usuario/gps-familia'`). Este archivo no se sube a GitHub.

## 5. Subir el programa

Primero detén el programa que esté corriendo: `mpremote connect PUERTO repl`,
**Ctrl + C** hasta ver `>>>`, y sal con **Ctrl + ]**. Luego:

```shell
mpremote connect PUERTO cp firmware/main.py firmware/programa.py firmware/sms.py firmware/ota.py firmware/version.json firmware/config.py :
mpremote connect PUERTO reset
```

## 6. Ver qué hace

```shell
mpremote connect PUERTO repl
```

Debes ver `[walter] 5/5 Listo (v1.0)...`. Sal con **Ctrl + ]**.
Manda `VERSION` por SMS para probar que Walter llega a GitHub.
