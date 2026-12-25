"""Pestañas del visor 3D: el despiece animado de cada familia y el mapa de materiales."""
import json

FAMILIAS = [
    ('Trifasicas', 'Trifásicas de medio voltaje', lambda c, n: n == 'MT' and c[0] == '3'),
    ('Monofasicas', 'Monofásicas de medio voltaje', lambda c, n: n == 'MT' and c[0] == '1'),
    ('Bajo_voltaje', 'Bastidores de bajo voltaje', lambda c, n: n == 'BT' and c[1] != 'P'),
    ('Preensamblado', 'Cable preensamblado', lambda c, n: n == 'BT' and c[1] == 'P'),
]
# clave -> (singular, plural) para las etiquetas del modelo.
ETIQUETA = {
    'cruceta': ('cruceta', 'crucetas'), 'pie': ('pie amigo', 'pies amigos'), 'punta': ('perno punta de poste', 'pernos punta'),
    'pin': ('perno pin', 'pernos pin'), 'abr3': ('abrazadera 3 pernos', 'abrazaderas 3 pernos'), 'abr4': ('abrazadera 4 pernos', 'abrazaderas 4 pernos'),
    'maq': ('perno máquina', 'pernos máquina'), 'u': ('perno U', 'pernos U'), 'corrida': ('perno rosca corrida', 'pernos rosca corrida'),
    'ojo': ('perno de ojo', 'pernos de ojo'), 'tojo': ('tuerca de ojo', 'tuercas de ojo'), 'aespiga': ('aislador pin', 'aisladores pin'),
    'asusp': ('aislador de suspensión', 'aisladores de suspensión'), 'arollo': ('aislador rollo', 'aisladores rollo'), 'horq': ('horquilla', 'horquillas'),
    'gterm': ('grapa terminal', 'grapas terminales'), 'gang': ('grapa angular', 'grapas angulares'), 'alambre': ('atadura de 2 m', 'ataduras de 2 m'),
    'varilla': ('varilla de armar', 'varillas de armar'), 'ch': ('conector H', 'conectores H'), 'bast': ('bastidor', 'bastidores'),
    'ret': ('retención', 'retenciones'), 'mens': ('ménsula', 'ménsulas'), 'pinsus': ('pinza de suspensión', 'pinzas de suspensión'),
    'pinret': ('pinza de retención', 'pinzas de retención'), 'tensor': ('tensor mecánico', 'tensores mecánicos'), 'prec': ('precinto', 'precintos'),
    'prot': ('protector de punta', 'protectores de punta'),
}
MATERIALES = [
    ('Aisladores', 'orange', ['aislador_pin', 'aislador_suspension', 'aislador_rollo']),
    ('Crucetas y pies amigos', 'blue', ['cruceta', 'cruceta_volado', 'pie_amigo']),
    ('Abrazaderas', 'purple', ['abrazadera_3p', 'abrazadera_4p']),
    ('Bastidores y ménsulas', 'green', ['bastidor_1', 'bastidor_2', 'bastidor_3', 'bastidor_4', 'bastidor_5', 'bastidor_volado_4', 'bastidor_volado_5', 'mensula']),
    ('Pernos y tuercas', 'red', ['perno_punta', 'perno_punta_doble', 'perno_pin', 'perno_u', 'perno_maquina', 'esparrago', 'perno_ojo', 'tuerca_ojo']),
    ('Grapas, pinzas y tensores', 'yellow', ['horquilla', 'grapa_terminal', 'grapa_angular', 'retencion', 'pinza_suspension', 'pinza_retencion', 'tensor_mecanico']),
]


def escribir(carpeta, sel, armadas, nombre, nota):
    todas = [nombre(e['codigo']) for e in sel]
    for archivo, titulo, es in FAMILIAS:
        fam = [e for e in sel if es(e['codigo'], e['nivel'])]
        if not fam:
            continue
        mov, filas = {}, []
        propias = {nombre(e['codigo']) for e in fam}
        for e in fam:
            n, a = nombre(e['codigo']), armadas[e['codigo']]
            grupos, marcas = {}, []
            for c in a.cuerpos:
                # why: el visor admite 40 movimientos por pestaña y los suma. Con pasos de 20, 40, 80… 640 mm
                # por eje y sentido bastan 36 para cualquier desplazamiento.
                for eje, v in enumerate(c['exp']):
                    k = round(abs(v) / 20)
                    for bit in range(6):
                        if k >> bit & 1:
                            mov.setdefault((eje, (20 << bit) * (1 if v > 0 else -1)), []).append(f'{n}.{c["nombre"]}')
                if c['clave']:
                    grupos.setdefault(c['clave'], []).append(c)
            for k, cs in grupos.items():
                # La etiqueta va en la pieza más alejada del poste, donde se lee mejor.
                p = f'{n}.{max(cs, key=lambda c: abs(c["o"][0]) + abs(c["o"][1]))["nombre"]}'
                marcas.append({'at': [f'{p}.x', f'{p}.y', f'{p}.z'], 'on': p,
                               'text': f'{len(cs)} {ETIQUETA[k][len(cs) > 1]}'})
            filas.append({'name': e['codigo'], 'value': f'{sum(map(len, grupos.values()))} piezas', 'parts': [n], 'warn': '0',
                          'zoom': True, 'hide': [x for x in todas if x != n], 'marks': marcas, 'note': nota(e)})
        t = {'title': titulo.split(' de ')[0] if archivo != 'Preensamblado' else 'Preensamblado', 'about': 'Toque una estructura y separe sus piezas',
             'show': 'model', 'format': '4.159', 'headline': titulo, 'look': [-0.75, -1, 0.42],
             'hide': [x for x in todas if x not in propias],
             'rows': [{'name': 'Separar piezas', 'slider': 'separar', 'range': [0, 1], 'start': 0, 'step': 0.01, 'shownAs': 'ratio', 'play': True}] + filas,
             'moves': [{'parts': ps, 'by': [f'separar * {v} mm' if i == eje else 0 for i in range(3)]} for (eje, v), ps in sorted(mov.items())]}
        (carpeta / f'{archivo}.tab.txt').write_text(json.dumps(t, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    usadas = {c['pieza'] for a in armadas.values() for c in a.cuerpos}
    filas = []
    for n, color, ps in MATERIALES:
        ps = [p for p in ps if p in usadas]
        if ps:
            filas.append({'name': n, 'color': color, 'parts': ps, 'value': '{parts.count:0}'})
    t = {'title': 'Materiales', 'about': 'Cuántas piezas de cada tipo hay en el patio', 'show': 'model', 'format': '4.159',
         'headline': f'{len(sel)} estructuras tipo', 'look': [-0.6, -1, 0.7], 'rows': filas,
         'note': 'Cantidades de las listas oficiales. Postes y conductores se dibujan solo como referencia.'}
    (carpeta / 'Materiales.tab.txt').write_text(json.dumps(t, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
