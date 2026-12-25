#!/usr/bin/env python3
"""Consultas y dimensionamiento sobre inecel.db. Solo usa la biblioteca estándar.

    python3 normas/consulta.py buscar aislador suspension
    python3 normas/consulta.py ficha 3CP
    python3 normas/consulta.py seleccionar --fases 3 --calibre 1/0 --vano 70 --angulo 15
    python3 normas/consulta.py transformador --usuarios 40 --estrato C --alumbrado 1.2
    python3 normas/consulta.py conductor --kva 45 --longitud 120
    python3 normas/consulta.py poste --calibre 1/0 --conductores 4 --vano 60 --angulo 20

Redes soterradas:

    python3 normas/consulta.py soterrada --kva 60 --longitud 45 --circuitos 2
    python3 normas/consulta.py zanja 2x3B --lugar acera --longitud 45
    python3 normas/consulta.py unidad EU0-0PC

Añada --json a cualquier consulta para obtener datos en vez de texto.
Los resultados son un predimensionamiento: los revisa y firma un profesional.
"""
import argparse
import json
import math
import re
import sqlite3
import sys

try:
    from .base import Aviso, abrir, enlace, filas
    from . import soterradas as sot
except ImportError:
    from base import Aviso, abrir, enlace, filas
    import soterradas as sot

CALIBRES = ['4', '2', '1/0', '2/0', '3/0', '4/0', '266.8', '336.4']
FUENTES = ['MINISTERIO', 'EEQ', 'INECEL-1980', 'INECEL-1974-LINEAS', 'INECEL-1974-REDES']
CABLE_KGF = 3155      # cable de acero 3/8", carga mínima de rotura (EEQ, sección A-20, pág. 15)


# --- catálogo -----------------------------------------------------------------
def buscar(db, texto, limite=15, tipo=None):
    pal = re.findall(r'\w+', texto)
    if not pal:
        raise Aviso('Escriba al menos una palabra.')
    q = ' '.join(f'"{p}"*' for p in pal)
    return filas(db, """SELECT tipo, clave, titulo, snippet(buscador, 3, '', '', '…', 14) AS texto FROM buscador
        WHERE buscador MATCH ? AND (? IS NULL OR tipo = ?)
        ORDER BY bm25(buscador, 0, 0, 5, 1) + CASE tipo WHEN 'documento' THEN 3 ELSE 0 END LIMIT ?""", q, tipo, tipo, limite)


def resolver(db, codigo):
    """3CP, ESV-3CP, EST-3CP, MIN-3CP o un código histórico (CP, HS…)."""
    c = codigo.strip().upper()
    corto = re.sub(r'^(ES[VTDE]|MIN)-', '', c)
    r = filas(db, 'SELECT * FROM estructuras WHERE id = ?', c) or \
        filas(db, "SELECT * FROM estructuras WHERE codigo = ? ORDER BY CASE fuente WHEN 'MINISTERIO' THEN 0 WHEN 'EEQ' THEN 1 WHEN 'INECEL-1980' THEN 2 ELSE 3 END", corto)
    if not r:
        cerca = [x['codigo'] for x in filas(db, 'SELECT DISTINCT codigo FROM estructuras WHERE codigo LIKE ? LIMIT 8', f'%{corto[-2:]}%')]
        raise Aviso(f'No hay ninguna estructura «{codigo}».' + (f' Parecidas: {", ".join(cerca)}.' if cerca else ''))
    return r


def equivalencia(db, codigo):
    c = re.sub(r'^ES[VTDE]-', '', codigo.strip().upper())
    r = filas(db, 'SELECT * FROM equivalencias WHERE codigo_historico = ? OR codigo_ministerio = ?', c, c)
    if not r:
        raise Aviso(f'No hay equivalencia registrada para «{codigo}».')
    return r


def rangos(db, estructura_id):
    """Límites agrupados: junta los calibres que comparten vano y ángulo."""
    r = filas(db, """SELECT group_concat(calibre, ', ') AS calibres, kv, neutro, vano_min_m, vano_max_m, angulo_min, angulo_max, nota
        FROM limites WHERE estructura_id = ? GROUP BY kv, neutro, vano_min_m, vano_max_m, angulo_min, angulo_max, nota ORDER BY min(rowid)""", estructura_id)
    for x in r:
        if x['calibres']:
            x['calibres'] = ', '.join(sorted(x['calibres'].split(', '), key=CALIBRES.index))
    return r


def requisitos(db, estructura_id, angulo=None):
    """Lo que la lámina exige además (tensor, amortiguadores…). Con ángulo 0 omite lo que solo se pide en ángulo."""
    r = filas(db, 'SELECT requisito, condicion, texto, documento, pagina FROM requisitos WHERE estructura_id = ?', estructura_id)
    return [dict(x, enlace=enlace(db, x['documento'], x['pagina'])) for x in r if not (angulo == 0 and x['condicion'] == 'en ángulo')]


def lista(db, unidad, tipo='principal'):
    return filas(db, """SELECT l.referencia, m.descripcion, m.categoria, l.cantidad, l.unidad, l.nota FROM lista_materiales l
        JOIN materiales m ON m.id = l.material_id WHERE l.unidad_construccion = ? AND l.tipo = ? ORDER BY l.rowid""", unidad, tipo)


