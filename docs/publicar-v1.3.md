# Publicar la v1.3 (LED azul con PWM) y actualizar Walter por SMS

Qué cambia en la v1.3: el LED azul (IO4) queda **fijo con señal** y
**parpadea (medio segundo) sin señal**, con brillo al **50 %** por PWM.
El brillo se cambia con `LED_AZUL_BRILLO` (0 a 100) en el `config.py` de
Walter; si no lo pones, usa 50. Como `config.py` no se cambia por SMS, para
cambiar el brillo hay que subirlo por cable.

Pasos en PowerShell (igual que la v1.2, siempre en `main`):

```powershell
cd C:\Users\jhino\Documents\gps_walter
git status                                  # no debe aparecer firmware/config.py
python herramientas/publicar.py --revisar   # debe decir OK ... (v1.3)
git add -A
git commit -m "Version 1.3: LED azul con PWM"
git tag v1.3
git push origin main v1.3
```

Luego:

1. Espera unos **10 minutos** (GitHub guarda copias viejas de
   `version.json` unos minutos después de cada push).
2. Manda `VERSION`. Debe decir **"Tengo la v1.2. En GitHub (main) esta la v1.3."**
   Si todavía dice v1.2 en GitHub, espera un poco más.
3. Manda `ACTUALIZA` desde un número de `ADMINISTRADORES`.
4. Recibirás "Descargue la v1.3…" y luego "Listo: actualizado de la v1.2 a la v1.3."
5. Revisa el LED azul: fijo y más tenue cuando hay señal.

Si algo falla, usa la tabla de [publicar-v1.2.md](publicar-v1.2.md#si-algo-falla)
cambiando 1.2 por 1.3.
