#!/usr/bin/env python3
"""Construye normas/inecel.db a partir de normas/datos/**/*.csv. Solo usa la biblioteca estándar.

    python3 normas/construir.py
"""
import csv
import sqlite3
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def construir(destino=AQUI / 'inecel.db'):
    destino = Path(destino)
    tmp = destino.with_name(destino.name + '.nuevo')
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    try:
        db.executescript((AQUI / 'esquema.sql').read_text(encoding='utf-8'))
        tablas = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'buscador%'")}
        archivos = {p.stem: p for p in (AQUI / 'datos').rglob('*.csv')}
        if tablas != set(archivos):
            raise SystemExit(f'esquema.sql y datos/ no coinciden: {sorted(tablas ^ set(archivos))}')
        cuenta = {}
        for t, p in sorted(archivos.items()):
            with open(p, encoding='utf-8', newline='') as f:
                r = csv.reader(f)
                cols = next(r)
                filas = [[v if v != '' else None for v in x] for x in r]
            db.executemany(f'INSERT INTO {t} ({",".join(cols)}) VALUES ({",".join("?" * len(cols))})', filas)
            cuenta[t] = len(filas)
        indexar(db)
        mal = db.execute('PRAGMA foreign_key_check').fetchall()
        if mal:
            raise SystemExit(f'Referencias rotas: {mal[:5]}')
        db.commit()
        db.execute('ANALYZE')
        db.commit()
        db.execute('VACUUM')
    finally:
        db.close()
    tmp.replace(destino)
    return cuenta


def indexar(db):
    ins = 'INSERT INTO buscador (tipo, clave, titulo, texto) '
    db.execute(ins + """SELECT 'estructura', e.id, e.codigo || ' ' || coalesce(e.unidad_construccion, '') || ' ' || coalesce(e.unidad_13kv, ''),
        e.nombre || ' ' || e.fuente || ' ' || replace(e.funcion, '_', ' ') || ' ' || coalesce(e.nota, '') || ' ' ||
        coalesce((SELECT group_concat(q.codigo_historico, ' ') FROM equivalencias q WHERE q.codigo_ministerio = e.codigo), '')
        FROM estructuras e""")
    db.execute(ins + "SELECT 'material', id, descripcion, categoria FROM materiales")
    db.execute(ins + "SELECT 'documento', id, titulo, id || ' ' || institucion || ' ' || coalesce(autor, '') || ' ' || coalesce(anio, '') || ' ' || carpeta FROM documentos")
    db.execute(ins + "SELECT 'código', campo || ':' || codigo, codigo, replace(campo, '_', ' ') || ' ' || significado FROM codigos")
    db.execute(ins + "SELECT 'distancia', rowid, lugar, 'distancia de seguridad ' || sentido FROM distancias_seguridad")
    db.execute(ins + "SELECT 'tensor', codigo, codigo || ' ' || nombre, 'tensor anclaje retenida ' || uso FROM tensores_tipo")
    db.execute(ins + "SELECT 'poste', codigo_eeq, 'Poste de ' || material || ' ' || altura_m || ' m ' || rotura_kg || ' kg', codigo_eeq || ' ' || forma FROM postes")
    db.execute(ins + "SELECT 'conductor', clave, clave || ' ' || calibre, tipo FROM conductores")
    db.execute(ins + "SELECT 'soterrada', codigo, codigo || ' ' || coalesce(codigo_up, ''), 'red subterránea soterrada ' || CASE tipo WHEN 'banco' THEN 'zanja' WHEN 'pozo' THEN 'pozo de revisión' ELSE 'cámara de transformación' END || ' ' || descripcion || ' ' || coalesce(uso, '') || ' ' || coalesce(lugar, '') FROM soterradas_unidades")
    db.execute(ins + "SELECT 'equipo soterrado', unidad, unidad || ' ' || codigo_up, 'red subterránea ' || descripcion FROM soterradas_equipos")
    db.execute(ins + "SELECT 'regla', id, 'Redes soterradas: ' || tema, texto || ' ' || fuente || ' ' || coalesce(articulo, '') FROM soterradas_reglas")
    db.execute(ins + "SELECT 'cable soterrado', nivel || ' ' || material || ' ' || calibre, material || ' ' || calibre || ' ' || aislamiento, 'red subterránea ' || nivel || ' ' || kv || ' kV ' || codigo_eeq FROM soterradas_cables")
    db.execute(ins + "SELECT 'observación', tema, tema, texto FROM observaciones")


if __name__ == '__main__':
    c = construir()
    print(f'inecel.db: {len(c)} tablas, {sum(c.values())} filas')
    sys.exit(0)
