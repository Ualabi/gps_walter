# =====================================================================
#  Actualización del programa por SMS ("ACTUALIZA").
#
#  1. Lee firmware/version.json de GitHub (rama GITHUB_RAMA de config.py,
#     normalmente "main"). Ahí está la versión y la huella SHA-256 de cada archivo.
#  2. Si la versión es distinta a la instalada, baja cada archivo (en
#     pedazos) a /nuevo y revisa su tamaño y su huella.
#  3. Si todo llegó bien: copia los archivos actuales a /respaldo, marca
#     la actualización como "probando", pone los nuevos y pide reiniciar.
#  4. main.py (el arrancador) regresa a /respaldo si la versión nueva no
#     logra arrancar 3 veces. programa.py llama a confirmar() cuando ya se
#     conectó a la red, y avisa por SMS el resultado.
#
#  Nunca se tocan config.py (tus datos) ni main.py (el arrancador).
# =====================================================================

import asyncio
import binascii
import hashlib
import json
import os
import time

from walter_modem.coreEnums import WalterModemState
from walter_modem.coreStructs import WalterModemRsp
from walter_modem.mixins.http import WalterModemHttpQueryCmd
from walter_modem.mixins.tls_certs import WalterModemTlsValidation, WalterModemTlsVersion

RAIZ = ''                    # carpeta raíz de Walter ('' = /); se cambia solo en pruebas
SERVIDOR = 'raw.githubusercontent.com'
PERFIL_HTTP = 1
PERFIL_TLS = 1
NUEVO = '/nuevo'
RESPALDO = '/respaldo'
ESTADO = '/ota_estado.json'
VERSION = '/version.json'
PROTEGIDOS = ('config.py', 'main.py', 'boot.py')   # nunca se reemplazan por SMS
ESPERA_RESPUESTA_S = 60                             # por cada pedazo


def log(*a):
    print('[ota]', *a)


def version_actual():
    try:
        with open(VERSION) as f:
            return json.load(f).get('version', '?')
    except Exception:
        return '?'


def _existe(ruta):
    try:
        os.stat(ruta)
        return True
    except OSError:
        return False


def _borrar_carpeta(ruta):
    if not _existe(ruta):
        return
    for nombre in os.listdir(ruta):
        os.remove(ruta + '/' + nombre)
    os.rmdir(ruta)


def _copiar(origen, destino):
    with open(origen, 'rb') as a, open(destino, 'wb') as b:
        while True:
            datos = a.read(1024)
            if not datos:
                break
            b.write(datos)


def _espacio_libre():
    try:
        s = os.statvfs('/')
        return s[0] * s[3]
    except Exception:
        return None


def _leer_estado():
    try:
        with open(ESTADO) as f:
            return json.load(f)
    except Exception:
        return None


def confirmar():
    """Llamar cuando el programa ya arrancó bien y tiene red.

    Devuelve (numero, texto) para avisar por SMS, o None si no había nada.
    """
    e = _leer_estado()
    if not e:
        return None
    numero = e.get('numero')
    if e.get('estado') == 'probando':
        texto = 'Listo: actualizado de la v{} a la v{}.'.format(e.get('de'), e.get('a'))
    elif e.get('estado') == 'revertido':
        texto = ('La v{} no arranco bien; regrese sola a la v{}. '
                 'Revisa el codigo antes de intentar otra vez.').format(e.get('a'), e.get('de'))
    else:
        texto = 'La v{} fallo y no pude regresar a la v{}. Revisa Walter por USB.'.format(
            e.get('a'), e.get('de'))
    try:
        os.remove(ESTADO)
    except OSError:
        pass
    log(texto)
    return (numero, texto) if numero else None


