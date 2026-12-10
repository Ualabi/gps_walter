# Cómo funciona

## Las piezas

```
 Coche (arnés del estéreo)          Walter 1.6                       Tú
 ─────────────────────────          ──────────                       ──
 rojo (ignición) ──► PC817 ──► IO10   ESP32-S3 corre MicroPython     SMS ⇄ celular
 negro (tierra)  ──►              │   módem Sequans: LTE + GPS + SMS
                                  │                                  HTTPS ──► GitHub
 Powerbank USB-C ────────────────►┘   (alimentación)                          (actualizaciones)
```

- **Ignición:** el cable rojo del estéreo tiene 12 V solo cuando la llave
  está en ACC/ON. Un optoacoplador PC817 lo convierte en una señal segura
  para Walter: **IO10 = 0 V → coche encendido**. Ver [hardware](../hardware/README.md).
- **Alimentación:** Walter se alimenta de un powerbank USB-C, no de la
  batería del coche.
- **GPS y LTE no funcionan a la vez** en este módem. Para cada ubicación,
  Walter apaga la red, toma varias lecturas GPS, se queda con la más
  precisa y vuelve a conectarse para mandar el SMS.

## Los archivos dentro de Walter

| Archivo | Qué hace | ¿Se actualiza por SMS? |
|---|---|---|
| `main.py` | Arrancador: protege contra versiones que fallan y arranca el programa. | No (solo por cable) |
| `programa.py` | El programa: ignición, GPS, comandos SMS, LEDs, botón, batería y relevador. | Sí |
| `sms.py` | Mandar y leer SMS con comandos AT (la librería oficial no trae SMS). | Sí |
| `ota.py` | Descarga e instala versiones nuevas desde GitHub. | Sí |
| `version.json` | Qué versión está instalada. | Sí |
| `config.py` | **Tus datos:** números, APN, repositorio. | **Nunca** |
| `lib/walter_modem/` | Librería oficial de QuickSpot (+ el parche de `core.py`). | No |

## Qué hace el programa

1. Al arrancar: inicia el módem, revisa la SIM, configura GPS y SMS y
   busca red. El LED azul (IO4) parpadea mientras no hay red y queda fijo cuando la encuentra.
2. **Coche encendido** → manda por SMS la ubicación a `NUMERO_AVISO`.
3. **Coche apagado** → si alguien mandó `AVISAME`, le manda la hora y el lugar.
4. Revisa los SMS cada 15 s (o en cuanto llega uno) y responde los
   [comandos](comandos-sms.md).
5. Si un SMS no se puede enviar por falta de señal, lo reintenta.

## Cómo se protege una actualización

Ver [Actualizar por SMS](actualizar-por-sms.md). En resumen: Walter solo
instala archivos que llegaron completos y con la huella correcta, guarda
la versión anterior, y si la nueva no logra arrancar y conectarse a la red
en 3 intentos, regresa sola a la anterior.
