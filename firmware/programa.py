# =====================================================================
#  Programa de Walter 1.6 en la camioneta (MicroPython)
#  Lo arranca main.py. Tus datos personales están en config.py.
#
#  1. Enciende la salida de 3,3 V de Walter (pin IO0, activa en bajo).
#  2. Cuando la camioneta se enciende (IO10 = 0 V), manda por SMS su
#     ubicación más precisa al NUMERO_AVISO.
#  3. Cuando llega un SMS que dice "UBICACION", responde al número que lo
#     mandó con la ubicación más precisa.
#  4. Con "ESTADO" consulta el saldo Telcel (manda "SALDO" al 333), espera
#     la respuesta hasta 1 min y responde con un solo SMS: resumen + saldo.
#  5. Con "AVISAME" confirma y, cuando la camioneta se apague, manda la
#     hora y la ubicación donde se apagó.
#  6. Con "PARA" cancela todo lo pendiente (ubicaciones, saldo, avisos, SMS).
#  7. LEDs de la PCB (ver "PINES DE LA PCB" abajo y hardware/README.md).
#  8. Con "PING" hace ping a www.google.com y responde el resultado (sirve
#     para saber si la tarjeta tiene internet).
#  9. Con "VERSION" responde qué versión tiene y cuál hay en GitHub.
# 10. Con "ACTUALIZA" (solo ADMINISTRADORES) se baja la versión nueva de
#     GitHub, la instala y se reinicia (ver ota.py y docs/actualizar-por-sms.md).
# 11. Con "BLOQUEA" / "DESBLOQUEA" (solo ADMINISTRADORES) mueve el relevador
#     biestable G5RL-K1A-E. Si la camioneta está encendida, el bloqueo se
#     aplica en cuanto se apague (nunca se corta con el motor andando).
# 12. Con "BATERIA" responde el voltaje de la batería (divisor en IO9).
# 13. Botón (IO8): toque corto = manda la ubicación al NUMERO_AVISO;
#     mantenerlo 13 s = desbloquea (los últimos 3 s parpadea el LED del
#     tablero) y avisa por SMS (si BOTON_DESBLOQUEA = True en config.py).
# 14. Con "ECHO <palabra>" responde la primera palabra (máx. 10 caracteres),
#     o "echo" si no hay palabra. Sirve para probar que recibe y contesta.
# 15. Con "AUTORIZA <numero>" / "QUITA <numero>" (solo ADMINISTRADORES) da
#     de alta o quita números de AUTORIZADOS; "AUTORIZADOS" los lista. Se
#     guardan en /autorizados.json (config.py no se toca).
#  Si un SMS no se puede enviar (sin señal), se reintenta después.
# =====================================================================

import asyncio
import json
import machine  # type: ignore
import os
import sys
import time

# ========================= PINES DE LA PCB ============================
# Walter 1.6. Lado derecho: IO4 IO5 IO6 IO7 IO15 IO16 IO17 IO18 IO8 IO9 IO10
#             Lado izquierdo: IO0 IO12 IO11 IO13 IO38 IO39 IO40 IO41 IO42 IO2 IO1
PIN_3V3_EN = 0          # IO0: 0 = enciende la salida 3V3 OUT (pull-up del PC817)
PIN_IGNICION = 10       # IO10: optoacoplador, 0 V = camioneta encendida
PIN_BATERIA = 9         # IO9: divisor de voltaje de la batería (ADC)
PIN_BOTON = 8           # IO8: botón, 0 V = presionado
PIN_LED_OCUPADO = 17    # IO17: LED rojo, encendido = trabajando
PIN_LED_ENCENDIDO = 7   # IO7: LED verde (derecho), encendido = Walter prendido
PIN_LED_SENAL = 4       # IO4: LED azul, fijo = con señal, parpadeo = sin señal (PWM)
PIN_LED_TABLERO = 12    # IO12: LED rojo del tablero, encendido = camioneta bloqueada
PIN_BOBINA_RESET = 13   # IO13: transistor 1, bobina RESET (abre el contacto = bloquea)
PIN_LED_RELEVADOR = 38  # IO38: LED amarillo, actividad del relevador
PIN_LED_PERMITIDO = 41  # IO41: LED verde (izquierdo), encendido = puede arrancar
PIN_BOBINA_SET = 11     # IO11: transistor 2, bobina SET (cierra el contacto = permite)

# --- Lo primero: bobinas apagadas, 3,3 V encendidos, LED verde prendido ---
bobina_set = machine.Pin(PIN_BOBINA_SET, machine.Pin.OUT, value=0)
bobina_reset = machine.Pin(PIN_BOBINA_RESET, machine.Pin.OUT, value=0)
salida_3v3 = machine.Pin(PIN_3V3_EN, machine.Pin.OUT, value=0)   # 0 = encendida
led_encendido = machine.Pin(PIN_LED_ENCENDIDO, machine.Pin.OUT, value=1)

from walter_modem import Modem
from walter_modem.coreEnums import WalterModemNetworkRegState, WalterModemOpState, WalterModemRspType
from walter_modem.coreStructs import WalterModemRsp
from walter_modem.mixins.default_sim_network import WalterModemNetworkSelMode
from walter_modem.mixins.gnss import GNSSMixin, WalterModemGNSSAction, WalterModemGNSSAssistanceType
from walter_modem.mixins.http import HTTPMixin
from walter_modem.mixins.tls_certs import TLSCertsMixin

import config
import ota
from sms import SMS

# ============================ AJUSTES ================================
# Los datos personales vienen de config.py (no se sube a GitHub).
NUMERO_AVISO = config.NUMERO_AVISO
AUTORIZADOS_CONFIG = list(getattr(config, 'AUTORIZADOS', []))
ADMINISTRADORES = getattr(config, 'ADMINISTRADORES', []) or [NUMERO_AVISO]
CELL_APN = getattr(config, 'CELL_APN', '')
GITHUB_REPO = getattr(config, 'GITHUB_REPO', '')
GITHUB_RAMA = getattr(config, 'GITHUB_RAMA', 'main')
OTA_BLOQUE = getattr(config, 'OTA_BLOQUE', 1024)
LED_AZUL_BRILLO = getattr(config, 'LED_AZUL_BRILLO', 50)   # % de brillo (PWM)
ANTIRREBOTE_S = 2                # el encendido debe durar 2 s para contar

