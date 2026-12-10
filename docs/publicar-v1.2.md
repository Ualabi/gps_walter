# Publicar la v1.2 (comando ECHO) y actualizar Walter por SMS

Pasos para Windows (PowerShell). Walter se actualiza desde la rama **`main`**
de `github.com/Ualabi/gps_walter`; no se usa ninguna otra rama.

---

## 0. ¿De qué rama lee tu Walter hoy? (una sola vez)

Mándale `VERSION` por SMS. La respuesta dice la rama entre paréntesis:

- **"Tengo la v1.1. En GitHub (main) esta la v…"**: perfecto, salta al paso 1.
- **"… En GitHub (estable) …"** o **"No pude leer version.json…"**: su
  `config.py` todavía dice `estable` (esa rama no existe en tu GitHub).
  `config.py` nunca se cambia por SMS, así que esta vez hay que hacerlo
  **por cable** (sección A, abajo). Después ya todo es por SMS desde `main`.
- **No responde o no entiende `VERSION`**: tiene un programa anterior a la
  v1.1. También va por cable (sección A).

### A. Cambio por cable (solo si hizo falta)

Con Walter conectado en COM3, en PowerShell:

```powershell
cd C:\Users\jhino\Documents\gps_walter
mpremote connect COM3 repl
```

Presiona **Ctrl + C** hasta ver `>>>` y sal con **Ctrl + ]**. Luego baja su
`config.py` (tiene tus números; no se sube a GitHub):

```powershell
mpremote connect COM3 cp :config.py firmware/config.py
notepad firmware/config.py
```

En el Bloc de notas deja estas dos líneas así y guarda:

```python
GITHUB_REPO = 'Ualabi/gps_walter'
GITHUB_RAMA = 'main'
```

Sube el `config.py` y la v1.2, y reinicia:

```powershell
mpremote connect COM3 cp firmware/config.py firmware/programa.py firmware/sms.py firmware/ota.py firmware/version.json :
mpremote connect COM3 reset
```

Ese Walter ya queda en v1.2. Sigue con los pasos 1 a 5 para subirla a
GitHub (así las próximas versiones ya llegan por SMS); en el paso 6 te
dirá que tiene la v1.2 y no hace falta el paso 7.

---

## 1. Abre PowerShell en la carpeta del proyecto

```powershell
cd C:\Users\jhino\Documents\gps_walter
git status
```

Debes ver modificados archivos de `firmware/`, `docs/`, `herramientas/` y
este archivo nuevo. **No debe aparecer `firmware/config.py`**: tiene tus
números y está en `.gitignore`. Si aparece, detente y no sigas.

## 2. Comprueba que version.json esté al día

```powershell
python herramientas/publicar.py --revisar
```

Debe decir `OK: version.json al día (v1.2).`
Si dice que no coincide (por ejemplo, porque cambiaste algo después), corre
`python herramientas/publicar.py 1.2` y vuelve a revisar.

## 3. Guarda el cambio y crea la etiqueta

```powershell
git add -A
git commit -m "Version 1.2: comando ECHO"
git tag v1.2
```

## 4. Sube a GitHub

```powershell
git push origin main v1.2
```

Esto sube `main` (de ahí Walter lee qué versión hay) y la etiqueta `v1.2`
(de ahí baja cada archivo). Van juntos en un solo comando a propósito.

## 5. Revisa en GitHub

1. Abre <https://github.com/Ualabi/gps_walter/actions>: el último
   "Revisar version.json" debe tener ✓ verde. Si hay ✗ roja, ver
   *Si algo falla*.
2. Abre en el navegador
   <https://raw.githubusercontent.com/Ualabi/gps_walter/main/firmware/version.json>
   Debe decir `"version": "1.2"`. Si todavía dice 1.1, espera unos
   5 minutos (GitHub tarda en refrescar) y recarga.

## 6. Manda VERSION por SMS

```
VERSION
```

Debe responder **"Tengo la v1.1. En GitHub (main) esta la v1.2."**
Si dice otra versión en GitHub, espera unos minutos más.

## 7. Manda ACTUALIZA

Desde un número de `ADMINISTRADORES`:

```
ACTUALIZA
```

Lo que vas a recibir, en orden (puede tardar unos minutos; usa unos
0,1 a 0,2 MB de datos):

1. **"Descargue la v1.2. Reinicio para instalarla…"**
2. Walter se reinicia solo.
3. **"Listo: actualizado de la v1.1 a la v1.2."**

## 8. Prueba el comando nuevo

```
echo hola
```

Debe responder `hola`. Y `VERSION` ya debe decir que tiene la v1.2.

---

## Importante al usar `main`

Lo que esté en `main` es lo que bajará el próximo `ACTUALIZA`. Sube a `main`
solo versiones que ya probaste. Los cambios que no son de `firmware/` (docs,
KiCad, PDFs) se pueden subir cuando quieras, porque no cambian `version.json`.

---

## Si algo falla

| Lo que pasa | Qué hacer |
|---|---|
| `git push` pide usuario/contraseña o falla | Inicia sesión en GitHub desde Git para Windows (se abre una ventana) y repite el paso 4. |
| `git tag v1.2` dice que ya existe | Ya la habías creado: sigue con el paso 4. |
| ✗ roja en Actions | Corre `python herramientas/publicar.py 1.2`, luego `git add -A`, `git commit -m "Arreglo version.json"`, `git tag -f v1.2`, `git push origin main` y `git push -f origin v1.2`. |
| Walter responde "Solo un administrador…" | Manda `ACTUALIZA` desde un número de `ADMINISTRADORES`. |
| "Falta GITHUB_REPO en config.py" | Su `config.py` no tiene `GITHUB_REPO`. Agrégalo por cable (sección A). |
| "No pude leer version.json de GitHub…" | Revisa la sección 0 (rama), el paso 5, que el repositorio sea público y que Walter tenga datos (manda `PING`). |
| "Ya tengo la v1.2, la misma que en GitHub" | Ya estaba actualizado. Nada que hacer. |
| Error al bajar un archivo | Walter borra lo descargado y **sigue con la v1.1**. Espera a tener mejor señal y manda `ACTUALIZA` otra vez. Si falla seguido, pon `OTA_BLOQUE = 512` en su `config.py` (por cable). |
| Responde que regresó a la versión anterior | La v1.2 no logró arrancar 3 veces y Walter volvió solo a la v1.1. Conéctalo por cable a COM3 y mira el error con `mpremote connect COM3 repl`. |
| No responde nada en 15 minutos | Puede estar sin señal. Manda `VERSION` más tarde: si dice v1.2, sí se actualizó. |
