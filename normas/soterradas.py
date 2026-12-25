"""Redes soterradas: ductos, zanjas, pozos, cámaras y cables.

Las reglas son las de la EEQ (secciones A-15 y B-15) y del Ministerio; el NEC se usa como comprobación.
Se usa desde consulta.py:

    python3 normas/consulta.py soterrada --kva 60 --longitud 45 --circuitos 2
    python3 normas/consulta.py zanja 2x3B --lugar acera --longitud 45
"""
import math
import re

try:
    from .base import Aviso, enlace, filas
except ImportError:
    from base import Aviso, enlace, filas

A15 = 'eeq-parte-a-seccion-a-15-2024-10-18-signed'
SEPARACION, PARED, CAMA, SOBRE = .05, .10, .10, .10        # m; A-15, págs. 11, 17 y 22
CONFIGURACIONES = [(1, 2), (1, 3), (1, 4), (2, 2), (2, 3), (2, 4), (3, 2), (3, 3), (3, 4), (4, 2), (4, 3)]        # A-15, pág. 13
TRAFICO = {'ninguno': 'Sin tráfico vehicular', 'liviano': 'Tráfico vehicular liviano', 'pesado': 'Tráfico vehicular pesado'}
NOMBRES = {'transformador_ancho': 'el ancho del transformador', 'transformador_profundidad': 'la profundidad del transformador', 'celda_profundidad': 'la profundidad de las celdas', 'celda_alto': 'el alto de las celdas'}


def banco(texto):
    """'2x3B', 'EU0-0B(1x2C+2x2B)1' o 'EU0_0B4x3C2T' → grupos de ductos y lugar."""
    t = re.sub(r'\s', '', texto).upper().replace('X', 'x')
    m = re.fullmatch(r'(?:(?:EU0[-_])?0B)?\(?(\dx\d[ABC](?:\+\dx\d[ABC])*)\)?([12])?T?', t)
    if not m:
        raise Aviso(f'«{texto}» no es un banco de ductos. Escriba filas x columnas y la letra del ducto (A 50, B 110, C 160 mm): 2x3B o 1x2C+2x2B.')
    g = [(int(x[0]), int(x[2]), x[3]) for x in m[1].split('+')]
    if any(f == 0 or c == 0 for f, c, _ in g):
        raise Aviso('El banco necesita al menos una fila y una columna.')
    return g, {'1': 'acera', '2': 'calzada', None: None}[m[2]]