# Relevador biestable (G5RL-K1A-E): pulso a una bobina y se queda solo.
PULSO_MS = getattr(config, 'RELEVADOR_PULSO_MS', 50)      # datasheet: 10 ms mín., probado con 30 ms
BLOQUEO_SOLO_APAGADA = getattr(config, 'BLOQUEO_SOLO_APAGADA', True)
RELEVADOR_ARCHIVO = '/relevador.json'                      # guarda el estado (no lo toca ACTUALIZA)

# Batería: voltaje real = voltaje en IO9 x BATERIA_DIVISOR.
# Con R_arriba (a la batería) y R_abajo (a GND): (R_arriba + R_abajo) / R_abajo
BATERIA_DIVISOR = getattr(config, 'BATERIA_DIVISOR', None)
BATERIA_BAJA_V = getattr(config, 'BATERIA_BAJA_V', None)   # avisa por SMS debajo de esto

# Botón
BOTON_CORTO_S = 2                # menos de esto = toque corto (ubicación)
BOTON_LARGO_S = 13               # mantener esto = desbloquear
BOTON_AVISO_S = 3                # los últimos 3 s parpadea el LED del tablero
BOTON_DESBLOQUEA = getattr(config, 'BOTON_DESBLOQUEA', True)

NUMERO_SALDO = '333'             # Telcel: mandar "SALDO" al 333
SALDO_ESPERA_S = 60              # cuánto esperar la respuesta de Telcel
ZONA_HORARIA_H = -6              # hora de México centro (UTC-6)
PING_HOST = 'www.google.com'     # a dónde hace ping el comando PING
VER_COMANDOS_MODEM = False       # True = muestra todo lo que se habla con el módem

# "Más precisa": se toman varias lecturas y se queda la mejor.
GPS_INTENTOS = 4                 # máximo de lecturas por petición
GPS_BUENA_M = 15                 # si una lectura es mejor que esto, se para
GPS_MAX_ACEPTABLE_M = 500        # peor que esto no se considera ubicación
GPS_TIMEOUT_S = 120              # tiempo máximo por lectura
# =====================================================================

modem = Modem(GNSSMixin, HTTPMixin, TLSCertsMixin, load_default_power_saving_mixin=False)
actualizador = ota.Actualizador(modem, GITHUB_REPO, GITHUB_RAMA, OTA_BLOQUE)
rsp = WalterModemRsp()
sms = None

pendientes = []                  # SMS por enviar: [numero, texto]
peticiones = []                  # números que pidieron UBICACION
camioneta_encendida = asyncio.Event()
camioneta_apagada = asyncio.Event()
apagado_t = 0                    # time.time() del último apagado
avisar_apagado = []              # números que pidieron AVISAME
reloj_offset = None              # hora de la red - time.time()
estados = []                     # números que pidieron ESTADO
pings = []                       # números que pidieron PING
versiones = []                   # números que pidieron VERSION
actualizaciones = []             # números que pidieron ACTUALIZA
ota_confirmado = False           # ya se revisó si venimos de una actualización
saldo_esperando = []             # números que esperan la respuesta del 333
saldo_desde = 0                  # cuándo se pidió el saldo
saldo_texto = ''                 # respuesta de Telcel (puede llegar en partes)
saldo_llego_t = 0
trabajando = False               # para el LED
baterias = []                    # números que pidieron BATERIA
boton_presionado = False         # toque corto: mandar ubicación al NUMERO_AVISO
boton_contando = False           # últimos segundos antes de desbloquear con el botón
bateria_baja_avisada = False
relevador_activo_ms = None       # ticks_ms del último pulso (LED amarillo)
# bloqueado: contacto abierto (no arranca). pendiente: bloquear al apagarse.
# avisar: a quién confirmar cuando se aplique el bloqueo pendiente.
relevador = {'bloqueado': False, 'pendiente': False, 'avisar': ''}

inicio_t = time.time()
motor = {'encendida': False, 'desde': time.time()}
ultimo_fix = {'fix': None, 't': 0}

_REGISTRADO = (WalterModemNetworkRegState.REGISTERED_HOME,
               WalterModemNetworkRegState.REGISTERED_ROAMING)


def log(*a):
    print('[walter]', *a)


# --- Red ---------------------------------------------------------------

def conectado():
    return modem.get_network_reg_state() in _REGISTRADO


async def conectar(timeout=120):
    if conectado():
        return True
    await modem.set_op_state(WalterModemOpState.FULL)
    await modem.set_network_selection_mode(WalterModemNetworkSelMode.AUTOMATIC)
    for s in range(timeout):
        if conectado():
            log('Conectado a la red')
            await sincronizar_reloj()
            return True
        if s and s % 15 == 0:
            log('    ...buscando red, estado', modem.get_network_reg_state(),
                '(2 = buscando, 3 = rechazada)')
        await asyncio.sleep(1)
    log('Sin señal')
    return False


async def sincronizar_reloj():
    global reloj_offset
    try:
        if await modem.get_clock(rsp=rsp) and rsp.clock:
            reloj_offset = rsp.clock - time.time()
    except Exception:
        pass


def hora_local(t_local=None):
    """'HH:MM' de un time.time() (o de ahora), usando la hora de la red."""
    if reloj_offset is None:
        return None
    t = (t_local if t_local is not None else time.time()) + reloj_offset
    tm = time.gmtime(int(t) - 946684800 + ZONA_HORARIA_H * 3600)
    return '{:02d}:{:02d}'.format(tm[3], tm[4])


async def desconectar():
    # El GPS del módem no funciona mientras la red LTE está activa.
    await modem.set_op_state(WalterModemOpState.MINIMUM)
    for _ in range(10):
        if modem.get_network_reg_state() == WalterModemNetworkRegState.NOT_SEARCHING:
            return
        await asyncio.sleep(1)


# --- GPS ---------------------------------------------------------------

async def actualizar_asistencia():
    """Descarga datos de satélites para que el GPS sea rápido (necesita red)."""
    if not conectado():
        return
    if not await modem.gnss_assistance_get_status(rsp=rsp):
        if rsp.type != WalterModemRspType.GNSS_ASSISTANCE_DATA:
            return
    alm = rsp.gnss_assistance.almanac
    eph = rsp.gnss_assistance.realtime_ephemeris
    if not alm.available or alm.time_to_update <= 0:
        await modem.gnss_assistance_update(WalterModemGNSSAssistanceType.ALMANAC)
    if not eph.available or eph.time_to_update <= 0:
        await modem.gnss_assistance_update(WalterModemGNSSAssistanceType.REALTIME_EPHEMERIS)


