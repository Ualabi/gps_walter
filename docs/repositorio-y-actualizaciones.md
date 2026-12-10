# Repositorio y actualizaciones: cómo funciona y pasos a seguir

Este documento responde tres preguntas:

1. ¿Cómo dejo el repositorio para que otras personas entiendan qué hice?
2. Si subo el KiCad, PDFs y fotos, ¿Walter los va a descargar con `ACTUALIZA`?
3. ¿De verdad Walter puede actualizarse a sí mismo? ¿No necesita un `.bin`?

---

## 1. El repositorio para otras personas

El [`README.md`](../README.md) de la raíz (en inglés) es lo primero que GitHub muestra; hay versiones en [español](../README.es.md), [alemán](../README.de.md) y [polaco](../README.pl.md).
Explica qué es el proyecto, qué hace, cómo está hecho y a dónde ir después.
Lo demás está en `docs/` y `hardware/`.

Para que se vea completo, sube también:

| Qué | Dónde | Notas |
|---|---|---|
| Proyecto de KiCad (`.kicad_pro`, `.kicad_sch`, `.kicad_pcb`) | `hardware/pcb/` | Sin `*-backups/` ni `.kicad_prl` (ya están en `.gitignore`). |
| Librerías propias de símbolos/huellas | `hardware/pcb/librerias/` | Solo si hiciste alguna. |
| Esquema en PDF | `hardware/pcb/esquema.pdf` | En KiCad: *Archivo → Trazar/Plot → PDF*. Así cualquiera lo ve sin KiCad. |
| Gerbers y taladros (`.zip`) | `hardware/pcb/fabricacion/` | El mismo zip que mandaste a fabricar. |
| Imagen 3D o foto de la PCB | `hardware/pcb/pcb.png`, `docs/img/` | Puedes mostrarla en el README con `![PCB](hardware/pcb/pcb.png)`. |

Recomendación: agrega una **licencia** (en GitHub: *Add file → Create new
file → `LICENSE` → Choose a license template*). Sin licencia, nadie puede
reusar legalmente tu código. MIT es la más simple para el código; para el
diseño de la PCB se usa mucho CERN-OHL-P. Es tu decisión.

---

## 2. ¿`ACTUALIZA` va a descargar los PDF y el KiCad?

**No.** Walter no descarga el repositorio completo. Hace esto:

1. Descarga **un solo archivo pequeño**: `firmware/version.json` de la rama `estable`.
2. Ese archivo trae la lista de lo que hay que bajar. Hoy son solo:
   `programa.py`, `sms.py` y `ota.py` (unos 55 KB en total).
3. Baja **solo esos archivos**, uno por uno, desde
   `raw.githubusercontent.com/<tu-usuario>/gps-familia/v1.1/firmware/<archivo>`.

Quien arma esa lista es `herramientas/publicar.py`. Toma **solo** los
archivos `.py` que están directamente dentro de `firmware/`, y deja fuera
`config.py`, `config.ejemplo.py` y `main.py`. Por eso:

- Todo lo que pongas en `hardware/`, `docs/`, `web/`, etc. **nunca** llega a Walter.
- Las subcarpetas de `firmware/` (como `firmware/parche/`) tampoco se descargan.
- Un PDF de 20 MB en `hardware/pcb/` no cambia en nada el tamaño de la actualización.

La única regla: **no pongas archivos `.py` que no sean del programa
directamente en `firmware/`**, porque esos sí se agregarían a la lista.

---

## 3. ¿Walter puede actualizarse a sí mismo? ¿Necesita un `.bin`?

**No necesita un `.bin`.** Hay dos cosas distintas dentro de Walter:

| Qué | Qué es | Cómo se cambia |
|---|---|---|
| **MicroPython** (el `.bin`) | El "sistema operativo" que entiende Python. | Por cable con `esptool`, una sola vez. Casi nunca hace falta cambiarlo. |
| **Tu programa** (`.py`) | Archivos de texto guardados en la memoria de Walter, como en una USB. | Por SMS con `ACTUALIZA` (o por cable con `mpremote`). |

MicroPython lee los `.py` al arrancar. Actualizar es solo **reemplazar
archivos y reiniciar**. No hay que compilar nada ni volver a grabar el chip.

