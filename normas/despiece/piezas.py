"""Biblioteca de piezas 3D (Partdown) para el despiece de las estructuras tipo.

Ejes de cada pieza: Z arriba, X a lo largo de la cruceta, Y a lo largo de la línea.
Lo que sale de las láminas oficiales son los tamaños nominales (perfiles, pernos,
pletinas, largos). Las formas de fundición y porcelana son aproximadas y lo dicen
en un comentario «rough».
"""

import math
import re

ACERO = ('1018 steel', '#aeb6bd')
ACERO2 = ('1018 steel', '#8d979f')
ALUM = ('"Aluminio 1350" (density: 2705 kg/m3)', '#d5dade')
PORC = ('"Porcelana" (density: 2400 kg/m3)', '#6b2f1d')


def _mat(m):
    n, c = m
    return f'  material {n if n.startswith(chr(34)) else chr(34) + n + chr(34)}\n  color "{c}"\n'


def _bocetos(c):
    """En Partdown un boceto y su sólido no pueden llamarse igual: el boceto lleva «b_»."""
    for n in set(re.findall(r'^\s*sketch (\w+) on', c, re.M)):
        c = re.sub(rf'(sketch ){n}( on)', rf'\1b_{n}\2', c)
        c = re.sub(rf'((?:extrude|cut|revolve)\(){n}\b', rf'\1b_{n}', c)
    return c


def _parte(titulo, mat, cuerpo, params='', hecho='bought', desig=None):
    cuerpo = _bocetos(cuerpo)
    d = f'  designation "{desig}"\n' if desig else ''
    return (f'partdown 3\npart "{titulo}" {{\n{_mat(mat)}  {hecho}\n{d}{params}{cuerpo}'
            '  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n}\n')


def _p(nombre, val, lo, hi, etiqueta):
    return f'  param {nombre} = {val} mm in {lo}..{hi} mm "{etiqueta}"\n'


def _banda(tag, z, r, orejas=True):
    """Media abrazadera de pletina 38 x 4 mm con sus dos pernos de cierre."""
    return f'''  // Dos medias bandas de pletina unidas por los pernos de cierre.
  sketch banda_{tag} on xy({z}) {{
    aro = circle(r: {r} + 4 mm)
    orejas = rect(2 * ({r} + 42 mm), 24 mm)
    hueco = circle(r: {r})
    corte = rect(2 * ({r} + 60 mm), 14 mm)
    outline = aro + orejas - hueco - corte
  }}
  pletina_{tag} = extrude(banda_{tag}, 38 mm, both: true)
  sketch cierre_{tag} on xz {{
    der = circle(d: 12.7 mm, center: [{r} + 25 mm, {z}])
    izq = circle(d: 12.7 mm, center: [-({r} + 25 mm), {z}])
  }}
  pernos_{tag} = extrude(cierre_{tag}, 76 mm, both: true)
  sketch tuercas_{tag} on xz(12 mm) {{
    der = move(ngon(6, across: 19 mm), by: [{r} + 25 mm, {z}])
    izq = move(ngon(6, across: 19 mm), by: [-({r} + 25 mm), {z}])
  }}
  tuercas_{tag} = extrude(tuercas_{tag}, 11 mm)
  sketch cabezas_{tag} on xz(-23 mm) {{
    der = circle(d: 24 mm, center: [{r} + 25 mm, {z}])
    izq = circle(d: 24 mm, center: [-({r} + 25 mm), {z}])
  }}
  cabezas_{tag} = extrude(cabezas_{tag}, 11 mm)
'''


def _esparrago(tag, signo):
    # Perno que sale de la banda para fijar pie amigo, bastidor o tuerca de ojo.
    s = 'xz(-(r + 2 mm))' if signo > 0 else 'xz(r + 2 mm)'
    ab = ', down: true' if signo > 0 else ''
    return (f'  sketch vastago_{tag} on {s} {{ c = circle(d: 16 mm) }}\n'
            f'  vastago_{tag} = extrude(vastago_{tag}, salida + 2 mm{ab})\n')


def _abrazadera(n):
    esp = _esparrago('a', 1) + (_esparrago('b', -1) if n == 4 else '')
    return _parte(f'Abrazadera de pletina, {n} pernos', ACERO,
                  _banda('a', '0 mm', 'r') + esp,
                  _p('r', 75, 60, 110, 'Radio del poste') + _p('salida', 40, 20, 60, 'Salida del perno'),
                  desig=f'Abrazadera pletina 38 x 4 mm, {n} pernos, acero galvanizado')


