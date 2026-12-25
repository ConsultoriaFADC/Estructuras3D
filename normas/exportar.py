#!/usr/bin/env python3
"""Genera desde inecel.db lo que otros proyectos leen sin instalar nada:

    api/v1/indice.json                 las 132 estructuras, con sus límites y requisitos
    api/v1/estructuras/MIN-3CP.json    ficha completa, materiales y despiece
    api/v1/tablas/postes.json          cada tabla de la base
    api/v1/catalogo.json               qué hay en cada tabla, con sus columnas y su dirección
    api/v1/soterradas.json             todo lo de redes soterradas en un archivo
    explorador.html                    el navegador de estructuras, en un solo archivo
    soterradas.html                    el diseñador de redes soterradas, en un solo archivo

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
    r['api/v1/catalogo.json'] = txt({'aviso': AVISO, 'version': 1, 'indices': {'estructuras': 'api/v1/indice.json', 'redes soterradas': 'api/v1/soterradas.json'}, 'tablas': [
        c | {'filas': db.execute(f'SELECT count(*) FROM {c["tabla"]}').fetchone()[0], 'columnas': [x['name'] for x in q.filas(db, f'PRAGMA table_info({c["tabla"]})')],
             'archivo': f'api/v1/tablas/{c["tabla"]}.json'} for c in q.filas(db, 'SELECT * FROM catalogo ORDER BY tema, tabla')]})
    r['api/v1/soterradas.json'] = txt({'aviso': AVISO, 'version': 1} | soterradas(db))
    r['explorador.html'] = explorador(db, indice)
    r['soterradas.html'] = rellenar('soterradas.plantilla.html', {'/*DATOS*/null': txt(soterradas(db) | {
        'equipos': q.filas(db, 'SELECT codigo_up c, unidad u, descripcion d, pagina p FROM soterradas_equipos ORDER BY codigo_up'),
        'capacidad': q.filas(db, "SELECT red, instalacion, material, calibre, kv, kva_longitud FROM capacidad_1pct WHERE fases = 3 AND instalacion IN ('1 ducto', 'banco de ductos') ORDER BY instalacion, material, seccion_mm2"),
        'limite': q.filas(db, 'SELECT red, material, instalacion, calibre, corriente_a FROM limite_termico'),
        'caida': {x['red']: x['limite_pct'] for x in q.filas(db, "SELECT red, limite_pct FROM caida_admisible WHERE zona = 'urbana' AND cambiador_de_taps = 0")}})})
    db.close()
    return r


def soterradas(db):
    """Las tablas soterradas_* (menos los equipos, que son 556) y los documentos que citan."""
    r = {t['name'][11:]: q.filas(db, f'SELECT * FROM {t["name"]} ORDER BY rowid' if t['name'] in ('soterradas_materiales', 'soterradas_profundidad', 'soterradas_malla_tierra', 'soterradas_reglas') else f'SELECT * FROM {t["name"]}')
         for t in q.filas(db, "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'soterradas%' AND name <> 'soterradas_equipos' ORDER BY name")}
    r['observaciones'] = q.filas(db, "SELECT * FROM observaciones WHERE tema LIKE 'Soterradas:%'")
    citados = {x[k] for t in r.values() for x in t for k in ('documento', 'documento_materiales') if x.get(k)} | {'up-Codificacion-a9d3', 'eeq-parte-a-seccion-a-12-2024-10-18-signed'}
    r['documentos'] = {d['id']: {'titulo': d['titulo'], 'institucion': d['institucion'], 'url': d['url']} for d in q.filas(db, 'SELECT * FROM documentos') if d['id'] in citados}
    return r


def rellenar(plantilla, valores):
    t = (AQUI / plantilla).read_text(encoding='utf-8')
    for marca, v in valores.items():
        assert t.count(marca) == 1, marca
        t = t.replace(marca, v.replace('</', '<\\/'))      # un dato nunca puede cerrar el <script>
    return t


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
    return rellenar('explorador.plantilla.html', {'/*DATOS*/null': datos, '/*MALLAS*/null': mallas})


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
