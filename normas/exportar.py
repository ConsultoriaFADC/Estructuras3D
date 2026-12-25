#!/usr/bin/env python3
"""Genera desde inecel.db lo que otros proyectos leen sin instalar nada:

    api/v1/indice.json                 las 132 estructuras, con sus límites y requisitos
    api/v1/estructuras/MIN-3CP.json    ficha completa, materiales y despiece
    api/v1/tablas/postes.json          cada tabla de la base
    explorador.html                    el navegador de estructuras, en un solo archivo

    python3 normas/exportar.py
"""
import json
import shutil
from pathlib import Path

import consulta as q

AQUI = Path(__file__).resolve().parent
AVISO = 'Predimensionamiento: debe revisarlo un profesional. Manda la norma vigente de cada distribuidora.'


def txt(x):
    return json.dumps(x, ensure_ascii=False, separators=(',', ':'))


def limpio(d):
    return {k: v for k, v in d.items() if v not in (None, [], '')}


def archivos():
    """{ruta relativa: contenido} de todo lo que se genera."""
    db, r = q.abrir(), {}
    est = q.filas(db, 'SELECT id, fuente FROM estructuras')
    est.sort(key=lambda e: (q.FUENTES.index(e['fuente']), e['id']))
    indice = []
    for e in est:
        f = q.ficha(db, e['id'])
        lim = q.filas(db, 'SELECT calibre, kv, neutro, vano_min_m, vano_max_m, angulo_min, angulo_max, nota FROM limites WHERE estructura_id = ? ORDER BY rowid', e['id'])
        f['limites'] = [limpio(x) for x in lim]
        indice.append(limpio({k: f[k] for k in ('id', 'codigo', 'fuente', 'nivel', 'unidad_construccion', 'nombre', 'fases', 'funcion', 'disposicion', 'vias',
                                                'conductores', 'poste_kg', 'nota', 'enlace', 'limites')} |
                             {'requisitos': [{k: x[k] for k in ('requisito', 'condicion', 'texto')} for x in f['requisitos']],
                              'equivale_a': sorted({c for x in f['equivalencias'] for c in x.values()} - {f['codigo']})}))
        if e['fuente'] == 'MINISTERIO':
            f['despiece'] = [{k: v for k, v in x.items() if k not in ('estructura_id', 'material_id')} for x in q.despiece(db, f['codigo'])]
        r[f'api/v1/estructuras/{e["id"]}.json'] = txt({'aviso': AVISO} | f)
    r['api/v1/indice.json'] = txt({'aviso': AVISO, 'version': 1, 'estructuras': indice})
    for t in q.filas(db, "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'buscador%' AND name NOT LIKE 'sqlite%' ORDER BY name"):
        r[f'api/v1/tablas/{t["name"]}.json'] = txt(q.filas(db, f'SELECT * FROM {t["name"]}'))
    r['explorador.html'] = explorador(db, indice)
    db.close()
    return r


def explorador(db, indice):
    mat = {}
    for m in q.filas(db, """SELECT e.id, l.referencia r, m.descripcion d, m.categoria c, l.cantidad n, l.unidad u FROM lista_materiales l JOIN materiales m ON m.id = l.material_id
            JOIN estructuras e ON e.unidad_construccion = l.unidad_construccion AND e.fuente = 'MINISTERIO' WHERE l.tipo = 'principal' ORDER BY l.rowid"""):
        mat.setdefault(m.pop('id'), []).append(m)
    des = {}
    for p in q.filas(db, 'SELECT p.*, m.descripcion d FROM despiece p LEFT JOIN materiales m ON m.id = p.material_id'):
        des.setdefault(p['estructura_id'], []).append(
            [p['nombre'], p['d'], [p['x_mm'], p['y_mm'], p['z_mm']], [float(v) for v in p['eje_x'].split()], [float(v) for v in p['eje_z'].split()],
             [p['explota_x'], p['explota_y'], p['explota_z']]])
    geo = {r['id']: json.loads(r['geometria']) for r in q.filas(db, "SELECT id, geometria FROM estructuras WHERE geometria IS NOT NULL AND fuente <> 'MINISTERIO'")}
    datos = txt({'e': indice, 'm': mat, 'd': des, 'g': geo})
    mallas = (AQUI / 'despiece' / 'mallas.json').read_text(encoding='utf-8')
    t = (AQUI / 'explorador.plantilla.html').read_text(encoding='utf-8')
    for marca, v in (('/*DATOS*/null', datos), ('/*MALLAS*/null', mallas)):
        assert t.count(marca) == 1, marca
        t = t.replace(marca, v.replace('</', '<\\/'))      # un dato nunca puede cerrar el <script>
    return t


def main():
    r = archivos()
    shutil.rmtree(AQUI / 'api', ignore_errors=True)
    for k, v in r.items():
        p = AQUI / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(v, encoding='utf-8')
    print(f'{len(r)} archivos, {sum(len(v.encode()) for v in r.values()) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