def _perno_punta(doble):
    """Perno pin de punta de poste con sus dos abrazaderas de sujeción (el juego es una unidad)."""
    varillas = [-1, 1] if doble else [-1]
    c = _banda('a', '-100 mm', 'r') + _banda('b', '-300 mm', 'r')
    for i, s in enumerate(varillas):
        c += (f'  sketch varilla{i} on xy(-350 mm) {{ c = circle(d: 19 mm, center: [0, {s * 100} mm]) }}\n'
              f'  varilla{i} = extrude(varilla{i}, 457 mm)\n')
        for j, z in enumerate((-100, -300)):
            c += (f'  sketch taco{i}{j} on xy({z} mm) {{ c = rect(24 mm, 99 mm - r, center: [0, {s} * (101 mm + r) / 2]) }}\n'
                  f'  taco{i}{j} = extrude(taco{i}{j}, 38 mm, both: true)\n')
    t = 'doble' if doble else 'simple'
    return _parte(f'Perno pin punta de poste {t}', ACERO, c, _p('r', 71, 60, 110, 'Radio del poste'),
                  desig=f'Perno pin punta de poste {t}, 19 x 457 mm, con accesorios')


def _cruceta(volado):
    if volado:
        xs, lo, hi = '-200 mm', 'largo', ''
        vert = ['-x_perno', 'x_perno', '1500 mm', '2100 mm', '1100 mm', '1350 mm', '650 mm']
        hor = ['600 mm', '1400 mm', '2050 mm']
        plano = 'yz(-200 mm)'
    else:
        vert = ['-x_perno', 'x_perno', '-500 mm', '500 mm', '-1100 mm', '1100 mm']
        hor = ['-1050 mm', '1050 mm', '-400 mm', '400 mm']
        plano = 'yz(-largo / 2)'
    v = '\n'.join(f'    v{i} = circle(d: 17.5 mm, center: [{x}, -38 mm])' for i, x in enumerate(vert))
    h = '\n'.join(f'    h{i} = circle(d: 20.5 mm, center: [{x}, 40 mm])' for i, x in enumerate(hor))
    c = f'''  // Perfil L 75 x 75 x 6: el ala vertical apoya en el poste y la horizontal recibe los pernos pin.
  sketch perfil on {plano} {{
    ele = polygon([[0, 0], [75 mm, 0], [75 mm, -6 mm], [6 mm, -6 mm], [6 mm, -75 mm], [0, -75 mm]])
  }}
  angulo = extrude(perfil, largo)
  sketch agujeros_v on xz {{
{v}
  }}
  agujeros_v = cut(agujeros_v)
  sketch agujeros_h on xy {{
{h}
  }}
  agujeros_h = cut(agujeros_h)
'''
    return _parte('Cruceta L 75 x 75 x 6' + (' en volado' if volado else ''), ACERO, c,
                  _p('largo', 2400, 1500, 2600, 'Largo') + _p('x_perno', 100, 70, 130, 'Pernos junto al poste'),
                  hecho='made by saw then drill then "galvanizado"')


