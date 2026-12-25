#!/usr/bin/env python3
"""Pruebas de la base y de la herramienta: python3 normas/probar.py"""
import contextlib
import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import construir  # noqa: E402
import consulta as q  # noqa: E402
import exportar  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.db = q.abrir()

    def tearDown(self):
        self.db.close()

    def uno(self, sql, *p):
        return self.db.execute(sql, p).fetchone()[0]


class Datos(Base):
    def test_la_cota_de_la_cruceta_va_a_la_linea_de_pernos(self):
        """Láminas EST-3S* y 3V*: 0,20 m de la punta a los pernos, no al tope del ala."""
        n = self.db.execute("SELECT count(*), min(z_mm), max(z_mm) FROM despiece WHERE pieza IN ('perno_u', 'perno_ojo') "
                            "AND (estructura_id LIKE 'MIN-3S%' OR estructura_id LIKE 'MIN-3V%')").fetchone()
        self.assertGreater(n[0], 5)
        self.assertEqual((n[1], n[2]), (-200, -200))

    def test_la_base_corresponde_a_los_csv(self):
        with tempfile.TemporaryDirectory() as d:
            n = construir.construir(Path(d) / 'x.db')
            nueva = sqlite3.connect(Path(d) / 'x.db')
            for t in n:
                self.assertEqual(sorted(map(repr, nueva.execute(f'SELECT * FROM {t}'))), sorted(repr(tuple(r)) for r in self.db.execute(f'SELECT * FROM {t}')), t)
            nueva.close()

    def test_catalogo_completo(self):
        self.assertEqual(self.uno('SELECT count(*) FROM documentos'), 479)
        self.assertEqual(self.uno("SELECT count(*) FROM estructuras WHERE fuente = 'MINISTERIO'"), 49)
        self.assertEqual(self.uno('SELECT count(DISTINCT estructura_id) FROM despiece'), 49)

    def test_todo_limite_tiene_fuente(self):
        self.assertEqual(self.uno('SELECT count(*) FROM limites WHERE documento IS NULL OR pagina IS NULL'), 0)
        self.assertEqual(self.uno('SELECT count(*) FROM limites WHERE vano_max_m < vano_min_m OR angulo_max < angulo_min'), 0)

    def test_el_despiece_coincide_con_las_listas_oficiales(self):
        r = subprocess.run([sys.executable, str(AQUI / 'despiece' / 'generar.py'), '--verificar'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.count(' OK'), 49)

    def test_la_demanda_de_un_usuario_es_su_dmu(self):
        for e, dmu, dmd in self.db.execute('SELECT s.estrato, dmu_kw, dmd_kw FROM estratos s JOIN demanda_diversificada d ON d.estrato = s.estrato AND usuarios = 1'):
            self.assertAlmostEqual(dmu, dmd, msg=e)

    def test_dmd_es_M_por_N(self):
        """La tabla y la fórmula de la EEQ salen de sitios distintos: deben dar lo mismo."""
        mal = self.db.execute('''SELECT d.usuarios, d.estrato FROM demanda_diversificada d JOIN factor_m m USING (usuarios) JOIN estratos s ON s.estrato = d.estrato
            WHERE abs(dmd_kw - m.factor_m * factor_n) > 0.012 * dmd_kw''').fetchall()
        self.assertEqual([tuple(x) for x in mal], [])

    def test_corriente_nominal_de_los_transformadores(self):
        for f, kva, kv, i in self.db.execute("SELECT fases, kva, kv, corriente_nominal_a FROM fusibles_transformador WHERE lado = 'secundario' AND capacetas = 1"):
            self.assertAlmostEqual(i, kva / (float(kv) * (3 ** 0.5 if f == 3 else 1)), delta=0.01 * i, msg=(f, kva))


class Exportacion(Base):
    def test_api_y_explorador_al_dia(self):
        a = exportar.archivos()
        self.assertEqual({k for k, v in a.items() if not (AQUI / k).exists() or (AQUI / k).read_text(encoding='utf-8') != v}, set(), 'ejecute exportar.py')
        self.assertEqual({str(p.relative_to(AQUI).as_posix()) for p in (AQUI / 'api').rglob('*.json')}, set(a) - {'explorador.html', 'soterradas.html'})
        self.assertEqual(len(json.loads(a['api/v1/indice.json'])['estructuras']), 132)

    def test_un_dato_no_puede_inyectar_codigo(self):
        """Los datos van dentro de un <script>: ninguno puede cerrarlo."""
        a = exportar.archivos()
        for p in ('explorador.html', 'soterradas.html'):
            self.assertEqual(a[p].count('</script>'), 1, p)
        self.assertEqual(self.uno("SELECT count(*) FROM documentos WHERE url NOT LIKE 'https://%'"), 0)


class Soterradas(Base):
    def test_catalogo_describe_todas_las_tablas(self):
        tablas = {p.stem for p in (AQUI / 'datos').rglob('*.csv')}
        self.assertEqual({r[0] for r in self.db.execute('SELECT tabla FROM catalogo')}, tablas)
        self.assertEqual(self.uno("SELECT count(*) FROM soterradas_equipos"), 556)

    def test_toda_regla_tiene_pagina_o_articulo(self):
        for t in ('soterradas_reglas', 'soterradas_profundidad'):
            self.assertEqual(self.uno(f'SELECT count(*) FROM {t} WHERE pagina IS NULL AND articulo IS NULL'), 0, t)

    def test_el_ancho_coincide_con_la_superficie_del_ministerio(self):
        """El área de acabado por metro de zanja, en las listas oficiales, es el ancho que da la fórmula."""
        for c, ancho in (('1x2B', .47), ('1x3B', .63), ('1x4B', .79), ('1x2C', .57)):
            self.assertAlmostEqual(q.zanja(self.db, c)['ancho_m'], ancho, places=3, msg=c)

    def test_todas_las_unidades_se_pueden_calcular(self):
        u = self.db.execute("SELECT codigo, configuracion, lugar FROM soterradas_unidades WHERE tipo = 'banco'").fetchall()
        self.assertEqual(len(u), 26)
        for codigo, conf, lugar in u:
            z = q.zanja(self.db, codigo)
            self.assertEqual((z['configuracion'], z['lugar']), (conf, lugar), codigo)
            self.assertGreater(z['excavacion_m3'], z['arena_m3'] + z['relleno_y_acabado_m3'] - .02, codigo)
            self.assertEqual(q.unidad(self.db, codigo)['codigo'], codigo)

    def test_zanja(self):
        z = q.zanja(self.db, '2x2B', 'calzada', longitud=10)
        self.assertEqual((z['ancho_m'], z['profundidad_m'], z['sobre_ductos_m']), (.47, 1.67, 1.3))
        self.assertAlmostEqual(z['excavacion_m3'], .47 * 1.67 * 10, places=2)
        for mala in ('0x2B', '2x2D', 'EU0-0PC', ''):
            with self.assertRaises(q.Aviso):
                q.zanja(self.db, mala)

    def test_tramo(self):
        r = q.soterrada(self.db, 60, 45, circuitos=2)
        self.assertEqual((r['cable']['calibre'], r['zanja']['unidad'], r['ductos_libres'], r['pozo']['tipo']), ('4/0', 'EU0-0B1x3B1', 1, 'A'))
        r = q.soterrada(self.db, 1500, 400, red='primaria', lugar='calzada')
        self.assertIn(r['pozo']['tipo'], ('C', 'D'))        # A y B no son para medio voltaje
        self.assertTrue(any('110.74 y 314.71' in x for x in q.soterrada(self.db, 1500, 100, red='primaria')['avisos']))
        with self.assertRaises(q.Aviso):
            q.soterrada(self.db, 130, 300)

    def test_camara(self):
        r = q.camara(self.db, 'nivel-celdas', 500, 150, 100, 90, 190)
        self.assertEqual((r['ancho_cm'], r['profundidad_cm'], r['alto_cm'], r['ventilacion_m2']), (540, 430, 310, 1.4))
        with self.assertRaises(q.Aviso):
            q.camara(self.db, 'subterranea', 500)

    def test_buscar_encuentra_lo_soterrado(self):
        self.assertTrue({'soterrada', 'regla'} & {x['tipo'] for x in q.buscar(self.db, 'pozo revision')})
        self.assertEqual(q.unidad(self.db, 'tuv-3p75')['codigo_up'], 'TUV0055')


class Consultas(Base):
    def test_buscar_sin_tildes(self):
        self.assertTrue(any('DS-28' in x['titulo'] for x in q.buscar(self.db, 'suspension silicona ds-28')))
        self.assertEqual(q.buscar(self.db, '3CP')[0]['tipo'], 'estructura')
        self.assertEqual(q.buscar(self.db, '" OR *'), q.buscar(self.db, 'OR'))

    def test_ficha_acepta_cualquier_forma_del_codigo(self):
        for c in ('3CP', 'esv-3cp', 'MIN-3CP'):
            self.assertEqual(q.ficha(self.db, c)['id'], 'MIN-3CP')
        self.assertEqual(q.ficha(self.db, 'EST-3CP')['unidad_construccion'], 'EST-3CP')
        self.assertEqual(q.ficha(self.db, 'UP')['fuente'], 'INECEL-1980')
        with self.assertRaises(q.Aviso):
            q.ficha(self.db, '9ZZ')

    def test_seleccionar(self):
        ids = lambda **k: [x['id'] for x in q.seleccionar(self.db, **k)]
        self.assertIn('MIN-3CP', ids(fases=3, calibre='1/0', vano=70, angulo=8))
        self.assertNotIn('MIN-3CP', ids(fases=3, calibre='1/0', vano=100, angulo=8))
        self.assertIn('MIN-3CP', ids(fases=3, calibre='1/0', vano=80, angulo=8))   # «hasta 80 m» incluye los 80
        self.assertNotIn('MIN-3CP', ids(fases=3, calibre='1/0', vano=81, angulo=8))
        self.assertEqual(len(ids(fases=3, calibre='1/0', vano=80)), len(set(ids(fases=3, calibre='1/0', vano=80))))
        self.assertNotIn('MIN-3CD', ids(fases=3, calibre='2', vano=80, angulo=60))    # 30–60° es de 80 m en adelante
        self.assertIn('MIN-3CD', ids(fases=3, calibre='2', vano=81, angulo=60))
        self.assertIn('MIN-1CR', ids(fases=1, calibre='4/0', vano=60, funcion='terminal'))
        self.assertNotIn('MIN-1CR', ids(fases=1, calibre='266.8', vano=60, funcion='terminal'))   # máximo ACSR 4/0
        for i in ('I80-CR', 'L74-R'):                                                  # solo hasta 2 AWG
            self.assertIn(i, ids(fases=3, calibre='2', vano=60, funcion='terminal'))
            self.assertNotIn(i, ids(fases=3, calibre='1/0', vano=60, funcion='terminal'))
        self.assertTrue(all(x['funcion'] == 'terminal' for x in q.seleccionar(self.db, 3, '1/0', 50, funcion='terminal')))
        with self.assertRaises(q.Aviso):
            q.seleccionar(self.db, 3, '7', 50)

    def test_materiales_consolidados(self):
        r = {m['descripcion'][:22]: m['cantidad'] for m in q.materiales(self.db, ['3CP:5', '3CD:2'])['materiales']}
        self.assertEqual(r['Aislador espiga (pin),'], 5 * 3 + 2 * 3)

    def test_transformador(self):
        r = q.transformador(self.db, usuarios=40, estrato='C', alumbrado=1.2)
        self.assertAlmostEqual(r['demanda_diseno_kva'], (r['dmd_kw'] * 1.036 + 1.2) / 0.95, delta=0.02)
        self.assertEqual([(o['fases'], o['kva']) for o in r['opciones']], [(1, 75), (3, 75)])
        self.assertEqual(r['pararrayos']['kv_nominal'], 18)
        with self.assertRaises(q.Aviso):
            q.transformador(self.db, especiales=5000)
        self.assertGreater(q.demanda(self.db, 1000, 'C')[0], q.demanda(self.db, 500, 'C')[0])

    def test_conductor(self):
        r = q.conductor(self.db, kva=30, longitud=60, instalacion='preensamblada')
        self.assertEqual(r['elegidos'][0]['calibre'], '1/0')
        self.assertAlmostEqual(r['elegidos'][0]['caida_pct'], 30 * 60 / 785, places=2)
        self.assertTrue(q.conductor(self.db, kva=800, longitud=6, red='primaria', material='ACSR')['avisos'])

    def test_poste_reproduce_la_tabla_A3_de_1974(self):
        """Cuatro ACSR a 10 kg/mm² de sección total dan la columna «poste» de la tabla A-3 con menos de 1,5 % de diferencia."""
        for t, a in (('R', None), ('AR', 60), ('ARR', 90), ('P', 20)):
            f = self.db.execute("SELECT carga_poste_kg, tiro_tensor_kg FROM tensores_carga WHERE tipo_1974 = ? AND calibre = '4' AND angulo IS ?", (t, a)).fetchone()
            r = q.poste(self.db, '4', 4, 50, a or 0, terminal=a is None, tension=10, viento=0)
            self.assertAlmostEqual(r['fuerza_punta_kg'], f[0], delta=0.015 * f[0], msg=t)
            self.assertAlmostEqual(r['tensor']['tiro_kg'], f[1], delta=0.02 * f[1], msg=t)

    def test_requisitos(self):
        self.assertEqual([r['requisito'] for r in q.ficha(self.db, '3CD')['requisitos']], ['tensor'])
        s = lambda a: {x['id']: [r['requisito'] for r in x['requisitos']] for x in q.seleccionar(self.db, 3, '1/0', 60, a)}['MIN-3CP']
        self.assertEqual(s(0), [])
        self.assertIn('tensor', s(5))
        # Toda estructura de ángulo, terminal o doble retención de la EEQ y del Ministerio pide tensor en su lámina.
        self.assertEqual([r[0] for r in self.db.execute('''SELECT id FROM estructuras e WHERE nivel = 'MT' AND fuente IN ('MINISTERIO', 'EEQ') AND funcion IN ('angulo', 'terminal', 'doble_retencion')
            AND NOT EXISTS (SELECT 1 FROM requisitos r WHERE r.estructura_id = e.id AND requisito = 'tensor')''')], ['MIN-3BA', 'MIN-3BD'])

    def test_solo_lectura(self):
        with tempfile.TemporaryDirectory() as d:
            for s in (f"ATTACH '{d}/a.db' AS x", f"VACUUM INTO '{d}/b.db'"):
                with self.assertRaises(sqlite3.Error):
                    q.filas(self.db, s)
            self.assertEqual(list(Path(d).iterdir()), [])
        with self.assertRaises(sqlite3.OperationalError):
            q.filas(self.db, 'DELETE FROM estructuras')

    def test_rapidez(self):
        t = time.perf_counter()
        for _ in range(20):
            q.buscar(self.db, 'aislador'), q.ficha(self.db, '3CD'), q.seleccionar(self.db, 3, '1/0', 70, 5)
        self.assertLess((time.perf_counter() - t) / 60, 0.05)

    def test_linea_de_comandos(self):
        for a in (['buscar', 'cruceta'], ['ficha', '3VD'], ['ficha', '1PD4'], ['ficha', 'HS'], ['seleccionar', '--vano', '60'], ['materiales', '3CP:2', '1PP3'], ['despiece', '3CD'], ['transformador', '--usuarios', '30'],
                  ['conductor', '--kva', '20', '--longitud', '80'], ['poste', '--angulo', '30'], ['equivalencia', 'CP2'], ['descifrar', 'SPT-3S100_125R'], ['sql', 'SELECT 1 AS uno'],
                  ['soterrada', '--kva', '60', '--longitud', '45'], ['zanja', '2x3B', '--longitud', '45'], ['ducto', '4/0'], ['pozo', '--medio-voltaje'], ['unidad', 'EU0-0PC'], ['unidad', 'TUV-3P75'], ['reglas', 'pozos'],
                  ['camara', 'subterranea', '--ancho', '150', '--profundidad', '100', '--celda-profundidad', '90']):
            for extra in ([], ['--json']):
                s = io.StringIO()
                with contextlib.redirect_stdout(s):
                    self.assertEqual(q.main(a + extra), 0, a)
                self.assertTrue(s.getvalue().strip(), a)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(q.main(['ficha', 'ZZZ']), 1)


if __name__ == '__main__':
    unittest.main()