def ficha(db, codigo):
    e = resolver(db, codigo)[0]
    uc = e['unidad_construccion']
    if codigo.strip().upper().startswith('EST-') and e['unidad_13kv']:
        uc = e['unidad_13kv']
    e['unidad_construccion'] = uc
    e['geometria'] = json.loads(e['geometria']) if e['geometria'] else None
    e['enlace'] = enlace(db, e['documento'], e['pagina']) if e['documento'] else None
    e['limites'] = rangos(db, e['id'])
    e['requisitos'] = requisitos(db, e['id'])
    e['tambien_en'] = filas(db, 'SELECT id, fuente FROM estructuras WHERE codigo = ? AND id <> ?', e['codigo'], e['id'])
    e['equivalencias'] = filas(db, 'SELECT * FROM equivalencias WHERE codigo_historico = ? OR codigo_ministerio = ?', e['codigo'], e['codigo'])
    e['materiales'] = lista(db, uc) if uc else []
    e['sustitutivos'] = lista(db, uc, 'sustitutivo') if uc else []
    return e


def seleccionar(db, fases, calibre, vano, angulo=0, funcion='linea', kv='22', neutro=1, disposicion=None, fuente=None):
    if calibre not in CALIBRES:
        raise Aviso(f'Calibre no reconocido. Use uno de: {", ".join(CALIBRES)}.')
    fn = {'linea': ('paso', 'angulo', 'doble_retencion'), 'terminal': ('terminal',), 'retencion': ('doble_retencion',)}[funcion]
    r = filas(db, f"""SELECT e.id, e.codigo, e.fuente, e.nombre, e.funcion, e.disposicion, e.poste_kg, l.vano_min_m, l.vano_max_m, l.limitado_por,
          l.angulo_min, l.angulo_max, l.nota, d.url || coalesce('#page=' || l.pagina, '') AS enlace
        FROM limites l JOIN estructuras e ON e.id = l.estructura_id JOIN documentos d ON d.id = l.documento
        WHERE e.nivel = 'MT' AND e.fases = ? AND l.calibre = ? AND (l.kv IS NULL OR l.kv = ?) AND (l.neutro IS NULL OR l.neutro = ?)
          AND ? >= l.vano_min_m AND (l.vano_max_m IS NULL OR ? <= l.vano_max_m)
          -- «hasta 80 m» incluye los 80: en el borde manda el primer rango, aunque su ángulo no sirva
          AND NOT EXISTS (SELECT 1 FROM limites b WHERE b.estructura_id = l.estructura_id AND b.calibre = l.calibre AND b.kv IS l.kv
            AND b.neutro IS l.neutro AND l.vano_min_m > 0 AND l.vano_min_m = ? AND b.vano_max_m = l.vano_min_m)
          AND (e.funcion = 'terminal' OR l.angulo_min IS NULL OR ? BETWEEN l.angulo_min AND l.angulo_max)
          AND e.funcion IN ({','.join('?' * len(fn))}) AND (? IS NULL OR e.disposicion = ?) AND (? IS NULL OR e.fuente = ?)""",
        fases, calibre, kv, neutro, vano, vano, vano, angulo, *fn, disposicion, disposicion, fuente, fuente)
    of, od = 'paso angulo doble_retencion terminal'.split(), 'centrada semicentrada volado bandera dos_postes tres_postes doble_circuito'.split()
    for x in r:
        x['requisitos'] = [q for q in requisitos(db, x['id'], angulo if funcion == 'linea' else None) if q['requisito'] != 'amortiguadores' or vano >= 300]
    return sorted(r, key=lambda x: (FUENTES.index(x['fuente']), of.index(x['funcion']), od.index(x['disposicion'])))


def materiales(db, items):
    """items: ['3CP:5', 'ESD-1PP3:12', 'TRT-1A-R']. Devuelve la lista consolidada."""
    total, detalle = {}, []
    for it in items:
        cod, _, n = it.partition(':')
        try:
            n = float((n or '1').replace(',', '.'))
        except ValueError:
            raise Aviso(f'Cantidad no válida en «{it}».')
        c = cod.strip().upper()
        u = db.execute('SELECT DISTINCT unidad_construccion FROM lista_materiales WHERE upper(unidad_construccion) = ?', (c,)).fetchone()
        uc = u[0] if u else resolver(db, c)[0]['unidad_construccion']
        ls = lista(db, uc) if uc else []
        if not ls:
            raise Aviso(f'«{cod}» no tiene lista de materiales. Las listas son del catálogo del Ministerio.')
        detalle.append({'unidad': uc, 'cantidad': n})
        for m in ls:
            t = total.setdefault((m['descripcion'], m['unidad']), dict(categoria=m['categoria'], descripcion=m['descripcion'], unidad=m['unidad'], cantidad=0, nota=None))
            if m['cantidad'] is None:
                t['nota'] = 'cantidad según ' + (m['nota'] or 'la lámina')
            else:
                t['cantidad'] += m['cantidad'] * n
    return {'unidades': detalle, 'materiales': sorted(total.values(), key=lambda t: (t['categoria'], t['descripcion']))}


def despiece(db, codigo):
    e = next((x for x in resolver(db, codigo) if x['fuente'] == 'MINISTERIO'), None)
    r = e and filas(db, """SELECT p.*, m.descripcion FROM despiece p LEFT JOIN materiales m ON m.id = p.material_id WHERE estructura_id = ? ORDER BY z_mm DESC, nombre""", e['id'])
    if not r:
        raise Aviso(f'«{codigo}» no tiene despiece 3D. Lo tienen las 49 estructuras del Ministerio.')
    for x in r:
        x['parametros'] = json.loads(x['parametros']) if x['parametros'] else {}
        x['eje_x'], x['eje_z'] = ([float(v) for v in x[k].split()] for k in ('eje_x', 'eje_z'))
    return r


