"""Reglas de armado: qué pieza va en qué sitio en cada una de las 49 estructuras.

Origen: la punta del poste en su eje. X = cruceta, Y = línea, Z = arriba. Milímetros.
La geometría sale de la hoja 2 de cada lámina oficial y las cantidades de la hoja 1.
Cada cuerpo cuenta como una unidad de la lista de materiales, para poder comparar.
"""
import math

# Descripción oficial -> palabras que la identifican (se cruza con materiales.csv).
CLAVES = {
    'cruceta': ('Cruceta de acero',), 'pie': ('Pie amigo',), 'punta': ('Perno pin punta de poste',),
    'pin': ('Perno pin de acero',), 'abr3': ('3 pernos',), 'abr4': ('4 pernos',), 'maq': ('Perno máquina',),
    'u': ('Perno "U"',), 'corrida': ('Perno rosca corrida',), 'ojo': ('Perno ojo',), 'tojo': ('Tuerca ojo',),
    'aespiga': ('Aislador espiga',), 'asusp': ('Aislador de suspensión',), 'arollo': ('Aislador rollo',),
    'horq': ('Horquilla',), 'gterm': ('terminal apernado',), 'gang': ('suspensión angular',), 'alambre': ('Alambre de Al',),
    'varilla': ('Varilla de armar',), 'ch': ('Conector de aleación',), 'bast': ('Bastidor',), 'ret': ('Retención preformada',),
    'mens': ('Ménsula',), 'pinsus': ('Pinza termoplástica',), 'pinret': ('Pinza de aleación',), 'tensor': ('Tensor mecánico',),
    'prec': ('Precinto',), 'prot': ('Protector de punta',),
}
NOMBRE = {
    'cruceta': 'cruceta', 'pie': 'pie_amigo', 'punta': 'perno_punta', 'pin': 'perno_pin', 'abr3': 'abrazadera', 'abr4': 'abrazadera',
    'maq': 'perno_maquina', 'u': 'perno_u', 'corrida': 'esparrago', 'ojo': 'perno_ojo', 'tojo': 'tuerca_ojo', 'aespiga': 'aislador_pin',
    'asusp': 'aislador_susp', 'arollo': 'aislador_rollo', 'horq': 'horquilla', 'gterm': 'grapa', 'gang': 'grapa', 'alambre': 'atadura',
    'varilla': 'varilla_armar', 'ch': 'conector', 'bast': 'bastidor', 'ret': 'retencion', 'mens': 'mensula', 'pinsus': 'pinza',
    'pinret': 'pinza', 'tensor': 'tensor', 'prec': 'precinto', 'prot': 'protector', None: 'conductor',
}


AGUJEROS = 38      # mm del tope del ala de la cruceta a la línea de sus agujeros


