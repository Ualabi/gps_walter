# Hardware

![Diagrama de conexión](diagrama-conexion.svg)

## Cables del arnés del estéreo

| Cable | Qué es | Uso |
|---|---|---|
| Rojo | 12 V solo con la llave en ACC/ON | Detectar encendido/apagado (a través del PC817) |
| Negro | Tierra del coche | Regreso del LED del PC817 |
| Amarillo | 12 V siempre (batería) | No se usa |

## Lista de materiales

| Pieza | Para qué |
|---|---|
| Walter 1.6 + SIM con datos y SMS | El rastreador |
| Antena LTE (p. ej. Taoglas FXUB63.07.0150C) y antena GPS pasiva (p. ej. Taoglas FXP611.07.0092C), u.FL | Señal celular y GPS |
| Optoacoplador PC817 | Aísla los 12 V del coche de Walter |
| Resistencia 3,3 kΩ ½ W (R1) | Limita la corriente del LED del PC817 (~4 mA a 14,4 V) |
| Diodo 1N4148 | Protege el LED del PC817 de voltaje al revés |
| Portafusible + fusible 0,5 A | Protege el cable rojo del coche |
| Resistencia pull-up (R2) | Mantiene IO10 en 3,3 V cuando el coche está apagado (además del pull-up interno) |
| LEDs + resistencias ~330 Ω | 6 LEDs de estado (ver tabla de pines) |
| Relevador Omron G5RL-K1A-E (doble bobina, biestable) | Bloqueo de arranque |
| 2 × 2N2222 + 470 Ω a la base + 10 kΩ base-GND + 1N4148 en cada bobina | Pulsos a las bobinas SET y RESET |
| Divisor de voltaje | Medir la batería en IO9 (máx. ~3 V en el pin) |
| Push button | Botón en IO8 |
| Powerbank USB-C | Alimenta a Walter. Debe no apagarse sola con poco consumo y, si se carga en el coche, permitir carga y uso al mismo tiempo. |

Revisa los valores de R2 y de las resistencias de los LEDs contra tu PCB; si son distintos, corrige el
diagrama y esta tabla.

## Pines de Walter que usa el programa

| Lado | Pin | Uso |
|---|---|---|
| Izq. | IO0 | Se pone en 0 para encender la salida **3V3 OUT** (alimenta el pull-up de IO10). |
| Der. | IO10 | Entrada de ignición (PC817): **0 V = camioneta encendida**. |
| Der. | IO9 | Batería por divisor de voltaje (ADC). Ajusta `BATERIA_DIVISOR` en `config.py`. |
| Der. | IO8 | Botón (0 V = presionado). |
| Der. | IO17 | LED rojo: trabajando. |
| Der. | IO7 | LED verde: Walter encendido. |
| Der. | IO4 | LED azul (PWM, `LED_AZUL_BRILLO`): fijo con señal, parpadeo sin señal. |
| Izq. | IO12 | LED rojo del tablero: camioneta bloqueada. |
| Izq. | IO13 | Transistor 1 → bobina **RESET** (pin 1 del relevador): **abre** el contacto = bloquea. |
| Izq. | IO38 | LED amarillo: actividad del relevador. |
| Izq. | IO41 | LED verde: relevador cerrado, puede arrancar. |
| Izq. | IO11 | Transistor 2 → bobina **SET** (pin 8 del relevador): **cierra** el contacto = permite arrancar. |

Relevador G5RL-K1A-E (vista de abajo): pin 9 = **+** común de las dos bobinas,
pin 1 = **−** de RESET, pin 8 = **−** de SET, contacto entre 3/6 y 4/5.
Los transistores van del lado de tierra (colector al − de cada bobina).

## PCB

Los archivos del diseño van en [`pcb/`](pcb/).