def zanja(db, configuracion, lugar=None, trafico=None, longitud=1.0):
    """Medidas y volúmenes de la zanja de un banco de ductos."""
    if longitud <= 0:
        raise Aviso('La longitud debe ser mayor que cero.')
    grupos, propio = banco(configuracion)
    lugar = lugar or propio or 'acera'
    trafico = trafico or ('ninguno' if lugar == 'acera' else 'pesado')
    if trafico not in TRAFICO or lugar not in ('acera', 'calzada'):
        raise Aviso('Use lugar acera o calzada, y tráfico ninguno, liviano o pesado.')
    d = {r['letra']: r['nominal_mm'] / 1000 for r in filas(db, 'SELECT letra, nominal_mm FROM soterradas_ductos')}
    p = filas(db, "SELECT profundidad_m, documento, pagina FROM soterradas_profundidad WHERE norma = 'EEQ' AND lugar = ?", TRAFICO[trafico])[0]
    nf, n = sum(f for f, _, _ in grupos), sum(f * c for f, c, _ in grupos)
    ancho = max(c * d[t] + (c - 1) * SEPARACION for _, c, t in grupos) + 2 * PARED
    alto = sum(f * d[t] for f, _, t in grupos) + (nf - 1) * SEPARACION
    hondo = p['profundidad_m'] + alto + CAMA
    macizo = sum(f * c * math.pi / 4 * d[t] ** 2 for f, c, t in grupos)
    ductos = {}
    for f, c, t in grupos:
        k = int(d[t] * 1000)
        ductos[k] = ductos.get(k, 0) + f * c
    arena, encima = ancho * (CAMA + alto + SOBRE) - macizo, ancho * (p['profundidad_m'] - SOBRE)
    avisos = []
    if (nf, max(c for _, c, _ in grupos)) not in CONFIGURACIONES:
        avisos.append('Esa configuración no está en la tabla A-15.01_3 de la EEQ (de 1x2 a 4x3).')
    conf = '+'.join(f'{f}x{c}{t}' for f, c, t in grupos)
    if len(grupos) > 1:
        conf = f'({conf})'
    u = filas(db, "SELECT codigo, codigo_up FROM soterradas_unidades WHERE fuente = 'MINISTERIO' AND tipo = 'banco' AND configuracion = ? AND lugar = ?", conf, lugar)
    if not u:
        avisos.append(f'El Ministerio no tiene unidad de propiedad para {conf} en {lugar}: defínala con la distribuidora.')
    if trafico == 'ninguno' and lugar == 'calzada':
        avisos.append('Una calzada sin tráfico es un caso raro: confirme el tipo de vía.')
    return dict(configuracion=conf, unidad=u[0]['codigo'] if u else None, codigo_up=u[0]['codigo_up'] if u else None, lugar=lugar, trafico=trafico, longitud_m=longitud,
                ductos=[dict(diametro_mm=k, cantidad=v, metros=round(v * longitud, 1)) for k, v in sorted(ductos.items(), reverse=True)], total_ductos=n,
                ancho_m=round(ancho, 3), alto_banco_m=round(alto, 3), sobre_ductos_m=p['profundidad_m'], profundidad_m=round(hondo, 3),
                cintas=1 if ancho <= .5 + 1e-9 else 2, planos_de_separadores=math.ceil(longitud / 3 - 1e-9) + 1, triducto_m=round(longitud, 1),
                excavacion_m3=round(ancho * hondo * longitud, 2), arena_m3=round(arena * longitud, 2), relleno_y_acabado_m3=round(encima * longitud, 2),
                avisos=avisos, fuentes=[enlace(db, p['documento'], x) for x in (13, 17, 22)])


def _cable(db, nivel, material, calibre):
    r = filas(db, 'SELECT * FROM soterradas_cables WHERE nivel = ? AND material = ? AND calibre = ?', nivel, material, calibre)
    return r[0] if r else None