class Actualizador:
    def __init__(self, modem, repo, rama='main', bloque=1024):
        self.modem = modem
        self.repo = repo.strip('/')      # 'usuario/gps-familia'
        self.rama = rama
        self.bloque = bloque             # bytes por pedazo (Range)
        self._listo = False

    async def _preparar(self):
        if self._listo:
            return True
        rsp = WalterModemRsp()
        # TLS 1.2 sin validar el certificado: la huella SHA-256 de cada
        # archivo protege contra archivos dañados o incompletos.
        ok = await self.modem.tls_config_profile(
            profile_id=PERFIL_TLS,
            tls_version=WalterModemTlsVersion.TLS_VERSION_12,
            tls_validation=WalterModemTlsValidation.NONE,
            rsp=rsp)
        if ok:
            ok = await self.modem.http_config_profile(
                profile_id=PERFIL_HTTP, server_address=SERVIDOR, port=443,
                tls_profile_id=PERFIL_TLS, rsp=rsp)
        if not ok:
            log('no se pudo configurar HTTPS, resultado', rsp.result)
        self._listo = ok
        return ok

    async def _get(self, ruta, desde=None, hasta=None):
        """GET a raw.githubusercontent.com. Devuelve (status, bytes)."""
        rsp = WalterModemRsp()
        extra = 'Range: bytes={}-{}'.format(desde, hasta) if desde is not None else None
        if not await self.modem.http_query(
                profile_id=PERFIL_HTTP, uri=ruta, query_cmd=WalterModemHttpQueryCmd.GET,
                extra_header_line=extra, rsp=rsp):
            log('GET no aceptado por el modem', rsp.result)
            self.modem._http_mirror_state_reset()
            return 0, None
        for _ in range(ESPERA_RESPUESTA_S):
            await asyncio.sleep(1)
            r = WalterModemRsp()
            if await self.modem.http_did_ring(profile_id=PERFIL_HTTP, rsp=r):
                h = r.http_response
                return h.http_status, bytes(h.data or b'')
            if r.result != WalterModemState.AWAITING_RING:
                log('GET fallo', ruta, r.result)
                return 0, None
        log('GET sin respuesta', ruta)
        self.modem._http_mirror_state_reset()   # liberar el perfil para el siguiente
        return 0, None

    def _ruta(self, ref, nombre):
        return '/{}/{}/firmware/{}'.format(self.repo, ref, nombre)

    async def _manifiesto(self):
        # "?t=" evita que nos den una copia vieja guardada en caché.
        ruta = self._ruta(self.rama, 'version.json') + '?t={}'.format(time.time())
        for _ in range(3):
            st, datos = await self._get(ruta)
            if st == 200 and datos:
                try:
                    return json.loads(datos.decode())
                except ValueError:
                    log('version.json no es JSON valido')
                    return None
            if st == 404:
                log('version.json no existe; revisa GITHUB_REPO y GITHUB_RAMA')
                return None
            await asyncio.sleep(3)
        return None

    async def _bajar(self, ruta, destino, tam, sha):
        h = hashlib.sha256()
        hecho = 0
        with open(destino, 'wb') as f:
            while hecho < tam:
                fin = min(hecho + self.bloque, tam) - 1
                for intento in range(4):
                    st, datos = await self._get(ruta, hecho, fin)
                    if st == 200 and datos:          # el servidor ignoró Range
                        datos = datos[hecho:fin + 1]
                    if st in (200, 206) and datos:
                        break
                    log('pedazo', hecho, 'fallo (status', st, '); reintento')
                    await asyncio.sleep(3)
                else:
                    return False
                f.write(datos)
                h.update(datos)
                hecho += len(datos)
                log('  {} {}/{} bytes'.format(destino, hecho, tam))
        if hecho != tam:
            log('tamaño incorrecto', hecho, 'de', tam)
            return False
        huella = binascii.hexlify(h.digest()).decode()
        if huella != sha:
            log('huella incorrecta en', destino)
            return False
        return True

    async def revisar(self):
        """Solo pregunta qué versión hay en GitHub. Devuelve texto para SMS."""
        if not await self._preparar():
            return 'No pude configurar HTTPS en el modem.'
        man = await self._manifiesto()
        if not man:
            return 'No pude leer version.json de GitHub. Tengo la v{}.'.format(version_actual())
        return 'Tengo la v{}. En GitHub ({}) esta la v{}.'.format(
            version_actual(), self.rama, man.get('version', '?'))

    async def actualizar(self, numero):
        """Devuelve (reiniciar, texto_para_sms)."""
        actual = version_actual()
        if not await self._preparar():
            return False, 'No pude configurar HTTPS en el modem. Sigo con la v{}.'.format(actual)
        log('leyendo version.json de', self.repo, self.rama)
        man = await self._manifiesto()
        if not man or 'version' not in man or 'archivos' not in man:
            return False, 'No pude leer version.json de GitHub. Sigo con la v{}.'.format(actual)
        nueva = man['version']
        if nueva == actual:
            return False, 'Ya tengo la v{}, la misma que en GitHub.'.format(actual)
        ref = man.get('ref') or self.rama
        archivos = {}
        for nombre, info in man['archivos'].items():
            if nombre in PROTEGIDOS or '/' in nombre:
                log('se ignora', nombre)
                continue
            archivos[nombre] = info

        total = sum(i['tam'] for i in archivos.values())
        libre = _espacio_libre()
        if libre is not None and libre < 2 * total + 8192:
            return False, 'No hay espacio para la v{} ({} KB libres). Sigo con la v{}.'.format(
                nueva, libre // 1024, actual)

        log('bajando la v{} ({} archivos, {} bytes) desde {}'.format(nueva, len(archivos), total, ref))
        _borrar_carpeta(NUEVO)
        os.mkdir(NUEVO)
        for nombre, info in archivos.items():
            if not await self._bajar(self._ruta(ref, nombre), NUEVO + '/' + nombre,
                                     info['tam'], info['sha256']):
                _borrar_carpeta(NUEVO)
                return False, 'Fallo la descarga de {} (v{}). Sigo con la v{}.'.format(
                    nombre, nueva, actual)
        with open(NUEVO + '/version.json', 'w') as f:
            json.dump(man, f)

        # Respaldo de lo que hay ahora (para regresar si la nueva falla).
        cambiar = list(archivos) + ['version.json']
        _borrar_carpeta(RESPALDO)
        os.mkdir(RESPALDO)
        for nombre in cambiar:
            if _existe(RAIZ + '/' + nombre):
                _copiar(RAIZ + '/' + nombre, RESPALDO + '/' + nombre)

        with open(ESTADO, 'w') as f:
            json.dump({'estado': 'probando', 'intentos': 0, 'de': actual,
                       'a': nueva, 'numero': numero}, f)

        for nombre in cambiar:
            if _existe(RAIZ + '/' + nombre):
                os.remove(RAIZ + '/' + nombre)
            os.rename(NUEVO + '/' + nombre, RAIZ + '/' + nombre)
        _borrar_carpeta(NUEVO)
        log('v{} instalada; hay que reiniciar'.format(nueva))
        return True, 'Descargue la v{}. Reinicio para instalarla; te aviso cuando arranque.'.format(nueva)