async def ubicacion_precisa():
    """Hace varias lecturas y devuelve la más precisa (o None)."""
    log('Buscando ubicacion GPS (hasta {} lecturas de {} s)...'.format(GPS_INTENTOS, GPS_TIMEOUT_S))
    await actualizar_asistencia()
    await desconectar()
    mejor = None
    for i in range(GPS_INTENTOS):
        log('GPS: lectura', i + 1, 'en curso...')
        if not await modem.gnss_perform_action(WalterModemGNSSAction.GET_SINGLE_FIX, rsp=rsp):
            continue
        try:
            fix = await asyncio.wait_for(modem.gnss_wait_for_fix(), GPS_TIMEOUT_S)
        except asyncio.TimeoutError:
            await modem.gnss_perform_action(WalterModemGNSSAction.CANCEL)
            log('GPS: lectura', i + 1, 'sin resultado')
            continue
        log('GPS: lectura', i + 1, 'precisión', fix.estimated_confidence, 'm,',
            len(fix.sats), 'satélites')
        if fix.estimated_confidence <= GPS_MAX_ACEPTABLE_M and \
                (mejor is None or fix.estimated_confidence < mejor.estimated_confidence):
            mejor = fix
        if mejor and mejor.estimated_confidence <= GPS_BUENA_M:
            break
    if mejor:
        ultimo_fix['fix'], ultimo_fix['t'] = mejor, time.time()
        log('GPS: mejor precision', mejor.estimated_confidence, 'm')
    else:
        log('GPS: sin ubicacion (revisa la antena GPS y la vista al cielo)')
    log('Reconectando a la red para enviar el SMS...')
    await conectar()
    return mejor


def texto_ubicacion(titulo, fix):
    if fix is None:
        return titulo + ': no se pudo obtener la ubicacion GPS. Intenta de nuevo.'
    hora = ''
    if fix.timestamp:
        t = time.gmtime(int(fix.timestamp) - 946684800 + ZONA_HORARIA_H * 3600)
        hora = ' a las {:02d}:{:02d}'.format(t[3], t[4])
    return '{}{}: https://maps.google.com/?q={:.6f},{:.6f} (precision aprox. {} m)'.format(
        titulo, hora, fix.latitude, fix.longitude, int(fix.estimated_confidence))


# --- Relevador biestable -----------------------------------------------
# Datasheet G5RL-K1A-E: bobina SET (pin 8) cierra el contacto 3/6-4/5 y la
# bobina RESET (pin 1) lo abre; el pin 9 es el + común de las dos bobinas.
# Contacto cerrado = la camioneta SÍ puede arrancar.

def _guardar_relevador():
    """Guarda en la memoria flash (no se borra al quitar la corriente).
    Primero escribe un archivo temporal y luego lo renombra: si la batería
    se muere justo al guardar, queda el archivo anterior completo."""
    tmp = RELEVADOR_ARCHIVO + '.tmp'
    try:
        with open(tmp, 'w') as f:
            json.dump(relevador, f)
        os.rename(tmp, RELEVADOR_ARCHIVO)
    except Exception as e:
        log('No se pudo guardar el estado del relevador:', e)


def _leer_relevador():
    """True si se leyó el estado guardado; False si no hay o está dañado."""
    for ruta in (RELEVADOR_ARCHIVO, RELEVADOR_ARCHIVO + '.tmp'):
        try:
            with open(ruta) as f:
                datos = json.load(f)
            if isinstance(datos.get('bloqueado'), bool):
                relevador.update(datos)
                return True
        except Exception:
            pass
    return False


def _pulso(bobina):
    """Un pulso corto a UNA bobina (nunca las dos a la vez)."""
    global relevador_activo_ms
    bobina_set.value(0)
    bobina_reset.value(0)
    relevador_activo_ms = time.ticks_ms()
    bobina.value(1)
    time.sleep_ms(PULSO_MS)        # bloqueante a propósito: el pulso dura lo justo
    bobina.value(0)


def mover_relevador(bloquear):
    """Mueve el relevador y guarda el estado. Devuelve el texto para el SMS."""
    _pulso(bobina_reset if bloquear else bobina_set)
    relevador['bloqueado'] = bloquear
    relevador['pendiente'] = False
    relevador['avisar'] = ''
    _guardar_relevador()
    log('Relevador:', 'BLOQUEADA (contacto abierto)' if bloquear else 'desbloqueada (contacto cerrado)')
    hora = hora_local()
    cuando = ' a las ' + hora if hora else ''
    if bloquear:
        return 'Camioneta BLOQUEADA{}: ya no podra arrancar. Manda DESBLOQUEA para quitarlo.'.format(cuando)
    return 'Camioneta DESBLOQUEADA{}: ya puede arrancar.'.format(cuando)


def pedir_bloqueo(numero):
    if relevador['bloqueado'] and not relevador['pendiente']:
        return 'La camioneta ya estaba bloqueada.'
    if motor['encendida'] and BLOQUEO_SOLO_APAGADA:
        relevador['pendiente'] = True
        relevador['avisar'] = numero
        _guardar_relevador()
        log('Bloqueo pendiente: se aplicara al apagarse')
        return ('La camioneta esta ENCENDIDA. Por seguridad la bloqueare en cuanto se apague '
                'y te aviso. DESBLOQUEA o PARA lo cancelan.')
    return mover_relevador(True)


def restaurar_relevador():
    """Al arrancar: el relevador recuerda su posición solo, pero se repite el
    pulso por si un golpe lo movió. Nunca bloquea con el motor andando."""
    if not _leer_relevador():
        # Sin estado guardado (primera vez o archivo dañado): NO se mueve el
        # relevador. Como es biestable, se queda como estaba al apagarse.
        log('Sin estado guardado del relevador; lo dejo como esta')
        return
    encendida = machine.Pin(PIN_IGNICION, machine.Pin.IN, machine.Pin.PULL_UP).value() == 0
    if not relevador['bloqueado']:
        mover_relevador(False)
    elif encendida and BLOQUEO_SOLO_APAGADA:
        relevador['pendiente'] = True      # se vuelve a asegurar al apagarse
        log('Relevador guardado como bloqueado; se reafirma al apagarse')
    else:
        mover_relevador(True)