def descifrar(db, codigo):
    """Explica un código de unidad de propiedad: TRT-1A37,5, SPT-3S100_125R, ESV-3CA1,5…"""
    T = lambda campo, k: (filas(db, 'SELECT significado FROM codigos WHERE campo = ? AND codigo = ?', campo, k) or [{'significado': None}])[0]['significado']
    m = re.fullmatch(r'([A-Z]{2})([CEDUSTVR0O])-([\dO])([A-Z])([A-Z]?)(.*)', codigo.strip().upper().replace(' ', ''))
    if not m or not T('grupo', m[1]):
        raise Aviso(f'«{codigo}» no sigue la regla GRUPO+VOLTAJE-FASES+TIPO, por ejemplo ESV-3CP o TRT-1A37,5.')
    g, v, n, a, b, resto = m.groups()
    r = [(g, 'Grupo', T('grupo', g)), (v, 'Voltaje', T('voltaje', '0' if v == 'O' else v))]
    if g == 'ES':
        bv = v in 'CDU' or (v == 'E' and T('disposicion_bt', a))
        r += [(n, 'Vías' if bv else 'Fases', n), (a, 'Disposición', T('disposicion_bt' if bv else 'disposicion_mt', a)), (b, 'Función', T('funcion', b))]
        if resto:
            r.append((resto, 'Conductores' if bv and a == 'P' else 'Complemento', resto))
    elif g == 'PO':
        r += [(a, 'Material', T('poste_material', a)), (b, 'Forma', T('poste_forma', b)), (resto, 'Altura (m) y rotura (kg)', resto.replace('_', ' m, ') + ' kg' if '_' in resto else resto + ' m')]
    elif g == 'TA':
        r.append((a + b, 'Tipo de tensor', T('tensor', a + b)))
    else:
        campo = {'TR': 'transformador', 'SP': 'seccionamiento', 'CO': 'conductor', 'AC': 'conductor', 'EC': 'compensacion'}.get(g)
        if n not in '0O':
            r.append((n, 'Fases', n))
        r.append((a, 'Tipo', T(campo, a) if campo else 'vea la Sección 1 del catálogo'))
        if b + resto:
            r.append((b + resto, 'Potencia (kVA)' if g == 'TR' else 'Detalle', b + resto))
    return [{'parte': p, 'campo': c, 'significado': s or 'no consta en la regla'} for p, c, s in r]


# --- dimensionamiento eléctrico -------------------------------------------------
def demanda(db, usuarios, estrato):
    """Demanda máxima diversificada en kW (EEQ, tabla A-11.03_1); interpola entre filas y sobre 500 usa DMD = M·N."""
    e = filas(db, 'SELECT * FROM estratos WHERE estrato = ?', estrato.upper())
    if not e:
        raise Aviso('Estrato no válido. Use E, D, C, B, A o A1.')
    if usuarios < 1:
        raise Aviso('Hace falta al menos un usuario.')
    t = filas(db, 'SELECT usuarios, dmd_kw, pagina FROM demanda_diversificada WHERE estrato = ? ORDER BY usuarios', estrato.upper())
    tabla = 'tabla A-11.03_1'
    f = 1.0
    if usuarios > t[-1]['usuarios']:
        t = filas(db, 'SELECT usuarios, factor_m AS dmd_kw, pagina FROM factor_m ORDER BY usuarios')
        f, tabla = e[0]['factor_n'], 'apéndice A-11-B, DMD = M·N'
        if usuarios > t[-1]['usuarios']:
            raise Aviso(f'La norma llega a {t[-1]["usuarios"]} usuarios.')
    a = max((x for x in t if x['usuarios'] <= usuarios), key=lambda x: x['usuarios'])
    b = min((x for x in t if x['usuarios'] >= usuarios), key=lambda x: x['usuarios'])
    k = 0 if a is b else (usuarios - a['usuarios']) / (b['usuarios'] - a['usuarios'])
    return f * (a['dmd_kw'] + k * (b['dmd_kw'] - a['dmd_kw'])), tabla, a['pagina']


def transformador(db, usuarios=0, estrato='C', alumbrado=0, especiales=0, kv='22.8', fases=None, tipo='convencional', edificio=False):
    dmd, tabla, pag = demanda(db, usuarios, estrato) if usuarios else (0, None, None)
    dpt = dmd * (0.01 if edificio else 0.036)
    dd = (dmd + (0 if edificio else alumbrado) + dpt) / 0.95
    kva = dd + especiales
    if kva <= 0:
        raise Aviso('Indique usuarios o cargas especiales.')
    op = filas(db, 'SELECT fases, kva FROM transformadores WHERE tipo = ? AND kv = ? AND kva >= ? AND (? IS NULL OR fases = ?) ORDER BY fases, kva', tipo, kv, kva, fases, fases)
    r = dict(dmd_kw=round(dmd, 2), perdidas_kw=round(dpt, 2), alumbrado_kw=alumbrado, demanda_diseno_kva=round(dd, 2), especiales_kva=especiales,
             kva_requerido=round(kva, 2), fuente_demanda=tabla, opciones=[])
    for f in sorted({o['fases'] for o in op}):
        q = next(o['kva'] for o in op if o['fases'] == f)
        r['opciones'].append(dict(
            tipo=tipo, fases=f, kva=q, carga_pct=round(100 * kva / q, 1),
            proteccion=filas(db, 'SELECT lado, capacetas, corriente_nominal_a, fusible_a, tipo FROM fusibles_transformador WHERE fases = ? AND kva = ? AND (lado = ? OR kv = ?)', f, q, 'secundario', kv),
            conexion=(filas(db, 'SELECT cobre_ttu, ampacidad_a FROM conexion_transformador WHERE fases = ? AND kva = ?', f, q) or [None])[0]))
    if not r['opciones']:
        m = db.execute('SELECT max(kva) FROM transformadores WHERE tipo = ? AND kv = ?', (tipo, kv)).fetchone()[0]
        raise Aviso(f'Se necesitan {kva:.1f} kVA y el mayor {tipo} de la norma a {kv} kV es de {m:g} kVA: reparta la carga.' if m else f'La norma no lista transformadores «{tipo}» a {kv} kV.')
    r['pararrayos'] = (filas(db, 'SELECT * FROM pararrayos WHERE kv_sistema = ?', kv) or [None])[0]
    D = 'eeq-parte-a-seccion-a-%s-2024-10-18-signed'
    r['fuentes'] = [enlace(db, D % 11, pag or 15), enlace(db, D % 12, 16), enlace(db, D % 13, 21)]
    return r


