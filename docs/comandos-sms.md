# Comandos por SMS

Manda el comando al número de la SIM de Walter. No importan mayúsculas ni
acentos (`ubicación` = `UBICACION`). Solo responden los números de
`AUTORIZADOS` en `config.py` (si la lista está vacía, responde a cualquiera).

| SMS | Respuesta |
|---|---|
| `UBICACION` | Enlace de Google Maps con la ubicación más precisa. |
| `AVISAME` | Responde "Registrado…" y, cuando el coche se apague, manda la hora y la ubicación. Un aviso por registro. |
| `PARA` | Cancela todo lo pendiente (ubicaciones, ESTADO, AVISAME y SMS por enviar). |
| `ESTADO` | Pide el saldo a Telcel (333) y manda un SMS: encendido/apagado y desde cuándo, bloqueo, batería, señal, última ubicación, tiempo activo, temperatura y saldo. |
| `PING` | Hace ping a www.google.com: sirve para saber si la SIM tiene internet. |
| `VERSION` | Qué versión tiene Walter y cuál hay en GitHub (rama `GITHUB_RAMA`, normalmente `main`). |
| `BATERIA` | Voltaje de la batería (divisor en IO9). |
| `BLOQUEA` | **Solo `ADMINISTRADORES`.** Abre el relevador para que la camioneta no pueda arrancar. Si está encendida, espera a que se apague y entonces bloquea y avisa. |
| `DESBLOQUEA` | **Solo `ADMINISTRADORES`.** Cierra el relevador: la camioneta puede arrancar. También cancela un bloqueo que estaba esperando. |
| `ACTUALIZA` | **Solo `ADMINISTRADORES`.** Baja la versión nueva de GitHub, la instala, se reinicia y avisa el resultado. Ver [Actualizar por SMS](actualizar-por-sms.md). |

## LEDs de la PCB

| LED | Pin | Significado |
|---|---|---|
| Verde (derecho) | IO7 | Walter encendido y el programa corriendo. |
| Rojo | IO17 | Trabajando (GPS, SMS, actualización). |
| Azul | IO4 | Fijo: sin señal. Parpadeo rápido: con señal. |
| Amarillo | IO38 | 1 s cada vez que se mueve el relevador. Parpadeo lento: bloqueo esperando a que se apague. |
| Verde (izquierdo) | IO41 | Relevador cerrado: la camioneta puede arrancar. |
| Rojo del tablero | IO12 | Camioneta bloqueada. |

## Botón (IO8)

- Toque corto (menos de 2 s): manda la ubicación al `NUMERO_AVISO`.
- Mantener 13 s: en los últimos 3 s parpadea el LED rojo del tablero (IO12); al llegar a 13 s desbloquea y manda SMS al `NUMERO_AVISO` diciendo que la camioneta fue desbloqueada. Si lo sueltas antes, no pasa nada. Se puede apagar con `BOTON_DESBLOQUEA = False`.