# --- Batería (IO9) -----------------------------------------------------

_adc = None


def leer_bateria():
    """Volts en la batería (o en el pin si falta BATERIA_DIVISOR). None si falla."""
    global _adc
    try:
        if _adc is None:
            _adc = machine.ADC(machine.Pin(PIN_BATERIA), atten=machine.ADC.ATTN_11DB)
        total = 0
        for _ in range(16):
            total += _adc.read_uv()
        v = total / 16 / 1000000
        return v * BATERIA_DIVISOR if BATERIA_DIVISOR else v
    except Exception as e:
        log('No se pudo leer la bateria:', e)
        return None


def texto_bateria(corto=False):
    v = leer_bateria()
    if v is None:
        return 'Bat ?' if corto else 'No pude leer la bateria.'
    if not BATERIA_DIVISOR:
        return 'Bat pin {:.2f}V'.format(v) if corto else \
            'Voltaje en IO9: {:.2f} V (falta BATERIA_DIVISOR en config.py).'.format(v)
    return 'Bat {:.1f}V'.format(v) if corto else 'Bateria: {:.2f} V'.format(v)


# --- Tareas ------------------------------------------------------------

async def vigilar_ignicion():
    """Detecta el paso de apagada (3,3 V) a encendida (0 V) en IO10."""
    global apagado_t
    pin = machine.Pin(PIN_IGNICION, machine.Pin.IN, machine.Pin.PULL_UP)  # + pull-up interno por si el externo falla
    encendida = pin.value() == 0
    motor['encendida'], motor['desde'] = encendida, time.time()
    log('Camioneta al arrancar:', 'encendida' if encendida else 'apagada')
    desde = None
    while True:
        ahora_encendida = pin.value() == 0
        if ahora_encendida != encendida:
            if desde is None:
                desde = time.ticks_ms()
            elif time.ticks_diff(time.ticks_ms(), desde) >= ANTIRREBOTE_S * 1000:
                encendida = ahora_encendida
                desde = None
                motor['encendida'], motor['desde'] = encendida, time.time()
                log('Camioneta', 'ENCENDIDA' if encendida else 'apagada')
                if encendida:
                    camioneta_encendida.set()
                else:
                    apagado_t = time.time()
                    camioneta_apagada.set()
                    if relevador['pendiente']:
                        avisar = relevador['avisar']
                        texto = mover_relevador(True)
                        if avisar:
                            pendientes.append([avisar, texto])
        else:
            desde = None
        await asyncio.sleep_ms(100)


def normalizar(texto):
    t = texto.upper().strip()
    for a, b in (('Á', 'A'), ('É', 'E'), ('Í', 'I'), ('Ó', 'O'), ('Ú', 'U')):
        t = t.replace(a, b)
    return ''.join(c for c in t if c.isalpha())


# Caracteres que ECHO puede devolver: solo los que valen lo mismo en ASCII y
# en el alfabeto GSM del SMS. Fuera quedan los de control (Ctrl+Z termina el
# SMS, ESC lo cancela, CR/LF), las comillas y lo que el módem cambiaría.
ECHO_PERMITIDOS = ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                   '0123456789!#%&()*+,-./:;<=>?')
ECHO_MAX = 10


def comando_echo(texto):
    """'echo palabra x' -> 'palabra'. None si el SMS no es un ECHO.

    El texto del SMS es solo un dato: nunca se evalúa ni se ejecuta; se
    filtra carácter por carácter y se recorta a ECHO_MAX.
    """
    partes = texto.split()
    if not partes or partes[0].upper() != 'ECHO':
        return None
    if len(partes) < 2:
        return 'echo'
    palabra = ''.join(c for c in partes[1] if c in ECHO_PERMITIDOS)[:ECHO_MAX]
    return palabra or 'echo'


def numero_completo(numero):
    """'7771234567' -> '+527771234567' (el módem a veces quita el +52)."""
    n = ''.join(c for c in numero if c.isdigit() or c == '+')
    if not n.startswith('+'):
        if len(n) == 10:
            n = '+52' + n
        elif len(n) == 12 and n.startswith('52'):
            n = '+' + n
    return n


def autorizado(numero):
    """Los ADMINISTRADORES siempre pueden. Si la lista está vacía, cualquiera."""
    if es_admin(numero):
        return True
    return not AUTORIZADOS or any(n[-10:] == numero[-10:] for n in AUTORIZADOS)


# --- Alta y baja de AUTORIZADOS por SMS (solo ADMINISTRADORES) ----------
# Se guarda en AUTORIZADOS_ARCHIVO solo lo que cambió por SMS: "agregados"
# y "quitados" (también se pueden quitar los de config.py). La lista que se
# usa = (config.py + agregados) - quitados.
AUTORIZADOS_ARCHIVO = '/autorizados.json'
AUTORIZADOS_MAX = 20             # máximo de números agregados por SMS
_cambios_aut = {'agregados': [], 'quitados': []}
AUTORIZADOS = []


def _solo_numero(n):
    """Acepta solo cadenas de dígitos con '+' opcional al inicio."""
    return isinstance(n, str) and 10 <= len(n) <= 16 and \
        (n[1:] if n.startswith('+') else n).isdigit()


def _recalcular_autorizados():
    quitados = [q[-10:] for q in _cambios_aut['quitados']]
    lista = []
    for n in AUTORIZADOS_CONFIG + _cambios_aut['agregados']:
        if n[-10:] not in quitados and all(x[-10:] != n[-10:] for x in lista):
            lista.append(n)
    AUTORIZADOS[:] = lista


def _leer_autorizados():
    try:
        with open(AUTORIZADOS_ARCHIVO) as f:
            datos = json.load(f)
        for clave in ('agregados', 'quitados'):
            lista = datos.get(clave, [])
            if isinstance(lista, list):
                _cambios_aut[clave] = [n for n in lista if _solo_numero(n)][:AUTORIZADOS_MAX]
    except Exception:
        pass                       # primera vez: solo los de config.py
    _recalcular_autorizados()


def _guardar_autorizados():
    tmp = AUTORIZADOS_ARCHIVO + '.tmp'
    try:
        with open(tmp, 'w') as f:
            json.dump(_cambios_aut, f)
        os.rename(tmp, AUTORIZADOS_ARCHIVO)    # así nunca queda a medias
        return True
    except Exception as e:
        log('No se pudo guardar', AUTORIZADOS_ARCHIVO, e)
        return False