def conductor(db, kva, longitud, red='secundaria', fases=3, kv=None, instalacion=None, material=None, limite=None, zona='urbana', taps=0):
    """longitud en m (secundaria) o km (primaria), con toda la carga en el extremo."""
    if kva <= 0 or longitud <= 0:
        raise Aviso('La carga y la longitud deben ser mayores que cero.')
    kv = kv or ({3: '0.22', 1: '0.24'}[fases] if red == 'secundaria' else '22.8')
    if limite is None:
        limite = db.execute('SELECT limite_pct FROM caida_admisible WHERE red = ? AND zona = ? AND cambiador_de_taps = ?', (red, zona, taps)).fetchone()[0]
    t = filas(db, """SELECT c.*, d.url || '#page=' || c.pagina AS enlace FROM capacidad_1pct c JOIN documentos d ON d.id = c.documento
        WHERE red = ? AND fases = ? AND kv = ? AND (? IS NULL OR instalacion LIKE '%' || ? || '%') AND (? IS NULL OR material LIKE '%' || ? || '%')
        ORDER BY instalacion, material, seccion_mm2""", red, fases, kv, instalacion, instalacion, material, material)
    if not t:
        raise Aviso('La norma no tiene tabla para esa combinación de red, voltaje, fases, instalación y material.')
    i = kva / ((3 ** 0.5 if fases == 3 else 1) * float(kv) / (3 ** 0.5 if fases == 1 and red == 'primaria' else 1))
    out = []
    for x in t:
        amp = db.execute("""SELECT corriente_a FROM limite_termico WHERE red = ? AND calibre = ? AND substr(?, 1, 2) = material
            AND instalacion = CASE ? WHEN 'banco de ductos' THEN '3 ductos' ELSE ? END""", (red, x['calibre'], x['material'], x['instalacion'], x['instalacion'])).fetchone()
        if amp is None and x['material'] == 'ACSR':
            amp = db.execute('SELECT corriente_a FROM conductores WHERE calibre = ?', (x['calibre'],)).fetchone()
        dv = kva * longitud / x['kva_longitud']
        a = amp[0] if amp else None
        out.append(dict(instalacion=x['instalacion'], material=x['material'], calibre=x['calibre'], seccion_mm2=x['seccion_mm2'], caida_pct=round(dv, 2),
                        corriente_admisible_a=a, cumple=dv <= limite and (a is None or i <= a), enlace=x['enlace']))
    # Los conductores de un solo cable por ducto no siguen el orden: se elige la menor sección que cumple.
    menor = {}
    for x in out:
        if x['cumple']:
            menor.setdefault((x['instalacion'], x['material']), x)
    return dict(red=red, kv=kv, fases=fases, kva=kva, longitud=longitud, corriente_a=round(i, 1), limite_pct=limite, elegidos=list(menor.values()), tabla=out,
                avisos=[f'{x["material"]} {x["calibre"]}: la EEQ pide 1/0 AWG como mínimo en redes aéreas (sección A-12, pág. 10)' for x in menor.values()
                        if 'aérea' in x['instalacion'] and x['calibre'] in ('4', '2')])


# --- redes soterradas -----------------------------------------------------------
zanja, ducto, pozo, camara, unidad, reglas = sot.zanja, sot.ducto, sot.pozo, sot.camara, sot.unidad, sot.reglas


def soterrada(db, kva, longitud, red='secundaria', kv=None, material='Al', circuitos=1, reserva=1, lugar='acera', trafico=None, limite=None):
    """Un tramo completo: cable, ductos, zanja y pozos. kva es por circuito trifásico; longitud, en m."""
    nivel = 'BV' if red == 'secundaria' else 'MV'
    c = conductor(db, kva, longitud if nivel == 'BV' else longitud / 1000, red, 3, kv, '1 ducto' if circuitos == 1 else 'banco de ductos', material, limite)
    sirve = {x['calibre'] for x in filas(db, 'SELECT calibre FROM soterradas_cables WHERE nivel = ? AND material = ?', nivel, material)}
    if nivel == 'BV':
        sirve -= {'6', '8'}                    # tabla A-15.01_1: desde 4 AWG
    e = next((x for x in c['tabla'] if x['cumple'] and x['calibre'] in sirve and x['corriente_admisible_a']), None)
    if e is None:
        raise Aviso(f'Ningún cable {material} de la norma sirve para {c["corriente_a"]} A en {longitud:g} m: acorte el tramo o baje los kVA por circuito.')
    r = sot.proyecto(db, e, nivel, material, longitud, circuitos, reserva, lugar, trafico)
    return dict(red=red, kv=c['kv'], kva_por_circuito=kva, circuitos=circuitos, longitud_m=longitud, corriente_a=c['corriente_a'], limite_caida_pct=c['limite_pct'],
                cable=dict(material=material, calibre=e['calibre'], caida_pct=e['caida_pct'], corriente_admisible_a=e['corriente_admisible_a']), **r,
                fuentes=sorted({e['enlace'], *r['ducto']['fuentes'], *r['zanja']['fuentes'], *r['pozo']['fuentes']}))


