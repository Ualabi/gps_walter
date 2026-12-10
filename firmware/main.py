# =====================================================================
#  Arrancador de Walter (MicroPython lo ejecuta solo al encender).
#
#  Este archivo es pequeño a propósito y NO se actualiza por SMS.
#  Su trabajo:
#   1. Si se acaba de instalar una versión nueva por SMS, cuenta cuántas
#      veces ha arrancado sin confirmarse. Si falla 3 veces, regresa sola
#      a la versión anterior (la que quedó en /respaldo).
#   2. Arranca el programa de verdad (programa.py). Si el programa tiene
#      un error, reinicia Walter en vez de quedarse detenido.
# =====================================================================

import json
import machine  # type: ignore
import os
import sys
import time

ESTADO = '/ota_estado.json'
RESPALDO = '/respaldo'
MAX_INTENTOS = 3


def _leer_estado():
    try:
        with open(ESTADO) as f:
            return json.load(f)
    except Exception:
        return None


def _guardar_estado(e):
    with open(ESTADO, 'w') as f:
        json.dump(e, f)


def _restaurar_respaldo():
    for nombre in os.listdir(RESPALDO):
        with open(RESPALDO + '/' + nombre, 'rb') as a, open('/' + nombre, 'wb') as b:
            while True:
                datos = a.read(1024)
                if not datos:
                    break
                b.write(datos)
        print('[arranque] restaurado', nombre)


estado = _leer_estado()
if estado and estado.get('estado') == 'probando':
    estado['intentos'] = estado.get('intentos', 0) + 1
    print('[arranque] probando la version', estado.get('a'), '- intento', estado['intentos'])
    if estado['intentos'] > MAX_INTENTOS:
        print('[arranque] la version nueva no arranco bien; regresando a la', estado.get('de'))
        try:
            _restaurar_respaldo()
            estado['estado'] = 'revertido'
        except Exception as e:
            sys.print_exception(e)
            estado['estado'] = 'error_al_revertir'
    _guardar_estado(estado)

try:
    import programa  # noqa: F401  (el programa arranca al importarlo)
except KeyboardInterrupt:
    raise                      # Ctrl+C desde la computadora: detenerse
except Exception as e:
    sys.print_exception(e)
    print('[arranque] error en el programa; reinicio en 10 s (Ctrl+C para parar)')
    time.sleep(10)
    machine.reset()