class Armado:
    def __init__(self, codigo, largo, r0):
        self.codigo, self.largo, self.r0 = codigo, largo, r0
        self.cuerpos, self.n = [], {}
        self.pon('poste', None, (0, 0, -largo), par={'largo': largo, 'r_punta': r0}, nombre='poste')

    def r(self, z):
        """Radio del poste a la cota z (negativa hacia abajo)."""
        return self.r0 + 0.0075 * max(0, -z)

    def pon(self, pieza, clave, o, x=(1, 0, 0), z=(0, 0, 1), par=None, espejo=None, exp=(0, 0, 0), nombre=None):
        base = nombre or NOMBRE[clave]
        if nombre != 'poste':
            self.n[base] = self.n.get(base, 0) + 1
            base = f'{base}_{self.n[base]}'
        self.cuerpos.append(dict(nombre=base, pieza=pieza, clave=clave, o=tuple(round(v, 2) for v in o),
                                 x=tuple(round(v, 6) for v in x), z=tuple(round(v, 6) for v in z),
                                 par={k: round(v, 2) for k, v in (par or {}).items()}, espejo=espejo, exp=tuple(round(v) for v in exp)))

    # --- conjuntos -----------------------------------------------------------
    def cadena(self, P, d, exp0, angular=False, conductor=True):
        """Horquilla + aislador de suspensión + grapa, desde el centro del ojo P hacia d."""
        x = (d[1], -d[0], 0)
        en = lambda k, dz=0: (P[0] + d[0] * k, P[1] + d[1] * k, P[2] + dz)
        ex = lambda k: (d[0] * k, d[1] * k, 0)
        self.pon('horquilla', 'horq', en(11), x, exp=ex(exp0 + 130))
        self.pon('aislador_suspension', 'asusp', en(77.5), x, exp=ex(exp0 + 270))
        if angular:
            self.pon('grapa_angular', 'gang', en(507.5), x, exp=ex(exp0 + 420))
            c = en(577.5)
            self.pon('varilla_armar', 'varilla', c, exp=ex(exp0 + 560))
            self.pon('conductor', None, (c[0], c[1] - 700, c[2]), par={'largo': 1400}, exp=ex(exp0 + 700))
        else:
            self.pon('grapa_terminal', 'gterm', en(507.5), x, exp=ex(exp0 + 420))
            if conductor:
                self.pon('conductor', None, en(698.5), x, par={'largo': 500}, exp=ex(exp0 + 560))

    def puente(self, ax, y1, y2, az, m, conector=True, exp=(0, 0, 500), h=160):
        """Puente entre dos grapas: sale recto 70 mm, sube, cruza recto sobre m y baja igual."""
        self.pon('puente', None, (0, 0, 0), exp=exp, nombre='puente',
                 par=dict(ax=ax, y1=y1, y2=y2, az=az, mx=m[0], my=m[1], mz=m[2], h=h))
        if conector:
            p, q = (m[0], m[1] + h, m[2]), (ax, y2 - 70, az)
            t = [b - a for a, b in zip(p, q)]
            L = math.hypot(*t)
            y = tuple(v / L for v in t)
            # Z del conector: la vertical, corregida para que sea perpendicular al cable.
            z = (-y[0] * y[2], -y[1] * y[2], 1 - y[2] ** 2)
            Lz = math.hypot(*z)
            z = tuple(v / Lz for v in z)
            x = (y[1] * z[2] - y[2] * z[1], y[2] * z[0] - y[0] * z[2], y[0] * z[1] - y[1] * z[0])
            self.pon('conector_h', 'ch', tuple((a + b) / 2 for a, b in zip(p, q)), x, z, exp=(exp[0], exp[1] + 200, exp[2] + 160))

    def espiga(self, x, y, zc, s, varilla=False, exp=(0, 0, 0)):
        """Perno pin + aislador + atadura sobre el ala de la cruceta (zc) o sobre la punta (zc=None)."""
        base = 57 if zc is None else zc + 152
        e = lambda k: (exp[0], exp[1], exp[2] + k)
        if zc is not None:
            self.pon('perno_pin', 'pin', (x, y, zc), exp=e(220))
        self.pon('aislador_pin', 'aespiga', (x, y, base), exp=e(430))
        self.pon('atadura_pin', 'alambre', (x, y, base), exp=e(620))

    def linea(self, x, z, exp, y=0, varilla=True):
        if varilla:
            self.pon('varilla_armar', 'varilla', (x, y, z), exp=(exp[0], exp[1], exp[2] + 760))
        self.pon('conductor', None, (x, y - 800, z), par={'largo': 1600}, exp=(exp[0], exp[1], exp[2] + 880))

    def abrazadera(self, z, n, d=(0, 1), salida=40, exp=(0, 0, 0)):
        self.pon(f'abrazadera_{n}p', f'abr{n}', (0, 0, z), (d[1], -d[0], 0), par={'r': self.r(z), 'salida': salida}, exp=exp)

    def crucetas(self, zc, doble, volado=False):
        rp = self.r(zc - 76) + 0.2
        lados = (1, -1) if doble else (1,)
        xp = 100 if doble else 84
        for s in lados:
            self.pon('cruceta_volado' if volado else 'cruceta', 'cruceta', (0, s * rp, zc), par={'largo': 2400, 'x_perno': xp},
                     espejo='xz' if s < 0 else None, exp=(0, s * 420, 0))
        # Pies amigos: del agujero de la cruceta a la abrazadera inferior.
        largo, xb = (1760, [1500]) if volado else (660, [500, -500])
        dz = math.sqrt(largo ** 2 - xb[0] ** 2)
        za = zc - 38 - dz
        ra = self.r(za)
        for s in lados:
            for j, x in enumerate(xb):
                y = ra + 4.6 + 6.6 * j
                a, b = x / largo, dz / largo
                esp = s * a > 0
                # El ala va abajo y hacia fuera: así deja libre el perno pin vecino.
                signo = -1 if a > 0 else 1
                self.pon('pie_amigo', 'pie', (0, s * y, za), (a, 0, b), (-b * signo, 0, a * signo), par={'entre': largo},
                         espejo='xz' if esp else None, exp=(x * 0.15, s * 420, -300))
                self.pon('perno_maquina', 'maq', (x, s * rp, zc - 38), (s, 0, 0), par={'apriete': y + 6.2 - rp},
                         exp=(x * 0.15, s * 640, -120))
        return rp, za, 2 * (rp + 6)

    def corrido(self, x, zc, sep, exp=None):
        self.pon('esparrago', 'corrida', (x, 0, zc - 38), par={'sep': sep}, exp=exp or (0, 0, -240))


