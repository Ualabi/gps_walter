"""Prepara una versión nueva del programa de Walter.

Uso (desde la carpeta del repositorio):

    python herramientas/publicar.py 1.3        # escribe firmware/version.json
    python herramientas/publicar.py --revisar  # solo revisa que esté al día

Calcula el tamaño y la huella SHA-256 de cada archivo que Walter baja por
SMS. Las huellas se calculan con fin de línea LF, igual que en GitHub.
"""

import hashlib
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FIRMWARE = RAIZ / 'firmware'
MANIFIESTO = FIRMWARE / 'version.json'

# Lo que NO se manda por SMS: tus datos, el ejemplo y el arrancador.
EXCLUIR = {'config.py', 'config.ejemplo.py', 'main.py', 'boot.py'}


def archivos():
    for ruta in sorted(FIRMWARE.glob('*.py')):
        if ruta.name not in EXCLUIR:
            yield ruta


def describir(ruta):
    datos = ruta.read_bytes().replace(b'\r\n', b'\n')
    return {'tam': len(datos), 'sha256': hashlib.sha256(datos).hexdigest()}


def calcular():
    return {r.name: describir(r) for r in archivos()}


def revisar():
    if not MANIFIESTO.exists():
        print('Falta firmware/version.json. Corre: python herramientas/publicar.py 1.0')
        return 1
    man = json.loads(MANIFIESTO.read_text(encoding='utf-8'))
    if man.get('archivos') != calcular():
        print('firmware/version.json no coincide con los archivos.')
        print('Corre: python herramientas/publicar.py <version nueva>')
        return 1
    print('OK: version.json al día (v{}).'.format(man.get('version')))
    return 0


def publicar(version):
    if not all(p.isdigit() for p in version.split('.')):
        print('La versión debe ser como 1.3 o 2.0.1')
        return 1
    man = {'version': version, 'ref': 'v' + version, 'archivos': calcular()}
    MANIFIESTO.write_text(json.dumps(man, indent=2, ensure_ascii=False) + '\n',
                          encoding='utf-8', newline='\n')
    total = sum(a['tam'] for a in man['archivos'].values())
    print('Escrito firmware/version.json: v{}, {} archivos, {:.1f} KB'.format(
        version, len(man['archivos']), total / 1024))
    print()
    print('Ahora publica (ver docs/actualizar-por-sms.md):')
    print('  git add -A')
    print('  git commit -m "Version {}"'.format(version))
    print('  git tag v{}'.format(version))
    print('  git push origin main v{}'.format(version))
    print('  git push origin main:estable')
    print()
    print('Luego manda ACTUALIZA por SMS a Walter.')
    return 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == '--revisar':
        sys.exit(revisar())
    sys.exit(publicar(sys.argv[1]))