# --- dimensionamiento mecánico --------------------------------------------------
def poste(db, calibre, conductores=4, vano=50, angulo=0, altura=12, terminal=False, tension=11.0, viento=44.0, angulo_tensor=45, d_punta=0.16, conicidad=0.015):
    """Fuerza horizontal en la punta y poste o tensor que la resiste. Hipótesis de INECEL-UNEPER 1980 (pág. 31)."""
    c = filas(db, 'SELECT * FROM conductores WHERE calibre = ?', calibre)
    if not c:
        raise Aviso('Solo hay datos mecánicos de ACSR 6, 4, 2, 1/0, 2/0, 3/0 y 4/0 AWG.')
    if not (0 <= angulo <= 90 and vano > 0 and conductores > 0 and 0 < angulo_tensor < 90 and tension > 0):
        raise Aviso('Revise los datos: ángulo de 0 a 90°, vano, conductores y tensión mayores que cero.')
    c = c[0]
    T = tension * c['seccion_total_mm2']
    h = altura - (altura / 10 + 0.5)
    fv = 0 if terminal else conductores * viento * c['diametro_mm'] / 1000 * vano * math.cos(math.radians(angulo / 2))
    fa = conductores * T * (1 if terminal else 2 * math.sin(math.radians(angulo / 2)))
    fp = viento * (d_punta * h ** 2 / 2 + conicidad * h ** 3 / 6) / (h - 0.2)
    H = fv + fa + fp
    ps = filas(db, 'SELECT * FROM postes WHERE altura_m = ? ORDER BY rotura_kg, material DESC', altura)
    if not ps:
        raise Aviso('La norma lista postes de 10, 12 y 14 m.')
    for p in ps:
        p['util_kg'] = p['rotura_kg'] / p['factor_seguridad']
        p['cumple_sin_tensor'] = H <= p['util_kg']
    tiro = H / math.sin(math.radians(angulo_tensor))
    return dict(conductor=c['clave'], tension_conductor_kg=round(T), viento_conductores_kg=round(fv), angulo_o_terminal_kg=round(fa), viento_poste_kg=round(fp),
                fuerza_punta_kg=round(H), rotura_minima_kg=round(2 * H), empotramiento_m=round(altura / 10 + 0.5, 2), postes=ps,
                tensor=dict(angulo_con_poste=angulo_tensor, tiro_kg=round(tiro), cables_3_8=math.ceil(2 * tiro / CABLE_KGF), factor_seguridad=2),
                supuestos=[f'Tensión del conductor: {tension:g} kg/mm² por sección total', f'Viento: {viento:g} kg/m²',
                           f'Todas las fuerzas aplicadas a 20 cm de la punta (del lado seguro)', f'Poste de {d_punta * 100:g} cm en la punta y {conicidad * 100:g} cm/m de conicidad (supuesto)'],
                fuentes=[enlace(db, 'epn-6139', 31), enlace(db, 'eeq-seccion-c-i-2024-10-18-signed', 8), enlace(db, 'eeq-parte-a-seccion-a-20-2024-10-18-signed', 15)])


# --- salida ---------------------------------------------------------------------
def n(v, d=1):
    return '' if v is None else (f'{v:,.{d}f}'.rstrip('0').rstrip('.') if d else f'{v:,.0f}').replace(',', ' ').replace('.', ',') if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def tabla(rs, cols):
    if not rs:
        return
    g = [[t for _, t in cols]] + [['sí' if r[k] is True else 'no' if r[k] is False else n(r[k], 2) for k, _ in cols] for r in rs]
    w = [min(76, max(len(x[i]) for x in g)) for i in range(len(cols))]
    for j, x in enumerate(g):
        print('  ' + '  '.join(v[:76].ljust(w[i]) for i, v in enumerate(x)).rstrip())
        if j == 0:
            print('  ' + '  '.join('-' * v for v in w))


def rango(l):
    v = f'{n(l["vano_min_m"])}–{n(l["vano_max_m"])} m' if l['vano_max_m'] and l['vano_min_m'] else f'hasta {n(l["vano_max_m"])} m' if l['vano_max_m'] else f'desde {n(l["vano_min_m"])} m' if l['vano_min_m'] else 'sin vano máximo'
    return v + ('' if l['angulo_max'] is None else f', {n(l["angulo_min"])}–{n(l["angulo_max"])}°')