def media_tension(cod, g):
    """cod: 3CP, 1VD…; g: geometría de la lámina (cm)."""
    fase, disp, fn = cod[0], cod[1], cod[2]
    a = Armado(cod, 2900 if cod in ('3BA', '3BD') else 1700 if disp == 'V' else 1500, 70)
    doble = fn != 'P'
    if disp == 'B':
        for i, z in enumerate((-200, -1200, -2200) if fase == '3' else (-200,)):
            if fn == 'A':
                a.abrazadera(z, 3, (1, 0), 36)
                a.pon('tuerca_ojo', 'tojo', (a.r(z) + 12, 0, z), (0, -1, 0), exp=(160, 0, 0))
                a.cadena((a.r(z) + 73, 0, z), (1, 0), 160, angular=True)
            else:
                ys = []
                for s, zz in ((1, z), (-1, z - 100)):
                    a.abrazadera(zz, 3, (0, s), 36, exp=(0, 0, 60 * s))
                    a.pon('tuerca_ojo', 'tojo', (0, s * (a.r(zz) + 12), zz), (s, 0, 0), exp=(0, s * 160, 60 * s))
                    a.cadena((0, s * (a.r(zz) + 73), zz), (0, s), 160)
                    ys.append(s * (a.r(zz) + 73 + 564.5))
                # El puente se abre 370 mm del eje para no acercarse a las abrazaderas, que están a tierra.
                a.puente(0, ys[1], ys[0], z + 66, (370, 0, z + 66), exp=(420, 0, 0))
        return a
    if disp == 'C' and fase == '1' and fn == 'R':
        a.abrazadera(-300, 3, (0, 1), 36)
        a.pon('tuerca_ojo', 'tojo', (0, a.r(-300) + 12, -300), exp=(0, 160, 0))
        a.cadena((0, a.r(-300) + 73, -300), (0, 1), 160)
        return a
    # Punta de poste: disposición centrada.
    if disp == 'C' and fn in 'PAD':
        a.pon('perno_punta_doble' if fn == 'A' else 'perno_punta', 'punta', (0, 0, 0), par={'r': 72.3}, exp=(0, 0, 200))
        for y in ((-100, 100) if fn == 'A' else (-100,)):
            a.espiga(0, y, None, 1, exp=(0, 0, 0))
        if fn in 'PA' or fase == '1':
            if fn != 'D':
                a.linea(0, 195, (0, 0, 0))
            else:
                a.pon('varilla_armar', 'varilla', (0, -100, 195), par={'largo': 220}, exp=(0, 0, 760))
    if disp == 'C' and fn in 'RD':
        z = {'1D': -400, '3R': -300, '3D': -500}[fase + fn]
        a.abrazadera(z, 4 if fn == 'D' else 3, (0, 1), 36)
        for s in ((1, -1) if fn == 'D' else (1,)):
            a.pon('tuerca_ojo', 'tojo', (0, s * (a.r(z) + 12), z), (s, 0, 0), exp=(0, s * 160, 0))
            a.cadena((0, s * (a.r(z) + 73), z), (0, s), 160)
        if fn == 'D':
            f = a.r(z) + 73 + 564.5
            # h=330: el puente pasa recto sobre la punta y baja lejos del poste.
            a.puente(0, -f, f, z + 66, (0, -100, 195), exp=(0, 0, 880), h=330)
    if fase == '1' and disp == 'C':
        return a
    # Crucetas. Se arman con zc en el tope del ala y al final suben AGUJEROS: la cota de la lámina
    # (0,20 m desde la punta en 3S y 3V) va a la línea de pernos, no al tope.
    desde = len(a.cuerpos)
    vol = disp == 'V'
    zc = {'CP': -500, 'CA': -500, 'CR': -500, 'CD': -700}.get(disp + fn, -200)
    rp, za, sep = a.crucetas(zc, doble, vol)
    zb = zc - 38
    if doble:
        a.abrazadera(za, 4, (0, 1), 40, exp=(0, 0, -420))
    else:
        a.abrazadera(za, 3, (0, 1), 40, exp=(0, 0, -420))
        a.pon('perno_u', 'u', (0, 0, zb), par={'r': rp}, exp=(0, -360, 0))
    fases = {'C': [-1, 1], 'S': [-1, 0, 1], 'V': [0, 1, 2] if fase == '3' else [2]}[disp]
    xpin = {'C': lambda i: 1050 * i, 'S': lambda i: (-1050, -400, 1050)[i + 1], 'V': lambda i: (600, 1400, 2050)[i]}[disp]
    xret = {'C': lambda i: 1100 * i, 'S': lambda i: (-1100, -100, 1100)[i + 1], 'V': lambda i: (650, 1350, 2100)[i]}[disp]
    ypin = rp + 40
    ztop = zc + 152 + 138
    if fn in 'PA':
        for i in fases:
            for s in ((1, -1) if doble else (1,)):
                a.espiga(xpin(i), s * ypin, zc, s, exp=(0, s * 420, 0))
            a.linea(xpin(i), ztop, (0, 0 if doble else 420, 0), y=0 if doble else ypin)
    if doble:
        # Pernos corridos que aprietan las dos crucetas; donde hay retención va un perno de ojo.
        libres = [100] if disp == 'S' and fn in 'RD' else [-100, 100]
        if fn == 'A':
            libres += {'C': [-1100, 1100], 'S': [-1100, 1100], 'V': [1100, 2100] if fase == '1' else [1100, 2100]}[disp]
        elif vol and fase == '1':
            libres += [1100]
        for x in libres:
            a.corrido(x, zc, sep)
    if fn in 'RD':
        for i in fases:
            x = xret(i)
            a.pon('perno_ojo', 'ojo', (x, 0, zb), par={'sep': sep}, exp=(0, 460, -120))
            a.cadena((x, sep / 2 + 70, zb), (0, 1), 480)
            if fn == 'D':
                a.pon('tuerca_ojo', 'tojo', (x, -(sep / 2 + 14), zb), (-1, 0, 0), exp=(0, -480, 0))
                a.cadena((x, -(sep / 2 + 75), zb), (0, -1), 480)
                a.espiga(xpin(i), -ypin, zc, -1, exp=(0, -420, 0))
                if vol and fase == '1':
                    a.pon('varilla_armar', 'varilla', (xpin(i), -ypin, ztop), par={'largo': 220}, exp=(0, -420, 760))
                a.puente(x, -(sep / 2 + 75 + 564.5), sep / 2 + 70 + 564.5, zb + 66, (xpin(i), -ypin, ztop), exp=(0, -300, 880))
    for c in a.cuerpos[desde:]:
        x, y, z = c['o']
        c['o'] = (x, y, round(z + AGUJEROS, 2))
    return a


