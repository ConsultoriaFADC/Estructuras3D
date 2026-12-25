#!/usr/bin/env python3
"""Genera el despiece 3D de las 49 estructuras tipo.

    python3 normas/despiece/generar.py --verificar
    python3 normas/despiece/generar.py --partdown CARPETA --solo 3CP,3CD
    python3 normas/despiece/generar.py --csv

--verificar compara cada estructura con su lista oficial de materiales.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.dont_write_bytecode = True
from armado import CLAVES, baja_tension, media_tension  # noqa: E402
from pestanas import escribir  # noqa: E402
from piezas import partes  # noqa: E402

DATOS = Path(__file__).resolve().parent.parent / 'datos'


def leer(nombre):
    with open(next(DATOS.rglob(nombre)), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def oficiales():
    """Las 49 estructuras del Ministerio: 24 de medio voltaje (serie 22 kV) y 25 de bajo voltaje."""
    return [e for e in leer('estructuras.csv') if e['fuente'] == 'MINISTERIO']


def armar(e):
    return media_tension(e['codigo'], json.loads(e['geometria'])) if e['nivel'] == 'MT' else baja_tension(e['codigo'])


def unidad(e):
    return e['unidad_construccion']


def clave_de(desc):
    for k, ps in CLAVES.items():
        if all(p in desc for p in ps):
            if k in ('abr3', 'abr4') and not desc.startswith('Abrazadera'):
                continue
            return k
    return None


def verificar(e, a, lista):
    """Compara cuerpos dibujados con cantidades oficiales. Devuelve las diferencias."""
    pide, mat = {}, {}
    for r in lista:
        k = clave_de(r['descripcion'])
        if k is None:
            return [f'sin pieza: {r["descripcion"]}'], {}
        c = float(r['cantidad'])
        if r['unidad'] == 'm' and k == 'alambre':
            c /= 2  # 2 m por atadura en todas las láminas
        pide[k] = pide.get(k, 0) + c
        mat.setdefault(k, r['material_id'])
    hay = {}
    for c in a.cuerpos:
        if c['clave']:
            hay[c['clave']] = hay.get(c['clave'], 0) + 1
    return [f'{k}: lista {pide.get(k, 0):g}, modelo {hay.get(k, 0)}' for k in sorted(set(pide) | set(hay)) if pide.get(k, 0) != hay.get(k, 0)], mat


def v3(t, u=' mm'):
    return '[' + ', '.join('0' if abs(x) < 1e-9 else f'{x:g}{u}' for x in t) + ']'


def asm(e, a):
    L = ['partdown 3', f'assembly "{e["codigo"]}: {e["nombre"]}" {{']
    J = []
    for i, c in enumerate(a.cuerpos):
        ps = ''.join(f', {k}: {v:g} mm' for k, v in c['par'].items())
        if c['espejo']:
            ps += f', mirror: {c["espejo"]}'
        L.append(f'  use {c["nombre"]} = part("{c["pieza"]}.part"{ps})')
        if i:
            o = (c['o'][0], c['o'][1], c['o'][2] + a.largo)
            J.append(f'  frame f{i} = place(origin: {v3(o)}, z: {v3(c["z"], "")}, x: {v3(c["x"], "")})')
            J.append(f'  joint j{i} = fixed(f{i}, {c["nombre"]}.o, same_way: true)')
    return '\n'.join(L + J + ['}']) + '\n'


def familia(c):
    return ('1' if c[:2] in ('3C', '3S') else '2' if c[1] == 'V' else '3' if c[1] in 'CB' else '4' if c[1] in 'EO' else '5')


def nombre_asm(c):
    return 'e' + c.lower()


def patio(sel):
    """Coloca las estructuras en filas por familia, separadas para que no se toquen."""
    filas = {}
    for e in sel:
        filas.setdefault(familia(e['codigo']), []).append(e)
    pos, y = {}, 0
    for f in sorted(filas):
        ancho = {'1': 3000, '2': 3000, '3': 2200, '4': 1300, '5': 1700}[f]
        n = len(filas[f])
        for i, e in enumerate(filas[f]):
            pos[e['codigo']] = ((i - (n - 1) / 2) * ancho, y)
        y -= 3200
    return pos


def nota(e):
    """Una frase con el uso de la estructura: vano y ángulo con 1/0 AWG, y la hoja oficial."""
    ls = [l for l in leer('limites.csv') if l['estructura_id'] == e['id'] and l['calibre'] in ('1/0', '')]
    tr = []
    for l in ls:
        v = f'hasta {l["vano_max_m"]} m' if l['vano_max_m'] else (f'desde {l["vano_min_m"]} m' if l['vano_min_m'] != '0' else '')
        a = f'{l["angulo_min"]} a {l["angulo_max"]}°' if l['angulo_max'] else ''
        tr.append(', '.join(x for x in (v, a) if x))
    uso = ('Con 1/0 AWG: ' if ls and ls[0]['calibre'] else 'Uso: ') + '; '.join(tr) + '. ' if any(tr) else ''
    rq = {r['requisito']: r for r in leer('requisitos.csv') if r['estructura_id'] == e['id']}
    # Las láminas de 3BA y 3BD no traen notas: se avisa con lo que pide la EEQ.
    t = rq.get('tensor') or next((r for r in leer('requisitos.csv') if r['estructura_id'] == 'EEQ-' + e['codigo'] and r['requisito'] == 'tensor'), None)
    av = '' if not t else 'Necesita tensor (no dibujado). ' if t['condicion'] == 'siempre' else 'En ángulo necesita tensor (no dibujado). '
    return f'{e["nombre"]}. {uso}{av}Hoja {e["unidad_construccion"]}.'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--verificar', action='store_true')
    ap.add_argument('--partdown', type=Path)
    ap.add_argument('--csv', action='store_true')
    ap.add_argument('--solo')
    o = ap.parse_args()
    sel = oficiales()
    if o.solo:
        sel = [e for e in sel if e['codigo'] in o.solo.split(',')]
    listas = {}
    for r in leer('lista_materiales.csv'):
        listas.setdefault(r['unidad_construccion'], []).append(r)
    mats = {m['id']: m for m in leer('materiales.csv')}
    armadas, mal, filas = {}, 0, []
    for e in sel:
        a = armadas[e['codigo']] = armar(e)
        l = [dict(r, descripcion=mats[r['material_id']]['descripcion']) for r in listas[unidad(e)] if r['tipo'] == 'principal']
        dif, mat = verificar(e, a, l)
        mal += bool(dif)
        if o.verificar:
            print(f'{unidad(e):9} {len(a.cuerpos):3} cuerpos  ' + ('OK' if not dif else 'DIFIERE ' + '; '.join(dif)))
        for c in a.cuerpos:
            filas.append(dict(estructura_id=e['id'], nombre=c['nombre'], pieza=c['pieza'], material_id=mat.get(c['clave'], ''),
                              x_mm=c['o'][0], y_mm=c['o'][1], z_mm=c['o'][2], eje_x=' '.join(f'{v:g}' for v in c['x']),
                              eje_z=' '.join(f'{v:g}' for v in c['z']), espejo=c['espejo'] or '',
                              parametros=json.dumps(c['par'], separators=(',', ':')) if c['par'] else '',
                              explota_x=c['exp'][0], explota_y=c['exp'][1], explota_z=c['exp'][2]))
    if o.csv:
        with open(DATOS / '2-estructuras' / 'despiece.csv', 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, filas[0], lineterminator='\n')
            w.writeheader()
            w.writerows(filas)
        print(f'despiece.csv: {len(filas)} piezas')
    if o.partdown:
        d = o.partdown
        d.mkdir(parents=True, exist_ok=True)
        usadas = {c['pieza'] for a in armadas.values() for c in a.cuerpos}
        for k, t in partes().items():
            if k in usadas:
                (d / f'{k}.part.txt').write_text(t, encoding='utf-8')
        pos = patio(sel)
        L, J = [], []
        for i, e in enumerate(sel):
            c = e['codigo']
            (d / f'{nombre_asm(c)}.asm.txt').write_text(asm(e, armadas[c]), encoding='utf-8')
            L.append(f'  use {nombre_asm(c)} = assembly("{nombre_asm(c)}.asm")')
            x, y = pos[c]
            J.append(f'  frame p{i} = place(origin: [{x:g} mm, {y:g} mm, 0], z: [0, 0, 1], x: [1, 0, 0])')
            J.append(f'  joint u{i} = fixed(p{i}, {nombre_asm(c)}.poste.o, same_way: true)')
        (d / 'main.asm.txt').write_text('\n'.join(['partdown 3', 'assembly "Patio de estructuras tipo" {'] + L + J + ['}']) + '\n', encoding='utf-8')
        escribir(d, sel, armadas, nombre_asm, nota)
        print(f'{len(sel)} estructuras, {sum(len(a.cuerpos) for a in armadas.values())} cuerpos en {d}')
    if mal:
        sys.exit(f'{mal} estructuras no coinciden con la lista oficial')


if __name__ == '__main__':
    main()