¿Y si se reemplaza el archivo que está corriendo? No pasa nada. Cuando el
programa arranca, MicroPython ya cargó `programa.py` en la memoria RAM, así
que cambiar el archivo en la memoria flash no afecta lo que está corriendo.
Además, el programa toma estas precauciones:

1. Baja todo a una carpeta aparte (`/nuevo`) y revisa el **tamaño y la huella
   SHA-256** de cada archivo. Si un solo byte está mal, no instala nada.
2. Guarda la versión actual en `/respaldo`.
3. Cambia los archivos y se reinicia.
4. `main.py` (que **nunca** se actualiza por SMS) cuenta los arranques. Si la
   versión nueva no logra arrancar y conectarse en 3 intentos, **regresa
   sola** a la versión anterior.
5. Te avisa por SMS el resultado.

Tampoco se tocan `config.py` (tus números) ni `/relevador.json` (si la
camioneta está bloqueada).

### Lo que todavía no está probado en el Walter real

- Que el módem descargue bien desde GitHub por HTTPS. Mandar `VERSION` lo
  prueba sin instalar nada.
- Que el módem acepte bajar en pedazos de 1 KB (encabezado `Range`). Si las
  descargas fallan, pon `OTA_BLOQUE = 512` en `config.py`.
- `programa.py` ya pesa unos 38 KB. Si algún día Walter marca `MemoryError`
  al arrancar, se puede subir precompilado (`.mpy`). Por ahora no hace falta.

---

## 4. Pasos a seguir

### A. Una sola vez: crear el repositorio

1. Crea en GitHub un repositorio **público** llamado `gps-familia`
   (sin README, porque ya tienes uno).
2. Instala [Git](https://git-scm.com/download/win) y descomprime
   `gps-familia-v1.1.zip` en tu computadora.
3. Copia tus archivos de KiCad, el PDF y los Gerbers a `hardware/pcb/`
   (ver la tabla de la sección 1).
4. Revisa que **no** exista `firmware/config.py` dentro de la carpeta, o que
   esté en `.gitignore` (ya lo está). Ahí van tus números.
5. En una terminal, dentro de la carpeta:

   ```shell
   python herramientas/publicar.py --revisar
   git init
   git add -A
   git commit -m "Version 1.1"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/gps-familia.git
   git push -u origin main
   git tag v1.1
   git push origin v1.1
   git push origin main:estable
   ```

6. Abre el repositorio en GitHub y revisa que `config.py` **no** aparezca.

### B. Una sola vez: Walter por cable

Sigue [Instalación](instalacion.md). En `config.py` pon
`GITHUB_REPO = 'TU_USUARIO/gps-familia'` y súbelo junto con los demás archivos.
Después manda `VERSION` por SMS: debe responder la versión que tiene y la que
hay en GitHub.

### C. Cada vez que cambies el programa

1. Edita los archivos de `firmware/` y, si puedes, pruébalos por cable.
2. Escoge una versión nueva y genera la lista:
   `python herramientas/publicar.py 1.2`
3. Sube y pasa a `estable`:

   ```shell
   git add -A
   git commit -m "Version 1.2"
   git tag v1.2
   git push origin main v1.2
   git push origin main:estable
   ```

4. Espera unos 5 minutos y manda `VERSION`. Debe decir que en GitHub está la v1.2.
5. Manda `ACTUALIZA` desde un número de `ADMINISTRADORES`.

### D. Si solo cambias documentación, KiCad o PDFs

Haz `git add`, `git commit` y `git push` a `main` como siempre. **No hace falta**
correr `publicar.py`, crear etiqueta ni tocar `estable`, porque Walter no ve
esos archivos. Puedes pasarlos a `estable` en la próxima versión del programa.

---

## Resumen

- Walter baja **solo** lo que dice `firmware/version.json` (unos 55 KB),
  nunca PDFs ni KiCad.
- **No hace falta un `.bin`**: el programa son archivos `.py` y se reemplazan
  como archivos. El `.bin` de MicroPython se instala una vez por cable.
- Si una actualización sale mal, Walter regresa solo a la versión anterior.
