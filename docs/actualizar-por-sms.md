# Actualizar por SMS

## La idea

Walter no baja todo el repositorio: baja solo los archivos de `firmware/`
que aparecen en `firmware/version.json`. Ese archivo dice la versión y la
**huella SHA-256** de cada archivo, y lo genera `herramientas/publicar.py`.

Walter se actualiza desde la rama **`main`** (`GITHUB_RAMA` en `config.py`).
Los coches no cambian solos: solo cuando mandas `ACTUALIZA`. Aun así, todo
lo que subas a `main` es lo que bajará el próximo `ACTUALIZA`, así que sube
a `main` solo versiones probadas.

## Publicar una versión nueva

1. Haz tus cambios en `firmware/programa.py`, `sms.py` u `ota.py` y
   pruébalos por cable si puedes.
2. Escoge un número de versión mayor al anterior y genera `version.json`:

   ```shell
   python herramientas/publicar.py 1.1
   ```

3. Sube a GitHub con su etiqueta:

   ```shell
   git add -A
   git commit -m "Version 1.1"
   git tag v1.1
   git push origin main v1.1
   ```

4. Espera unos 5 minutos (GitHub tarda en refrescar sus copias) y manda
   `VERSION` por SMS: debe decir que en GitHub está la v1.1.
5. Manda **`ACTUALIZA`** desde un número de `ADMINISTRADORES`.

## Qué pasa dentro de Walter

1. Lee `version.json` de la rama `main`. Si es la misma versión que tiene,
   responde "Ya tengo la v1.1".
2. Baja cada archivo desde la etiqueta `v1.1`, en pedazos de 1 KB, a la
   carpeta `/nuevo`. Revisa tamaño y huella. Si algo falla, borra `/nuevo`,
   responde el error y **sigue con la versión que tenía**.
3. Copia la versión actual a `/respaldo`, pone la nueva y responde
   "Descargue la v1.1. Reinicio…".
4. Se reinicia. El arrancador (`main.py`) cuenta los arranques.
5. Cuando el programa nuevo se conecta a la red, confirma y responde
   **"Listo: actualizado de la v1.0 a la v1.1"**.
6. Si el programa nuevo falla 3 veces antes de conectarse, `main.py`
   restaura `/respaldo` y Walter responde que regresó a la versión anterior.

## Lo que nunca cambia por SMS

- `config.py`: tus números y ajustes.
- `main.py`: el arrancador. Si alguna vez hay que cambiarlo, se hace por cable.
- La librería `walter_modem`.

## Costos y seguridad

- Una actualización baja unos 40 KB más algo de tráfico por cada pedazo:
  alrededor de 0,1 a 0,2 MB de datos.
- Solo los números de `ADMINISTRADORES` pueden mandar `ACTUALIZA`
  (si la lista está vacía, solo `NUMERO_AVISO`).
- La conexión es HTTPS. Walter no valida el certificado del servidor (es
  más simple y no caduca); la huella de cada archivo evita instalar algo
  incompleto o dañado. La seguridad real depende de que **tu cuenta de
  GitHub** esté protegida: activa la verificación en dos pasos.
- GitHub revisa en cada push que `version.json` esté al día
  (`.github/workflows/revisar-version.yml`). Si ves una ✗ roja, corre
  `publicar.py` otra vez.

## Lo que falta probar en el Walter real

- Que el módem baje bien desde `raw.githubusercontent.com` por HTTPS.
- Que acepte el encabezado `Range` (si no, Walter usa la respuesta
  completa; funciona igual si el módem aguanta archivos de 25 KB).
- Si las descargas fallan seguido, prueba `OTA_BLOQUE = 512` en `config.py`.