def baja_tension(cod):
    n, disp, fn = int(cod[0]), cod[1], cod[2]
    PASO = {1: (0,), 2: (0,), 3: (-100, 100), 4: (-200, 200), 5: (-300, 300)}
    if disp in 'EO':
        alto = (n - 1) * 200 + 130
        a = Armado(cod, alto + 600, 80)
        z0 = -(alto / 2 + 150)
        zs = [z0 + (i - (n - 1) / 2) * 200 for i in range(n)]
        r = a.r(z0 + min(PASO[n])) + 4.5
        if disp == 'O':
            x, d0 = (0, -1, 0), 560
            a.pon(f'bastidor_volado_{n}', 'bast', (0, 0, z0), x, par={'r': a.r(z0) + 1.5}, exp=(250, 0, 0))
            lados = [(1, 0)]
        else:
            lados = {'P': [(1, 0)], 'R': [(0, 1)], 'D': [(0, 1), (0, -1)]}[fn]
            d0 = r
            for z in PASO[n]:
                a.abrazadera(z0 + z, 4 if fn == 'D' else 3, lados[0], 28)
        for d in lados:
            x = (d[1], -d[0], 0)
            en = lambda k, z: (d[0] * k, d[1] * k, z)
            ex = lambda k, z=0: (d[0] * k, d[1] * k, z)
            if disp == 'E':
                a.pon(f'bastidor_{n}', 'bast', en(d0, z0), x, exp=ex(220))
            for z in zs:
                a.pon('aislador_rollo', 'arollo', en(d0 + 75, z), x, exp=ex(420))
                if fn == 'P':
                    a.pon('atadura_rollo', 'alambre', en(d0 + 75, z), x, exp=ex(560))
                    c = en(d0 + 111.7, z)
                    a.pon('varilla_armar', 'varilla', c, exp=ex(700))
                    a.pon('conductor', None, (c[0], -700, z), par={'largo': 1400}, exp=ex(820))
                else:
                    a.pon('retencion', 'ret', en(d0 + 75, z), x, exp=ex(620))
                    a.pon('conductor', None, en(d0 + 265, z), x, par={'largo': 700}, exp=ex(760))
        if fn == 'D':
            f = d0 + 75 + 640
            for z in zs:
                m = r + 130
                a.puente(13, -f, f, z, (m, 0, z), conector=False, exp=(420, 0, 0))
                a.pon('conector_h', 'ch', (6.5, f - 32, z), exp=(420, 160, 0))
        return a
    # Preensamblado
    nc = int(cod[3])
    a = Armado(cod, 900, 80)
    z = -300
    r = a.r(z)
    if fn == 'P':
        a.abrazadera(z, 3, (1, 0), 30)
        a.pon('mensula', 'mens', (r + 4.5, 0, z), (0, -1, 0), exp=(200, 0, 0))
        a.pon('pinza_suspension', 'pinsus', (r + 114.5, 0, z - 26), (0, 1, 0), exp=(300, 0, -180))
        c = (r + 114.5, z - 126)
        prec, e = (-300, 160, 300), (300, 0, -380)
    elif fn == 'A':
        a.abrazadera(z, 3, (1, 0), 28)
        a.pon('bastidor_1', 'bast', (r + 4.5, 0, z), (0, -1, 0), exp=(200, 0, 0))
        a.pon('aislador_rollo', 'arollo', (r + 79.5, 0, z), (0, -1, 0), exp=(380, 0, 0))
        c = (r + 79.5 + 23.5 + 20, z)
        prec, e = (-280, -140, 140, 280), (560, 0, 0)
    if fn in 'PA':
        a.pon(f'haz_{nc}', None, (c[0], -700, c[1]), par={'largo': 1400}, exp=e, nombre='cable')
        for y in prec:
            a.pon('precinto', 'prec', (c[0], y, c[1]), exp=(e[0], y * 0.6, e[2] + 120))
        return a
    lados = (1,) if fn == 'R' else (1, -1)
    a.abrazadera(z, 3 if fn == 'R' else 4, (0, 1), 36)
    ini = 330 if fn == 'R' else 270
    for s in lados:
        x = (s, 0, 0)
        y = lambda k: (0, s * (r + k), z)
        ex = lambda k, dz=0: (0, s * k, dz)
        a.pon('tuerca_ojo', 'tojo', y(12), x, exp=ex(120))
        a.pon('tensor_mecanico', 'tensor', y(73 + 28), x, exp=ex(260))
        k = 73 + 28 + 315
        a.pon('pinza_retencion', 'pinret', y(k), x, exp=ex(400))
        a.pon('conductor', None, y(k + 82), x, par={'largo': ini - 86}, exp=ex(560), nombre='neutro')
        a.pon(f'haz_{nc}', None, y(k + ini), x, par={'largo': 800}, exp=ex(700), nombre='cable')
        for i in range(9 if fn == 'R' else 4):
            a.pon('precinto', 'prec', y(k + ini + 60 + i * (80 if fn == 'R' else 180)), x, exp=ex(700, 160))
        if fn == 'R':
            R, ang = (13.6, (90, 210, 330)) if nc == 3 else (13.6, (45, 135, 225, 315))
            for g in ang:
                q = math.radians(g)
                a.pon('protector_punta', 'prot', (R * math.cos(q), r + k + ini - 0.3, z + R * math.sin(q)), (-1, 0, 0), exp=ex(560, 200))
    if fn == 'D':
        f = r + k + ini + 60
        a.pon('haz_puente', None, (0, 0, z), par=dict(ax=36, ay=f, az=0, bx=130, by=f * 0.45, bz=0, mx=r + 60, mz=0), exp=(420, 0, 0), nombre='puente')
    return a