def _bastidor_n(n, volado=False):
    """Bastidor de n vías: espalda, brazos y varilla pasante. Una sola pieza de la lista."""
    y0 = 560 if volado else 0
    zs = [(i - (n - 1) / 2) * 200 for i in range(n)]
    alto = (n - 1) * 200 + 130
    c = f'''  // rough: los brazos y la varilla siguen la lámina; el doblez de fábrica no está acotado.
  sketch espalda on xz({-y0} mm) {{ p = rect(38 mm, {alto} mm) }}
  espalda = extrude(espalda, 4 mm, down: true)
  sketch brazos on yz {{
'''
    for i, z in enumerate(zs):
        c += f'    s{i} = rect(97 mm, 4 mm, center: [{y0 + 49.5} mm, {z + 44} mm])\n    i{i} = rect(97 mm, 4 mm, center: [{y0 + 49.5} mm, {z - 44} mm])\n'
    c += f'''  }}
  brazos = extrude(brazos, 38 mm, both: true)
  sketch varilla on xy({zs[0] - 62} mm) {{ c = circle(d: 16 mm, center: [0, {y0 + 75} mm]) }}
  varilla = extrude(varilla, {zs[-1] - zs[0] + 124} mm)
  sketch cabeza on xy({zs[-1] + 55} mm) {{ c = circle(d: 28 mm, center: [0, {y0 + 75} mm]) }}
  cabeza = extrude(cabeza, 9 mm)
'''
    if volado:
        for j, z in enumerate((-200, 200) if n >= 4 else (0,)):
            c += _banda(f'v{j}', f'{z} mm', 'r')
            c += (f'  sketch brazo_v{j} on xz({-y0 - 1} mm) {{ p = rect(38 mm, 30 mm, center: [0, {z} mm]) }}\n'
                  f'  brazo_v{j} = extrude(brazo_v{j}, {y0 + 1} mm - r - 1 mm)\n')
        par = _p('r', 80, 60, 110, 'Radio del poste')
    else:
        for j, z in enumerate(CLAMP_BASTIDOR[n]):
            c += (f'  sketch paso{j} on xz(1 mm) {{ c = circle(d: 17.5 mm, center: [0, {z} mm]) }}\n'
                  f'  paso{j} = cut(paso{j}, depth: 14 mm, both: true)\n')
        par = ''
    s = 'vía' if n == 1 else 'vías'
    return _parte(f'Bastidor {"volado " if volado else ""}de {n} {s}', ACERO, c, par,
                  desig=f'Bastidor{" volado" if volado else ""}, {n} {s}, 38 x 4 mm, acero galvanizado')


CLAMP_BASTIDOR = {1: (0,), 2: (0,), 3: (-100, 100), 4: (-200, 200), 5: (-300, 300)}


def _tuerca(tag, plano, x='0 mm', z='0 mm', esp=13, across=24):
    return (f'  sketch {tag} on {plano} {{ h = move(ngon(6, across: {across} mm), by: [{x}, {z}]) }}\n'
            f'  {tag} = extrude({tag}, {esp} mm)\n')