def leer_numero_sms(texto):
    """'AUTORIZA +52 777 123 4567' -> '+527771234567'; None si no es válido.

    El texto del SMS es solo un dato: después del comando solo se aceptan
    dígitos, '+' al inicio y separadores (espacio, guion, punto, paréntesis).
    Cualquier otro carácter hace que se rechace todo.
    """
    partes = texto.strip().split(None, 1)
    if len(partes) < 2:
        return None
    resto = partes[1].strip()
    if not resto or len(resto) > 25:
        return None
    digitos = ''
    for i, c in enumerate(resto):
        if c.isdigit() and c in '0123456789':
            digitos += c
        elif c == '+' and i == 0:
            pass
        elif c in ' -.()':
            continue
        else:
            return None
    if resto.startswith('+'):
        if not 10 <= len(digitos) <= 15:
            return None
        return '+' + digitos
    if len(digitos) == 10:
        return '+52' + digitos
    if len(digitos) == 12 and digitos.startswith('52'):
        return '+' + digitos
    return None


def _corto(n):
    return n[-10:]


def autorizar_numero(n):
    clave = n[-10:]
    if any(x[-10:] == clave for x in AUTORIZADOS):
        return 'El {} ya estaba autorizado.'.format(_corto(n))
    if len(_cambios_aut['agregados']) >= AUTORIZADOS_MAX:
        return 'Ya hay {} numeros agregados por SMS; quita alguno primero.'.format(AUTORIZADOS_MAX)
    _cambios_aut['quitados'] = [q for q in _cambios_aut['quitados'] if q[-10:] != clave]
    if not any(x[-10:] == clave for x in AUTORIZADOS_CONFIG):
        _cambios_aut['agregados'].append(n)
    _recalcular_autorizados()
    if not _guardar_autorizados():
        return 'Autorice el {} pero no pude guardarlo; se perdera al reiniciar.'.format(_corto(n))
    return 'Listo, autorice el {}. Autorizados: {}.'.format(_corto(n), len(AUTORIZADOS))


def quitar_numero(n):
    clave = n[-10:]
    if not any(x[-10:] == clave for x in AUTORIZADOS):
        return 'El {} no estaba en autorizados.'.format(_corto(n))
    _cambios_aut['agregados'] = [a for a in _cambios_aut['agregados'] if a[-10:] != clave]
    if any(x[-10:] == clave for x in AUTORIZADOS_CONFIG) and \
            not any(q[-10:] == clave for q in _cambios_aut['quitados']):
        _cambios_aut['quitados'].append(n)
    _recalcular_autorizados()
    guardado = _guardar_autorizados()
    texto = 'Listo, quite el {}.'.format(_corto(n))
    if es_admin(n):
        texto += ' Ojo: es administrador y puede seguir mandando comandos.'
    if not AUTORIZADOS:
        texto += ' La lista quedo vacia: CUALQUIER numero puede mandar comandos.'
    if not guardado:
        texto += ' No pude guardarlo; se perdera al reiniciar.'
    return texto


def textos_autorizados():
    """Lista para SMS, partida en mensajes de hasta 150 caracteres."""
    if not AUTORIZADOS:
        return ['Autorizados: ninguno, asi que cualquier numero puede mandar comandos. '
                'Los administradores siempre pueden.']
    textos, actual = [], 'Autorizados ({}):'.format(len(AUTORIZADOS))
    for n in AUTORIZADOS:
        if len(actual) + 11 > 150:
            textos.append(actual)
            actual = ''
        actual = (actual + ' ' + _corto(n)).strip()
    textos.append(actual)
    return textos


_leer_autorizados()


def es_admin(numero):
    return any(n[-10:] == numero[-10:] for n in ADMINISTRADORES)


def ocupado():
    return bool(trabajando or peticiones or estados or pendientes or pings
                or versiones or actualizaciones or baterias or boton_presionado
                or saldo_esperando or camioneta_encendida.is_set())


class LedPWM:
    """LED con brillo fijo por PWM (1 kHz). value(1) = prende al brillo dado."""

    def __init__(self, pin, brillo):
        try:
            brillo = int(brillo)
        except (TypeError, ValueError):
            brillo = 50
        brillo = max(0, min(100, brillo))
        self._duty = brillo * 65535 // 100
        self._encendido = None
        try:
            self._pwm = machine.PWM(machine.Pin(pin, machine.Pin.OUT), freq=1000, duty_u16=0)
            self._pin = None
        except Exception as e:      # si el PWM falla, se usa como LED normal
            log('PWM no disponible en IO{}: {}'.format(pin, e))
            self._pwm = None
            self._pin = machine.Pin(pin, machine.Pin.OUT, value=0)

    def value(self, v):
        v = 1 if v else 0
        if v == self._encendido:
            return
        self._encendido = v
        if self._pwm is not None:
            self._pwm.duty_u16(self._duty if v else 0)
        else:
            self._pin.value(v)