def mostrar(cmd, r):
    if cmd == 'buscar':
        for x in r:
            print(f'  [{x["tipo"]}] {x["clave"]}  {x["titulo"]}\n      {x["texto"]}')
    elif cmd == 'ficha':
        print(f'{r["unidad_construccion"] or r["codigo"]}  {r["nombre"]}  ({r["fuente"]})')
        print(f'  Lámina: {r["enlace"] or "no disponible"}')
        if r['nota']:
            print(f'  Nota: {r["nota"]}')
        for l in r['limites']:
            ex = ' · '.join(x for x in (f'{l["kv"]} kV' if l['kv'] else '', '' if l['neutro'] is None else 'con neutro' if l['neutro'] else 'sin neutro', l['nota'] or '') if x)
            print(f'  {l["calibres"] or "todos los calibres"}: {rango(l)}' + (f' ({ex})' if ex else ''))
        for q in r['requisitos']:
            print(f'  Exige {q["requisito"]} ({q["condicion"]}): {q["texto"]}')
        for q in r['equivalencias']:
            print(f'  Equivalencia: {q["codigo_historico"]} = {q["codigo_ministerio"]}')
        if r['tambien_en']:
            print('  También en: ' + ', '.join(x['id'] for x in r['tambien_en']))
        print()
        tabla(r['materiales'], [('referencia', 'Ref'), ('cantidad', 'Cant'), ('unidad', 'Un'), ('descripcion', 'Material')])
    elif cmd == 'seleccionar':
        if not r:
            print('  Ninguna estructura cumple. Pruebe otro vano, calibre o función.')
        for x in r:
            print(f'  {x["id"]:9} {x["nombre"]}: {rango(x)}' + (f', poste de {x["poste_kg"]} kg' if x['poste_kg'] else '') + (f'. {x["nota"]}' if x['nota'] else '') +
                  (f'. Exige: {", ".join(q["requisito"] for q in x["requisitos"])}' if x['requisitos'] else '') + f'\n            {x["enlace"]}')
    elif cmd == 'materiales':
        print('  ' + ', '.join(f'{n(u["cantidad"])} × {u["unidad"]}' for u in r['unidades']))
        tabla(r['materiales'], [('categoria', 'Categoría'), ('cantidad', 'Cant'), ('unidad', 'Un'), ('descripcion', 'Material')])
    elif cmd == 'despiece':
        tabla([dict(x, nota=x['descripcion'] or '(referencia)') for x in r], [('nombre', 'Pieza'), ('x_mm', 'X mm'), ('y_mm', 'Y mm'), ('z_mm', 'Z mm'), ('nota', 'Material')])
    elif cmd == 'transformador':
        print(f'  Demanda diversificada: {n(r["dmd_kw"], 2)} kW · demanda de diseño: {n(r["demanda_diseno_kva"], 2)} kVA · requerido: {n(r["kva_requerido"], 2)} kVA')
        for o in r['opciones']:
            print(f'\n  {n(o["kva"])} kVA, {o["fases"]} fase(s), {o["tipo"]}: cargado al {n(o["carga_pct"])} %')
            for p in o['proteccion']:
                cc = f', {p["capacetas"]} capaceta(s)' if p['capacetas'] else ''
                print(f'    {p["lado"]}{cc}: {n(p["corriente_nominal_a"], 2)} A → {p["tipo"]}' + (f' {n(p["fusible_a"])} A' if p['fusible_a'] else ''))
            if o['conexion']:
                print(f'    conexión a la red: Cu TTU {o["conexion"]["cobre_ttu"]} AWG ({n(o["conexion"]["ampacidad_a"])} A)')
        if r['pararrayos']:
            print(f'\n  Pararrayos: {n(r["pararrayos"]["kv_nominal"])} kV, MCOV {n(r["pararrayos"]["mcov_kv"])} kV')
        print('  Fuentes: ' + '\n           '.join(r['fuentes']))
    elif cmd == 'conductor':
        print(f'  Corriente: {n(r["corriente_a"])} A · caída máxima: {n(r["limite_pct"])} %')
        for x in r['elegidos']:
            print(f'  → {x["material"]}, {x["instalacion"]}: {x["calibre"]} con {n(x["caida_pct"], 2)} %')
        if not r['elegidos']:
            print('  Ningún calibre de la norma cumple: acorte el circuito o reparta la carga.')
        for x in r['avisos']:
            print(f'  Aviso: {x}')
        print()
        tabla(r['tabla'], [('instalacion', 'Instalación'), ('material', 'Material'), ('calibre', 'Calibre'), ('caida_pct', 'ΔV %'), ('corriente_admisible_a', 'I máx A'), ('cumple', 'Cumple')])
    elif cmd == 'poste':
        print(f'  {r["conductor"]}: {r["tension_conductor_kg"]} kg por conductor')
        print(f'  Viento en conductores {r["viento_conductores_kg"]} + ángulo o terminal {r["angulo_o_terminal_kg"]} + viento en poste {r["viento_poste_kg"]} = {r["fuerza_punta_kg"]} kg en la punta')
        print(f'  Rotura mínima sin tensor (factor 2): {r["rotura_minima_kg"]} kg · empotramiento {n(r["empotramiento_m"], 2)} m')
        tabla(r['postes'], [('codigo_eeq', 'Código'), ('material', 'Material'), ('altura_m', 'Altura'), ('rotura_kg', 'Rotura kg'), ('util_kg', 'Útil kg'), ('cumple_sin_tensor', 'Sin tensor')])
        t = r['tensor']
        print(f'  Con tensor a {n(t["angulo_con_poste"])}°: tiro {t["tiro_kg"]} kg → {t["cables_3_8"]} cable(s) de 3/8″ (factor 2)')
        print('  Supuestos: ' + '. '.join(r['supuestos']) + '.\n  Fuentes: ' + '\n           '.join(r['fuentes']))
    elif cmd in ('zanja', 'ducto', 'pozo', 'camara', 'unidad', 'reglas', 'soterrada'):
        mostrar_soterrada(cmd, r)
    elif r:
        tabla(r, [(k, k) for k in r[0]])
    else:
        print('  Sin resultados.')