def partes():
    P = {}
    P['poste'] = _parte('Punta del poste de hormigón', ('"Hormigón armado" (density: 2500 kg/m3)', '#c9c4b8'),
        '''  // rough: solo se dibuja el tramo superior. El diámetro de punta sale de la abrazadera de 140 mm
  // y la conicidad de 15 mm/m es la habitual del poste circular; confirme con el fabricante.
  let r_base = r_punta + largo * 0.0075
  sketch corte on xz { m = polygon([[r_punta - 40 mm, largo], [r_punta, largo], [r_base, 0], [r_base - 40 mm, 0]]) }
  fuste = revolve(corte, axis: y)
''', _p('largo', 1400, 600, 6000, 'Tramo dibujado') + _p('r_punta', 70, 60, 110, 'Radio en la punta'))
    P['cruceta'] = _cruceta(False)
    P['cruceta_volado'] = _cruceta(True)
    P['pie_amigo'] = _parte('Pie amigo L 38 x 38 x 6', ACERO,
        '''  // La distancia es entre agujeros: el largo total suma 20 mm en cada punta.
  sketch plano on xz { p = rect(entre + 40 mm, 38 mm, center: [entre / 2, 0], corner: 6 mm) }
  plano = extrude(plano, 6 mm, down: true)
  // why: el ala saliente se recorta en las puntas para que dos pies amigos compartan un perno.
  sketch ala on xy(13 mm) { p = rect(entre - 130 mm, 38 mm, center: [entre / 2, 19 mm]) }
  ala = extrude(ala, 6 mm)
  sketch pasos on xz { a = circle(d: 17.5 mm)
    b = circle(d: 17.5 mm, center: [entre, 0]) }
  pasos = cut(pasos)
''', _p('entre', 660, 300, 1900, 'Distancia entre agujeros'), hecho='made by saw then drill then "galvanizado"')
    P['perno_pin'] = _parte('Perno pin 19 x 305', ACERO,
        '''  sketch eje on xy(-105 mm) { c = circle(d: 19 mm) }
  eje = extrude(eje, 305 mm)
  sketch collar on xy { c = circle(d: 38 mm) }
  collar = extrude(collar, 10 mm)
  sketch rosca on xy(152 mm) { c = circle(d: 25 mm) }
  rosca = extrude(rosca, 48 mm)
  sketch arandela on xy(-9 mm) { c = circle(d: 44 mm) }
  arandela = extrude(arandela, 3 mm)
''' + _tuerca('tuerca', 'xy(-26 mm)', esp=17, across=28), desig='Perno pin 19 x 305 mm, rosca plástica 50 mm')
    P['perno_punta'] = _perno_punta(False)
    P['perno_punta_doble'] = _perno_punta(True)
    P['aislador_pin'] = _parte('Aislador espiga ANSI 56-1', PORC,
        '''  // rough: perfil aproximado de la clase 56-1; la norma ANSI C29.6 tiene la forma exacta.
  sketch perfil on xz { m = polygon([[13.5 mm, 0], [36 mm, 0], [40 mm, 26 mm], [76 mm, 14 mm], [80 mm, 22 mm], [42 mm, 52 mm],
    [90 mm, 44 mm], [95 mm, 54 mm], [54 mm, 88 mm], [36 mm, 96 mm], [36 mm, 112 mm], [48 mm, 120 mm], [48 mm, 146 mm], [0, 146 mm], [0, 52 mm], [13.5 mm, 52 mm]], corner: 1.5 mm) }
  cuerpo = revolve(perfil, axis: y)
  sketch ranura on xz { r = slot(from: [0, 138 mm], to: [0, 160 mm], width: 24 mm) }
  ranura = cut(ranura)
''', desig='Aislador espiga (pin) porcelana, 25 kV, ANSI 56-1')
    P['atadura_pin'] = _parte('Atadura de alambre 4 AWG', ALUM,
        '''  // rough: se dibuja el anillo del cuello y los dos amarres; en obra son 2 m de alambre arrollado.
  sketch cuello on xy(104 mm) { a = circle(r: 41.5 mm) - circle(r: 36.3 mm) }
  cuello = extrude(cuello, 5.2 mm, both: true)
  sketch amarre on xz { a = circle(d: 24 mm, center: [0, 138 mm]) - circle(d: 16.4 mm, center: [0, 138 mm]) }
  amarre_a = extrude(amarre, 40 mm, from: 50 mm)
  amarre_b = extrude(amarre, 40 mm, from: 50 mm, down: true)
  pata_a = tube(along: [[0, 39 mm, 104 mm], [0, 60 mm, 128 mm]], d: 5.2 mm)
  pata_b = tube(along: [[0, -39 mm, 104 mm], [0, -60 mm, 128 mm]], d: 5.2 mm)
''', desig='Alambre de Al desnudo 4 AWG, 2 m')
    P['varilla_armar'] = _parte('Varilla de armar preformada', ALUM,
        '''  sketch aro on xz { a = circle(d: 16 mm) - circle(d: 10.4 mm) }
  camisa = extrude(aro, largo, both: true)
''', _p('largo', 700, 200, 1600, 'Largo'), desig='Varilla de armar preformada para cable de Al')
    P['conductor'] = _parte('Tramo de conductor 1/0', ('"Aluminio 1350" (density: 2705 kg/m3)', '#eef1f3'),
        '''  // rough: tramo de referencia (Raven, 10,1 mm). El conductor no está en la lista de la estructura.
  sketch c on xz { c = circle(d: 10.1 mm) }
  cable = extrude(c, largo, down: true)
''', _p('largo', 600, 100, 3000, 'Largo dibujado'))
    P['perno_u'] = _parte('Perno U 16 x 152', ACERO,
        '''  // rough: el doblez se ajusta al poste; el ancho interior de 152 mm es el nominal.
  aro = tube(along: [[-84 mm, r + 55 mm, 0], [-84 mm, -(r + 11 mm), 0], [84 mm, -(r + 11 mm), 0], [84 mm, r + 55 mm, 0]], d: 16 mm, bend: 82 mm)
''' + _tuerca('tuerca_a', 'xz(-(r + 6.5 mm + 13 mm))', x='84 mm') + _tuerca('tuerca_b', 'xz(-(r + 6.5 mm + 13 mm))', x='-84 mm'),
        _p('r', 74, 60, 110, 'Radio del poste'), desig='Perno U 16 x 152 mm, 2 tuercas, 4 arandelas')
    P['perno_maquina'] = _parte('Perno máquina 16 x 38', ACERO2,
        '''  sketch eje on xz(1 mm) { c = circle(d: 16 mm) }
  eje = extrude(eje, 39 mm, down: true)
''' + _tuerca('cabeza', 'xz(0.2 mm)', esp=10) + _tuerca('tuerca', 'xz(-(apriete + 13 mm))'),
        _p('apriete', 15, 6, 24, 'Espesor que aprieta'), desig='Perno máquina 16 x 38 mm con tuerca y arandelas')
    P['esparrago'] = _parte('Perno rosca corrida 16 x 306', ACERO2,
        '''  sketch eje on xz { c = circle(d: 16 mm) }
  eje = extrude(eje, 306 mm, both: true)
''' + _tuerca('t1', 'xz(sep / 2 + 0.3 mm)') + _tuerca('t2', 'xz(-(sep / 2 + 13.3 mm))')
          + _tuerca('t3', 'xz(sep / 2 - 6.3 mm - 13 mm)') + _tuerca('t4', 'xz(-(sep / 2 - 6.3 mm))'),
        _p('sep', 160, 140, 220, 'Entre caras de crucetas'), desig='Perno rosca corrida 16 x 306 mm, 4 tuercas')
    P['perno_ojo'] = _parte('Perno de ojo 16 x 254', ACERO2,
        '''  let ojo = sep / 2 + 70 mm
  sketch eje on xz(-(ojo - 24 mm)) { c = circle(d: 16 mm) }
  eje = extrude(eje, 230 mm)
  sketch aro on yz { a = circle(r: 32 mm, center: [ojo, 0]) - circle(r: 19 mm, center: [ojo, 0]) }
  aro = extrude(aro, 14 mm, both: true)
''' + _tuerca('t1', 'xz(-(sep / 2 + 13.3 mm))') + _tuerca('t2', 'xz(-(sep / 2 - 6.3 mm))')
          + _tuerca('t3', 'xz(sep / 2 - 6.3 mm - 13 mm)') + _tuerca('t4', 'xz(sep / 2 + 0.3 mm)'),
        _p('sep', 160, 140, 220, 'Entre caras de crucetas'), desig='Perno de ojo 16 x 254 mm, 4 tuercas')
    P['tuerca_ojo'] = _parte('Tuerca de ojo ovalado', ACERO2,
        '''  sketch base on xz { c = circle(d: 30 mm) }
  base = extrude(base, 34 mm, down: true)
  sketch aro on yz { a = ellipse(74 mm, 64 mm, center: [60 mm, 0]) - circle(r: 19 mm, center: [61 mm, 0]) }
  aro = extrude(aro, 14 mm, both: true)
  sketch rosca on xz(1 mm) { c = circle(d: 16.4 mm) }
  rosca = cut(rosca, depth: 64 mm, both: true)
''', desig='Tuerca de ojo ovalado para perno de 16 mm')
    P['horquilla'] = _parte('Horquilla de anclaje 16 x 75', ACERO2,
        '''  // why: el origen es el centro del pasador, que entra en el ojo.
  arco = tube(along: [[-23 mm, -10 mm, 0], [-23 mm, 62 mm, 0], [23 mm, 62 mm, 0], [23 mm, -10 mm, 0]], d: 14 mm, bend: 22 mm)
  sketch pasador on yz { c = circle(d: 16 mm) }
  pasador = extrude(pasador, 76 mm, both: true)
''', desig='Horquilla de anclaje 16 x 75 mm')
    aletas = ''.join(f'    d{i} = rect(46 mm, 5 mm, center: [23 mm, {92 + 36 * i} mm], corner: 2 mm)\n' for i in range(8))
    P['aislador_suspension'] = _parte('Aislador suspensión ANSI DS-28', ('"Caucho siliconado" (density: 1500 kg/m3)', '#4b5663'),
        f'''  // rough: largo y aletas típicos de un polimérico de 25 kV; revise la ficha del fabricante.
  sketch perfil on xy {{
    nucleo = rect(13 mm, 300 mm, center: [6.5 mm, 215 mm])
    f1 = rect(18 mm, 46 mm, center: [9 mm, 47 mm])
    f2 = rect(18 mm, 46 mm, center: [9 mm, 383 mm])
{aletas}    outline = nucleo + f1 + f2 + {' + '.join(f'd{i}' for i in range(8))}
  }}
  cuerpo = revolve(perfil, axis: y)
  sketch ojo on yz {{ a = circle(r: 24 mm) + rect(30 mm, 24 mm, center: [22 mm, 0]) - circle(r: 13 mm) }}
  ojo = extrude(ojo, 14 mm, both: true)
  sketch lengua on yz {{ a = slot(from: [395 mm, 0], to: [430 mm, 0], width: 34 mm) - circle(d: 17.5 mm, center: [430 mm, 0]) }}
  lengua = extrude(lengua, 14 mm, both: true)
''', desig='Aislador de suspensión caucho siliconado, 25 kV, ANSI DS-28')
    P['grapa_terminal'] = _parte('Grapa terminal tipo pistola', ('"Aleación de aluminio" (density: 2700 kg/m3)', '#b8c2cc'),
        '''  // rough: fundición simplificada; el perno de la horquilla está en el origen.
  sketch mejillas on yz { a = slot(from: [0, 0], to: [40 mm, 0], width: 36 mm) }
  mejillas = extrude(mejillas, 36 mm, both: true)
  sketch boca on yz { a = rect(60 mm, 60 mm, center: [-6 mm, 0]) }
  boca = cut(boca, depth: 16 mm, both: true)
  sketch cuerpo on yz { p = polygon([[30 mm, -18 mm], [190 mm, -18 mm], [190 mm, 10 mm], [90 mm, 12 mm], [70 mm, 60 mm], [44 mm, 60 mm], [30 mm, 18 mm]], corner: 4 mm) }
  cuerpo = extrude(cuerpo, 30 mm, both: true)
  sketch perno on yz { c = circle(d: 16 mm) }
  perno = extrude(perno, 58 mm, both: true)
  sketch prensas on xy(-28 mm) { a = repeat(circle(d: 9 mm), at: [[-10 mm, 115 mm], [10 mm, 115 mm], [-10 mm, 165 mm], [10 mm, 165 mm]]) }
  prensas = extrude(prensas, 56 mm)
''', desig='Grapa terminal apernada tipo pistola, aleación de Al')
    P['grapa_angular'] = _parte('Grapa de suspensión angular', ('"Aleación de aluminio" (density: 2700 kg/m3)', '#b8c2cc'),
        '''  // rough: fundición simplificada; el conductor pasa a lo largo de X.
  sketch mejillas on yz { a = slot(from: [0, 0], to: [44 mm, 0], width: 36 mm) }
  mejillas = extrude(mejillas, 36 mm, both: true)
  sketch boca on yz { a = rect(60 mm, 60 mm, center: [-6 mm, 0]) }
  boca = cut(boca, depth: 16 mm, both: true)
  sketch canal on yz { a = rect(40 mm, 44 mm, center: [70 mm, 0], corner: 8 mm) - circle(d: 16.6 mm, center: [70 mm, 0]) }
  canal = extrude(canal, 150 mm, both: true)
  sketch perno on yz { c = circle(d: 16 mm) }
  perno = extrude(perno, 58 mm, both: true)
''', desig='Grapa de suspensión angular apernada, aleación de Al')
    P['puente'] = _parte('Puente de conductor', ('"Aluminio 1350" (density: 2705 kg/m3)', '#eef1f3'),
        '''  // rough: la curva del puente es ilustrativa. El conductor no está en la lista de la estructura.
  cable = tube(along: [[ax, y1, az], [ax, y1 + 70 mm, az], [mx, my - h, mz], [mx, my + h, mz], [ax, y2 - 70 mm, az], [ax, y2, az]], d: 10.1 mm, bend: 90 mm)
''', ''.join(f'  param {n} = {v} mm in -3000..3000 mm "{t}"\n' for n, v, t in
             [('ax', 0, 'Extremo X'), ('y1', -600, 'Extremo Y 1'), ('y2', 600, 'Extremo Y 2'), ('az', 0, 'Extremo Z'),
              ('mx', 0, 'Centro X'), ('my', 0, 'Centro Y'), ('mz', 300, 'Centro Z'), ('h', 110, 'Mitad del tramo recto')]))
    P['conector_h'] = _parte('Conector H de compresión', ('"Aleación de aluminio" (density: 2700 kg/m3)', '#9fb4c8'),
        '''  sketch h on xz { a = rect(40 mm, 30 mm, corner: 6 mm) - slot(from: [-6.5 mm, 0], to: [6.5 mm, 0], width: 15 mm) }
  cuerpo = extrude(h, 56 mm, both: true)
''', desig='Conector de compresión tipo H, aleación de Al')
    for n in range(1, 6):
        P[f'bastidor_{n}'] = _bastidor_n(n)
    P['bastidor_volado_4'] = _bastidor_n(4, True)
    P['bastidor_volado_5'] = _bastidor_n(5, True)
    P['aislador_rollo'] = _parte('Aislador rollo ANSI 53-2', PORC,
        '''  sketch perfil on xz { m = polygon([[9 mm, -38 mm], [36 mm, -38 mm], [39.5 mm, -33 mm], [39.5 mm, -20 mm], [23 mm, -8 mm], [23 mm, 8 mm], [39.5 mm, 20 mm], [39.5 mm, 33 mm], [36 mm, 38 mm], [9 mm, 38 mm]]) }
  cuerpo = revolve(perfil, axis: y)
''', desig='Aislador rollo porcelana, 0,25 kV, ANSI 53-2')
    P['atadura_rollo'] = _parte('Atadura de alambre 4 AWG', ALUM,
        '''  // rough: anillo y amarres; en obra son 2 m de alambre arrollado. El conductor pasa por y = 36,7 a lo largo de X.
  sketch cuello on xy { a = circle(r: 28.4 mm) - circle(r: 23.2 mm) }
  cuello = extrude(cuello, 5.2 mm, both: true)
  sketch amarre on yz { a = circle(d: 24 mm, center: [36.7 mm, 0]) - circle(d: 16.4 mm, center: [36.7 mm, 0]) }
  amarre_a = extrude(amarre, 34 mm, from: 24 mm)
  amarre_b = extrude(amarre, 34 mm, from: 24 mm, down: true)
  pata_a = tube(along: [[22 mm, 13 mm, 0], [30 mm, 27 mm, 0]], d: 5.2 mm)
  pata_b = tube(along: [[-22 mm, 13 mm, 0], [-30 mm, 27 mm, 0]], d: 5.2 mm)
''', desig='Alambre de Al desnudo 4 AWG, 2 m')
    P['retencion'] = _parte('Retención preformada', ('"Acero aluminizado" (density: 6600 kg/m3)', '#c3cad0'),
        '''  // rough: lazo y manguito; la pieza real son varillas helicoidales.
  lazo = tube(along: [[5 mm, 170 mm, 0], [27.5 mm, 60 mm, 0], [27.5 mm, -27.5 mm, 0], [-27.5 mm, -27.5 mm, 0], [-27.5 mm, 60 mm, 0], [-5 mm, 170 mm, 0]], d: 8 mm, bend: 26 mm)
  sketch aro on xz(-160 mm) { a = circle(d: 19 mm) - circle(d: 10.4 mm) }
  manguito = extrude(aro, 360 mm, down: true)
''', desig='Retención preformada para cable de Al')
    P['mensula'] = _parte('Ménsula de suspensión', ACERO,
        '''  // rough: ojal espiralado simplificado.
  sketch placa on xz { p = rect(50 mm, 110 mm, corner: 6 mm) - circle(d: 17.5 mm) }
  placa = extrude(placa, 5 mm, down: true)
  gancho = tube(along: [[0, 4 mm, -36 mm], [0, 60 mm, -36 mm], [0, 140 mm, -36 mm], [0, 140 mm, 10 mm], [0, 96 mm, 10 mm]], d: 14 mm, bend: 20 mm)
''', desig='Ménsula de suspensión para poste, ojal espiralado abierto')
    P['pinza_suspension'] = _parte('Pinza de suspensión de neutro', ('"Termoplástico" (density: 1300 kg/m3)', '#2b2f36'),
        '''  // rough: cuerpo simplificado; el ojo superior cuelga del gancho y el haz pasa por z = -100.
  sketch cuerpo on xz { p = rect(38 mm, 83 mm, center: [0, -34 mm], corner: 8 mm) - circle(d: 17 mm, center: [0, -11 mm]) }
  cuerpo = extrude(cuerpo, 14 mm, both: true)
  sketch cuna on yz { p = circle(d: 60 mm, center: [0, -100 mm]) - circle(d: 42 mm, center: [0, -100 mm]) }
  cuna = extrude(cuna, 80 mm, both: true)
''', desig='Pinza termoplástica de suspensión, neutro portante 35-95 mm2')
    P['tensor_mecanico'] = _parte('Tensor mecánico', ACERO,
        '''  // rough: cuerpo abierto simplificado.
  sketch ojo on xy { a = circle(r: 24 mm) - circle(r: 13 mm) }
  ojo = extrude(ojo, 12 mm, both: true)
  sketch ejes on xz(-18 mm) { c = circle(d: 13 mm) }
  eje_a = extrude(ejes, 88 mm, down: true)
  sketch marco on yz { a = rect(170 mm, 44 mm, center: [165 mm, 0], corner: 16 mm) - rect(140 mm, 24 mm, center: [165 mm, 0], corner: 8 mm) }
  marco = extrude(marco, 22 mm, both: true)
  sketch eje2 on xz(-225 mm) { c = circle(d: 13 mm) }
  eje_b = extrude(eje2, 80 mm, down: true)
  sketch ojo2 on yz { a = circle(r: 20 mm, center: [315 mm, 0]) - circle(r: 9 mm, center: [315 mm, 0]) }
  ojo2 = extrude(ojo2, 12 mm, both: true)
''', desig='Tensor mecánico con perno ojo y grillete')
    P['pinza_retencion'] = _parte('Pinza de retención de neutro', ('"Aleación de aluminio" (density: 2700 kg/m3)', '#b8c2cc'),
        '''  // rough: cuñas interiores no dibujadas.
  asa = tube(along: [[0, 0, 0], [34 mm, 0, 0], [34 mm, 90 mm, 0]], d: 8 mm, bend: 20 mm)
  asa2 = tube(along: [[0, 0, 0], [-34 mm, 0, 0], [-34 mm, 90 mm, 0]], d: 8 mm, bend: 20 mm)
  sketch cuerpo on xz(-80 mm) { a = rect(84 mm, 34 mm, corner: 8 mm) - circle(d: 11 mm) }
  cuerpo = extrude(cuerpo, 150 mm, down: true)
''', desig='Pinza de retención de Al para neutro portante 25-35 mm2')
    P['precinto'] = _parte('Precinto plástico', ('"Nylon" (density: 1140 kg/m3)', '#15181c'),
        '''  sketch aro on xz { a = circle(d: 46 mm) - circle(d: 40 mm) + rect(9 mm, 9 mm, center: [0, 25 mm]) }
  aro = extrude(aro, 8 mm, both: true)
''', desig='Precinto plástico')
    P['protector_punta'] = _parte('Protector de punta de cable', ('"Caucho" (density: 1200 kg/m3)', '#c2412d'),
        '''  // rough: capuchón visto desde fuera, sin el hueco interior.
  sketch c on xz { c = circle(d: 16 mm) }
  capuchon = extrude(c, 45 mm, down: true)
''', desig='Protector de punta de cable para red preensamblada')
    for n in (3, 4):
        ang = [90, 210, 330] if n == 3 else [45, 135, 225, 315]
        R = 9.6 if n == 3 else 11.4
        cs = '\n'.join(f'    c{i} = circle(d: 16 mm, center: [{R * math.cos(math.radians(a)):.2f} mm, {R * math.sin(math.radians(a)):.2f} mm])' for i, a in enumerate(ang))
        P[f'haz_{n}'] = _parte(f'Cable preensamblado de {n} conductores', ('"Cable de Al con XLPE" (density: 2100 kg/m3)', '#23272e'),
            f'''  // rough: conductores rectos; el cable real va torcido. No está en la lista de la estructura.
  sketch seccion on xz {{
{cs}
    alma = circle(d: 8 mm)
  }}
  haz = extrude(seccion, largo, down: true)
''', _p('largo', 600, 200, 3000, 'Largo dibujado'))
    P['haz_puente'] = _parte('Puente de cable preensamblado', ('"Cable de Al con XLPE" (density: 2100 kg/m3)', '#23272e'),
        '''  // rough: el haz completo se dibuja como un solo cable de 24 mm.
  cable = tube(along: spline([[ax, -ay, az], [bx, -by, bz], [mx, 0, mz], [bx, by, bz], [ax, ay, az]]), d: 24 mm)
''', ''.join(f'  param {n} = {v} mm in -3000..3000 mm "{t}"\n' for n, v, t in
             [('ax', 0, 'Extremo X'), ('ay', 600, 'Extremo Y'), ('az', 0, 'Extremo Z'), ('bx', 100, 'Intermedio X'), ('by', 300, 'Intermedio Y'),
              ('bz', 0, 'Intermedio Z'), ('mx', 200, 'Centro X'), ('mz', 0, 'Centro Z')]))
    P['abrazadera_3p'] = _abrazadera(3)
    P['abrazadera_4p'] = _abrazadera(4)
    return P
