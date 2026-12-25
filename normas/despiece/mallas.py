#!/usr/bin/env python3
"""Reduce las mallas del visor 3D a un archivo ligero: normas/despiece/mallas.json.

    python3 normas/despiece/mallas.py EXPORTACION.json     (salida de «--built» de 3D Builds; requiere numpy)

mallas.json: formas[i] = {e: escala en mm, v: vértices int16 en base64, t: triángulos uint16 en base64, c: color}
             cuerpos[estructura_id][nombre] = i
La posición de cada pieza no está aquí: es la de datos/2-estructuras/despiece.csv.
"""
import base64
import csv
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
PASO = 1.2      # mm: los vértices más juntos que esto se funden


def b64(a):
    return base64.b64encode(a.tobytes()).decode()


def matriz(r):
    x, z = (np.array([float(v) for v in r[k].split()]) for k in ('eje_x', 'eje_z'))
    x, z = x / np.linalg.norm(x), z / np.linalg.norm(z)
    return np.stack([x, np.cross(z, x), z], 1), np.array([float(r[k]) for k in ('x_mm', 'y_mm', 'z_mm')])


def main():
    d = json.loads(Path(sys.argv[1]).read_text())
    des = {(r['estructura_id'][4:].lower(), r['nombre']): r for r in csv.DictReader(open(AQUI.parent / 'datos' / 'despiece.csv', encoding='utf-8'))}
    formas, idx, cuerpos, peor = [], {}, {}, 0
    org = {b['id'].split('#')[1][:-6]: np.array(b['matrix'][12:15]) for b in d['bodies'] if b['id'].endswith('.poste')}
    largo = {'e' + k[0]: json.loads(r['parametros'])['largo'] for k, r in des.items() if k[1] == 'poste'}
    for b in d['bodies']:
        e, n = b['id'].split('#')[1].split('.')
        r = des.pop((e[1:], n))
        M = np.array(b['matrix']).reshape(4, 4).T
        R, o = matriz(r)
        # El origen del conjunto en el patio es el pie del tramo de poste dibujado.
        base = org[e] + np.array([0, 0, largo[e]])
        F = R.T @ M[:3, :3]                                # identidad, o reflejo si la pieza va en espejo
        peor = max(peor, abs(M[:3, 3] - base - o).max(), abs(abs(F) - np.eye(3)).max())
        k = (b['shape'], b['color'], tuple(np.sign(np.diag(F)).astype(int)))
        if k not in idx:
            s = d['shapes'][b['shape']]
            P = np.frombuffer(base64.b64decode(s['positions']), '<f4').reshape(-1, 3) * np.diag(F)
            I = np.frombuffer(base64.b64decode(s['indices']), '<u4').reshape(-1, 3)
            if np.linalg.det(F) < 0:
                I = I[:, ::-1]
            esc = max(abs(P).max() / 32000, 0.01)
            _, uno, inv = np.unique(np.round(P / PASO).astype(int), axis=0, return_index=True, return_inverse=True)
            T = inv.reshape(-1)[I]
            T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
            assert len(uno) < 65536
            idx[k] = len(formas)
            formas.append({'e': round(float(esc), 5), 'v': b64(np.round(P[uno] / esc).astype('<i2')), 't': b64(T.astype('<u2')), 'c': b['color']})
        cuerpos.setdefault('MIN-' + e[1:].upper(), {})[n] = idx[k]
    assert not des, f'faltan en la exportación: {list(des)[:5]}'
    assert peor < 0.05, f'despiece.csv y la exportación no coinciden ({peor:.3f})'
    (AQUI / 'mallas.json').write_text(json.dumps({'formas': formas, 'cuerpos': cuerpos}, separators=(',', ':')), encoding='utf-8')
    print(f'{len(formas)} formas, {sum(map(len, cuerpos.values()))} cuerpos; diferencia máxima {peor:.4f}')


if __name__ == '__main__':
    main()
