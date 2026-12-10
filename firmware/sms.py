# SMS para Walter.
# La librería oficial walter_modem (v1.3) no trae funciones de SMS, así que
# aquí se mandan los comandos AT estándar (3GPP 27.005) al módem Sequans
# usando el mismo mecanismo interno que usa la librería.

import asyncio

from walter_modem.coreEnums import WalterModemCmdType, WalterModemCmdState


def _ucs2_a_texto(s):
    """Si el SMS llegó codificado en UCS2 (hex), lo convierte a texto."""
    if len(s) >= 4 and len(s) % 4 == 0:
        try:
            datos = bytes(int(s[i:i + 2], 16) for i in range(0, len(s), 2))
            return ''.join(
                chr((datos[i] << 8) | datos[i + 1]) for i in range(0, len(datos), 2)
            )
        except ValueError:
            pass
    return s


class SMS:
    def __init__(self, modem):
        self.modem = modem
        self.nuevo = asyncio.Event()      # se activa cuando llega un SMS
        self._enviado = asyncio.Event()   # se activa con la confirmación +CMGS
        self._lineas = None
        self.ultimo_error = None          # último +CMS ERROR recibido
        self._ping = None                 # respuestas +PING mientras se hace un ping
        # El patrón b'' recibe todas las líneas que manda el módem.
        modem.register_application_queue_rsp_handler(b'', self._linea)

    def _linea(self, cmd, linea):
        if linea.startswith(b'+CMTI:'):
            self.nuevo.set()
            return
        if linea.startswith(b'+CMGS:'):
            self._enviado.set()
            return
        if self._ping is not None and (linea.startswith(b'+PING:') or
                                       (linea.startswith(b'+CME ERROR') and cmd is not None
                                        and 'PING' in str(cmd.at_cmd))):
            self._ping.append(bytes(linea).decode())
            return
        if linea.startswith(b'+CMS ERROR'):
            # La librería no conoce este error; marcamos el comando como fallido.
            self.ultimo_error = bytes(linea).decode()
            print('[sms] Error del módem:', self.ultimo_error)
            if cmd is not None:
                cmd.state = WalterModemCmdState.RETRY_AFTER_ERROR
            return
        if self._lineas is not None and cmd is not None and 'CMGL' in str(cmd.at_cmd):
            if linea != b'OK':
                self._lineas.append(bytes(linea))

    async def configurar(self):
        m = self.modem
        ok = await m._run_cmd(at_cmd='AT+CMGF=1', at_rsp=b'OK')          # modo texto
        await m._run_cmd(at_cmd='AT+CSCS="GSM"', at_rsp=b'OK')            # alfabeto
        await m._run_cmd(at_cmd='AT+CSDH=0', at_rsp=b'OK')                # cabeceras cortas
        await m._run_cmd(at_cmd='AT+CNMI=2,1,0,0,0', at_rsp=b'OK')        # avisar +CMTI
        return ok

    async def leer_todos(self):
        """Devuelve una lista de (indice, numero, texto) de los SMS guardados."""
        self._lineas = []
        ok = await self.modem._run_cmd(at_cmd='AT+CMGL="ALL"', at_rsp=b'OK')
        lineas, self._lineas = self._lineas, None
        if not ok:
            return []

        mensajes = []
        actual = None
        for linea in lineas:
            try:
                texto = linea.decode()
            except UnicodeError:
                texto = ''.join(chr(b) if b < 128 else '?' for b in linea)
            if texto.startswith('+CMGL:'):
                if actual:
                    mensajes.append(actual)
                # +CMGL: 1,"REC UNREAD","+34600111222",,"25/10/05,06:00:00+08"
                partes = texto.split('"')
                try:
                    indice = int(partes[0][6:].strip(' ,'))
                    numero = partes[3] if len(partes) > 3 else ''
                except (ValueError, IndexError):
                    actual = None
                    continue
                actual = [indice, numero, '']
            elif actual is not None:
                actual[2] = (actual[2] + '\n' + texto) if actual[2] else texto
        if actual:
            mensajes.append(actual)

        return [(i, n, _ucs2_a_texto(t.strip())) for i, n, t in mensajes]

    async def borrar(self, indice):
        return await self.modem._run_cmd(at_cmd=f'AT+CMGD={indice}', at_rsp=b'OK')

    async def enviar(self, numero, texto):
        """Envía un SMS (máx. 160 caracteres, sin acentos). True si salió."""
        texto = texto[:160]
        self._enviado.clear()
        self.ultimo_error = None
        ok = await self.modem._run_cmd(
            at_cmd=f'AT+CMGS="{numero}"',
            at_rsp=b'+CMGS:',
            data=texto.encode() + b'\x1a',   # Ctrl+Z termina el mensaje
            cmd_type=WalterModemCmdType.DATA_TX_WAIT,
            max_attempts=1,                   # nunca reintentar: evitaría duplicados
        )
        if ok:
            return True
        if self.ultimo_error:             # el operador lo rechazó: no esperar
            return False
        # El módem a veces tarda más que el límite de la librería en confirmar.
        try:
            await asyncio.wait_for(self._enviado.wait(), 15)
            return True
        except asyncio.TimeoutError:
            return False

    async def ping(self, host, veces=4, espera_s=30):
        """Ping desde el módem (AT+PING de Sequans). Devuelve las líneas
        '+PING: id,"ip",ms,ttl' (ms = -1 si no hubo respuesta) o un error."""
        self._ping = []
        await self.modem._run_cmd(at_cmd=f'AT+PING="{host}",{veces}',
                                  at_rsp=b'OK', max_attempts=1)
        # Las respuestas llegan una por segundo; se esperan todas o hasta espera_s.
        for _ in range(espera_s * 2):
            if len(self._ping) >= veces or any('ERROR' in l for l in self._ping):
                break
            await asyncio.sleep(0.5)
        lineas, self._ping = self._ping, None
        return lineas
