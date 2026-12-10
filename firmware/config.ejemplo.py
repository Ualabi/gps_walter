# =====================================================================
#  Tus datos personales. Copia este archivo como config.py, llénalo y
#  súbelo a Walter:   mpremote connect PUERTO cp firmware/config.py :
#
#  config.py NO se sube a GitHub (está en .gitignore) y la actualización
#  por SMS nunca lo toca. Así el repositorio puede ser público.
# =====================================================================

NUMERO_AVISO = '+52XXXXXXXXXX'   # a quién avisar al encender (siempre con +52)

AUTORIZADOS = [                  # quién puede mandar comandos; vacío = cualquiera
    # '+52XXXXXXXXXX',           # se comparan los últimos 10 dígitos
]                                # los administradores pueden cambiarla por SMS
                                 # (AUTORIZA / QUITA); eso se guarda en Walter

ADMINISTRADORES = [              # quién puede mandar ACTUALIZA
    # '+52XXXXXXXXXX',           # vacío = solo NUMERO_AVISO
]

CELL_APN = ''                    # APN de tu SIM, si hace falta

# --- Actualización por SMS ---
GITHUB_REPO = 'TU_USUARIO/gps-familia'   # usuario/repositorio en GitHub
GITHUB_RAMA = 'main'                     # rama de donde se actualiza
OTA_BLOQUE = 1024                        # bytes por pedazo al descargar

# --- PCB (v1.1) ---
# Divisor de la batería en IO9: (R_arriba + R_abajo) / R_abajo.
# Ej.: 100k arriba y 27k abajo -> (100 + 27) / 27 = 4.70
# Ojo: en IO9 nunca deben llegar más de ~3,0 V.
BATERIA_DIVISOR = None           # None = solo reporta el voltaje en el pin
BATERIA_BAJA_V = None            # ej. 11.8 -> avisa por SMS si baja de eso

RELEVADOR_PULSO_MS = 50          # pulso a la bobina SET/RESET
BLOQUEO_SOLO_APAGADA = True      # True = nunca bloquea con el motor andando
BOTON_DESBLOQUEA = True          # mantener el botón 13 s desbloquea
LED_AZUL_BRILLO = 50             # brillo del LED azul (IO4), de 0 a 100 %