def mostrar_soterrada(cmd, r):
    if cmd == 'reglas':
        tema = None
        for x in r:
            if x['tema'] != tema:
                tema = x['tema']
                print(f'\n  {tema}')
            print(f'    [{x["fuente"]} {x["articulo"] or ""}'.rstrip() + (f', pág. {x["pagina"]}' if x['pagina'] else '') + f'] {x["texto"]}')
        return
    if cmd == 'unidad':
        print(f'  {r.get("codigo") or r["unidad"]}  {r["descripcion"]}' + (f' ({r["codigo_up"]})' if r['codigo_up'] else '') + f'\n  {r["enlace"]}\n')
        tabla([dict(x, cantidad='según diseño' if x['cantidad'] is None else n(x['cantidad'], 4)) for x in r['materiales']], [('tipo', 'Tipo'), ('referencia', 'Ref'), ('cantidad', 'Cant'), ('medida', 'Un'), ('descripcion', 'Material')])
        return
    z = r if cmd == 'zanja' else r.get('zanja')
    d = r if cmd == 'ducto' else r.get('ducto') if cmd == 'soterrada' else None
    p = r if cmd == 'pozo' else r.get('pozo')
    if cmd == 'soterrada':
        c = r['cable']
        print(f'  Cable: {c["material"]} {c["calibre"]}, {n(r["corriente_a"])} A de {n(c["corriente_admisible_a"])} A · caída {n(c["caida_pct"], 2)} % de {n(r["limite_caida_pct"])} % · {n(r["cable_m"])} m en total')
    if d:
        print(f'  Ducto: {d["ducto_mm"]} mm con {d["conductores"]} cable(s) por ducto' + (f', ocupado al {n(d["ocupacion_pct"])} % (máx. {d["limite_pct"]} %)' if d['ocupacion_pct'] else ''))
        if d.get('radio_curvatura_mm'):
            print(f'  Radio de curvatura: {d["radio_curvatura_mm"]["EEASA"]} mm (EEASA) · {d["radio_curvatura_mm"]["NEC"]} mm (NEC)')
    if z:
        print(f'  Banco: {z["configuracion"]} en {z["lugar"]}' + (f' = {z["unidad"]}' if z['unidad'] else '') + f' · {z["total_ductos"]} ductos' + (f', {r["ductos_libres"]} libre(s)' if cmd == 'soterrada' else ''))
        print(f'  Zanja: {n(z["ancho_m"], 2)} m de ancho × {n(z["profundidad_m"], 2)} m de profundidad ({n(z["sobre_ductos_m"])} m sobre los ductos) · {z["cintas"]} cinta(s)')
        print(f'  En {n(z["longitud_m"])} m: excavación {n(z["excavacion_m3"], 2)} m³ · arena {n(z["arena_m3"], 2)} m³ · relleno y acabado {n(z["relleno_y_acabado_m3"], 2)} m³ · {z["planos_de_separadores"]} planos de separadores')
    if p:
        print('  Pozo' + (f's: {r["pozos"]} de' if cmd == 'soterrada' else ':') + f' tipo {p["tipo"]}, {n(p["largo_m"], 2)} × {n(p["ancho_m"], 2)} × {n(p["profundidad_m"], 2)} m · tapa: {p["tapa"]}, {p["carga_tapa_kn"]} kN')
    if cmd == 'camara':
        print(f'  Interior: {n(r["ancho_cm"])} de ancho × {n(r["profundidad_cm"])} de profundidad × {n(r["alto_cm"])} cm de alto')
        for e, x in r['partes'].items():
            print(f'    {e}: ' + ' + '.join(f'{n(y["cm"])} ({y["concepto"].lower()})' for y in x))
        print(f'  Ventilación: {n(r["ventilacion_m2"], 2)} m² netos, dos ventanas de {n(r["ventanas"][0], 2)} × {n(r["ventanas"][1], 2)} m' + (f' · dos pozos de {n(r["pozos_ventilacion_m"][0], 2)} × {n(r["pozos_ventilacion_m"][1], 2)} m' if r.get('pozos_ventilacion_m') else ''))
        if r.get('por_perdidas_m2'):
            print(f'  Por pérdidas (Ministerio): entrada {n(r["por_perdidas_m2"]["entrada"], 2)} m², salida {n(r["por_perdidas_m2"]["salida"], 2)} m²')
    for x in r['avisos']:
        print(f'  Aviso: {x}')
    print('  Fuentes: ' + '\n           '.join(r['fuentes']))