def ducto(db, calibre, nivel='BV', material='Al', conductores=None, ducto_mm=None):
    """Qué ducto pide la norma para un cable y cuánto lo ocupa."""
    calibre, nivel = calibre.strip().upper(), nivel.upper()
    if nivel not in ('MV', 'BV') or material not in ('Al', 'Cu'):
        raise Aviso('Use nivel MV o BV y material Al o Cu.')
    c = _cable(db, nivel, material, calibre)
    norma = filas(db, "SELECT fuente, instalacion, conductores, ducto_mm, documento, pagina FROM soterradas_conductores_por_ducto WHERE nivel = ? AND calibre = ? ORDER BY fuente, instalacion", nivel, calibre)
    if not c and not norma:
        raise Aviso(f'La norma no trae el cable {material} {calibre} en {nivel}. Calibres: ' + ', '.join(x['calibre'] for x in filas(db, 'SELECT calibre FROM soterradas_cables WHERE nivel = ? AND material = ? ORDER BY diametro_exterior_mm', nivel, material)) + '.')
    eeq = next((x for x in norma if x['fuente'] == 'EEQ' and x['instalacion'] == 'canalizacion'), None)
    k = conductores or (eeq['conductores'] if eeq else 4 if nivel == 'BV' else 3)
    if k < 1:
        raise Aviso('Debe haber al menos un cable.')
    limite, avisos, ocupa = {1: .53, 2: .31}.get(k, .40), [], None
    dentro = {int(r['nominal_mm']): r['interior_min_mm'] for r in filas(db, 'SELECT nominal_mm, interior_min_mm FROM soterradas_ductos WHERE interior_min_mm IS NOT NULL')}
    pct = lambda mm: k * c['diametro_exterior_mm'] ** 2 / dentro[mm] ** 2
    if ducto_mm is None:
        if eeq and k <= eeq['conductores']:
            ducto_mm = int(eeq['ducto_mm'])
        elif c:
            ducto_mm = next((mm for mm in sorted(dentro) if pct(mm) <= limite), None)
            avisos.append('Ducto elegido por ocupación: la tabla de la EEQ no cubre este caso.')
            if ducto_mm is None:
                raise Aviso(f'{k} cables {calibre} no caben ni en el ducto de 160 mm: repártalos.')
        else:
            raise Aviso('La EEQ no publica el diámetro de ese cable: indique el ducto.')
    ducto_mm = int(ducto_mm)
    if c and ducto_mm in dentro:
        ocupa = pct(ducto_mm)
        if ocupa > limite:
            avisos.append(f'Ocupa más del {round(limite * 100)} % que admite el NEC (cap. 9, tabla 1).')
        j = dentro[ducto_mm] / c['diametro_exterior_mm']
        if k == 3 and 2.8 <= j <= 3.2:
            avisos.append(f'Relación entre ducto y cable de {j:.2f}: entre 2,8 y 3,2 los tres cables pueden trabarse al halarlos.'.replace('.', ',', 1))
    if eeq and ducto_mm == eeq['ducto_mm'] and k > eeq['conductores']:
        avisos.append(f'La EEQ admite como máximo {eeq["conductores"]} por ducto.')
    r = dict(nivel=nivel, material=material, calibre=calibre, conductores=k, ducto_mm=ducto_mm, ocupacion_pct=None if ocupa is None else round(ocupa * 100, 1), limite_pct=round(limite * 100),
             diametro_cable_mm=c and c['diametro_exterior_mm'], diametro_de=c and c['diametro_de'], norma=norma, avisos=avisos)
    if c:
        de = c['diametro_exterior_mm']
        r['radio_curvatura_mm'] = dict(EEASA=round(8 * de), NEC=round((12 if nivel == 'MV' else 8) * de))
        r['pozo_recto_nec_m'] = round(48 * de / 1000, 2) if nivel == 'MV' else None
    r['fuentes'] = sorted({enlace(db, x['documento'], x['pagina']) for x in norma} | ({enlace(db, c['documento'], c['pagina'])} if c else set()))
    return r


def pozo(db, medio_voltaje=False, configuracion=None, lugar=None, trafico=None, cable_mm=None):
    """El menor pozo de la EEQ que sirve para el uso y, si se da el banco, para su profundidad."""
    z = zanja(db, configuracion, lugar, trafico) if configuracion else None
    lugar = lugar or (z['lugar'] if z else 'acera')
    todos = filas(db, "SELECT tipo, largo_m, ancho_m, profundidad_m, aplicacion, tapa, documento, pagina FROM soterradas_pozos WHERE fuente = 'EEQ' AND (medio_voltaje = 1 OR ? = 0) ORDER BY profundidad_m", int(medio_voltaje))
    pide = z['sobre_ductos_m'] + z['alto_banco_m'] + .10 if z else 0
    ancho = z['ancho_m'] - 2 * PARED if z else 0
    r = next((x for x in todos if x['profundidad_m'] >= pide - 1e-9 and x['ancho_m'] >= ancho), None)
    avisos = []
    if r is None:
        r = todos[-1]
        avisos.append(f'Ningún pozo tipo alcanza: hacen falta {pide:.2f} m de profundidad libre. La EEQ permite aumentar las medidas del tipo {r["tipo"]}.'.replace('.', ',', 1))
    if cable_mm and medio_voltaje and 48 * cable_mm / 1000 > max(r['largo_m'], r['ancho_m']):
        pide_nec, mide = (f'{x:.2f}'.replace('.', ',') for x in (48 * cable_mm / 1000, r['largo_m']))
        avisos.append(f'Para halar el cable en tramo recto el NEC (110.74 y 314.71) pide {pide_nec} m; este pozo mide {mide} m. La EEQ no lo exige.')
    kn = 400 if lugar == 'calzada' else 125
    return dict(tipo=r['tipo'], largo_m=r['largo_m'], ancho_m=r['ancho_m'], profundidad_m=r['profundidad_m'], profundidad_necesaria_m=round(pide, 2) if z else None, aplicacion=r['aplicacion'],
                tapa=r['tapa'], carga_tapa_kn=kn, avisos=avisos + (['Tapa de 250 kN si pueden subir vehículos livianos a la acera.'] if kn == 125 else []), fuentes=[enlace(db, r['documento'], x) for x in (23, 26)])


