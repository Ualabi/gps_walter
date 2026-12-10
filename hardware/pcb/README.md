# Diseño de la PCB

Pon aquí los archivos de tu PCB. Si usas **KiCad**, sube:

- `*.kicad_pro` (proyecto), `*.kicad_sch` (esquema), `*.kicad_pcb` (placa)
- Las librerías propias de símbolos o huellas, si las hiciste
- Una carpeta `fabricacion/` con los Gerber y el archivo de taladros
  que mandaste al fabricante (`.zip`), y un `esquema.pdf` para verlo sin KiCad

No subas las carpetas `*-backups/` ni `*.kicad_prl` (ya están en `.gitignore`).

Si usas otro programa (EasyEDA, Fritzing…), exporta el proyecto y un PDF del esquema.

Sugerencia de orden:

```
hardware/pcb/
├── gps-walter.kicad_pro / .kicad_sch / .kicad_pcb
├── librerias/          (si hiciste símbolos o huellas propias)
├── esquema.pdf         (KiCad: Archivo → Trazar → PDF)
├── pcb.png             (vista 3D o foto, para mostrar en el README)
└── fabricacion/        (Gerbers + taladros .zip)
```

Nada de esta carpeta se descarga en Walter con `ACTUALIZA`; ver
[Repositorio y actualizaciones](../../docs/repositorio-y-actualizaciones.md).