def main(argv=None):
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument('--json', action='store_true', help='salida en JSON')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    P = lambda k, h: sp.add_parser(k, help=h, parents=[comun])
    p = P('buscar', 'busca en estructuras, materiales, códigos y 479 documentos')
    p.add_argument('texto', nargs='+'), p.add_argument('--tipo'), p.add_argument('--limite', type=int, default=15)
    for k, h in (('ficha', 'límites, materiales y enlaces de una estructura'), ('equivalencia', 'código INECEL ↔ Ministerio'), ('despiece', 'piezas con su posición en 3D'), ('descifrar', 'explica un código')):
        P(k, h).add_argument('codigo')
    p = P('seleccionar', 'estructuras que admiten un caso')
    p.add_argument('--fases', type=int, choices=(1, 3), default=3), p.add_argument('--calibre', default='1/0'), p.add_argument('--vano', type=float, required=True)
    p.add_argument('--angulo', type=float, default=0), p.add_argument('--funcion', choices=('linea', 'terminal', 'retencion'), default='linea')
    p.add_argument('--kv', choices=('13', '22', '34'), default='22'), p.add_argument('--sin-neutro', dest='neutro', action='store_const', const=0, default=1)
    p.add_argument('--disposicion'), p.add_argument('--fuente', choices=FUENTES)
    P('materiales', 'lista consolidada: 3CP:5 3CD:2 TRT-1A-R').add_argument('items', nargs='+')
    p = P('transformador', 'potencia, fusibles, conexión y pararrayos')
    p.add_argument('--usuarios', type=int, default=0), p.add_argument('--estrato', default='C'), p.add_argument('--alumbrado', type=float, default=0, help='kW')
    p.add_argument('--especiales', type=float, default=0, help='kVA'), p.add_argument('--kv', choices=('22.8', '13.2', '6.3'), default='22.8')
    p.add_argument('--fases', type=int, choices=(1, 3)), p.add_argument('--tipo', default='convencional', choices=('convencional', 'autoprotegido', 'pedestal', 'frente muerto')), p.add_argument('--edificio', action='store_true')
    p = P('conductor', 'calibre por caída de voltaje')
    p.add_argument('--kva', type=float, required=True), p.add_argument('--longitud', type=float, required=True, help='m en secundaria, km en primaria')
    p.add_argument('--red', choices=('secundaria', 'primaria'), default='secundaria'), p.add_argument('--fases', type=int, choices=(1, 3), default=3), p.add_argument('--kv', choices=('22.8', '13.2', '6.3'))
    p.add_argument('--instalacion'), p.add_argument('--material'), p.add_argument('--limite', type=float, help='%% (por defecto, el de la norma)')
    p.add_argument('--zona', choices=('urbana', 'rural'), default='urbana'), p.add_argument('--taps', action='store_const', const=1, default=0, help='subestación con cambiador bajo carga')
    p = P('poste', 'fuerza en la punta, poste y tensor')
    p.add_argument('--calibre', default='1/0'), p.add_argument('--conductores', type=int, default=4), p.add_argument('--vano', type=float, default=50), p.add_argument('--angulo', type=float, default=0)
    p.add_argument('--altura', type=int, default=12), p.add_argument('--terminal', action='store_true'), p.add_argument('--tension', type=float, default=11.0, help='kg/mm²')
    p.add_argument('--viento', type=float, default=44.0, help='kg/m²'), p.add_argument('--angulo-tensor', type=float, default=45)
    p = P('soterrada', 'tramo soterrado completo: cable, ductos, zanja y pozos')
    p.add_argument('--kva', type=float, required=True, help='por circuito trifásico'), p.add_argument('--longitud', type=float, required=True, help='m'), p.add_argument('--red', choices=('secundaria', 'primaria'), default='secundaria')
    p.add_argument('--kv', choices=('22.8', '13.2', '6.3')), p.add_argument('--material', choices=('Al', 'Cu'), default='Al'), p.add_argument('--circuitos', type=int, default=1)
    p.add_argument('--reserva', type=int, default=1, help='ductos libres'), p.add_argument('--limite', type=float, help='%% de caída')
    lug = lambda p, d: (p.add_argument('--lugar', choices=('acera', 'calzada'), default=d), p.add_argument('--trafico', choices=('ninguno', 'liviano', 'pesado')))
    lug(p, 'acera')
    p = P('zanja', 'medidas y volúmenes: zanja 2x3B')
    p.add_argument('configuracion'), p.add_argument('--longitud', type=float, default=1.0), lug(p, None)
    p = P('ducto', 'ducto y ocupación para un cable')
    p.add_argument('calibre'), p.add_argument('--nivel', choices=('MV', 'BV'), default='BV'), p.add_argument('--material', choices=('Al', 'Cu'), default='Al'), p.add_argument('--conductores', type=int)
    p.add_argument('--ducto', dest='ducto_mm', type=int, choices=(110, 160))
    p = P('pozo', 'pozo de revisión que corresponde')
    p.add_argument('--medio-voltaje', action='store_true'), p.add_argument('--configuracion', help='banco que llega: 2x3B'), p.add_argument('--cable-mm', type=float), lug(p, None)
    p = P('camara', 'medidas y ventilación de una cámara')
    p.add_argument('modelo', choices=('nivel-barrajes', 'nivel-celdas', 'subterranea')), p.add_argument('--kva', type=float, default=0)
    for k, h in (('ancho', 'del transformador, cm'), ('profundidad', 'del transformador, cm'), ('celda-profundidad', 'cm'), ('celda-alto', 'cm'), ('perdidas', 'W, para la fórmula del Ministerio'), ('altura', 'm entre aberturas')):
        p.add_argument('--' + k, type=float, help=h)
    P('unidad', 'banco, pozo, cámara o equipo soterrado: EU0-0PC, TUV-3P75').add_argument('codigo')
    P('reglas', 'reglas de redes soterradas por tema').add_argument('tema', nargs='?')
    P('sql', 'consulta SQL de solo lectura').add_argument('consulta')
    a = vars(ap.parse_args(argv))
    cmd, js = a.pop('cmd'), a.pop('json')
    db = None
    try:
        db = abrir()
        if cmd == 'buscar':
            a['texto'] = ' '.join(a['texto'])
        r = filas(db, a['consulta']) if cmd == 'sql' else globals()[cmd](db, **a)
    except (Aviso, sqlite3.Error) as e:
        print(f'consulta: {e}', file=sys.stderr)
        return 1
    finally:
        if db:
            db.close()
    print(json.dumps(r, ensure_ascii=False, indent=1)) if js else mostrar(cmd, r)
    return 0


if __name__ == '__main__':
    sys.exit(main())