def camara(db, modelo='nivel-celdas', kva=0, ancho=None, profundidad=None, celda_profundidad=None, celda_alto=None, perdidas=None, altura=None):
    """Medidas interiores (cm) de una cámara tipo. ancho y profundidad son los del transformador, en cm."""
    medidas = dict(transformador_ancho=ancho, transformador_profundidad=profundidad, celda_profundidad=celda_profundidad, celda_alto=celda_alto)
    f = filas(db, 'SELECT * FROM soterradas_camaras WHERE modelo = ? ORDER BY eje, orden', modelo)
    if not f:
        raise Aviso('Modelos: ' + ', '.join(x['modelo'] for x in filas(db, 'SELECT DISTINCT modelo FROM soterradas_camaras')) + '.')
    faltan = [NOMBRES[k] for k in medidas if medidas[k] is None and any(x['equipo'] == k for x in f)]
    if faltan:
        raise Aviso('Falta ' + ', '.join(faltan) + ' (en cm, de la ficha del fabricante).')
    if any(v is not None and v <= 0 for v in medidas.values()):
        raise Aviso('Las medidas de los equipos deben ser mayores que cero.')
    v = filas(db, 'SELECT * FROM soterradas_ventilacion WHERE kva_hasta >= ? ORDER BY kva_hasta LIMIT 1', kva)
    if not v or kva < 0:
        raise Aviso('La tabla de ventilación de la EEQ llega a 2000 kVA.')
    partes = {e: [dict(concepto=x['concepto'], cm=x['cm'] if x['cm'] is not None else medidas[x['equipo']]) for x in f if x['eje'] == e] for e in ('profundidad', 'ancho', 'alto')}
    v, avisos = v[0], []
    r = dict(modelo=modelo, **{f'{e}_cm': round(sum(x['cm'] for x in p), 1) for e, p in partes.items()}, partes=partes, ventilacion_m2=v['area_neta_m2'], ventanas=[1.0, round(v['area_neta_m2'] / 2, 2)])
    if modelo == 'subterranea':
        r['pozos_ventilacion_m'] = [v['pozo_largo_m'], v['pozo_ancho_m']]
        if (celda_alto or 0) > 200:
            avisos.append('Celdas de más de 200 cm: aumente el alto en la misma medida.')
    if perdidas is not None or altura is not None:
        if not perdidas or not altura or perdidas <= 0 or altura <= 0:
            raise Aviso('Para la ventilación por pérdidas indique --perdidas (W) y --altura entre aberturas (m).')
        s = 1.8e-4 * perdidas / math.sqrt(altura)
        r['por_perdidas_m2'] = dict(entrada=round(s, 2), salida=round(1.1 * s, 2))
        if 2.1 * s > v['area_neta_m2']:
            avisos.append('La fórmula del Ministerio pide más ventilación que la tabla de la EEQ: use la mayor.')
    r.update(puerta_m=None if modelo == 'subterranea' else [2.3, 1.6], avisos=avisos, fuentes=[enlace(db, A15, x) for x in (f[0]['pagina'], 35, 30)] + [enlace(db, 'up-Manual-de-Construccion-Rev-02-a475', 35)])
    return r