async def controlar_leds():
    """Cada 100 ms:
    - Verde derecho (IO7): siempre encendido mientras el programa corre.
    - Rojo (IO17): encendido mientras trabaja (GPS, SMS, actualización...).
    - Azul (IO4): fijo = con señal; parpadeo (0,5 s) = sin señal. Con PWM
      al LED_AZUL_BRILLO % para que no deslumbre.
    - Amarillo (IO38): 1 s después de mover el relevador; parpadeo lento
      si hay un bloqueo esperando a que se apague la camioneta.
    - Tablero rojo (IO12) / verde izquierdo (IO41): bloqueada / puede arrancar.
    """
    led_ocupado = machine.Pin(PIN_LED_OCUPADO, machine.Pin.OUT, value=0)
    led_senal = LedPWM(PIN_LED_SENAL, LED_AZUL_BRILLO)
    led_relevador = machine.Pin(PIN_LED_RELEVADOR, machine.Pin.OUT, value=0)
    led_tablero = machine.Pin(PIN_LED_TABLERO, machine.Pin.OUT, value=0)
    led_permitido = machine.Pin(PIN_LED_PERMITIDO, machine.Pin.OUT, value=0)
    n = 0
    while True:
        n += 1
        led_encendido.value(1)
        led_ocupado.value(1 if ocupado() else 0)
        try:
            con = conectado()
        except Exception:
            con = False
        led_senal.value(1 if con else (n // 5) % 2)
        if relevador_activo_ms is not None and \
                time.ticks_diff(time.ticks_ms(), relevador_activo_ms) < 1000:
            led_relevador.value(1)
        elif relevador['pendiente']:
            led_relevador.value(1 if (n // 5) % 2 else 0)
        else:
            led_relevador.value(0)
        if boton_contando:
            led_tablero.value(n % 2)            # parpadeo rápido: va a desbloquear
        else:
            led_tablero.value(1 if relevador['bloqueado'] else 0)
        led_permitido.value(0 if relevador['bloqueado'] else 1)
        await asyncio.sleep_ms(100)


async def vigilar_boton():
    """Toque corto (menos de BOTON_CORTO_S): manda la ubicación al NUMERO_AVISO.
    Mantener BOTON_LARGO_S (13 s): desbloquea y avisa por SMS (si BOTON_DESBLOQUEA).
    En los últimos BOTON_AVISO_S (3 s) parpadea el LED del tablero; si se
    suelta antes de los 13 s no pasa nada."""
    global boton_presionado, boton_contando
    boton = machine.Pin(PIN_BOTON, machine.Pin.IN, machine.Pin.PULL_UP)
    while True:
        if boton.value() == 0:
            await asyncio.sleep_ms(50)            # antirrebote
            if boton.value() != 0:
                continue
            desde = time.ticks_ms()
            hecho = False
            while boton.value() == 0:
                t = time.ticks_diff(time.ticks_ms(), desde) / 1000
                if BOTON_DESBLOQUEA and not hecho:
                    boton_contando = t >= BOTON_LARGO_S - BOTON_AVISO_S
                    if t >= BOTON_LARGO_S:
                        hecho = True
                        boton_contando = False
                        log('Boton mantenido {} s: desbloqueando'.format(BOTON_LARGO_S))
                        mover_relevador(False)
                        hora = hora_local()
                        pendientes.append([numero_completo(NUMERO_AVISO),
                                           'La camioneta ha sido desbloqueada{} con el boton de la PCB. '
                                           'Ya puede arrancar.'.format(' a las ' + hora if hora else '')])
                await asyncio.sleep_ms(20)
            boton_contando = False
            t = time.ticks_diff(time.ticks_ms(), desde) / 1000
            if not hecho and t < BOTON_CORTO_S:
                log('Boton: mandar ubicacion al NUMERO_AVISO')
                boton_presionado = True
            elif not hecho:
                log('Boton soltado a los {:.0f} s: no se desbloquea'.format(t))
        await asyncio.sleep_ms(20)


def duracion(segundos):
    m = int(segundos) // 60
    if m < 60:
        return '{} min'.format(m)
    if m < 48 * 60:
        return '{}h{:02d}m'.format(m // 60, m % 60)
    return '{} dias'.format(m // 1440)


async def texto_estado():
    """Resumen corto (~80 caracteres) para dejar espacio al saldo."""
    ahora = time.time()
    partes = ['{} {}'.format('ENCENDIDA' if motor['encendida'] else 'APAGADA',
                             duracion(ahora - motor['desde']))]
    if relevador['pendiente']:
        partes.append('Bloqueo pendiente')
    elif relevador['bloqueado']:
        partes.append('BLOQUEADA')
    partes.append(texto_bateria(corto=True))
    if await modem.get_signal_quality(rsp=rsp) and rsp.signal_quality:
        rsrp = rsp.signal_quality.rsrp
        nivel = 'buena' if rsrp >= -95 else 'regular' if rsrp >= -110 else 'debil'
        partes.append('Senal {} {}dBm'.format(nivel, rsrp))
    if ultimo_fix['fix']:
        partes.append('Ubic hace {}'.format(duracion(ahora - ultimo_fix['t'])))
    else:
        partes.append('Sin ubic')
    partes.append('Activo {}'.format(duracion(ahora - inicio_t)))
    try:
        import esp32  # type: ignore
        partes.append('{}C'.format(int(esp32.mcu_temperature())))
    except Exception:
        pass
    return '. '.join(partes)


def resumir_saldo(texto):
    """Saca el monto ($) y la vigencia del mensaje de Telcel, si los encuentra."""
    t = ' '.join(texto.split())
    i = t.find('$')
    if i < 0:
        return t
    j = i + 1
    while j < len(t) and (t[j].isdigit() or t[j] in '.,'):
        j += 1
    monto = t[i:j].rstrip('.,')
    resumen = monto
    k = t.upper().find('VIG')
    if k >= 0:
        resto = t[k:]
        for n, c in enumerate(resto):     # primera fecha después de "vigencia"
            if c.isdigit():
                fecha = ''
                for c2 in resto[n:]:
                    if c2.isdigit() or c2 in '/-':
                        fecha += c2
                    else:
                        break
                if len(fecha) >= 5:
                    resumen += ' vence ' + fecha
                break
    return resumen


def mensaje_estado(estado):
    if saldo_texto:
        saldo = 'Saldo: ' + resumir_saldo(saldo_texto)
    else:
        saldo = 'Saldo: Telcel no respondio'
    texto = estado + '. ' + saldo
    return texto[:160]


async def hacer_ping():
    """Hace ping a PING_HOST y arma un SMS corto con el resultado."""
    log('PING a', PING_HOST, '...')
    lineas = await sms.ping(PING_HOST)
    for l in lineas:
        log('   ', l)
    ip, tiempos, perdidos = '', [], 0
    for l in lineas:
        if not l.startswith('+PING:'):
            continue
        partes = l[6:].replace('"', '').split(',')
        if len(partes) >= 3:
            ip = ip or partes[1].strip()
            try:
                ms = int(partes[2])
            except ValueError:
                ms = -1
            if ms >= 0:
                tiempos.append(ms)
            else:
                perdidos += 1
    total = len(tiempos) + perdidos
    if tiempos:
        texto = 'PING {} {}: {}/{} respuestas, ms: {} (prom {}). Hay internet.'.format(
            PING_HOST, ip, len(tiempos), total, ','.join(str(t) for t in tiempos),
            sum(tiempos) // len(tiempos))
    elif lineas:
        texto = 'PING {}: sin respuesta ({}). Sin internet.'.format(
            PING_HOST, lineas[-1] if 'ERROR' in lineas[-1] else '0/{}'.format(total))
    else:
        texto = 'PING {}: el modem no contesto. Sin internet.'.format(PING_HOST)
    return texto[:160]


def es_telcel(numero):
    return ''.join(c for c in numero if c.isdigit()) == NUMERO_SALDO or 'TELCEL' in numero.upper()


async def revisar_sms():
    global saldo_texto, saldo_llego_t
    sms.nuevo.clear()
    for indice, numero, texto in await sms.leer_todos():
        await sms.borrar(indice)
        log('SMS de', numero, ':', texto)

        if es_telcel(numero):
            if saldo_esperando:
                saldo_texto = (saldo_texto + ' ' + texto).strip()
                saldo_llego_t = time.time()
            continue

        if not autorizado(numero):
            continue
        comando = normalizar(texto)
        numero = numero_completo(numero)
        eco = comando_echo(texto)
        if eco is not None:
            pendientes.append([numero, eco])
            log('ECHO para', numero)
            continue
        if comando == 'PARA':
            parar_todo()
            pendientes.append([numero, 'Listo, cancele todo lo pendiente. Sigo atento a nuevos mensajes.'])
            log('PARA: se cancelo todo lo pendiente')
            continue
        if comando == 'UBICACION':
            if numero not in peticiones:
                peticiones.append(numero)
                log('Pidieron la ubicacion; se respondera a', numero)
        elif comando == 'AVISAME':
            if numero not in avisar_apagado:
                avisar_apagado.append(numero)
            if motor['encendida']:
                texto_r = 'Registrado, te avisare cuando la camioneta se apague.'
            else:
                texto_r = ('Registrado. La camioneta ya esta apagada; '
                           'te avisare la proxima vez que se apague.')
            pendientes.append([numero, texto_r])
            log('AVISAME registrado para', numero)
        elif comando == 'PING':
            if numero not in pings:
                pings.append(numero)
                log('Pidieron PING; se respondera a', numero)
        elif comando == 'ESTADO':
            if numero not in estados:
                estados.append(numero)
                log('Pidieron el estado; se respondera a', numero)
        elif comando == 'VERSION':
            if numero not in versiones:
                versiones.append(numero)
        elif comando in ('BATERIA', 'BAT'):
            if numero not in baterias:
                baterias.append(numero)
        elif comando in ('BLOQUEA', 'BLOQUEAR', 'BLOQUEO'):
            if not es_admin(numero):
                pendientes.append([numero, 'Solo un administrador puede bloquear la camioneta.'])
                log('BLOQUEA rechazado para', numero)
            else:
                pendientes.append([numero, pedir_bloqueo(numero)])
        elif comando in ('DESBLOQUEA', 'DESBLOQUEAR', 'DESBLOQUEO'):
            if not es_admin(numero):
                pendientes.append([numero, 'Solo un administrador puede desbloquear la camioneta.'])
                log('DESBLOQUEA rechazado para', numero)
            else:
                pendientes.append([numero, mover_relevador(False)])
        elif comando in ('AUTORIZA', 'AUTORIZAR', 'ALTA',
                         'QUITA', 'QUITAR', 'BAJA', 'AUTORIZADOS'):
            if not es_admin(numero):
                pendientes.append([numero, 'Solo un administrador puede cambiar los autorizados.'])
                log(comando, 'rechazado para', numero)
            elif comando == 'AUTORIZADOS':
                for t in textos_autorizados():
                    pendientes.append([numero, t])
            else:
                nuevo = leer_numero_sms(texto)
                if not nuevo:
                    pendientes.append([numero, 'Numero no valido. Ejemplo: {} 7771234567'.format(
                        'QUITA' if comando in ('QUITA', 'QUITAR', 'BAJA') else 'AUTORIZA')])
                elif comando in ('QUITA', 'QUITAR', 'BAJA'):
                    pendientes.append([numero, quitar_numero(nuevo)])
                    log('QUITA', nuevo, 'por', numero)
                else:
                    pendientes.append([numero, autorizar_numero(nuevo)])
                    log('AUTORIZA', nuevo, 'por', numero)
        elif comando in ('ACTUALIZA', 'ACTUALIZAR'):
            if not es_admin(numero):
                pendientes.append([numero, 'Solo un administrador puede actualizar el programa.'])
                log('ACTUALIZA rechazado para', numero)
            elif not GITHUB_REPO:
                pendientes.append([numero, 'Falta GITHUB_REPO en config.py; no puedo actualizar.'])
            elif numero not in actualizaciones:
                actualizaciones.append(numero)
                log('Pidieron ACTUALIZA; se respondera a', numero)


SMS_REINTENTOS_S = 60             # tiempo máximo reintentando un SMS antes de descartarlo
SMS_ESPACIO_S = 5                 # segundos entre intentos


async def enviar_pendientes():
    """Intenta cada SMS pendiente una vez; uno que falla no bloquea a los demás."""
    global saldo_desde
    for item in list(pendientes):
        if not conectado():
            return
        if item not in pendientes:          # lo borró PARA mientras tanto
            continue
        if len(item) >= 4 and time.time() - item[3] < SMS_ESPACIO_S:
            continue                      # todavía no toca reintentar este
        numero, texto = item[0], item[1]
        log('Enviando SMS a', numero, ':', texto)
        if await sms.enviar(numero, texto):
            log('SMS enviado a', numero)
            pendientes.remove(item)
            continue
        if len(item) < 4:
            item += [time.time(), 0]      # [numero, texto, primer fallo, último intento]
        item[3] = time.time()
        if time.time() - item[2] >= SMS_REINTENTOS_S:
            log('No se pudo enviar a', numero, 'en', SMS_REINTENTOS_S, 's; se descarta')
            pendientes.remove(item)
            if numero == NUMERO_SALDO:
                saldo_desde = 0           # responder ESTADO ya, sin saldo
        else:
            log('No se pudo enviar a', numero, '; reintento en', SMS_ESPACIO_S, 's')


def parar_todo():
    """Comando PARA: cancela todo lo pendiente."""
    global trabajando, boton_presionado
    for lista in (peticiones, estados, pings, versiones, actualizaciones,
                  saldo_esperando, avisar_apagado, pendientes, baterias):
        lista.clear()
    boton_presionado = False
    if relevador['pendiente'] and not relevador['bloqueado']:
        relevador['pendiente'] = False      # cancela el bloqueo que esperaba
        relevador['avisar'] = ''
        _guardar_relevador()
    camioneta_encendida.clear()
    camioneta_apagada.clear()
    trabajando = False


async def principal():
    global sms, trabajando, saldo_desde, saldo_texto, saldo_llego_t, ota_confirmado
    global boton_presionado, bateria_baja_avisada
    restaurar_relevador()
    asyncio.create_task(controlar_leds())
    asyncio.create_task(vigilar_boton())
    log('1/5 Iniciando el módem...')
    try:
        # Si el módem no contesta en 60 s, se reinicia Walter y se reintenta.
        await asyncio.wait_for(modem.begin(uart_debug=VER_COMANDOS_MODEM), 60)
    except asyncio.TimeoutError:
        log('El módem no respondió al iniciar; reiniciando Walter en 5 s...')
        await asyncio.sleep(5)
        machine.reset()
    if not await modem.check_comm():
        raise RuntimeError('El módem no responde')
    log('2/5 Revisando la SIM...')
    await modem.get_sim_state(rsp=rsp)
    log('    Estado SIM:', rsp.sim_state, '(0 = lista)')
    await modem.pdp_context_create(apn=CELL_APN, rsp=rsp)
    log('3/5 Configurando GPS y SMS...')
    await modem.gnss_config()
    sms = SMS(modem)
    await sms.configurar()
    log('4/5 Buscando red (puede tardar hasta 2 min)...')
    await conectar()
    log('5/5 Listo (v{}). Esperando encendido o SMS "UBICACION" / "ESTADO" / "PING"'.format(
        ota.version_actual()))

    asyncio.create_task(vigilar_ignicion())

    ultima_revision = 0
    while True:
        if camioneta_encendida.is_set():
            camioneta_encendida.clear()
            trabajando = True              # LED encendido mientras busca y avisa
            fix = await ubicacion_precisa()
            pendientes.append([numero_completo(NUMERO_AVISO), texto_ubicacion('Camioneta encendida', fix)])

        if camioneta_apagada.is_set():
            camioneta_apagada.clear()
            if avisar_apagado:
                trabajando = True
                fix = await ubicacion_precisa()
                hora = hora_local(apagado_t)
                titulo = 'La camioneta fue apagada' + (' a las ' + hora if hora else '')
                if fix:
                    texto = '{} en: https://maps.google.com/?q={:.6f},{:.6f} (precision aprox. {} m)'.format(
                        titulo, fix.latitude, fix.longitude, int(fix.estimated_confidence))
                else:
                    texto = titulo + '. No se pudo obtener la ubicacion GPS.'
                while avisar_apagado:
                    pendientes.append([avisar_apagado.pop(0), texto[:160]])

        if boton_presionado:
            trabajando = True
            fix = await ubicacion_precisa()
            boton_presionado = False
            pendientes.append([numero_completo(NUMERO_AVISO),
                               texto_ubicacion('Presionaron el boton de la camioneta', fix)])

        if baterias:
            texto = texto_bateria()
            while baterias:
                pendientes.append([baterias.pop(0), texto])

        if BATERIA_BAJA_V and BATERIA_DIVISOR:
            v = leer_bateria()
            if v is not None and v < BATERIA_BAJA_V and not bateria_baja_avisada:
                bateria_baja_avisada = True
                pendientes.append([numero_completo(NUMERO_AVISO),
                                   'Bateria baja: {:.1f} V (aviso debajo de {} V).'.format(v, BATERIA_BAJA_V)])
            elif v is not None and v > BATERIA_BAJA_V + 0.3:
                bateria_baja_avisada = False

        if peticiones:
            fix = await ubicacion_precisa()    # una lectura sirve para todos
            while peticiones:
                pendientes.append([peticiones.pop(0), texto_ubicacion('Ubicacion', fix)])

        if estados:
            # Pedir el saldo una sola vez y esperar la respuesta de Telcel.
            if not saldo_esperando:
                pendientes.append([NUMERO_SALDO, 'SALDO'])
                saldo_desde, saldo_texto, saldo_llego_t = time.time(), '', 0
                log('Consultando saldo con Telcel (espera hasta', SALDO_ESPERA_S // 60, 'min)...')
            while estados:
                n = estados.pop(0)
                if n not in saldo_esperando:
                    saldo_esperando.append(n)

        # Responder ESTADO cuando llegó el saldo (se dan 20 s por si llega en
        # varias partes) o cuando se acabó la espera.
        if saldo_esperando and conectado() and (
                (saldo_texto and time.time() - saldo_llego_t >= 20) or
                time.time() - saldo_desde > SALDO_ESPERA_S):
            texto = mensaje_estado(await texto_estado())
            log('Estado:', texto)
            while saldo_esperando:
                pendientes.append([saldo_esperando.pop(0), texto])

        if await conectar(timeout=60):
            if not ota_confirmado:
                # Ya arrancó y tiene red: si venimos de una actualización,
                # se confirma (main.py ya no regresará a la versión anterior).
                ota_confirmado = True
                aviso = ota.confirmar()
                if aviso:
                    pendientes.append([numero_completo(aviso[0]), aviso[1]])
            if sms.nuevo.is_set() or time.time() - ultima_revision >= 15:
                await revisar_sms()
                ultima_revision = time.time()
            if versiones:
                trabajando = True
                texto = await actualizador.revisar()
                while versiones:
                    pendientes.append([versiones.pop(0), texto])
            if actualizaciones:
                trabajando = True
                numero = actualizaciones[0]
                reiniciar, texto = await actualizador.actualizar(numero)
                for n in actualizaciones:
                    pendientes.append([n, texto])
                actualizaciones.clear()
                if reiniciar:
                    await enviar_pendientes()     # avisar antes de reiniciar
                    log('Reiniciando para usar la version nueva...')
                    await asyncio.sleep(3)
                    machine.reset()
            if pings:
                trabajando = True
                texto = await hacer_ping()
                log('Resultado:', texto)
                while pings:
                    pendientes.append([pings.pop(0), texto])
            await enviar_pendientes()

        trabajando = False
        await asyncio.sleep(1)


async def main():
    try:
        await principal()
    except Exception as e:
        sys.print_exception(e)
        log('Error: reinicio en 30 s (Ctrl+C para parar)')
        await asyncio.sleep(30)
        machine.reset()


asyncio.run(main())
