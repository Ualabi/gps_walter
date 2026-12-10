# Publicar la v1.4 (alta y baja de autorizados por SMS)

Qué trae la v1.4 (solo para números de `ADMINISTRADORES`):

| SMS | Qué hace |
|---|---|
| `AUTORIZA 7771234567` (o `ALTA …`) | Da de alta ese número. |
| `QUITA 7771234567` (o `BAJA …`) | Lo quita, aunque esté en `config.py`. |
| `AUTORIZADOS` | Responde la lista. |

- Los cambios se guardan en Walter (`/autorizados.json`) y sobreviven a
  reinicios y actualizaciones. `config.py` no se toca.
- Los **administradores siempre pueden** mandar comandos, estén o no en la lista.
- Si quitas a todos, la lista queda vacía y **cualquier número** puede mandar
  comandos (como antes). Walter te lo avisa en la respuesta.
- El número solo puede llevar dígitos, `+` al inicio, espacios, guiones,
  puntos o paréntesis; cualquier otra cosa se rechaza con "Numero no valido".

## Pasos en PowerShell (siempre en `main`)

```powershell
cd C:\Users\jhino\Documents\gps_walter
git status                                  # no debe aparecer firmware/config.py
python herramientas/publicar.py --revisar   # debe decir OK ... (v1.4)
git add -A
git commit -m "Version 1.4: alta y baja de autorizados por SMS"
git tag v1.4
git push origin main v1.4
```

Luego:

1. Espera unos **10 minutos** (GitHub guarda copias viejas de
   `version.json` unos minutos después de cada push).
2. Manda `VERSION`. Debe decir que en GitHub (main) está la **v1.4**.
3. Manda `ACTUALIZA` desde un número de `ADMINISTRADORES`.
4. Recibirás "Descargue la v1.4…" y luego "Listo: actualizado de la v… a la v1.4."
5. Prueba: manda `AUTORIZADOS`, luego `AUTORIZA` con un número de prueba,
   otra vez `AUTORIZADOS`, y `QUITA` con ese mismo número.

Si algo falla, usa la tabla de [publicar-v1.2.md](publicar-v1.2.md#si-algo-falla)
cambiando 1.2 por 1.4.