def unidad(db, codigo):
    """Banco, pozo, cámara (EU0-0PC, EU0025, 0B2x3B1) o equipo soterrado (TUV-3P75), con sus materiales."""
    c = re.sub(r'\s', '', codigo).upper()
    corto = re.sub(r'^EU0[-_]', '', c)
    r = [x for x in filas(db, 'SELECT * FROM soterradas_unidades') if c in (x['codigo_up'], x['codigo'].upper()) or (corto == x['codigo'].upper()[4:])]
    if not r:
        e = filas(db, 'SELECT * FROM soterradas_equipos WHERE codigo_up = ? OR upper(unidad) = ?', c, c.replace(',', '.'))
        if e:
            return dict(e[0], materiales=[], enlace=enlace(db, e[0]['documento'], e[0]['pagina']))
        raise Aviso(f'No hay ninguna unidad soterrada «{codigo}». Pruebe EU0-0B2x3B1, EU0-0PC, EU0-0CS o TUV-3P75.')
    r = r[0]
    r['enlace'] = enlace(db, r['documento'], r['pagina'])
    r['materiales'] = filas(db, 'SELECT tipo, referencia, descripcion, cantidad, medida, nota FROM soterradas_materiales WHERE unidad = ? ORDER BY rowid', r['codigo'])
    r['enlace_materiales'] = enlace(db, r['documento_materiales'], r['pagina_materiales']) if r['materiales'] else None
    return r


def reglas(db, tema=None):
    r = filas(db, "SELECT * FROM soterradas_reglas WHERE ? IS NULL OR lower(tema) LIKE '%' || lower(?) || '%' ORDER BY id", tema, tema)
    if not r:
        raise Aviso('Temas: ' + ', '.join(x['tema'] for x in filas(db, 'SELECT tema FROM soterradas_reglas GROUP BY tema ORDER BY min(id)')) + '.')
    for x in r:
        x['enlace'] = enlace(db, x['documento'], x['pagina'])
    return r


def proyecto(db, eleccion, nivel, material, longitud, circuitos, reserva, lugar, trafico):
    """Del cable elegido por caída y corriente a los ductos, la zanja y los pozos."""
    if circuitos < 1 or reserva < 0:
        raise Aviso('Debe haber al menos un circuito y la reserva no puede ser negativa.')
    d = ducto(db, eleccion['calibre'], nivel, material)
    fases = 4 if nivel == 'BV' else 3
    por_circuito = math.ceil(fases / d['conductores'])
    usados = por_circuito * circuitos
    total = usados + reserva
    cand = sorted((f * c, abs(f - c), f, c) for f, c in CONFIGURACIONES if f * c >= total)
    if not cand:
        raise Aviso(f'Hacen falta {total} ductos y el banco más grande de la EEQ tiene 12: reparta los circuitos en dos zanjas.')
    letra = {50: 'A', 110: 'B', 160: 'C'}[d['ducto_mm']]
    mejor = next((x for x in cand if x[0] == cand[0][0] and filas(db, "SELECT 1 FROM soterradas_unidades WHERE fuente = 'MINISTERIO' AND configuracion = ? AND lugar = ?", f'{x[2]}x{x[3]}{letra}', lugar)), cand[0])
    z = zanja(db, f'{mejor[2]}x{mejor[3]}{letra}', lugar, trafico, longitud)
    p = pozo(db, nivel == 'MV', z['configuracion'], lugar, trafico, d['diametro_cable_mm'])
    avisos = [*d['avisos'], *z['avisos'], *p['avisos']]
    if usados > 3:
        avisos.append('La corriente admisible de la EEQ es para tres ductos con carga; con más, el banco se calienta más y hay que reducirla con un cálculo térmico.')
    return dict(ducto=d, ductos_por_circuito=por_circuito, ductos_con_cable=usados, ductos_libres=z['total_ductos'] - usados, zanja=z, pozo=p, pozos=math.ceil(longitud / 60 - 1e-9) + 1,
                cable_m=round(longitud * fases * circuitos, 1), avisos=avisos)
