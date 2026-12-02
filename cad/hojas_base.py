"""Marco común de las láminas: contexto, hoja con cajetín diferido, registro de soldaduras (ISO 2553), ajustes (ISO 286), inspección, tablas estándar."""
import math, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cadquery as cq
import draw
from draw import Sheet, wrap, wrapw, tw, T_N, T_S, T_T, T_MIN
from geom import *
import vistas
import iso286
import propuestas
from vistas import View, COTAS

import geom
REV = geom.REV       # letra del juego (geom.set_rev la cambia en el juego TT300-BX)


def circ(c, r, n=96, a0=0.0, a1=360.0):
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def polar(r, deg):
    return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))


def fillet_min(t):
    """Tamaño mínimo de filete (mm) según la parte más gruesa — AWS D1.1:2020 §7.13, Tabla 7.7: ≤6,4: 3; ≤12,7: 5; ≤19: 6; >19: 8."""
    return 3 if t <= 6.4 else 5 if t <= 12.7 else 6 if t <= 19 else 8


def mat_class(p):
    """Clase de achurado ISO 128-50 según el material de la pieza."""
    s = (p.material + " " + p.name).lower()
    if "a240" in p.material.lower() or "inoxidable" in p.material.lower():
        return "inox"
    if "uhmw" in s:
        return "plastico"
    if "madera" in s:
        return "madera"
    if "grafito" in s and "bronce" not in s:
        return "grafito"
    if "bronce" in s or "cuAl" in s.lower() or "cu" in s and "autolub" in s:
        return "bronce"
    if "inox" in s or "17-4" in s or "a240" in s:
        return "inox"
    return "acero"


def rev_fila(r, vigente, lineas=5, ancho=74.0):
    """Fila del cuadro de revisiones del cajetín (TT300-BX) para una emisión {letra, fecha, rev_calculo, descripcion}: la descripción se abrevia en
    palabra a «lineas» renglones del ancho de la columna (3,0 mm) y termina en «… Ver GEN-001» cuando no entra completa."""
    txt = (f"EMITIDO PARA REVISIÓN (cálculo BX rev. {r['rev_calculo']}): " if vigente else "") + str(r["descripcion"]).rstrip(".") + "."
    if len(wrapw(txt, ancho, 3.0)) > lineas:
        w_ = txt.split(" ")
        while w_ and len(wrapw(" ".join(w_).rstrip(" ,;:(") + "… Ver GEN-001.", ancho, 3.0)) > lineas:
            w_.pop()
        txt = " ".join(w_).rstrip(" ,;:(") + "… Ver GEN-001."
    firma = "A DEFINIR" if vigente else "—"
    return (r["letra"], r.get("fecha") or "—", txt, firma, firma, firma)


class Ctx:
    def __init__(self, m):
        self.m, self.g, self.D, self.P = m, m.g, m.D, m.g.P
        self.sup = supuestos(m.g)
        self.DV = m.g.DV
        self.M = m.g.M
        self.shapes = {p.key: cq.Compound.makeCompound(list(p.solid.vals())) for p in m.parts}
        if m.get("cil_camisa") and not m.get("cilindro_pv"):
            # TT300-BX rev. 7d: el cilindro fabricado (cad/cil_bx.py) reemplaza a la pieza comercial; las láminas de conjunto del núcleo dibujan el
            # cilindro con la clave «cilindro_pv» (forma compuesta de sus piezas, sin ítem de despiece: los globos de las piezas van en ACC-013)
            import cil_bx
            self.shapes["cilindro_pv"] = cq.Compound.makeCompound([s_ for k_ in cil_bx.KEYS for s_ in self.shapes[k_].Solids()])
        COTAS.set_shapes(self.shapes)
        self.hojas = []
        self.group_of = {}          # clave de pieza -> código de la pieza líder del plano
        self.balloons = {}          # plano -> set(pos)
        self.welds = []
        self.mat = {p.key: mat_class(p) for p in m.parts}
        if "cilindro_pv" in self.shapes and not m.get("cilindro_pv"):
            self.mat["cilindro_pv"] = "acero"
        g = self.g
        self.revs = [
            ("C", g.FECHA, "EMITIDO PARA REVISIÓN. Juego de planos de fabricación rehecho: conjunto, subconjuntos, piezas, soldaduras ISO 2553, ajustes ISO 286, inspección y listas. "
             "Valores leídos del JSON de diseño del núcleo.", "A DEFINIR", "A DEFINIR", "A DEFINIR"),
            ("B", "—", "Emisión anterior (planos básicos), reemplazada por la rev. C.", "—", "—", "—"),
        ]
        self.revisiones = None
        if g.opt == 4:
            # TT300-BX (README_BX §13.8): una sola letra por emisión para todo el paquete; historial en bx.revisiones (BX.REVISIONES_PLANOS).
            # El cuadro de revisiones del cajetín muestra las 3 últimas emisiones (la vigente arriba, descripción abreviada); el historial completo va en GEN-001.
            self.revisiones = revisiones_bx(self.D)
            # rev. 9e (Rev. E): la vigente en 3 renglones y las anteriores en 2, para que el cuadro con 3 emisiones ocupe lo mismo que con 2 (5 + 2)
            self.revs = [rev_fila(r_, i_ == 0, lineas=3 if i_ == 0 else 2) for i_, r_ in enumerate(reversed(self.revisiones[-3:]))]

    # --------------- copias locales de piezas ---------------
    def local(self, key, newkey, near=None, r=1e9, shift=(0, 0, 0), rot=0.0):
        sol = [x for x in self.shapes[key].Solids() if near is None or math.dist((x.Center().x, x.Center().y, x.Center().z), near) < r]
        c = cq.Compound.makeCompound(sol).translate(cq.Vector(*shift))
        if rot:
            c = c.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), rot)
        self.shapes[newkey] = c
        self.mat[newkey] = self.mat.get(key, "acero")
        return newkey

    def local_ang(self, key, newkey, a_deg, span_deg):
        sol = []
        for x in self.shapes[key].Solids():
            c = x.Center()
            d = ((math.degrees(math.atan2(c.y, c.x)) - a_deg + 180) % 360) - 180
            if abs(d) < span_deg / 2:
                sol.append(x)
        c = cq.Compound.makeCompound(sol).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -a_deg) if sol else None
        if c is not None:
            self.shapes[newkey] = c
            self.mat[newkey] = self.mat.get(key, "acero")
        return newkey if sol else None

    def parts(self, *keys):
        return [self.m.get(k) for k in keys if self.m.get(k)]

    def conflicto(self, cid):
        """Conflicto geométrico del núcleo activo (existe en la geometría del JSON) o None."""
        return (self.m.info.get("conflictos_ids") or {}).get(cid)

    def sh(self, *keys):
        return {k: self.shapes[k] for k in keys if k in self.shapes}

    def mass_of(self, *keys):
        return sum(p.mass_total for p in self.parts(*keys))

    def code(self, key):
        return self.m.get(key).code

    def plano_of(self, key):
        p = self.m.get(key)
        lead = self.group_of.get(key)
        return lead if lead else ("CATÁLOGO: " + (p.catalogo or "A DEFINIR POR CATÁLOGO") if p.comercial else p.code_lamina)


# piezas cuya lámina de fabricación queda RETENIDA mientras el conflicto del núcleo exista en la geometría (ids de modelo3d_tt300c.CONFLICTOS_NUCLEO)
RET_PIEZAS = {"cil_cajon": ("cilindro_pv", "cajon_pared_x", "cajon_pared_y", "cajon_munon", "cajon_tapa"),
              "placa_orejas": ("placa_leva", "placa_leva_h", "orejas"),
              "af2_pasadores": ("int_tornillo_af2", "int_disco_mesa", "mesa_anillo_inf"),
              "plancha_E": ("base_plancha", "cajon_pared_x", "cajon_pared_y", "cajon_munon", "cajon_tapa"),      # verificación pendiente del núcleo (no es choque)
              "pasE_refuerzo": ("pasador_E",),           # el pasador E entra en el refuerzo: se corrige en el pasador (núcleo)
              "oreja_refuerzo": ("orejas",),             # oreja de la diagonal fuera del refuerzo: posición de la oreja (núcleo)
              "mensula_refuerzo": ("mensula_mejilla", "mensula_oreja_inf")}     # modo guiado: mejillas de la ménsula fuera del refuerzo


class Hoja:
    def __init__(self, ctx, plano, titulo, escala, fmt="A1", material="Ver despiece", masa="—", trat="Ver notas", serie="FAB", items=(), grupo=""):
        self.ctx = ctx
        self.fmt = fmt
        self.s = Sheet(fmt)
        self.plano = plano if plano.startswith(CODE) else f"{CODE}-{plano}-{REV}"
        # el título identifica la variante del juego (H-05/H-06: AF2 ≠ A, W ≠ base)
        titulo = titulo if titulo.endswith(f"VARIANTE {ctx.g.variante}") else f"{titulo} — VARIANTE {ctx.g.variante}"
        self.titulo, self.escala, self.material, self.masa, self.trat = titulo, escala, material, masa, trat
        self.serie, self.items, self.grupo = serie, list(items), grupo
        self.tag = self.plano.replace(CODE + "-", "")
        ctx.hojas.append(self)
        ctx.balloons[self.plano] = set()
        COTAS.sheet = self.plano
        self.R = self.s.regions(ctx.revs)
        self.welds_here = []
        self.retenida = {}          # id del conflicto del núcleo -> motivo corto (solo choques que existen en la geometría)

    def retener(self, cid, motivo=None):
        """Retiene la lámina si el conflicto cid del núcleo está activo; devuelve True si lo está."""
        c = self.ctx.conflicto(cid)
        if c:
            self.retenida[cid] = motivo or c["corto"]
        return bool(c)

    def begin(self):
        COTAS.sheet = self.plano
        return self.s

    # ----- soldaduras -----
    def weld(self, jid, p, q, kind=None, other=None, all_round=None, field=False, extra_tail=(), sh=None, L=None, length=None, size=None, prep=None):
        """Símbolo ISO 2553 de la junta jid del registro (tamaños, proceso, WPS, END del registro; nada a mano)."""
        w = self.ctx.weld_by_id(jid)
        if w is None:
            return
        w["sheets"].add(self.plano)
        self.welds_here.append(jid)
        end_c = w["end"].replace(" · ", " ").replace(" 100 %", "100").replace(" 10 %", "10").replace("de la unión", "").strip()
        pre_ = propuestas.pre_of(w)
        ex3 = ["precal. s/WPS calificada"] if w.get("pasador_soldado") else ([f"precal. ≥ {pre_} °C"] if pre_ >= 65 else [])
        tail = [f"{jid} · {w['proceso']} · {w['wps_corto']}", f"{w['nivel']} · {end_c}"] + ([" · ".join(ex3)] if ex3 else []) + list(extra_tail)
        kd = kind or w["sym"]
        sz = size if size is not None else w["size_txt"]
        ln = length if length is not None else w.get("len_txt", "")
        pr = prep if prep is not None else w.get("prep_txt", "")
        ar = w["contorno"] if all_round is None else all_round
        # el símbolo (línea de referencia + rabo de texto) no debe salir de la zona de vistas: se vuelca al otro lado si hace falta
        sh_ = sh if sh in (1, -1) else (1 if q[0] >= p[0] else -1)
        wl_ = max(34.0, 8 + sum(tw(t_, T_N) for t_ in (sz, ln, pr)) + 12) if L is None else L
        ext_ = wl_ + max(tw(t_, T_N) for t_ in tail) + 6
        zr = getattr(self, "zone", self.R["left"])
        qm = 2 * p[0] - q[0]
        if sh_ == 1 and q[0] + ext_ > zr[2] and qm - ext_ > zr[0] + 5:
            q, sh_ = (qm, q[1]), -1
        elif sh_ == -1 and q[0] - ext_ < zr[0] and qm + ext_ < zr[2]:
            q, sh_ = (qm, q[1]), 1
        self.s.weld(p, q, kd, sz, ln, other=other if other is not None else w.get("other"), all_round=ar, field=field, tail=tail, sh=sh_, L=L, prep=pr, backing=w.get("backing"))
        if not hasattr(self.s, "reserved"):
            self.s.reserved = []
        xe = q[0] + sh_ * ext_
        self.s.reserved.append((min(q[0], xe, p[0]), min(q[1] - 12, p[1]), max(q[0], xe, p[0]), max(q[1] + 12, p[1])))

    def balloon(self, pos, p, q):
        self.s.balloon(p, q, pos)
        self.ctx.balloons[self.plano].add(pos)

    def info(self, n, total):
        g = self.ctx.g
        return dict(proj=("TT300-BX" if g.opt == 4 else "TT300-C") + " · TORNAMESA HIDRÁULICA " + (f"{f(g.P['W_tf'])} tf" if g.opt == 4 else "300 tf"), subproj=f"Variante {g.variante} · {g.variante_nombre}", titulo=self.titulo, plano=self.plano, lamina=f"{n} de {total}",
                    escala=self._escala_txt(), formato=f"{self.fmt} ({int(self.s.W)}×{int(self.s.H)})", material=self.material, masa=self.masa, trat=self.trat, rev=REV, fecha=g.FECHA, revs=self.ctx.revs,
                    aviso=ADVERTENCIA, estado=("RETENIDA (REQUIERE NÚCLEO, GEN-009) — EMITIDA PARA REVISIÓN — NO FABRICAR" if self.retenida else
                                               "EMITIDO PARA REVISIÓN — NO APTO PARA FABRICACIÓN HASTA SU APROBACIÓN"),
                    generales=("NOTAS GENERALES: EN ESTA LÁMINA." if self.tag.startswith("GEN-001") else "NOTAS GENERALES: VER GEN-001."))

    def _escala_txt(self):
        # lista explícita de escalas, igual que en el índice de GEN-001 (A-43, B-57, H-28)
        return self.escala

    def finish(self, n, total):
        s = self.s
        s.n_frame0 = len(s.m)
        s.frame(self.info(n, total))
        s.n_frame1 = len(s.m)
        W, H = s.W, s.H
        caj = (self.R["right"][0], 10.0, W - 10.0, self.R["right"][1] - 3.0)
        band = (self.R["right"][0] - 1.0, self.R["right"][1], s.W - 10.0, s.H - 10.0)
        s.declutter(forbid=[caj, band] + [(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5) for (x0, y0, x1, y1) in getattr(s, "block_rects", [])])
        s.interrumpir_lineas()
        return s

    def control_calidad(self):
        """Choques de texto, salida del marco e invasiones (cajetín; banda de notas por las vistas). Llamar después de finish()."""
        import colisiones as C
        s = self.s
        ents = list(s.m)
        n0, n1 = getattr(s, "n_frame0", len(ents)), getattr(s, "n_frame1", len(ents))
        body = ents[:n0] + ents[n1:]
        caj = (self.R["right"][0] + 0.5, 10.5, s.W - 10.5, self.R["right"][1] - 3.5, "cajetín")
        rects = [caj]
        v0, v1 = getattr(s, "n_views0", None), getattr(s, "n_views1", None)
        inv = C.invasiones(body, rects)
        if v0 is not None and v1 is not None:
            band = [(x0, y0, x1, y1, "bloque de notas/tablas") for (x0, y0, x1, y1) in getattr(s, "block_rects", [])]
            inv += C.invasiones(ents[v0:v1], band)
        return dict(choques=C.choques(ents), fuera=C.fuera_de_marco(body, s.W, s.H), invasiones=inv, movidos=getattr(s, "n_moved", 0),
                    lineas_texto=C.lineas_sobre_texto(body), cruces_globos=getattr(self, "cruces_globos", 0),
                    interrumpidas=getattr(s, "n_interrumpidas", 0))

    def ocupacion(self):
        """(vistas / área útil del marco, vistas / zona de vistas [área de dibujo], tinta / zona de vistas).
        «Vistas» = unión (rejilla de 4 mm) de los recuadros de las vistas, cortes y detalles; «zona de vistas» = marco menos cajetín, banda lateral y franja de tablas;
        «tinta» = celdas de 8 mm de la zona que contienen algún trazo, cota o texto (mide lo realmente dibujado, no el recuadro)."""
        s = self.s
        vs = getattr(s, "views", [])
        a = self.R["all"]
        tot = (a[2] - a[0]) * (a[3] - a[1])
        zone = getattr(self, "zone", None) or self.R["main"]
        zarea = max((zone[2] - zone[0]) * (zone[3] - zone[1]), 1.0)
        cells = set()
        for (x0, y0, x1, y1) in vs:
            for i in range(int(max(x0, zone[0]) // 4), int(min(x1, zone[2]) // 4) + 1):
                for j in range(int(max(y0, zone[1]) // 4), int(min(y1, zone[3]) // 4) + 1):
                    cells.add((i, j))
        A = len(cells) * 16.0
        fcells = set()
        for (x0, y0, x1, y1) in getattr(s, "footprints", []):
            for i in range(int(max(x0, zone[0]) // 4), int(min(x1, zone[2]) // 4) + 1):
                for j in range(int(max(y0, zone[1]) // 4), int(min(y1, zone[3]) // 4) + 1):
                    fcells.add((i, j))
        self.huella = len(fcells) * 16.0 / zarea
        # tinta: puntos de las entidades que caen en la zona
        ink = set()
        st = 8.0
        def mark(x, y):
            if zone[0] <= x <= zone[2] and zone[1] <= y <= zone[3]:
                ink.add((int(x // st), int(y // st)))
        for e in s.m:
            t = e.dxftype()
            try:
                if t == "LINE":
                    p, q = e.dxf.start, e.dxf.end
                    n = max(1, int(math.hypot(q.x - p.x, q.y - p.y) / (st / 2)))
                    for k in range(n + 1):
                        mark(p.x + (q.x - p.x) * k / n, p.y + (q.y - p.y) * k / n)
                elif t == "LWPOLYLINE":
                    pts = list(e.get_points("xy"))
                    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / (st / 2)))
                        for k in range(n + 1):
                            mark(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n)
                elif t == "CIRCLE":
                    c, r = e.dxf.center, e.dxf.radius
                    for k in range(max(8, int(2 * math.pi * r / (st / 2)))):
                        a_ = 2 * math.pi * k / max(8, int(2 * math.pi * r / (st / 2)))
                        mark(c.x + r * math.cos(a_), c.y + r * math.sin(a_))
                elif t == "TEXT":
                    p = e.dxf.insert
                    w_ = len(e.dxf.text) * e.dxf.height * 0.55
                    for k in range(int(w_ // (st / 2)) + 1):
                        mark(p.x + k * st / 2, p.y)
                elif t == "HATCH":
                    for path in e.paths:
                        for v in getattr(path, "vertices", []):
                            mark(v[0], v[1])
            except Exception:
                pass
        # las zonas reservadas por tablas y notas cuentan como ocupadas fuera de la zona de vistas; dentro de ella no hay
        return A / tot, A / zarea, len(ink) * st * st / zarea


# ----------------------------------------------------------------------------------------------
# soldaduras: registro único (tabla, símbolos y programa salen de aquí)
# ----------------------------------------------------------------------------------------------
def passes(z=None, t=None, groove=False):
    if groove:
        return max(2, math.ceil(t / 4.0))
    return 1 if z <= 6 else 2 if z <= 8 else 3 if z <= 12 else max(4, math.ceil(z / 4.0))


def build_welds(ctx):
    P, g, m, D = ctx.P, ctx.g, ctx.m, ctx.D
    BR, KG = g.BR, g.KG
    tb = g.tb
    W_ = []
    BX = g.opt == 4                     # TT300-BX: correcciones de la auditoría de soldaduras rev. 9c (el juego TT300-C no cambia)
    SM = (((getattr(g, "bx", None) or {}).get("mesa") or {}).get("soldaduras") or {}) if BX else {}
    PROC = "135"
    A5 = "ER70S-6 (AWS A5.18) / E7018 (AWS A5.1)"

    def add(desc, piezas, tipo, sym, z=None, t=None, prep="Sin preparación", prep_txt="", nivel="ISO 5817-B", end="VT 100 % · MT 100 %", wps=1, len_total=0.0, nota="", core=None,
            contorno=False, groove=False, aporte=A5, proc=PROC, other=None, len_txt="", modelada=True, jn=None, t_pre=None, jid=None, t_min=None):
        j = dict(id=jid or (f"J{jn:02d}" if jn else f"J{len(W_) + 1:02d}"), desc=desc, piezas=piezas, tipo=tipo, sym=sym, prep=prep, prep_txt=prep_txt, nivel=nivel, end=end, len_total=len_total, nota=nota, contorno=contorno,
                 aporte=aporte, proceso=proc, other=other, len_txt=len_txt, sheets=set(), wps=f"WPS-P{wps:02d} — {propuestas.ROTULO_WPS}", wps_corto=f"WPS-P{wps:02d}", wps_n=wps, modelada=modelada, groove=groove)
        if groove:
            j["t"] = t
            j["z"] = None
            j["a"] = None
            j["size_txt"] = f"s{fm(t, 0)}"
            j["garganta"] = f"CJP, penetración total t = {fm(t, 0)}"
            j["cateto"] = "—"
            j["pasadas"] = passes(t=t, groove=True)
            j["origen"] = "CJP (penetración completa); t de la parte más delgada"
        else:
            if core is not None:
                zz, org = float(core[0]), core[1]
            else:
                zz, org = float(fillet_min(t)), f"mínimo AWS D1.1:2020 Tabla 7.7 por la parte más gruesa (t = {fm(t, 0)} mm), a confirmar"
                if BX and t_min is not None:     # rev. 9c: con bajo hidrógeno el mínimo va por la parte MÁS DELGADA (AWS D1.1:2020 Tabla 7.7 nota; AISC 360-22 Tabla J2.4)
                    org = f"z{fm(zz, 0)} adoptado (a confirmar) ≥ mín. AWS D1.1:2020 T. 7.7 / AISC T. J2.4, parte más delgada t = {fm(t_min, 0)}, bajo H: {fm(fillet_min(t_min), 0)}"
            j["z"] = zz
            j["a"] = round(zz * 0.7071, 1)
            j["size_txt"] = f"z{fm(zz, 0)}"
            j["garganta"] = f"a = {fm(j['a'], 1)}"
            j["cateto"] = f"z = {fm(zz, 0)}"
            j["pasadas"] = passes(z=zz)
            j["origen"] = org
            j["t"] = t
        j["t_pre"] = float(t_pre if t_pre is not None else (t or 0.0))
        if t_min is not None:
            j["t_min"] = float(t_min)     # espesor de la parte más gruesa de la junta (precalentamiento AWS D1.1:2020 Tabla 5.8)
        if "ER309L" in aporte:
            j["t_pre"] = 0.0                  # inoxidable sobre inoxidable: sin precalentamiento (GEN-012), fuera de la Tabla 5.8
        W_.append(j)
        return j

    def add_n(jn, *a, **k):
        return add(*a, jn=jn, **k)

    def c(name):
        fr = g.fila(name)
        return f"{fm(fr['dem'], 0)}" if fr else "—"
    L_ch, Win, Wout, H_, Llug = P["L_ch"], BR["Win"], BR["Wout"], BR["H"], BR["Llug"]
    nb = int(P["n_br"])
    B = g.B
    # BAS
    sc_ = lambda k_: ctx.code(k_).replace(CODE + "-", "").replace("-" + REV, "")
    L_ml, L_mc = m.info.get("marco_long") or (B, B - 2 * P["rim_t"])
    n_esq = m.info.get("marco_esquinas", 2 if m.info.get("marco_long") else 4)     # esquinas largas–cortas que quedan (el marco se interrumpe en los soportes y en los refuerzos)
    add_n(1, "Marco perimetral largo – plancha base", f"{sc_('marco_largo')} / {sc_('base_plancha')}", "Filete en T, solo lado interior (pletina a ras del canto), continuo", "fillet", t=max(P["rim_t"], tb), len_total=2 * L_ml, wps=1, end="VT 100 % · MT 10 %", nivel="ISO 5817-C",
        contorno=False, len_txt="", t_min=min(P["rim_t"], tb))
    add_n(2, "Marco corto – plancha base", f"{sc_('marco_corto')} / {sc_('base_plancha')}", "Filete en T, solo lado interior (pletina a ras del canto), continuo", "fillet", t=max(P["rim_t"], tb), len_total=2 * L_mc, wps=1, end="VT 100 % · MT 10 %", nivel="ISO 5817-C", t_min=min(P["rim_t"], tb))
    if n_esq:
     add_n(3, "Marco largo – marco corto (esquinas)", f"{sc_('marco_largo')} / {sc_('marco_corto')}", f"Filete vertical en el rincón interior (extremo de la corta contra la cara interior de la larga), {n_esq} esquinas", "fillet", t=P["rim_t"], len_total=n_esq * P["rim_h"], wps=1, end="VT 100 % · MT 10 %", nivel="ISO 5817-C", t_min=P["rim_t"])
    if g.modo == 2:
        _welds_pivotado(ctx, add_n, c)
    INS = m.info.get("refuerzo")
    sob = sc_("refuerzo") if (INS and g.modo == 1) else sc_("base_plancha")
    if g.modo == 1:
     add_n(4, "Mejillas de ménsula – " + ("refuerzo de esquina" if INS else "plancha base"), f"BAS-005 / {sob}", "Filete en T, ambos lados de cada mejilla", "fillet", core=(P["w_br"], f"calculado (memoria, soldadura mejillas–base); mín. AWS D1.1:2020 Tabla 7.7 = {c('Filete mínimo mejillas–base')}, máx. AISC 360-22 J2.2b = t − 2 = {fm(P['t_ch'] - 2, 0)} mm"),
        t=P["t_ch"], len_total=2 * 2 * nb * L_ch, wps=2, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_br'], 0)}"))
     add_n(5, "Oreja superior – mejillas de ménsula", "BAS-006 / BAS-005", "Filete en T, 2 caras de la oreja contra cada mejilla", "fillet", t=P["t_ch"], len_total=nb * 2 * 2 * Llug, wps=2, end="VT 100 % · MT 100 %",
        other=dict(kind="fillet", size=f"z{fillet_min(P['t_ch'])}"))
     add_n(6, "Oreja inferior (bloque) – mejillas de ménsula", "BAS-007 / BAS-005", "Filete en T, ambos lados, cara superior del bloque", "fillet", t=BR["spacer"] + P["t_ch"], len_total=nb * 2 * Llug, wps=11, end="VT 100 % · MT 100 %",
        other=dict(kind="fillet", size=f"z{fillet_min(BR['spacer'] + P['t_ch'])}"))
     add_n(7, "Oreja inferior (bloque) – " + ("refuerzo de esquina" if INS else "plancha base"), f"BAS-007 / {sob}", "Filete perimetral del bloque", "fillet", t=max(BR["spacer"] + P["t_ch"] - ((INS["t"] - tb) if INS else 0), (INS["t"] if INS else tb)), len_total=nb * 2 * (Win + Llug), wps=11, end="VT 100 % · MT 100 %", contorno=True)
     add_n(8, "Bancada – plancha base", "ACC-001 / BAS-001", "Filete en T, ambos lados, continuo, precalentar 65 °C", "fillet", core=(P["w_bed_f"], "calculado (memoria, soldadura bancada–base)"), t=P["t_bed"], len_total=int(P["n_cyl"]) * 2 * 2 * KG["L_bed"], wps=3,
        end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_bed_f'], 0)}"))
    if g.boss:
        add_n(9, "Collar del pivote – plancha base", "BAS-002 / BAS-001", "Filete perimetral continuo", "fillet", core=(g.w_collar, f"calculado (memoria, collar del pivote); mín. AWS D1.1:2020 Tabla 7.7 = {c('Collar: filete mínimo')}"), t=g.h_boss,
            len_total=math.pi * g.D_boss, wps=4, end="VT 100 % · MT 100 %", contorno=True)
    ois = [o for o in m.info.get("orejas_refuerzo", [])]
    INS0 = m.info.get("refuerzo")
    j10_pre = (max(P["t_ear"], tb, float(INS0["t_d"]) if (ois and INS0) else 0.0) if BX else None)   # rev. 9c: parte más gruesa de la junta (base 22 o refuerzo 45), no la oreja
    j10 = add_n(10, "Orejas de izaje – plancha base" + (f" ({len(ois)} sobre el refuerzo de esquina)" if ois else ""), "IZA-001 / BAS-001" + (f", {sc_('refuerzo')}" if ois else ""), "Filete en T, ambos lados, L = 2R", "fillet", core=(P["w_ear"], f"calculado (memoria, orejas de izaje); mín. AWS D1.1:2020 Tabla 7.7 = {c('Oreja: filete mínimo')}"), t=P["t_ear"],
        len_total=4 * 2 * 2 * P["R_ear"], wps=5, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_ear'], 0)}"), t_pre=j10_pre)
    if BX:
        j10["origen"] += f" (el núcleo toma la parte más gruesa; por la más delgada, oreja de {fm(P['t_ear'], 0)} con bajo hidrógeno: {fm(fillet_min(P['t_ear']), 0)} mm)"
        if ois and INS0:
            j10["pre_txt"] = (f"{propuestas.precalentamiento(j10_pre)} °C mín. (parte más gruesa: refuerzo de esquina de {fm(INS0['t_d'], 0)} mm en las {len(ois)} orejas sobre el refuerzo; "
                              f"en las otras, sobre la base de {fm(tb, 0)}: {propuestas.precalentamiento(max(P['t_ear'], tb))} °C)")
    if INS:
        _welds_refuerzo(ctx, add, INS, sc_)
    # MES
    tp = g.tpr
    # N-03: secuencia de espesores de los anillos: partida tp + 3; empalmes (J11) en la partida; MES-002 se planea a tp antes de J12;
    # MES-004 se suelda a tp + 3 (J13) y su cara inferior se planea a tp después de soldar, junto con la plancha inferior (tbo + 3 → tbo)
    if g.mesa_entera:
        # TT300-BX rev. 7c: planchas enteras con los agujeros de los pasadores: sin empalmes de anillos (J11) ni uniones plancha–anillo (J12, J13)
        j12 = j13 = None
    else:
     add_n(11, "Empalmes de los anillos de pasadores (4 × 90°, superior e inferior)", "MES-002 / MES-004", f"A tope en V 60°, raíz 3, con respaldo (en la partida de {fm(tp + 3, 0)}, antes de planear)", "V", t=tp + 3, prep="V 60°, abertura de raíz 3 mm, cara de raíz 2 mm, respaldo de acero",
        prep_txt="60°", groove=True, len_total=2 * 4 * (g.Rt - g.prIn), wps=6, end="VT 100 % · UT 100 %")
     land_ = (g.R_pin - g.d_pin / 2 - BORDE_MIN) - g.prIn          # chaflán 1:4 del anillo: hasta 3 mm del agujero de pasador (B-04)
     j12 = add_n(12, "Plancha superior – anillo superior", "MES-001 / MES-002", f"A tope circunferencial, transición de espesores 1:4 (anillo ya planeado a {fm(tp, 0)})", "V", t=g.tt, t_pre=max(g.tt, tp), prep="V 60°, raíz 3 mm, respaldo; chaflán 1:4 en el lado de la plancha más gruesa",
        prep_txt="60°", groove=True, len_total=2 * math.pi * g.prIn, wps=6, end="VT 100 % · UT 100 %")
     j13 = add_n(13, "Plancha inferior – anillo inferior", "MES-003 / MES-004", f"A tope circunferencial, transición de espesores 1:4 (al soldar: plancha {fm(g.tbo + 3, 0)} = {fm(g.tbo, 0)} + 3 y anillo {fm(tp + 3, 0)} = {fm(tp, 0)} + 3, sobremetal en la cara inferior de ambos, planeada después)", "V", t=g.tbo + 3, t_pre=max(g.tbo + 3, tp + 3), prep="V 60°, raíz 3 mm, respaldo; chaflán 1:4 en el lado de la plancha más gruesa",
        prep_txt="60°", groove=True, len_total=2 * math.pi * g.prIn, wps=6, end="VT 100 % · UT 100 %")
     j12.update(t_thick=tp, land=land_)
     j13.update(t_thick=tp + 3, land=land_)
    _weld_pasadores(ctx, add)
    rin = [r for r in D["almas"]]
    add_n(14, "Almas anulares – planchas inferior y superior", "MES-005…007 / MES-001, 003", "Filete en T, ambos lados, continuo (4 líneas por alma)", "fillet", core=(P["w_web"], f"calculado (memoria, soldadura de almas y nervios) ({'supera el máx. AISC 360-22 J2.2b = t − 2 = ' + fm(P['t_web'] - 2, 0) + ' mm: pendiente del calculista (GEN-009)' if P['w_web'] > P['t_web'] - 2 else 'cumple mín. AWS D1.1:2020 Tabla 7.7'})"),
        t=P["t_web"], len_total=sum(2 * 2 * 2 * math.pi * r for r in rin), wps=7, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_web'], 0)}"))
    n_tr = len(rin)                                               # tramos de nervio por línea radial (cubo–A1, A1–A2, …)
    L_rib = sum(rib_lengths(ctx))
    add_n(15, "Nervios radiales – planchas, almas y cubo", "MES-008…010 / MES-001, 003, 005…007, 011", "Filete en T, ambos lados, continuo (a las 2 planchas y en los 2 extremos de cada tramo)", "fillet", core=(P["w_web"], "calculado (memoria, soldadura de almas y nervios)"), t=P["t_rib"],
        len_total=int(P["N_rib"]) * (2 * 2 * L_rib + 2 * 2 * n_tr * g.hw), wps=7, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_web'], 0)}"))
    add_n(16, "Empalme de cada alma anular", "MES-005…007", "A tope en V 60° (1 por alma)", "V", t=P["t_web"], prep="V 60°, raíz 2 mm, con respaldo", prep_txt="60°", groove=True, len_total=len(rin) * g.hw, wps=6, end="VT 100 % · UT 100 %")
    # B-07: una junta por plancha (espesores y longitudes propios); unión en T: el cubo apoya sobre la plancha, bisel 45° en el canto exterior del cubo
    for jid_, desc_, pz_, tt_ in (("J17a", "Cubo – plancha inferior (unión en T)", "MES-011 / MES-003", g.tbo + (0 if g.mesa_entera else 3)), ("J17b", "Cubo – plancha superior (unión en T)", "MES-011 / MES-001", g.tt)):
        jw_ = add(desc_, pz_, f"En T, bisel 45° en el canto exterior del cubo, raíz 2 mm, respaldo interior; penetración del espesor de la plancha (t = {fm(tt_, 0)})", "bevel", t=tt_, t_pre=(P["D_hub"] - g.d_bush) / 2,
                  prep="Bisel 45° en el cubo, raíz 2 mm, respaldo interior (unión en T)", prep_txt="45°", groove=True, len_total=math.pi * P["D_hub"], wps=6, end="VT 100 % · UT 100 %", jid=jid_)
        jw_["en_T"] = True
        jw_["t_alma"] = (P["D_hub"] - g.d_bush) / 2
        if g.opt == 4:
            jw_["txt_corto"] = True      # TT300-BX (planchas de 22): cota corta en el detalle de la unión en T (el detalle queda a 1:1 junto al otro)
    rc_ = ranuras_cierre(ctx)
    n_sl = sum(r[3] for r in rc_)
    j18 = add_n(18, "Cierre de la plancha superior (soldadura de ranura sobre almas y nervios)", "MES-001 / MES-005…010", f"Ranura 22×80 c/250, relleno completo ({n_sl} ranuras, tabla de MES-001)", "slot", t=g.tt, groove=True, prep="Ranura rectangular 22×80 pasante, relleno completo",
        prep_txt="", len_txt="80", nivel="ISO 5817-C", end="VT 100 % · MT 100 %", len_total=n_sl * 80.0, wps=12, modelada=False, nota="Ranuras no modeladas en 3D; posiciones en la tabla de MES-001 (PROPUESTA, confirmar)")
    j18.update(size_txt="c22", len_txt=f"{n_sl} × 80 (250)")
    if BX and g.mesa_entera and SM:
        _welds_mesa_bx(ctx, add, add_n, SM, W_)
    if g.opt and g.removable:
        tpb = g.tope("base")
        if tpb:
            wt = (P["w_tope"], f"calculado (memoria, topes de la interfaz); mín. AWS D1.1:2020 Tabla 7.7 = {fm(tpb['w_min'], 0)}; cabe bajo el chaflán de {fm(tpb['a_inf'], 0)} mm del sector")
            nsec = g.n_sec if g.opt != 3 or g.conf != 3 else int(P["bz_npad"])
            add_n(19, "Barras de tope – plancha base", "INT tope base / BAS-001", "2 filetes (frente y dorso de la barra), continuos", "fillet", core=wt, t=max(tb, P["b_tope"]), len_total=nsec * 2 * tpb["L"], wps=8,
                end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_tope'], 0)}"), nota="soldar antes del alivio y del rectificado de las caras")
            add_n(20, "Barras de tope – plancha inferior de la mesa", "INT tope mesa / MES-003", "2 filetes (frente y dorso de la barra), continuos", "fillet", core=wt, t=max(g.tbo, P["b_tope"]), len_total=g.n_sec * 2 * (g.tope("mesa") or tpb)["L"], wps=8,
                end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_tope'], 0)}"))
        if g.opt == 2 and g.tope("uhmw"):
            Lb_ = g.tope("uhmw")["L"]
            r0_ = g.Ri + 50
            r0j = min(m.info.get("uhmw_filete_r0", r0_), r0_ + Lb_)
            add_n(21, "Barras del rebaje UHMW – disco inoxidable de la base", "INT tope UHMW / INT disco base",
                  f"2 filetes, aporte inoxidable 309L: lado opuesto a la junta continuo en todo el largo; lado de la junta del disco desde r = {fm(r0j, 0)} (≥ 10 mm de la junta entre sectores, N-05)", "fillet", core=(P["w_tope"], "calculado (memoria, topes de la interfaz)"), t=max(g.I["tss"], P["b_tope"]),
                len_total=g.n_seg * (2 * Lb_ - (r0j - r0_)), wps=9, end="VT 100 % · PT 100 %", aporte="ER309L (AWS A5.9)", proc="135 / 141", other=dict(kind="fillet", size=f"z{fm(P['w_tope'], 0)}"))
    if g.wood:
        add_n(22, "Anillo de contención de la madera – plancha superior", "MAD anillo / MES-001", "Filete en T, ambos lados, continuo", "fillet", t=max(g.t_ring, g.tt), len_total=2 * math.pi * P["D_top"] / 2 * 2, wps=10, end="VT 100 % · MT 10 %",
            nivel="ISO 5817-C", other=dict(kind="fillet", size=f"z{fillet_min(max(g.t_ring, g.tt))}"))
    if g.FLG:
        _welds_leva(ctx, add_n)
    if g.opt == 4:                       # TT300-BX: CJP de los semidiscos y filetes del portador (tipo, tamaño, END y largo del bloque «bx» del JSON)
        import bx_welds
        bx_welds.welds(ctx, add_n)
        import cil_bx
        cil_bx.welds(ctx, add_n)          # rev. 7d: cilindro fabricado (solo con bx.cilindro)
    for w in W_:
        w["len_txt"] = w.get("len_txt", "")
    # respaldo de las CJP (B-32): removible (MR) donde la cara queda funcional; permanente (M) en el interior de la mesa
    for w in W_:
        if w["groove"] and "respaldo" in w["prep"] and not w.get("refuerzo_j") and not w.get("backing") and not w.get("no_backing"):
            mr = any(x in w["desc"] for x in ("Empalmes de los anillos", "Plancha superior – anillo", "Plancha inferior – anillo"))
            w["backing"] = "MR" if mr else "M"
            w["backing_txt"] = "MR: respaldo removible cerámico (PROPUESTA)" if mr else "M: respaldo permanente de acero 6×40 (PROPUESTA)"
            w["prep"] = w["prep"].replace("con respaldo", "respaldo").replace("respaldo de acero", "respaldo").replace("respaldo", "respaldo " + ("removible MR (cerámico)" if mr else "permanente M (acero 6×40)"), 1)
    # un WPS = una familia de junta y un rango de precalentamiento (A-03): los grupos mezclados se separan en WPS nuevos
    # rev. 9e (BX): las juntas nuevas con wps = 0 (J19) toman un número propio DESPUÉS de los ya asignados, sin renumerar los WPS existentes
    grp = {}
    for w in W_:
        if w["wps_n"]:
            grp.setdefault(w["wps_n"], []).append(w)
    nxt = max(grp) + 1
    for n in sorted(grp):
        sub = {}
        for w in grp[n]:
            sub.setdefault((propuestas.wps_family(w), propuestas.pre_of(w)), []).append(w)
        for i, (_k, ws) in enumerate(sorted(sub.items(), key=lambda kv: (any(w.get("refuerzo_j") for w in kv[1]), kv[1][0]["id"]))):
            if i == 0:
                continue
            for w in ws:
                w["wps_n"], w["wps_corto"], w["wps"] = nxt, f"WPS-P{nxt:02d}", f"WPS-P{nxt:02d} — {propuestas.ROTULO_WPS}"
            nxt += 1
    nuevos = {}
    for w_ in W_:                        # un WPS existente de la misma familia y el mismo precalentamiento (sin texto de familia propio) se reutiliza
        if w_["wps_n"] and not w_.get("fam_txt"):
            nuevos.setdefault((propuestas.wps_family(w_), propuestas.pre_of(w_)), w_["wps_n"])
    nuevos = {k_: v_ for k_, v_ in nuevos.items() if all(not x.get("fam_txt") for x in W_ if x["wps_n"] == v_)}
    for w in sorted(W_, key=lambda x: bool(x.get("wps_al_final"))):     # rev. 9g: J18 (no precalificada) toma el último número
        if not w["wps_n"]:
            k_ = (propuestas.wps_family(w), propuestas.pre_of(w))
            if k_ not in nuevos or w.get("wps_ensayo"):
                k_ = k_ + (("ensayo", w["id"]),) if w.get("wps_ensayo") else k_
                nuevos[k_], nxt = nxt, nxt + 1
            w["wps_n"], w["wps_corto"], w["wps"] = nuevos[k_], f"WPS-P{nuevos[k_]:02d}", (f"WPS-P{nuevos[k_]:02d} — {propuestas.ROTULO_WPS_ENSAYO}" if w.get("wps_ensayo") else f"WPS-P{nuevos[k_]:02d} — {propuestas.ROTULO_WPS}")
    ctx.welds = W_
    return W_


def _welds_mesa_bx(ctx, add, add_n, SM, W_):
    """TT300-BX rev. 9c (mesa de plancha entera, auditoría de soldaduras): las celdas quedan cerradas al montar la plancha superior, así que J14/J15 son
    filetes SOLO a la plancha inferior (y en los extremos de los nervios), la plancha superior se une por las ranuras J18 (rev. 9g: unión en T a través de ranura 15 × L sin respaldo, no precalificada;
    geometría del bloque bx.mesa.soldaduras.ranuras), el cubo va con J17a (PJP en T con el bisel en la pared del cubo, desde arriba antes de cerrar) y J17b
    (filete en el agujero central de la plancha superior, accesible con la mesa cerrada), y los extremos de los nervios contra el cubo son J15b (precalentamiento
    por la pared de 80 del cubo). El empalme de las almas J16 pasa a la junta precalificada B-U2a. Todos los tamaños salen del JSON (núcleo BX)."""
    P, g, D = ctx.P, ctx.g, ctx.D
    byid = {w["id"]: w for w in W_}
    sc = lambda k: ctx.code(k).replace(CODE + "-", "").replace("-" + REV, "") if ctx.m.get(k) else k
    cI, cS, cH = sc("mesa_plancha_inf"), sc("mesa_plancha_sup"), sc("mesa_cubo")
    RG, CB = SM.get("ranuras") or {}, SM.get("cubo") or {}
    if SM.get("topologia") and CB.get("cont"):
        return _welds_mesa_cont(ctx, add, SM, W_, byid, sc)
    t_hub = (P["D_hub"] - g.d_bush) / 2
    rin = D["almas"]
    N, n_tr = int(P["N_rib"]), len(D["almas"])
    zmin_ = fillet_min(min(P["t_web"], g.tbo))
    w = byid.get("J14")
    if w:
        w.update(desc="Almas anulares – plancha inferior", piezas=f"MES-005…007 / {cI}",
                 tipo="Filete en T, ambos lados, continuo, SOLO a la plancha inferior (la superior: J18)",
                 len_total=sum(2 * 2 * math.pi * r for r in rin), t_pre=float(max(P["t_web"], g.tbo)),
                 origen=f"calculado (memoria, almas y nervios); mín. T. 7.7 / J2.4 (parte más delgada) = {fm(zmin_, 0)}; §J2.2b no aplica (filete en T)")
    w = byid.get("J15")
    if w:
        L_rib = sum(rib_lengths(ctx))
        w.update(desc="Nervios radiales – plancha inferior y almas (extremos)", piezas=f"MES-008…010 / {cI}, MES-005…007",
                 tipo="Filete en T, ambos lados, continuo: a la plancha inferior y en los extremos contra las almas (la superior: J18; contra el cubo: J15b)",
                 len_total=N * (2 * L_rib + 2 * (2 * n_tr - 1) * g.hw), t_pre=float(max(P["t_rib"], g.tbo)),
                 origen=f"calculado (memoria, almas y nervios); mín. T. 7.7 / J2.4 (parte más delgada) = {fm(zmin_, 0)}; §J2.2b no aplica (filete en T)")
        j15b = add("Nervios del tramo 1 – cubo (extremos)", f"MES-008 / {cH}", f"Filete en T, ambos lados, vertical (3F) en el extremo de cada nervio del tramo 1 contra la cara del cubo ({N} nervios)", "fillet",
                   core=(P["w_web"], f"calculado (memoria, soldadura de almas y nervios); mín. AWS D1.1:2020 Tabla 7.7 / AISC 360-22 Tabla J2.4 por la parte más delgada = {fm(fillet_min(P['t_rib']), 0)}"),
                   t=P["t_rib"], t_pre=t_hub, len_total=N * 2 * g.hw, wps=7, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_web'], 0)}"), jid="J15b",
                   nota=f"precalentamiento por la parte más gruesa: pared del cubo de {fm(t_hub, 0)} mm (AWS D1.1:2020 Tabla 5.8)")
        W_.remove(j15b)
        W_.insert(W_.index(w) + 1, j15b)
    w = byid.get("J16")
    if w:
        w.update(tipo="A tope en V simple 45° (1 por alma), CJP precalificada B-U2a con respaldo permanente", prep="V 45°, abertura de raíz R = 6, talón f = 0, respaldo permanente M de acero 6×40",
                 prep_txt="45°", backing="M", backing_txt="M: respaldo permanente de acero 6×40 (PROPUESTA)", det=dict(ang=45.0, root=6.0, face=0.0),
                 fam_txt="Ranura en V simple 45° a tope con respaldo permanente de acero (R = 6, f = 0), penetración completa (CJP): AWS D1.1:2020 Figura 5.1, B-U2a (SMAW); con GMAW/FCAW, B-U2a-GF (verificar R y α en la edición vigente)",
                 pasadas_txt=f"{w['pasadas']} (raíz sobre respaldo + relleno + tapa)")
    A_ = CB.get("J17a")
    w = byid.get("J17a")
    if w and A_:
        S_, E_, z_ = float(A_["S"]), float(A_["E"]), float(A_["z_refuerzo"])
        org = f"núcleo BX (bx.mesa.soldaduras.cubo.J17a: FU {fm(A_['fu'], 3)} con H = {fm(CB['H_kN'], 1)} kN; {A_['norma']})"
        w.update(desc="Cubo – plancha inferior (PJP en T, bisel 45° en la pared del cubo)", piezas=f"{cH} / {cI}", sym="bevel",
                 tipo=f"PJP en T: bisel simple 45° × {fm(S_, 0)} en el canto exterior inferior de la pared del cubo ({fm(A_['t_pared'], 0)} mm junto al rebaje), E = {fm(E_, 0)} = S − 3, sin placa de apoyo; filete de refuerzo z{fm(z_, 0)}; soldada desde arriba antes de cerrar la mesa",
                 prep=f"Bisel 45° × {fm(S_, 0)} en el cubo (la parte biselada es la pared del cubo), abertura de raíz 0–2 mm; filete de refuerzo z{fm(z_, 0)} sobre la plancha",
                 prep_txt="45°", t=S_, pjp=(S_, E_), refuerzo=z_, size_txt=f"s{fm(E_, 0)} + z{fm(z_, 0)}", garganta=f"PJP: S = {fm(S_, 0)}, E = {fm(E_, 0)}; filete de refuerzo z{fm(z_, 0)}",
                 cateto=f"z = {fm(z_, 0)} (refuerzo)", pasadas=passes(t=S_, groove=True) + passes(z=z_), origen=org, t_pre=t_hub, en_T=False, no_backing=True,
                 en_T_pjp=dict(t=float(g.tbo), tw=float(A_["t_pared"]), S=S_, E=E_, z=z_), end="VT 100 % · MT 100 %", len_total=float(A_["largo"]), nota=f"Acceso: {A_['acceso']}. {org}",
                 other=dict(kind="fillet", size=f"z{fm(z_, 0)}"))
        w.pop("txt_corto", None)
    B_ = CB.get("J17b")
    w = byid.get("J17b")
    if w and B_:
        zb = float(B_["z"])
        org = f"núcleo BX (bx.mesa.soldaduras.cubo.J17b: FU {fm(B_['fu'], 3)} con H = {fm(CB['H_kN'], 1)} kN; {B_['norma']})"
        cD_ = sc("mesa_disco") if ctx.m.get("mesa_disco") else None       # rev. 9e: el agujero central está en el disco central torneado (MES-016)
        w.update(desc=(f"Cubo – plancha superior, en el disco central (filete en el agujero Ø{fm(2 * B_['r'], 0)} del disco, sobre la cara del cubo)" if cD_ else f"Cubo – plancha superior (filete en el agujero central Ø{fm(2 * B_['r'], 0)} de la plancha, sobre la cara del cubo)"),
                 piezas=f"{cH} / {cD_ or cS}", sym="fillet", groove=False,
                 tipo=f"Filete z{fm(zb, 0)} todo alrededor en el borde del agujero central Ø{fm(2 * B_['r'], 0)} {'del disco central (después de soldar J19)' if cD_ else 'de la plancha superior'}, sobre la cara superior del cubo: el canto exterior del cubo queda dentro de la mesa cerrada; esta unión se suelda desde arriba con la mesa cerrada",
                 prep="Sin preparación", prep_txt="", t=float(g.tt), z=zb, a=round(zb * 0.7071, 1), size_txt=f"z{fm(zb, 0)}", garganta=f"a = {fm(zb * 0.7071, 1)}", cateto=f"z = {fm(zb, 0)}", pasadas=passes(z=zb),
                 origen=org, t_pre=t_hub, en_T=False, contorno=True, end="VT 100 % · MT 100 %", len_total=float(B_["largo"]), nota=f"Acceso: {B_['acceso']}; holgura del cordón a la tapa retenedora {fm(B_['holgura_tapa'], 1)} mm. {org}",
                 filete_agujero=dict(z=zb, t=float(g.tt), tw=float(B_["t_pared"]), r=float(B_["r"]), en_disco=bool(B_.get("en_disco") and ctx.m.get("mesa_disco"))), other=None)
        w.pop("txt_corto", None)
        w.pop("t_alma", None)
    w = byid.get("J18")
    if w and RG:                          # rev. 9g (Rev. H, decisión del mandante 24-11-2026): unión en T a través de ranura 15 × L sin respaldo, NO precalificada
        Wd, fl, n = float(RG["ancho"]), float(RG["relleno"]), int(RG["n_total"])
        Ls_ = sorted({float(q["L"]) for q in RG["almas"] + RG["tramos"]})
        Ltx = " / ".join(fm(x, 0) for x in Ls_)
        hg_ = float(RG["holgura_lado"])
        DCr_ = (SM.get("disco_central") or {}) if ctx.m.get("mesa_disco") else {}
        w.update(desc="Cierre de la plancha superior: unión en T a través de ranura (penetración en ranura) sobre almas y nervios, sin respaldo, NO PRECALIFICADA", piezas=f"{cS} / MES-005…010",
                 tipo=f"Ranura {fm(Wd, 0)} × L (L = {Ltx} según el elemento, tabla de MES-001), extremos semicirculares R{fm(Wd / 2, 1)}, centrada en el canto del alma o nervio de {fm(RG['t_alma'], 0)} ({fm(hg_, 1)} por lado), sin respaldo; relleno completo {fm(fl, 0)} fundido al canto y a las dos paredes, esmerilado a ras ({n} ranuras)",
                 prep=f"Ranura pasante de {fm(Wd, 0)} (< t + 8 = {fm(g.tt + 8, 0)}: no precalificada) cortada antes de montar (plasma, ISO 9013 clase 3), eje sobre el eje del alma o nervio ±1; sin respaldo; paredes y canto a metal brillante",
                 no_backing=True, backing=None, backing_txt=None,
                 len_total=float(RG["largo_total"]), size_txt=f"c{fm(Wd, 0)}", len_txt=f"{n} × L (tabla)", garganta=f"penetración en ranura {fm(Wd, 0)} × L, relleno {fm(fl, 0)} (fusión al canto t = {fm(RG['t_alma'], 0)} y a 2 paredes de {fm(fl, 0)})", cateto="—",
                 origen="núcleo BX (bx.mesa.soldaduras.ranuras; rev. 9g: unión en T a través de ranura, no precalificada; rev. 9h: L mínimo por elemento con FU ≤ 1)", t_pre=float(g.tt), t=fl, nivel=RG.get("nivel", "ISO 5817-C"), end="VT 100 % · MT 100 %",
                 nota=f"Ranuras no modeladas en 3D; dibujadas en la planta de {cS} con su tabla (L por elemento). {RG.get('ejecucion', '')}. {RG.get('calificacion', '')}; UT no practicable"
                 + (f". Rev. 9f: {DCr_['ranura_tramo1']['nota']}" if DCr_.get("ranura_tramo1") else ""),
                 slot=dict(w=Wd, L=float(RG.get("L_max_usado") or RG["L"]), t=float(g.tt), pitch=float(RG["paso_objetivo"]), tw=float(P["t_web"]), sin_respaldo=True, holgura=hg_, L_txt=Ltx),
                 fam_txt=(f"Unión en T a través de ranura {fm(Wd, 0)} × L sin respaldo (penetración en ranura, relleno completo {fm(fl, 0)}, a ras), plana; NO PRECALIFICADA (ancho < t + 8): "
                          "CALIFICAR POR ENSAYO (cl. 6, PQR; probeta de la misma geometría con macroataque)"),
                 pasadas_txt=f"{max(2, math.ceil(fl / 4.0))} capas (relleno completo)", wps_ensayo=True, wps_al_final=True)
        w["wps_n"] = 0                    # WPS nuevo al final de la numeración (no se renumeran los existentes): «calificar por ensayo»
    DC = SM.get("disco_central") or {}
    if DC.get("ok") and ctx.m.get("mesa_disco"):     # rev. 9f: disco central torneado sobre el cubo, soldado a la plancha superior (CJP J19, respaldo = cubo)
        _welds_disco_central(ctx, add, W_, DC, sc, byid)


def _welds_mesa_cont(ctx, add, SM, W_, byid, sc):
    """TT300-BX rev. 9i (Rev. J, cambio del mandante 01-12-2026): nervios CONTINUOS del cubo al cilindro A3, almas A1/A2 en tramos rectos intercostales
    y A3 de placa cilindrada. La mesa se arma sobre la plancha SUPERIOR boca abajo: J14/J15 son filetes a ambos costados contra ella (sin ranuras ni
    destajes en la superior); J14c (extremos de los tramos rectos contra los costados de los nervios), J15b (nervio–cubo), J15c (nervio–cilindro); J16 =
    costura vertical CJP B-U2 del cilindro; J17a = filete del canto exterior del cubo a la plancha superior (por dentro, antes de cerrar); la plancha
    INFERIOR cierra la mesa con las ranuras J18 desde afuera (tabla de MES-003), incluidas 14 ranuras curvas sobre la pared del cubo. Todo del JSON."""
    P, g = ctx.P, ctx.g
    TP, RG, CB = SM["topologia"], SM.get("ranuras") or {}, SM.get("cubo") or {}
    cI, cS, cH = sc("mesa_plancha_inf"), sc("mesa_plancha_sup"), sc("mesa_cubo")
    cu = TP["cuerdas"]
    cA = [sc(f"mesa_alma{k}") for k in range(len(cu))]
    cC, cN = sc(f"mesa_alma{len(cu)}"), sc("mesa_nervio0")
    N, hw, zw = int(P["N_rib"]), float(g.hw), float(P["w_web"])
    t_hub = (P["D_hub"] - g.d_bush) / 2
    zmin_ = fillet_min(min(P["t_web"], g.tt))
    org = f"calculado (núcleo BX rev. 9i: filas «Filetes J14/J15 … plancha superior» y «Tramos rectos … J14c»); mín. AWS D1.1:2020 T. 7.7 / AISC 360-22 T. J2.4 (parte más delgada) = {fm(zmin_, 0)}; §J2.2b no aplica (filete en T)"
    NV, CI = TP["nervio"], TP["cilindro"]
    L_cu = sum(int(c["n"]) * float(c["largo"]) for c in cu)
    CR = SM.get("cierre") or {}
    if CR.get("sin_ranuras"):          # rev. 9j (Rev. K, mandante 02-12-2026): sin ranuras; base = plancha inferior
        return _welds_mesa_k(ctx, add, SM, W_, byid, sc, TP, CB, CR, cI, cS, cH, cu, cA, cC, cN, N, hw, zw, t_hub, NV, CI, L_cu)
    w = byid.get("J14")
    if w:
        w.update(desc="Tramos rectos A1/A2 y cilindro A3 – plancha superior", piezas=f"{', '.join(cA)}, {cC} / {cS}",
                 tipo="Filete en T, ambos costados, continuo, SOLO a la plancha superior (armado boca abajo, por dentro); la inferior: J18",
                 len_total=2 * L_cu + 2 * 2 * math.pi * float(CI["r"]), t_pre=float(max(P["t_web"], g.tt)), origen=org)
    w = byid.get("J15")
    if w:
        w.update(desc="Nervios continuos – plancha superior", piezas=f"{cN} / {cS}",
                 tipo="Filete en T, ambos costados, continuo, SOLO a la plancha superior (sin destajes en la plancha; nervio de una pieza); la inferior: J18",
                 len_total=N * 2 * float(NV["largo"]), t_pre=float(max(P["t_rib"], g.tt)), origen=org)
        i0 = W_.index(w) + 1
        j14c = add("Tramos rectos A1/A2 – costados de los nervios (extremos)", f"{', '.join(cA)} / {cN}",
                   f"Filete en T, ambos lados, vertical (3F) en cada extremo oblicuo ({fm(cu[0]['angulo_extremo'], 1)}° fuera de escuadra) del tramo recto contra el costado del nervio continuo ({sum(int(c['n']) for c in cu)} tramos)", "fillet",
                   core=(zw, org), t=P["t_web"], t_pre=float(max(P["t_web"], P["t_rib"])), len_total=sum(int(c["n"]) for c in cu) * 2 * 2 * hw, wps=7, end="VT 100 % · MT 100 %",
                   other=dict(kind="fillet", size=f"z{fm(zw, 0)}"), jid="J14c",
                   nota="Ángulo diedro ≈ 77° (lado agudo) / 103° (lado obtuso): filete en T dentro de 60°–135° (AWS D1.1:2020 cl. 5.4 / Fig. 5.4, a confirmar en la edición vigente); en el lado agudo el tamaño se mide como cateto efectivo")
        j15b = add("Nervios continuos – cubo (extremo interior)", f"{cN} / {cH}", f"Filete en T, ambos lados, vertical (3F) en el extremo interior de cada nervio contra la cara del cubo ({N} nervios)", "fillet",
                   core=(zw, f"calculado (memoria, soldadura de almas y nervios); mín. AWS D1.1:2020 Tabla 7.7 / AISC 360-22 Tabla J2.4 por la parte más delgada = {fm(fillet_min(P['t_rib']), 0)}"),
                   t=P["t_rib"], t_pre=t_hub, len_total=N * 2 * hw, wps=7, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(zw, 0)}"), jid="J15b",
                   nota=f"precalentamiento por la parte más gruesa: pared del cubo de {fm(t_hub, 0)} mm (AWS D1.1:2020 Tabla 5.8)")
        j15c = add("Nervios continuos – cilindro A3 (extremo exterior)", f"{cN} / {cC}", f"Filete en T, ambos lados, vertical (3F) en el extremo exterior de cada nervio contra la cara interior del cilindro ({N} nervios)", "fillet",
                   core=(zw, org), t=P["t_rib"], t_pre=float(max(P["t_rib"], P["t_web"])), len_total=N * 2 * hw, wps=7, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(zw, 0)}"), jid="J15c")
        for j_ in (j14c, j15b, j15c):
            W_.remove(j_)
        for k_, j_ in enumerate((j15b, j15c)):
            W_.insert(i0 + k_, j_)
        W_.insert(W_.index(byid["J14"]) + 1 if byid.get("J14") in W_ else i0, j14c)
    w = byid.get("J16")
    if w:
        w.update(desc="Costura vertical del cilindro A3 (placa cilindrada)", piezas=cC,
                 tipo="A tope en V simple 60°, CJP precalificada B-U2 soldada por ambos lados con resanado (1 costura, al centro de un vano entre nervios); esmerilada a ras por dentro y por fuera",
                 prep="V 60°, abertura de raíz R = 0–3, talón f = 0–3; resanado de la raíz hasta metal sano por el reverso", prep_txt="60°", backing=None, backing_txt=None, sin_respaldo=True, des="B-U2",
                 det=dict(ang=60.0, root=3.0, face=2.0), len_total=hw * int(CI["costuras"]), end="VT 100 % · UT 100 %",
                 fam_txt="Ranura en V simple 60° a tope, sin respaldo, soldada por ambos lados con resanado, penetración completa (CJP): AWS D1.1:2020 Figura 5.1, B-U2 (SMAW; con GMAW/FCAW, B-U2-GF; verificar en la edición vigente)",
                 pasadas_txt=f"{w['pasadas']} (lado 1 + resanado + lado 2)", nota=f"{CI['costura']}. ε de conformado {fm(CI['eps_pct'], 2)} % ≤ {fm(CI['eps_lim'], 0)} %: sin tratamiento térmico (ASME VIII UCS-79 como referencia)")
    A_ = CB.get("J17a")
    w = byid.get("J17a")
    if w and A_:
        z_ = float(A_["z"])
        o_ = f"núcleo BX (bx.mesa.soldaduras.cubo.J17a: FU {fm(A_['fu'], 3)} con H = {fm(CB['H_kN'], 1)} kN; {A_['norma']})"
        w.update(desc="Cubo – plancha superior (filete del canto exterior del cubo, por dentro)", piezas=f"{cH} / {cS}", sym="fillet", groove=False,
                 tipo=f"Filete en T z{fm(z_, 0)} todo alrededor del canto exterior del cubo (Ø{fm(2 * A_['r'], 0)}) contra la cara interior de la plancha superior; por dentro, con la mesa abierta, antes de cerrar con la plancha inferior",
                 prep="Sin preparación", prep_txt="", t=float(g.tt), z=z_, a=round(z_ * 0.7071, 1), size_txt=f"z{fm(z_, 0)}", garganta=f"a = {fm(z_ * 0.7071, 1)}", cateto=f"z = {fm(z_, 0)}",
                 pasadas=passes(z=z_), origen=o_, t_pre=t_hub, en_T=False, contorno=True, end="VT 100 % · MT 100 %", len_total=float(A_["largo"]),
                 nota=f"Acceso: {A_['acceso']}. Destijer superior {fm(CB['destijer_cubo'], 0)}×{fm(CB['destijer_cubo'], 0)} de los nervios contra el cubo (libra el cordón). {o_}",
                 other=dict(kind="fillet", size=f"z{fm(z_, 0)}"))
        for k_ in ("txt_corto", "t_alma", "en_T_pjp", "pjp", "refuerzo", "no_backing"):
            w.pop(k_, None)
    B_ = CB.get("J17b")
    w = byid.get("J17b")
    if w and B_:
        zb = float(B_["z"])
        o_ = f"núcleo BX (bx.mesa.soldaduras.cubo.J17b: FU {fm(B_['fu'], 3)} con H = {fm(CB['H_kN'], 1)} kN; {B_['norma']})"
        cD_ = sc("mesa_disco") if ctx.m.get("mesa_disco") else None
        w.update(desc=(f"Cubo – disco central (filete en el agujero Ø{fm(2 * B_['r'], 0)} del disco, sobre la cara del cubo)" if cD_ else f"Cubo – plancha superior (filete en el agujero central Ø{fm(2 * B_['r'], 0)})"),
                 piezas=f"{cH} / {cD_ or cS}", sym="fillet", groove=False,
                 tipo=f"Filete z{fm(zb, 0)} todo alrededor en el borde del agujero central Ø{fm(2 * B_['r'], 0)} {'del disco central (después de J19)' if cD_ else 'de la plancha superior'}, sobre la cara superior del cubo; desde arriba con la mesa cerrada y volteada",
                 prep="Sin preparación", prep_txt="", t=float(g.tt), z=zb, a=round(zb * 0.7071, 1), size_txt=f"z{fm(zb, 0)}", garganta=f"a = {fm(zb * 0.7071, 1)}", cateto=f"z = {fm(zb, 0)}", pasadas=passes(z=zb),
                 origen=o_, t_pre=t_hub, en_T=False, contorno=True, end="VT 100 % · MT 100 %", len_total=float(B_["largo"]), nota=f"Acceso: {B_['acceso']}; holgura del cordón a la tapa retenedora {fm(B_['holgura_tapa'], 1)} mm. {o_}",
                 filete_agujero=dict(z=zb, t=float(g.tt), tw=float(B_["t_pared"]), r=float(B_["r"]), en_disco=bool(B_.get("en_disco") and ctx.m.get("mesa_disco"))), other=None)
        w.pop("txt_corto", None)
        w.pop("t_alma", None)
    w = byid.get("J18")
    if w and RG:
        Wd, fl, n = float(RG["ancho"]), float(RG["relleno"]), int(RG["n_total"])
        els = RG["almas"] + RG["tramos"] + ([RG["cubo"]] if RG.get("cubo") else [])
        Ls_ = sorted({float(q["L"]) for q in els})
        Ltx = " / ".join(fm(x, 0) for x in Ls_)
        hg_ = float(RG["holgura_lado"])
        w.update(desc="Cierre de la plancha INFERIOR desde afuera: unión en T a través de ranura sobre nervios, tramos rectos, cilindro A3 y pared del cubo, sin respaldo, NO PRECALIFICADA",
                 piezas=f"{cI} / {cN}, {', '.join(cA)}, {cC}, {cH}",
                 tipo=f"Ranura {fm(Wd, 0)} × L (L = {Ltx} según el elemento, tabla de {cI}), extremos semicirculares R{fm(Wd / 2, 1)}, centrada en el canto del atiesador de {fm(RG['t_alma'], 0)} ({fm(hg_, 1)} por lado; en el cubo, sobre la pared), sin respaldo; relleno completo {fm(fl, 0)} fundido al canto y a las dos paredes, esmerilado a ras ({n} ranuras)",
                 prep=f"Ranura pasante de {fm(Wd, 0)} (< t + 8 = {fm(g.tbo + 8, 0)}: no precalificada) cortada antes de montar (plasma, ISO 9013 clase 3), eje sobre el eje del atiesador ±1 (rectas sobre nervios y tramos rectos, curvas sobre el cilindro y el cubo); sin respaldo; paredes y canto a metal brillante",
                 no_backing=True, backing=None, backing_txt=None, t=fl, t_pre=float(max(g.tbo, t_hub)),
                 len_total=float(RG["largo_total"]), size_txt=f"c{fm(Wd, 0)}", len_txt=f"{n} × L (tabla)", garganta=f"penetración en ranura {fm(Wd, 0)} × L, relleno {fm(fl, 0)} (fusión al canto t = {fm(RG['t_alma'], 0)} y a 2 paredes de {fm(fl, 0)})", cateto="—",
                 origen="núcleo BX (bx.mesa.soldaduras.ranuras; rev. 9i: en la plancha INFERIOR, regla 25-11: L mínimo por elemento con FU ≤ 1, L ≥ 30; carga vertical por contacto)", nivel=RG.get("nivel", "ISO 5817-C"), end="VT 100 % · MT 100 %",
                 nota=f"Ranuras no modeladas en 3D; dibujadas en la planta de {cI} con su tabla. {RG.get('ejecucion', '')}. {RG.get('calificacion', '')}; UT no practicable",
                 slot=dict(w=Wd, L=float(RG.get("L_max_usado") or RG["L"]), t=float(g.tbo), pitch=float(RG["paso_objetivo"]), tw=float(P["t_web"]), sin_respaldo=True, holgura=hg_, L_txt=Ltx, tabla=cI),
                 fam_txt=(f"Unión en T a través de ranura {fm(Wd, 0)} × L sin respaldo (penetración en ranura, relleno completo {fm(fl, 0)}, a ras), plana desde afuera; NO PRECALIFICADA (ancho < t + 8): "
                          "CALIFICAR POR ENSAYO (cl. 6, PQR; probeta de la misma geometría con macroataque)"),
                 pasadas_txt=f"{max(2, math.ceil(fl / 4.0))} capas (relleno completo)", wps_ensayo=True, wps_al_final=True)
        w["wps_n"] = 0
    DC = SM.get("disco_central") or {}
    if DC.get("ok") and ctx.m.get("mesa_disco"):
        _welds_disco_central(ctx, add, W_, DC, sc, byid)


def _welds_mesa_k(ctx, add, SM, W_, byid, sc, TP, CB, CR, cI, cS, cH, cu, cA, cC, cN, N, hw, zw, t_hub, NV, CI, L_cu):
    """TT300-BX rev. 9j (Rev. K, decisión del mandante 02-12-2026): mesa SIN RANURAS. Se arma sobre la plancha INFERIOR (base): nervios continuos y
    cubo con filetes por ambos costados (J15, J15b) y J17a (cubo–inferior); la plancha SUPERIOR se suelda a los nervios por dentro, por ambos costados, con
    el brazo del soldador por el perímetro (J15s, desde A1 hacia afuera; zona del cubo solo apoyada); tramos rectos de A1/A2 y cilindro A3 al final, desde el
    exterior, con filete POR UN LADO (J14 a las dos planchas, J14c en los extremos contra los nervios); J16 costura del cilindro. Todo del JSON."""
    P, g = ctx.P, ctx.g
    zmin_ = fillet_min(min(P["t_web"], g.tbo))
    org = f"calculado (núcleo BX rev. 9j: filas «Filetes J15 …», «Filetes J15s …», «… J14 z… POR UN LADO», «… J14c …»); mín. AWS D1.1:2020 T. 7.7 / AISC 360-22 T. J2.4 (parte más delgada) = {fm(zmin_, 0)}; §J2.2b no aplica (filete en T)"
    NS = CR.get("nervio_superior") or {}
    r0s, r1s = float(NS.get("r0", 300.0)), float(NS.get("r1", NV["r1"]))
    w = byid.get("J14")
    if w:
        w.update(desc="Tramos rectos A1/A2 y cilindro A3 – planchas inferior y superior (por un lado, desde el exterior)", piezas=f"{', '.join(cA)}, {cC} / {cI}, {cS}",
                 tipo="Filete en T POR UN LADO (cara exterior del tramo o del cilindro), continuo, contra cada plancha; montados al final desde el perímetro (primero A1, luego A2, al final A3)",
                 len_total=2 * L_cu + 2 * 2 * math.pi * float(CI["r"]), t_pre=float(max(P["t_web"], g.tt)), origen=org, other=None,
                 nota="Filete por un lado: la carga vertical pasa por contacto de los cantos contra las planchas (separación ≤ 1 mm) y el filete solo toma el corte horizontal (sin giro alrededor de la raíz). ISO 5817-C; VT con espejo/boroscopio")
    w = byid.get("J15")
    if w:
        w.update(desc="Nervios continuos – plancha inferior (base del armado)", piezas=f"{cN} / {cI}",
                 tipo="Filete en T, ambos costados, continuo, a la plancha INFERIOR en todo el largo del nervio (armado sobre ella, abierto)",
                 len_total=N * 2 * float(NV["largo"]), t_pre=float(max(P["t_rib"], g.tbo)), origen=org)
        i0 = W_.index(w) + 1
        j15s = add("Nervios continuos – plancha superior (por dentro, desde el perímetro)", f"{cN} / {cS}",
                   f"Filete en T, ambos costados, continuo, a la plancha SUPERIOR desde R{fm(r0s, 0)} (A1) hasta el extremo del nervio (R{fm(r1s, 0)}), por dentro con el brazo del soldador por el perímetro, antes de montar A1/A2/A3; zona del cubo R{fm(P['D_hub'] / 2, 0)}–R{fm(r0s, 0)} sin soldar (contacto)", "fillet",
                   core=(zw, org), t=P["t_rib"], t_pre=float(max(P["t_rib"], g.tt)), len_total=N * 2 * (r1s - r0s), wps=7, end="VT 100 % (espejo/boroscopio) · MT donde se alcance",
                   other=dict(kind="fillet", size=f"z{fm(zw, 0)}"), jid="J15s",
                   nota="Alcance del brazo: canal de " + fm(float((CR.get('alcance') or {}).get('canal', 0)), 0) + " mm en R" + fm(r0s, 0) + " y " + fm(float((CR.get('alcance') or {}).get('profundidad', 0)), 0) + " mm de profundidad: VERIFICAR EN MAQUETA antes de producción. ISO 5817-C")
        j15s["nivel"] = "ISO 5817-C"
        j14c = add("Tramos rectos A1/A2 – costados de los nervios (extremos, por un lado)", f"{', '.join(cA)} / {cN}",
                   f"Filete en T POR UN LADO (cara exterior), vertical (3F) en cada extremo oblicuo ({fm(cu[0]['angulo_extremo'], 1)}° fuera de escuadra) del tramo recto contra el costado del nervio continuo ({sum(int(c['n']) for c in cu)} tramos), desde el exterior", "fillet",
                   core=(zw, org), t=P["t_web"], t_pre=float(max(P["t_web"], P["t_rib"])), len_total=sum(int(c["n"]) for c in cu) * 2 * hw, wps=7, end="VT 100 % · MT 100 %",
                   other=None, jid="J14c", nota="Lado exterior (accesible desde el perímetro); el lado interior queda cerrado. Ángulo diedro ≈ 77° / 103°: filete en T dentro de 60°–135° (AWS D1.1:2020, a confirmar en la edición vigente)")
        j15b = add("Nervios continuos – cubo (extremo interior)", f"{cN} / {cH}", f"Filete en T, ambos lados, vertical (3F) en el extremo interior de cada nervio contra la cara del cubo ({N} nervios), con la mesa abierta", "fillet",
                   core=(zw, f"calculado (memoria, soldadura de almas y nervios); mín. AWS D1.1:2020 Tabla 7.7 / AISC 360-22 Tabla J2.4 por la parte más delgada = {fm(fillet_min(P['t_rib']), 0)}"),
                   t=P["t_rib"], t_pre=t_hub, len_total=N * 2 * hw, wps=7, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(zw, 0)}"), jid="J15b",
                   nota=f"precalentamiento por la parte más gruesa: pared del cubo de {fm(t_hub, 0)} mm (AWS D1.1:2020 Tabla 5.8)")
        for j_ in (j15s, j14c, j15b):
            W_.remove(j_)
        for k_, j_ in enumerate((j15s, j15b)):
            W_.insert(i0 + k_, j_)
        W_.insert(W_.index(byid["J14"]) + 1 if byid.get("J14") in W_ else i0, j14c)
    w = byid.get("J16")
    if w:
        w.update(desc="Costura vertical del cilindro A3 (placa cilindrada)", piezas=cC,
                 tipo="A tope en V simple 60°, CJP precalificada B-U2 soldada por ambos lados con resanado (1 costura, entre nervios); esmerilada a ras por dentro y por fuera; se suelda antes de montar el cilindro",
                 prep="V 60°, abertura de raíz R = 0–3, talón f = 0–3; resanado de la raíz hasta metal sano por el reverso", prep_txt="60°", backing=None, backing_txt=None, sin_respaldo=True, des="B-U2",
                 det=dict(ang=60.0, root=3.0, face=2.0), len_total=hw * int(CI["costuras"]), end="VT 100 % · UT 100 %",
                 fam_txt="Ranura en V simple 60° a tope, sin respaldo, soldada por ambos lados con resanado, penetración completa (CJP): AWS D1.1:2020 Figura 5.1, B-U2 (SMAW; con GMAW/FCAW, B-U2-GF; verificar en la edición vigente)",
                 pasadas_txt=f"{w['pasadas']} (lado 1 + resanado + lado 2)", nota=f"{CI['costura']}. ε de conformado {fm(CI['eps_pct'], 2)} % ≤ {fm(CI['eps_lim'], 0)} %: sin tratamiento térmico (ASME VIII UCS-79 como referencia)")
    A_ = CB.get("J17a")
    w = byid.get("J17a")
    if w and A_:
        z_ = float(A_["z"])
        o_ = f"núcleo BX (bx.mesa.soldaduras.cubo.J17a: FU {fm(A_['fu'], 3)} con H = {fm(CB['H_kN'], 1)} kN; {A_['norma']})"
        w.update(desc="Cubo – plancha inferior (filete del canto exterior del cubo, por dentro)", piezas=f"{cH} / {cI}", sym="fillet", groove=False,
                 tipo=f"Filete en T z{fm(z_, 0)} todo alrededor del canto exterior del cubo (Ø{fm(2 * A_['r'], 0)}) contra la cara interior de la plancha inferior; por dentro, con la mesa abierta, antes de montar la plancha superior",
                 prep="Sin preparación", prep_txt="", t=float(g.tbo), z=z_, a=round(z_ * 0.7071, 1), size_txt=f"z{fm(z_, 0)}", garganta=f"a = {fm(z_ * 0.7071, 1)}", cateto=f"z = {fm(z_, 0)}",
                 pasadas=passes(z=z_), origen=o_, t_pre=t_hub, en_T=False, contorno=True, end="VT 100 % · MT 100 %", len_total=float(A_["largo"]),
                 nota=f"Acceso: {A_['acceso']}. Destijer inferior {fm(CB['destijer_cubo'], 0)}×{fm(CB['destijer_cubo'], 0)} de los nervios contra el cubo (libra el cordón). {o_}",
                 other=dict(kind="fillet", size=f"z{fm(z_, 0)}"))
        for k_ in ("txt_corto", "t_alma", "en_T_pjp", "pjp", "refuerzo", "no_backing"):
            w.pop(k_, None)
    B_ = CB.get("J17b")
    w = byid.get("J17b")
    if w and B_:
        zb = float(B_["z"])
        o_ = f"núcleo BX (bx.mesa.soldaduras.cubo.J17b: FU {fm(B_['fu'], 3)} con H = {fm(CB['H_kN'], 1)} kN; {B_['norma']})"
        cD_ = sc("mesa_disco") if ctx.m.get("mesa_disco") else None
        w.update(desc=(f"Cubo – disco central (filete en el agujero Ø{fm(2 * B_['r'], 0)} del disco, sobre la cara del cubo)" if cD_ else f"Cubo – plancha superior (filete en el agujero central Ø{fm(2 * B_['r'], 0)})"),
                 piezas=f"{cH} / {cD_ or cS}", sym="fillet", groove=False,
                 tipo=f"Filete z{fm(zb, 0)} todo alrededor en el borde del agujero central Ø{fm(2 * B_['r'], 0)} {'del disco central (después de J19)' if cD_ else 'de la plancha superior'}, sobre la cara superior del cubo; desde arriba",
                 prep="Sin preparación", prep_txt="", t=float(g.tt), z=zb, a=round(zb * 0.7071, 1), size_txt=f"z{fm(zb, 0)}", garganta=f"a = {fm(zb * 0.7071, 1)}", cateto=f"z = {fm(zb, 0)}", pasadas=passes(z=zb),
                 origen=o_, t_pre=t_hub, en_T=False, contorno=True, end="VT 100 % · MT 100 %", len_total=float(B_["largo"]), nota=f"Acceso: {B_['acceso']}; holgura del cordón a la tapa retenedora {fm(B_['holgura_tapa'], 1)} mm. {o_}",
                 filete_agujero=dict(z=zb, t=float(g.tt), tw=float(B_["t_pared"]), r=float(B_["r"]), en_disco=bool(B_.get("en_disco") and ctx.m.get("mesa_disco"))), other=None)
        w.pop("txt_corto", None)
        w.pop("t_alma", None)
    w = byid.get("J18")
    if w in W_:
        W_.remove(w)                  # rev. 9j: sin ranuras de cierre
    DC = SM.get("disco_central") or {}
    if DC.get("ok") and ctx.m.get("mesa_disco"):
        _welds_disco_central(ctx, add, W_, DC, sc, byid)


def _welds_disco_central(ctx, add, W_, DC, sc, byid):
    """TT300-BX rev. 9f (pedido del mandante 23-11-2026; reemplaza la rev. 9e): CJP circunferencial disco central–plancha superior (J19, AWS D1.1:2020
    B-U4a: bisel 45° cortado en el agujero de la PLANCHA, disco a escuadra, R = 6, f = 0; respaldo permanente = cara superior del cubo). Sin aro ni
    punteo de respaldo. Todo sale de bx.mesa.soldaduras.disco_central."""
    J, C = DC["junta"], DC["cubo"]
    cD, cS, cH = sc("mesa_disco"), sc("mesa_plancha_sup"), sc("mesa_cubo")
    t = float(DC["t"])
    org = f"núcleo BX (bx.mesa.soldaduras.disco_central): τ = {fm(DC['tau_junta'], 1)} ≤ F_v = {fm(DC['Fv'], 1)} MPa, FU {fm(DC['tau_junta'] / DC['Fv'], 3)} (H = {fm(DC['H_kN'], 1)} kN, r = {fm(J['r'], 0)}); CJP = metal base (AISC 360-22 T. J2.5)"
    bk = f"M: cara superior del cubo {cH} (respaldo permanente continuo; {fm(C['margen'], 0)} mm más allá de la raíz)"
    w = add(f"Disco central torneado – plancha superior (CJP circunferencial Ø{fm(DC['D'], 0)} sobre el cubo, desde arriba)", f"{cS} / {cD}",
            f"CJP B-U4a desde arriba: bisel {fm(J['alfa'], 0)}° en el agujero de la plancha (Ø{fm(DC['plancha']['agujero'], 0)}/Ø{fm(DC['plancha']['agujero_sup'], 0)}, corte térmico), disco a escuadra, R = {fm(J['R'], 0)}, f = {fm(J['f'], 0)}, respaldo = cara del cubo; esmerilada a ras", "bevel", t=t, groove=True,
            prep=f"Bisel {fm(J['alfa'], 0)}° +10°/−0° en la plancha (plasma/oxicorte), f = {fm(J['f'], 0)}, R = {fm(J['R'], 0)} (+6/−2 al armar); respaldo permanente: cara superior del cubo {cH}",
            prep_txt=f"{fm(J['alfa'], 0)}°", nivel=J.get("nivel", "ISO 5817-B"), end="VT 100 % · UT 100 %", wps=0, len_total=float(J["largo"]), t_pre=float(J["precalentamiento_t"]), jid="J19",
            nota=f"Desde arriba con la mesa cerrada; {int(J.get('sectores', 4))} sectores opuestos (paso peregrino); la raíz funde la cara del cubo ({C['material']}: Grupo II, respaldo admisible); precalentamiento por la pared del cubo ({fm(C['pared'], 0)} mm); "
                 + ("las ranuras J18 del tramo 1 se abren en el bisel y se rellenan a continuación; " if DC.get("ranura_tramo1") else "") + f"esmerilada a ras (planitud 0,5). {org}")
    w.update(backing="M", backing_txt=bk, backing_ext=(float(C["margen"]), float(DC["R_inf"] - C["R_int"])), det=dict(ang=float(J["alfa"]), root=float(J["R"]), face=float(J["f"])), origen=org, en_T=False, disco_j19=True,
             prep_labels=(f"plancha {cS}", f"disco {cD}"),
             fam_txt=f"CJP B-U4a (AWS D1.1:2020 Fig. 5.1): bisel {fm(J['alfa'], 0)}° con respaldo permanente (cara del cubo, Grupo II), R = {fm(J['R'], 0)}, f = {fm(J['f'], 0)}, plana, un lado (GMAW/FCAW: B-U4a-GF, verificar en la edición vigente)",
             pasadas_txt=f"{w['pasadas']} (raíz fundida en la cara del cubo + relleno + tapa)")
    W_.remove(w)
    j18 = byid.get("J18")
    idx = (W_.index(j18) + 1) if j18 in W_ else len(W_)
    W_.insert(idx, w)


def _welds_refuerzo(ctx, add, INS, sc_):
    """Juntas del refuerzo cuadrado soldado sobre la base (núcleo d537dda, refuerzo.juntas J-R1…J-R4): tapones, filete interior, PJP exterior y filete del
    atiesador. Tipo, tamaño, largo y verificación salen del JSON; nada se fija aquí."""
    g = ctx.g
    tb = float(g.tb)
    td, t = float(INS["t_d"]), float(INS["t"])
    n = len(INS["esquinas"])
    nodo = "soporte_E.refuerzo" if g.modo == 2 else "levaGuiada.fabricacion.refuerzo"
    cR, cB = sc_("refuerzo"), sc_("base_plancha")
    for jn in INS.get("juntas") or []:
        ver = jn.get("verificacion") or {}
        org = f"núcleo ({nodo}.juntas {jn['id']}" + (f": FU {fm(ver['fu'], 3)}" if ver.get("fu") is not None else "") + ")"
        nota = f"{org}; {ver.get('norma', '')}".strip("; ")
        j = jn["id"]
        if j == "J-R1":
            d, rel, npe = float(jn["d"]), float(jn["relleno"]), int(jn["n_por_esquina"])
            w = add(f"Refuerzo de esquina – plancha base: tapones ({j}; {npe} por refuerzo, Ø{f(d)}, relleno {fm(rel, 1)})", f"{cR} / {cB}",
                    f"Soldadura de tapón en agujero Ø{f(d)} del refuerzo, relleno {fm(rel, 1)} mm (de {f(td)}), por capas", "plug", t=rel, t_pre=max(td, tb),
                    prep=f"Agujero Ø{f(d)} taladrado en el refuerzo (pared recta), separación ≥ {fm(jn['separacion_min'], 0)}, borde ≥ {fm(jn['borde_min'], 0)}; refuerzo prensado contra la base (contacto ≤ 1 mm)",
                    prep_txt="", groove=True, len_total=0.0, wps=14, end="VT 100 % · MT 100 %", jid=j, nota=nota)
            w.update(size_txt=f"Ø{f(d)}", garganta=f"tapón Ø{f(d)}, relleno {fm(rel, 1)}", cateto="—", origen=org, len_txt=f"{n * npe} tapones ({n} × {npe})", tapon=dict(d=d, rel=rel, td=td, tb=tb),
                     pasadas=max(2, math.ceil(rel / 4.0)))
        elif j == "J-R2":
            z = float(jn["tamano"])
            w = add(f"Refuerzo de esquina – plancha base: filete en los 2 bordes interiores ({j})", f"{cR} / {cB}", f"Filete z{f(z)} continuo en los bordes interiores del cuadrado", "fillet",
                    core=(z, org), t=td, t_pre=max(td, tb), len_total=float(jn.get("largo_total", 0)), wps=1, end="VT 100 % · MT 100 %", jid=j, nota=nota)
            w["origen"] = org
        elif j == "J-R3":
            S_, E_ = float(jn["S"]), float(jn["E"])
            w = add(f"Refuerzo de esquina – plancha base: PJP en bisel 45° en los 2 cantos exteriores ({j}; S{f(S_)}/E{f(E_)}, esmerilada al ras)", f"{cR} / {cB}",
                    f"PJP en bisel simple 45° en el canto exterior del refuerzo, al ras del canto de la base, esmerilada al ras; sin filete", "bevel", t=S_, t_pre=max(td, tb),
                    prep=f"Bisel 45° × {f(S_)} en la cara inferior del canto exterior del refuerzo (garganta efectiva E = {f(E_)} = S − 3); sin respaldo; esmerilado al ras",
                    prep_txt="45°", groove=True, len_total=float(jn.get("largo_total", 0)), wps=15, end="VT 100 % · MT 100 %", jid=j, nota=nota)
            w.update(pjp=(S_, E_), pjp_ras=True, size_txt=f"s{f(E_)}", garganta=f"PJP: S = {f(S_)}, E = {f(E_)} (al ras)", origen=org, refuerzo_j=dict(td=td, tb=tb, S=S_, E=E_))
        elif j == "J-R4":
            AT = INS.get("atiesadores") or {}
            z = float(jn["tamano"])
            na = len(AT.get("por_esquina") or [])
            w = add(f"Atiesador tangencial – plancha base: filete a ambos lados ({j})", f"{sc_('refuerzo_ati') if ctx.m.get('refuerzo_ati') else 'atiesador'} / {cB}",
                    f"Filete z{f(z)} a ambos lados del atiesador {f(AT.get('t', 0))}×{f(AT.get('h', 0))}×{f(AT.get('largo', 0))}, con retorno en los extremos", "fillet",
                    core=(z, org), t=float(AT.get("t", 30)), t_pre=max(float(AT.get("t", 30)), tb), len_total=na * float(jn.get("largo", 0)), wps=1, end="VT 100 % · MT 100 %", jid=j, nota=nota,
                    other=dict(kind="fillet", size=f"z{f(z)}"))
            w["origen"] = org
        else:
            continue
        w["refuerzo_j"] = w.get("refuerzo_j") or True


def _weld_pasadores(ctx, add):
    """Pasadores de empuje soldados a ras (núcleo d537dda, pasadores_empuje.union): PJP en bisel 45° en el borde del agujero de cada anillo, toda la
    circunferencia, arriba y abajo; esmerilada a ras. WPS calificada por ensayo (acero bonificado no precalificado: material del JSON, 42CrMo4+QT en la rev. 9 de BX)."""
    PE = ctx.D.get("pasadores_empuje") or {}
    U = PE.get("union") or {}
    if not U or not ctx.m.get("pasadores"):
        return None
    g = ctx.g
    S_, E_ = float(U["S"]), float(U["E"])
    n = int(PE.get("n", g.N_pin))
    org = f"núcleo (pasadores_empuje.union: FU {fm(U['fu'], 3)}; {U.get('norma', '')})" if U.get("fu") is not None else "núcleo (pasadores_empuje.union)"
    ME = g.mesa_entera                   # TT300-BX rev. 7c: los pasadores se sueldan a las planchas enteras (no hay anillos)
    cp, ca, cb = (ctx.code(k).replace(CODE + "-", "").replace("-" + REV, "") for k in ("pasadores",) + (("mesa_plancha_sup", "mesa_plancha_inf") if ME else ("mesa_anillo_sup", "mesa_anillo_inf")))
    w = add(f"Pasadores de empuje – {'planchas enteras' if ME else 'anillos'} superior e inferior (PJP en bisel 45° S{f(S_)}/E{f(E_)}, toda la circunferencia, arriba y abajo; esmerilada a ras)", f"{cp} / {ca}, {cb}",
            f"PJP en bisel 45° en el borde del agujero {'de la plancha' if ME else 'del anillo'}, alrededor del pasador, en la cara superior del disco y en la cara inferior de la mesa; esmerilada a ras; " + ("enrasada abajo (apoyo de la lámina inoxidable INT-021)" if (g.opt == 4 and ctx.m.get("int_bx_lamina")) else "sin filete abajo"),
            "bevel", t=S_, t_pre=max(g.tpr, g.d_pin),
            prep=f"Bisel 45° × {f(S_)} en el borde del agujero Ø{f(g.d_pin)} H7 de cada {'plancha' if ME else 'anillo'} (cara exterior), E = {f(E_)} = S − 3; pasador montado (m6/H7) antes de soldar",
            prep_txt="45°", groove=True, len_total=2 * n * float(U.get("largo_por_extremo", math.pi * g.d_pin)), wps=16, end="VT 100 % · MT 100 % (48 h)", jid="J-P1",
            nota=f"{org}. {PE.get('soldabilidad', '')}")
    if g.opt == 4:                       # rev. 9c: material del pasador desde el JSON (42CrMo4+QT de stock, rev. 9); sin columna FCAW
        mat_ = str(PE.get("material") or "").split(";")[0].split(" (")[0] or "pasador"
        w.update(fam_txt=f"Pasador {mat_} a plancha {'ASTM A572 Gr. 50' if ME else 'S355/A572'}: ranura PJP con bisel 45° en el borde del agujero {'de la plancha' if ME else 'del anillo'}, toda la circunferencia, esmerilada a ras. "
                         "Acero NO precalificado (AWS D1.1:2020 Tabla 5.3): WPS CALIFICADA POR ENSAYO (cláusula 6, PQR con dureza ZAC ≤ 350 HV10); precalentamiento por el Anexo B",
                 corr_fcaw="No aplica: solo los procesos y consumibles H4 del PQR")
    w.update(pjp=(S_, E_), pjp_ras=True, pasador_soldado=True, size_txt=f"s{f(E_)}", garganta=f"PJP: S = {f(S_)}, E = {f(E_)} (a ras)", origen=org, contorno=True,
             pre_txt="WPS calificada: precalentamiento según AWS D1.1:2020 Anexo B (control de hidrógeno; del orden de 250–300 °C, núcleo); enfriamiento lento",
             interpase_txt=("≤ 300 °C y bajo la temperatura de revenido del QT (42CrMo4+QT de stock, sin banda templada; TT300-BX rev. 9)" if ((getattr(g, "bx", None) or {}).get("materiales") or {}).get("pasadores_empuje") else "≤ 300 °C (núcleo); banda templada ≤ 200 °C"),
             corr_gmaw="Aporte bajo hidrógeno H4 (o austenítico E309L con precalentamiento ≥ 150 °C, núcleo): según PQR",
             corr_smaw="E8018/E9018 H4R (o E309L-16) según PQR", aporte="Bajo hidrógeno H4 (o E309L), según PQR (núcleo pasadores_empuje.soldabilidad)", pasador_j=dict(S=S_, E=E_, d=float(g.d_pin), tpr=float(g.tpr), **({"pieza": "plancha"} if ME else {})))
    return w


def _welds_pivotado(ctx, add_n, c):
    """Juntas del soporte del ojal E (modo pivotado), una por cada junta del núcleo (pivotado.fabricacion.soporte_E.juntas): tipo, tamaño de la CJP/PJP y del
    filete de refuerzo, largo por soporte (× 2 soportes) y verificación (FU y norma) del núcleo. Nada se fija aquí."""
    P, g = ctx.P, ctx.g
    S = g.FPV["soporte_E"]
    cod = {"pared_X": "cajon_pared_x", "pared_Y": "cajon_pared_y", "munon_X": "cajon_munon", "munon_Y": "cajon_munon", "tapa_inf": "cajon_tapa", "tapa_sup": "cajon_tapa"}
    loc = {pz["id"]: pz for pz in S["piezas"]}

    INS = ctx.m.info.get("refuerzo")

    def code_of(pid):
        if pid == "base":
            # núcleo d537dda: el soporte se suelda sobre el refuerzo de esquina (la «base» de la junta es el refuerzo)
            return ctx.code("refuerzo" if INS else "base_plancha").replace(CODE + "-", "").replace("-" + REV, "")
        if pid in cod and ctx.m.get(cod[pid]):
            return ctx.code(cod[pid]).replace(CODE + "-", "").replace("-" + REV, "")
        return "BAS-012…014"
    for jn in S["juntas"]:
        tam = jn["tamano"]
        zr = float(tam.get("filete_refuerzo", 0) or 0)
        pz = [x for x in jn["piezas"]]
        pzs = " / ".join(dict.fromkeys(code_of(x) for x in pz))
        tbase_ = float(INS["t"]) if INS else float(g.tb)
        # rev. 9c (BX): INS["t"] es la cota de la cara superior del refuerzo (base + refuerzo = 67), no un espesor: el precalentamiento va por la parte más
        # gruesa de la junta, el refuerzo de t_d = 45 (AWS D1.1:2020 Tabla 5.8), como en las juntas del propio refuerzo
        tpre_b = (float(INS["t_d"]) if INS else float(g.tb)) if g.opt == 4 else tbase_
        ts = [float(loc[x]["t"]) for x in pz if x in loc] + ([tpre_b] if "base" in pz else [])
        t_pre = max(ts + [float(S["t_pared"])])
        ver = jn.get("verificacion") or {}
        org = f"núcleo (soporte_E.juntas {jn['id']}: FU {fm(ver['fu'], 3)}; {ver.get('norma', '')})" if ver.get("fu") is not None else "núcleo (soporte_E.juntas)"
        pjp = "PJP" in jn["tipo"]
        desc = f"Soporte del ojal E: {' – '.join(('refuerzo' if (x == 'base' and INS) else x) for x in pz)}".replace("pared_X", "pared X").replace("pared_Y", "pared Y").replace("munon_X", "muñón X").replace("munon_Y", "muñón Y").replace("tapa_inf", "tapa inferior").replace("tapa_sup", "tapa superior")
        back = ("resanado" in jn["tipo"] or "respaldo" in jn["tipo"]) and not pjp
        prep = ("Bisel 45° en el canto de la tapa, PJP S = %s (E = %s), soldada desde arriba; filete de refuerzo z%s; sin soldadura por debajo" % (fm(tam["S"], 0), fm(tam["E"], 0), fm(zr, 0)) if pjp else
                "Bisel simple 45° (TC-U4b) %s, raíz 3; resanado de raíz y pasada de cierre del otro lado; filete de refuerzo interior z%s" % ("por el interior" if "interior" in jn["tipo"] else "", fm(zr, 0)))
        w = add_n(None, desc, pzs, jn["tipo"], "bevel_fillet", t=float(tam["CJP"] if not pjp else tam["S"]), t_pre=t_pre, prep=prep, prep_txt="45°", groove=True,
                  len_total=2 * float(jn["largo"]), wps=2, end=("VT 100 % · MT 100 %" if pjp else "VT 100 % · UT 100 %"), jid=jn["id"],
                  other=(dict(kind="backrun", size="") if back else None), nota=f"Acceso: {jn.get('acceso', '—')}. {org}.")
        w["refuerzo"] = zr
        w["origen"] = org
        if pjp:
            w["pjp"] = (float(tam["S"]), float(tam["E"]))
            w["size_txt"] = f"s{fm(tam['E'], 0)} + z{fm(zr, 0)}"
            w["garganta"] = f"PJP: S = {fm(tam['S'], 0)}, E = {fm(tam['E'], 0)}; filete z{fm(zr, 0)}"
        else:
            w["size_txt"] = f"s{fm(tam['CJP'], 0)} + z{fm(zr, 0)}"
            w["garganta"] = f"CJP t = {fm(tam['CJP'], 0)}; filete de refuerzo z{fm(zr, 0)}"
        w["cateto"] = f"z = {fm(zr, 0)} (refuerzo)"
        if g.opt == 4 and not pjp:           # rev. 9c: TC-U4b sin respaldo (resanado de raíz y pasada de cierre), no «con respaldo»
            w["fam_txt"] = ("Ranura con bisel simple 45° en T o en esquina, penetración completa (CJP) SIN respaldo: resanado de raíz y pasada de cierre por el otro lado; "
                            "AWS D1.1:2020 Figura 5.1, TC-U4b; filete de refuerzo según la tabla de soldaduras")
            w["pasadas_txt"] = f"{w['pasadas']} (raíz + relleno + tapa; resanado y pasada de cierre por el otro lado)"
        w["soporte_E"] = jn
        # espesores del esquema de junta: pieza que se suelda (alma) y la que la recibe (plancha)
        w["t_alma"] = float(loc[pz[0]]["t"]) if pz[0] in loc else float(S["t_pared"])
        w["t_plancha"] = tbase_ if "base" in pz else (float(loc[pz[1]]["t"]) if len(pz) > 1 and pz[1] in loc else float(S["t_pared"]))


def _welds_leva(ctx, add_n):
    """Juntas de la leva de reenganche del modo guiado (pórticos y prolongación de la bancada)."""
    P, g = ctx.P, ctx.g
    F = g.FLG
    PO, PB = F["porticos"], F["prolongacion_bancada_local"]
    pa = PO["patas_local"][0]
    bx, by = pa["x"][1] - pa["x"][0], pa["y"][1] - pa["y"][0]
    tp = PO["tapas_local"][0]
    n_p = 4 * int(P["n_cyl"])
    fr = g.fila("Pórtico del riel: soldadura de cada pata")
    add_n(26, "Patas del pórtico – prolongación de la bancada (asiento)", "ACC-008 / ACC-010", "Filete perimetral de la pata, continuo", "fillet",
          core=(float(PO["filete_pata_asiento"]), "calculado (núcleo: soldadura pata–asiento" + (f", FU {fm(fr['fu'], 3)})" if fr else ")")), t=max(bx, PB[0]["z"][1] - PB[0]["z"][0]),
          len_total=n_p * 2 * (bx + by), wps=13, end="VT 100 % · MT 100 %", contorno=True)
    fpt = PO.get("filete_pata_tapa")
    add_n(27, "Patas del pórtico – tapa del pórtico", "ACC-008 / ACC-009", "Filete perimetral de la pata bajo la tapa, continuo", "fillet", t=max(bx, tp["z"][1] - tp["z"][0]),
          core=((float(fpt), "núcleo (porticos.filete_pata_tapa, verificado)") if fpt is not None else None),
          len_total=n_p * 2 * (bx + by), wps=13, end="VT 100 % · MT 100 %", contorno=True)
    PS = F.get("prolongacion_soldadura") or {}
    lx_, ly_ = PB[0]["x"][1] - PB[0]["x"][0], PB[0]["y"][1] - PB[0]["y"][0]
    if PS.get("filete"):
        add_n(28, "Prolongación de la bancada – plancha base", "ACC-010 / BAS-001", f"Filete perimetral a la base, continuo (núcleo: «{PS.get('tipo', '')}»)", "fillet",
              core=(float(PS["filete"]), "núcleo (prolongacion_soldadura.filete, verificado)"), t=PB[0]["z"][1] - PB[0]["z"][0],
              len_total=len(PB) * int(P["n_cyl"]) * 2 * (lx_ + ly_), wps=3, end="VT 100 % · MT 100 %", contorno=True)
    else:
        add_n(28, "Prolongación de la bancada – plancha base", "ACC-010 / BAS-001", "Filete en T, ambos lados, continuo (a continuación de la bancada)", "fillet",
              core=(P["w_bed_f"], "tamaño calculado de la soldadura bancada–base (núcleo); el núcleo no verifica la prolongación: a confirmar"), t=PB[0]["z"][1] - PB[0]["z"][0],
              len_total=len(PB) * int(P["n_cyl"]) * 2 * ly_, wps=3, end="VT 100 % · MT 100 %", other=dict(kind="fillet", size=f"z{fm(P['w_bed_f'], 0)}"))


def hw_len(g):
    return g.hw


def ranuras_cierre(ctx):
    """Ranuras de cierre J18 (22 × 80 a paso 250) sobre cada alma y cada tramo de nervio: [(elemento, ubicación, ángulo inicial y paso, cantidad)] (B-06)."""
    P, g, D = ctx.P, ctx.g, ctx.D
    out = []
    nr = int(P["N_rib"])
    SMk_ = (((getattr(g, "bx", None) or {}).get("mesa") or {}).get("soldaduras") or {}) if g.opt == 4 else {}
    if (SMk_.get("cierre") or {}).get("sin_ranuras"):
        return []                        # rev. 9j (Rev. K): mesa sin ranuras
    RG = SMk_.get("ranuras") if g.opt == 4 else None
    if RG:                               # TT300-BX: geometría y posiciones del núcleo BX (rev. 9g: ranura 15 × L sin respaldo, L por elemento) → (elemento, ubicación, ángulos, cant., L)
        CONT_ = RG.get("plancha") == "inferior"      # rev. 9i: ranuras en la plancha inferior; tramos rectos y pared del cubo
        for a in RG["almas"]:
            kv_ = int(a.get("cada_k_vanos") or 1)
            if a.get("recta"):
                ub_ = f"RECTA, sobre el eje del tramo recto (cuerda) a R{fm(a['r_eje'], 1)} en la bisectriz del vano, perpendicular al radio"
            else:
                ub_ = f"curva, sobre el eje R{fm(a['r'], 0)}, al centro del vano entre nervios" + (" (vanos alternados)" if kv_ > 1 else " (cada vano)")
            out.append((a["elemento"], ub_, f"{fm(a['a0_deg'], 3)}° + {fm(a['paso_deg'], 3)}°·k", a["n"], float(a["L"])))
        for t_ in RG["tramos"]:
            if CONT_:
                t_ = dict(t_, elemento=t_["elemento"].replace("Nervios, tramo", "Nervio continuo, zona"))
            k_ = int(t_["cada_k_nervios"])
            ang_ = f"ángulos de los nervios ({nr})" if k_ == 1 else f"nervios alternados: 1 de cada {k_} (N° 1, {1 + k_}, {1 + 2 * k_}, …)"
            ub_ = (f"sobre el eje del nervio, R{fm(t_['r_int'], 0)}–R{fm(t_['r_ext'], 0)}" if len(t_["centros"]) == 1 else
                   f"sobre el eje del nervio, centros a {', '.join('R' + fm(c, 0) for c in t_['centros'])}")
            out.append((t_["elemento"], ub_, ang_, int(t_["n"]), float(t_["L"])))
        cb_ = RG.get("cubo")
        if cb_:
            out.append((cb_["elemento"], f"curva, sobre la pared del cubo en R{fm(cb_['r'], 1)} (entre el agujero R{fm(cb_['r_agujero'], 0)} y el canto R{fm(cb_['r_cubo'], 0)}), al centro del vano entre nervios",
                        f"{fm(cb_['a0_deg'], 3)}° + {fm(cb_['paso_deg'], 3)}°·k", int(cb_["n"]), float(cb_["L"])))
        return out
    for i, r in enumerate(D["almas"]):
        n = max(1, round(2 * math.pi * r / 250.0))
        out.append((f"Alma A{i + 1}", f"sobre el eje R{fm(r, 0)}", f"{fm(180.0 / n, 3)}° + {fm(360.0 / n, 3)}°·k", n))
    rs = [P["D_hub"] / 2] + [r for r in D["almas"]]
    for i, (a, b) in enumerate(zip(rs, rs[1:])):
        L = b - a
        m_ = max(1, round(L / 250.0))
        cs = ", ".join(f"R{fm(a + L * (j + 0.5) / m_, 0)}" for j in range(m_))
        out.append((f"Nervios, tramo {i + 1}", f"sobre el eje de cada nervio, centros a {cs}", f"ángulos de los nervios ({nr})", m_ * nr))
    return out


def conflictos_j18_lamina(ctx):
    """TT300-BX rev. 9i (Rev. J): con las ranuras J18 en la plancha INFERIOR, cruces con la lámina inoxidable soldada a esa cara (tapones Ø d, junta de
    paneles y costuras del canto). Devuelve [(elemento, n.º de tapones que solapan una ranura, solape máx. mm)], las ranuras sobre la junta de paneles y
    las cruzadas por la costura interior, o None si la plancha que cierra no es la inferior."""
    g, D = ctx.g, ctx.D
    bx = getattr(g, "bx", None) or {}
    RG = (((bx.get("mesa") or {}).get("soldaduras") or {}).get("ranuras")) or {}
    dk = bx.get("disco") or {}
    TP = (dk.get("tapones") or {})
    if RG.get("plancha") != "inferior" or not TP.get("lista"):
        return None
    w, rp = float(RG["ancho"]), float(TP.get("d", 14.0)) / 2
    ang = sorted(float(a) for a in D["nervios"])
    segs = []
    for a in RG["almas"] + ([RG["cubo"]] if RG.get("cubo") else []):
        for k in range(int(a["n"])):
            th = math.radians(float(a["a0_deg"]) + float(a["paso_deg"]) * k)
            if a.get("recta"):
                r, h = float(a["r_eje"]), (float(a["L"]) - w) / 2
                c, t = (r * math.cos(th), r * math.sin(th)), (-math.sin(th), math.cos(th))
                segs.append(((c[0] - h * t[0], c[1] - h * t[1]), (c[0] + h * t[0], c[1] + h * t[1]), a["elemento"]))
            else:
                r, h = float(a["r"]), (float(a["L"]) - w) / 2 / float(a["r"])
                for i in range(6):
                    a1, a2 = th - h + 2 * h * i / 6, th - h + 2 * h * (i + 1) / 6
                    segs.append(((r * math.cos(a1), r * math.sin(a1)), (r * math.cos(a2), r * math.sin(a2)), a["elemento"]))
    for t_ in RG["tramos"]:
        for j in range(0, len(ang), int(t_["cada_k_nervios"])):
            ph = math.radians(ang[j])
            for c in t_["centros"]:
                r0, r1 = c - t_["L"] / 2 + w / 2, c + t_["L"] / 2 - w / 2
                segs.append(((r0 * math.cos(ph), r0 * math.sin(ph)), (r1 * math.cos(ph), r1 * math.sin(ph)), t_["elemento"].replace("Nervios, tramo", "Nervio continuo, zona")))

    def dps(p_, a, b):
        ax, ay = b[0] - a[0], b[1] - a[1]
        L2 = ax * ax + ay * ay or 1e-9
        u = max(0.0, min(1.0, ((p_[0] - a[0]) * ax + (p_[1] - a[1]) * ay) / L2))
        return math.hypot(p_[0] - a[0] - u * ax, p_[1] - a[1] - u * ay)
    por = {}
    for q in TP["lista"]:
        best = None
        for a, b, n in segs:
            dd = dps((float(q["x"]), float(q["y"])), a, b) - w / 2 - rp
            if dd < 0 and (best is None or dd < best[0]):
                best = (dd, n)
        if best:
            e = por.setdefault(best[1], [0, 0.0])
            e[0] += 1
            e[1] = max(e[1], -best[0])
    ys = [float(y) for y in (((dk.get("lamina") or {}).get("junta") or {}).get("lineas_y") or [])]
    en_junta = sorted({n for a, b, n in segs for y in ys if abs(a[1] - y) < w / 2 + 3 and abs(b[1] - y) < w / 2 + 3})
    n_junta = sum(1 for a, b, n in segs for y in ys if abs(a[1] - y) < w / 2 + 3 and abs(b[1] - y) < w / 2 + 3)
    Rci = float((((dk.get("costura") or {}).get("interior")) or {}).get("R", 0.0))
    cb = RG.get("cubo") or {}
    n_ci = int(cb.get("n", 0)) if cb and float(cb["r"]) - w / 2 < Rci < float(cb["r"]) + w / 2 else 0
    return dict(tapones=[(n, v[0], v[1]) for n, v in por.items()], n_tapones=sum(v[0] for v in por.values()), junta=en_junta, n_junta=n_junta, R_costura_int=Rci, n_costura_int=n_ci, d_tapon=2 * rp)


def rib_lengths(ctx):
    """Largos radiales de los tramos de nervio (cubo–alma 1, alma 1–alma 2, …), del modelo 3D."""
    import lista
    return [lista.rib_len(ctx, p) for p in ctx.m.parts if p.key.startswith("mesa_nervio")]


def weld_by_id(self, jid):
    return next((w for w in self.welds if w["id"] == jid), None)


def weld_find(self, frag):
    return next((w for w in self.welds if frag in w["desc"]), None)


Ctx.weld_by_id = weld_by_id
Ctx.weld_find = weld_find


# ----------------------------------------------------------------------------------------------
# ajustes (ISO 286), inspección, notas
# ----------------------------------------------------------------------------------------------
def ajustes(ctx):
    """(descripción, medida nominal, agujero, eje, aplicación) — los límites se calculan con iso286."""
    P, g = ctx.P, ctx.g
    return [
        ("Pivote en plancha base y collar", P["D_piv"], "H7", "p6", f"Aprieto, zona p6 del pivote (z = 0 a {fm(g.z_p6, 0)}, PIV-001): prensado o contracción (hielo seco); agujero mandrinado en línea"),
        ("Pivote en buje", P["D_piv"], "F7", "f7", f"Con juego, zona f7 del pivote (z = {fm(g.z_f7, 0)} a {fm(g.L_piv, 0)}, PIV-001); F7 del buje DESPUÉS del calado en el cubo (escariado o mandrinado final, PIV-002)"),
        ("Buje en cubo de la mesa", g.d_bush, "H7", "s6", "Aprieto: prensado"),
        ("Pasador de empuje en " + ("planchas" if g.mesa_entera else "anillos"), g.d_pin, "H7", "m6", "Transición: desmontable, sin soldadura"),
    ] + ([
        ("Pasador de articulación en ojales", P["d_pp"], "H9", "f8", "Con juego, grasa grafitada"),
        ("Cuello del patín en ranura de la bancada", P["w_slot"], "H8", "f7", "Con juego, guiado"),
        ("Uña en alojamiento (ancho)", P["dog_b"], "H9", "f8", "Con juego, retorno de resorte"),
        ("Uña en alojamiento (alto)", P["dog_h"], "H9", "f8", "Con juego, retorno de resorte"),
    ] if g.modo == 1 else [
        ("Pasador E en las tapas del soporte del ojal E", g.FPV["pasador_E"]["d"], "H9", "f8", "Con juego, grasa grafitada (núcleo: soporte_E.tapas.ajuste)"),
        ("Pasador Q en el bloque-uña", g.FPV["pasador_Q"]["d"], "H9", "f8", "Con juego, grasa grafitada (PROPUESTA igual a E: el núcleo no fija el ajuste de Q)"),
    ])


def ajuste_txt(d, hole, shaft):
    f_ = iso286.fit(d, hole, shaft)
    lo_h, hi_h = iso286.limits(d, hole)
    lo_s, hi_s = iso286.limits(d, shaft)
    return dict(d=d, hole=hole, shaft=shaft, h_lim=f"{lo_h:.3f} / {hi_h:.3f}".replace(".", ","), s_lim=f"{lo_s:.3f} / {hi_s:.3f}".replace(".", ","),
                juego=f"{f_['cmin']:+d} / {f_['cmax']:+d}", tipo=f_["tipo"])


def tol_txt(d, code):
    return f"Ø{fm(d, 0)} {code} ({iso286.fmt_dev(d, code)})"


def inox_juntas_txt(ctx):
    """TT300-BX: texto de las soldaduras con aporte 309L del juego (lámina o disco inoxidable de la mesa), sin las barras del rebaje UHMW que ya no existen."""
    ids = [w["id"] for w in getattr(ctx, "welds", []) if "309L" in w["aporte"] and not w.get("pasador_soldado")]
    pz = "lámina inoxidable " + ctx.code("int_bx_lamina").replace(CODE + "-", "").replace("-" + REV, "") + " soldada a la plancha inferior de la mesa" if ctx.m.get("int_bx_lamina") else "disco inoxidable de la mesa"
    return f"{pz}: {', '.join(ids)}"


def inspecciones(ctx):
    g, P = ctx.g, ctx.P
    L = [
        ("Recepción", "Certificado EN 10204 3.1 de todas las planchas, barras y forjas; trazabilidad por colada; punzonado de la marca de colada en cada pieza.", "100 %", "Doc."),
        ("Recepción", "UT de planchas de la mesa y de la base según ASTM A578 nivel B (si se especifica Z35).", "100 % planchas", "UT"),
        *([("Recepción", "TT300-BX rev. 9 (sin tratamientos térmicos de proceso): certificados 3.1 con Re de la barra o la forja — pasador E S355J2+N ≥ " + f(P['Fy_pp']) + ", pasador Q S355J2+N ≥ " + f(P['bx_Fy_pQ']) + ", pasadores de empuje 42CrMo4+QT ≥ " + f(P['Fy_pin']) + " (con el CE_IIW de la colada), pivote C45+N ≥ " + f(P['Fy_piv']) + ", bloque-uña 34CrNiMo6+QT ≥ " + f(P['Fy_dog']) + ", placas-guía 42CrMo4+QT ≥ " + f(P['Fy_camP']) + " MPa; buje del seguidor: dureza ≥ 55 HRC en 3 puntos y capa ≥ " + fm(P['bx_buje_capa'], 1) + " mm (metalografía de la 1.ª pieza)", "100 %", "Doc. / HRC")]
          if (((getattr(g, "bx", None) or {}).get("materiales")) and g.modo == 2) else
          [("Recepción", (f"Pasadores y uña: dureza superficial ≥ 55 HRC (límite elástico superficial supuesto en el cálculo: {f(P['Fy_surf'])} MPa) y profundidad de temple {g.z_hard_txt}; Re ≥ {f(P['Fy_dog'])} MPa en la forja de la uña." if g.modo == 1 else
                       f"Pasadores de empuje, bloque-uña, extremo del pasador Q y canto de las placas-leva: dureza superficial ≥ 55 HRC (límite elástico superficial supuesto en el cálculo: {f(P['Fy_surf'])} MPa), profundidad de temple {g.z_hard_txt}; Re ≥ {f(P['Fy_dog'])} MPa en la forja del bloque-uña."),
         "100 % uñas; 10 % pasadores" if g.modo == 1 else "100 % bloques, pasadores Q y placas; 10 % pasadores de empuje", "HRC / macro")]),
        ("Soldadura", "WPS/PQR calificados según AWS D1.1 y soldadores calificados; registro de precalentamiento e interpase (≤ 250 °C).", "Todas", "Doc."),
        ("Soldadura", "Inspección visual VT 100 % (ISO 17637 / AWS D1.1:2020 cláusula 8) de todas las juntas del programa antes de cualquier END.", "100 %", "VT"),
        ("Soldadura", "Partículas magnéticas MT en filetes críticos (" + ("mejillas, collar, orejas de izaje, bancadas" if g.modo == 1 else "PJP y filetes de refuerzo del soporte del ojal E, collar, orejas de izaje") + (", pórticos y prolongaciones de la leva" if g.FLG else "") + (", topes de la interfaz" if g.opt and g.removable else "") + ", almas y nervios) y en ranuras; 10 % en marco" + (" y anillo de la madera" if g.wood else "") + ".", "Según programa (100 % / 10 %)", "MT"),
        ("Soldadura", "Ultrasonido UT de uniones CJP (" + ("" if g.mesa_entera else "anillos, ") + "planchas de la mesa, cubo, empalmes de almas" + (", paredes y muñones del soporte del ojal E" if g.modo == 2 else "") + ("; pasadores de empuje–" + ("planchas" if g.mesa_entera else "anillos") + " (PJP, tras el esmerilado a ras)" if ctx.m.info.get("pasadores_empuje") else "") + "), según AWS D1.1:2020 cláusula 8 (cargas estáticas). Los filetes (collar, orejas de izaje) se controlan con MT 100 % y medición del tamaño; UT de laminación de la plancha base bajo esos filetes (ASTM A578 nivel B).", "100 %", "UT"),
        *([("Soldadura", "Rev. K (mesa sin ranuras): maqueta del canal entre nervios ANTES de producción (2 nervios + tramo de plancha superior, 700 mm de profundidad, 166 mm de alto) para demostrar el alcance del brazo y la sanidad de J15s (macroataque); "
                          "filetes interiores J15s y por un lado J14/J14c: ISO 5817-C, VT 100 % con espejo o boroscopio y MT donde se alcance; separación de armado ≤ 1 mm.", "1 maqueta + 100 %", "VT / macro")]
          if __import__("modelo3d_tt300c").mesa_k(g) else []),
        *([("Soldadura", "Líquidos penetrantes PT en soldaduras de acero inoxidable (" + (inox_juntas_txt(ctx) if g.opt == 4 else "barras del rebaje UHMW") + ").", "100 %", "PT")] if any("ER309L" in w["aporte"] for w in getattr(ctx, "welds", [])) else []),
        *([("Dimensional", (lambda I_: f"Refuerzos de esquina ({ctx.code('refuerzo').replace(CODE + '-', '')}, {len(I_['esquinas'])} u.): cantos exteriores al ras de los bordes de la base (±1; PJP J-R3 esmerilada al ras); "
                                         f"contacto con la base ≤ 1 mm antes de los tapones (galga); cara superior plana 1 mm en {fm(I_['lado'], 0)} (apoyo de las piezas soldadas encima); "
                                         f"base al ras sobre la losa (sin ventanas). VT 100 % de J-R1…J-R{len(I_.get('juntas') or [])}; MT de tapones y PJP.")(ctx.m.info["refuerzo"]), "100 %", "Regla, galgas, MT")]
          if ctx.m.info.get("refuerzo") else []),
        *([("Soldadura", (lambda PE_: f"Pasadores de empuje soldados ({ctx.code('pasadores').replace(CODE + '-', '')}): WPS calificada por ensayo (PQR con dureza ZAC ≤ 350 HV10); precalentamiento y "
                                          f"enfriamiento lento registrados; esmerilado a ras arriba y abajo (planitud de la cara de deslizamiento 0,20); MT 100 % después de 48 h; "
                                          + ("dureza HB de la ZAC en el pasador de la 1.ª mesa (42CrMo4+QT de stock, sin banda templada)." if (((getattr(g, "bx", None) or {}).get("materiales")) or {}).get("pasadores_empuje") else "dureza de la banda templada ≥ 55 HRC después de soldar (termocrayones: la banda no supera 200 °C)."))(ctx.m.info["pasadores_empuje"]), "100 %", "MT / durómetro")]
          if ctx.m.info.get("pasadores_empuje") else []),
        ("Dimensional", f"Planitud de la cara de apoyo de la base (zona Ø{f(P['D_top'] + 20)}) ≤ 0,20 mm y de la cara inferior de la mesa ≤ 0,20 mm antes de montar la interfaz.", "100 %", "Regla/nivel láser"),
        ("Dimensional", f"Pasadores de empuje: agujeros Ø{f(g.d_pin)} H7 en posición Ø0,3 respecto del eje de la mesa (PCD Ø{f(2 * g.R_pin)} y paso {fm(360 / g.N_pin, 3)}° teóricamente exactos); coaxialidad de los agujeros de {'ambas planchas' if g.mesa_entera else 'ambos anillos'} Ø0,05 (mandrinado en línea, CON-009).", "100 %", "CMM / plantilla"),
        ("Dimensional", f"Pivote: perpendicularidad ≤ 0,05 respecto de la cara de apoyo; coaxialidad collar–plancha base 0,05. " + (f"Ménsulas: centro de la luz entre orejas (eje del cilindro) a {f(g.hax)} ±0,5 sobre la cara de apoyo (A); agujeros de las orejas perpendiculares a A (CON-007, BAS-005)." if g.modo == 1 else
                        f"Soporte del ojal E: tapas a z {fm(g.FPV['soporte_E']['tapas']['z_inf'][0], 0)}–{fm(g.FPV['soporte_E']['tapas']['z_inf'][1], 0)} y {fm(g.FPV['soporte_E']['tapas']['z_sup'][0], 0)}–{fm(g.FPV['soporte_E']['tapas']['z_sup'][1], 0)} (±0,5 desde la cara inferior de la base); agujeros Ø{f(g.FPV['pasador_E']['d'])} H9 coaxiales Ø0,10 y perpendiculares a A (CON-007, {ctx.code('cajon_tapa').replace(CODE + '-', '')})."), "100 %", "CMM / comparador"),
        *([("Dimensional", f"CONTROL DIMENSIONAL DEL SOPORTE DEL OJAL E: después de soldar y del alivio, medir la posición de las caras exteriores de las paredes traseras X e Y y del eje del agujero Ø{f(g.FPV['pasador_E']['d'])} H9 "
                          f"respecto de los bordes de la base (datums B y C, CON-007): caras dentro de la zona de posición de 1 mm y eje en Ø1; holgura del cuerpo del cilindro al soporte ≥ {fm(g.FPV['soporte_E']['barrido']['holgura_exigida'], 0)} mm "
                          f"(diseño {fm(g.FPV['soporte_E']['barrido']['holgura_diseno'], 0)} mm, núcleo) verificada con el cilindro montado en ambos sentidos. Registrar ambos soportes; fuera de tolerancia: rechazo.",
                          "100 % (2 soportes)", "Cinta calibrada / estación total / CMM portátil")] if g.modo == 2 else []),
        ("Dimensional", f"Buje (PIV-002) DESPUÉS del calado s6/H7 en el cubo y del escariado o mandrinado final: Ø interior {f(P['D_piv'])} F7 = {fm(iso286.limits(P['D_piv'], 'F7')[0], 3)} / {fm(iso286.limits(P['D_piv'], 'F7')[1], 3)} medido en 3 secciones × 2 direcciones a 90°; coaxial con el agujero H7 del cubo Ø0,05. Fuera de tolerancia: rechazo (no se repasa el pivote).", "100 %", "Micrómetro de interiores / comparador"),
        *([("Dimensional", f"Ranura T de bancadas: ancho {f(P['w_slot'])} H8, paralelismo 0,10 en todo el largo, coaxial con el ojal de la ménsula ±0,2.", "100 %", "Calibre / comparador")] if g.modo == 1 else
          [("Dimensional", f"Placas-guía: contorno del canto de contacto dentro de la tolerancia de perfil de {ctx.code('placa_leva').replace(CODE + '-', '')} / {ctx.code('placa_leva_h').replace(CODE + '-', '')} respecto de los agujeros de los pernos; posición de las placas en la base según la tabla de BAS-001 (roscas M{f(g.FPV['placas_leva']['pernos']['d'])} en posición Ø0,5).", "100 %", "Plantilla / CMM portátil")]),
        *([("Dimensional", "Riel-leva: perfil del canto de leva según ACC-007 (tolerancia de perfil respecto de los agujeros); pórticos: tapas a la cota del núcleo bajo el riel, holgura riel–patín ≥ 2 mm en toda la carrera.", "100 %", "Plantilla / galgas")] if g.FLG else []),
        *(__import__("bx_notas").inspecciones(ctx) if g.opt == 4 else []),
        ("Montaje", ("Interfaz BX: portador centrado y soldado, pastillas a presión con su saliente sobre el portador" + (" y tornillos con cabeza bajo la cara; " if g.opt == 4 and g.bx["pastillas"].get("tornillo") else " (sin tornillos: cautivas entre la base y la mesa); ")
                     + ("lámina inoxidable soldada a la mesa (tapones, junta y costuras esmerilados a ras; separación lámina–plancha ≤ " + fm(float((g.bx['disco'].get('despegue_panel') or {}).get('g0') or 0.2), 2) + " mm con galga)"
                        if int((g.bx['disco'].get('modo') or 0)) == 1 else "disco atornillado con la CJP sobre el eje x") + "; caras sin partículas (CON-012)." if g.opt == 4 else
                     "Interfaz y engrase: película de grasa 0,3–0,5 mm por cara, sin partículas; juntas en frío entre sectores con galga (CON-012)." if g.opt and g.opt != 2 else
                     "Interfaz: sectores de UHMW en el rebaje sin partículas; juntas en frío entre sectores con galga (CON-012)." if g.opt == 2 else
                     f"Interfaz acero–acero: película de grasa 0,3–0,5 mm sobre la cara de apoyo de la base (zona Ø{f(P['D_top'] + 20)}) y la cara inferior de la mesa, sin partículas (instructivo de montaje, paso 4)."), "100 %", "VT / galgas" if g.opt else "VT"),
        ("Montaje", f"Holguras cubo–collar: radial {fm(g.c_boss_r, 0)} mm y axial {fm(g.c_boss_a, 0)} mm (CON-011) con galgas; giro libre a mano antes de cargar.", "100 %", "Galgas"),
        ("Dimensional", f"Posiciones de las piezas soldadas de la base según la tabla de BAS-001, ±1. Orejas de izaje: posición (±{f(P['x_lug'])}, ±{f(g.cl_lug)}) ±1 (tabla de posiciones de BAS-001); plano vertical radial; agujero Ø{f(P['d_ear'])} a {f(P['h_ear'])} sobre la base ±1.", "100 %", "Cinta / plantilla"),
        ("Torque", ("Tornillos de las tapas" if not ctx.m.get("pernos_pasador") else f"Pernos M20×45 de los {g.N_pin} pasadores y tornillos de las tapas") + ": torques propuestos en GEN-008; registro por tornillo y marca de pintura de control.", "100 %", "Torquímetro"),
        ("Prueba", f"Prueba hidráulica de cilindros y circuito a 1,5 × {f(P['p_relief'])} bar (según certificado del fabricante); presión nominal {fm(P['p_rated'] * 0.0689476, 0)} bar.", "100 %", "Certificado"),
        ("Prueba", "Prueba de carga de izaje de la base a 1,25 × WLL con grilletes y eslinga certificados; MT de las soldaduras de orejas después de la prueba.", "1 vez", "Prueba de carga"),
        ("Aceptación", f"Giro 360° con 1,0 × WLL registrando la presión de despegue; μ real ≤ {fm(P['mu_d'] if g.opt == 0 else ctx.D['apoyo']['mu']['d'], 2)} (diseño de la interfaz elegida).", "1 vez", "Manómetro"),
    ]
    return [(i + 1,) + x for i, x in enumerate(L)]


def centros_xy(objs):
    """Centros (x, y) de una lista de sólidos/Workplanes o de puntos (x, y)."""
    out = []
    for h in objs or []:
        if isinstance(h, (tuple, list)):
            out.append((float(h[0]), float(h[1])))
            continue
        c = (h.val() if hasattr(h, "val") else h).Center()
        out.append((c.x, c.y))
    return out


def patron_txt(pts, what, rmin=0.0, rmax=1e9):
    """Patrón polar de agujeros, leído de sus centros: «n × what en R… a a0° + paso°·k (k = 0…n−1)» por cada radio."""
    rs = {}
    for (x, y) in pts:
        r = math.hypot(x, y)
        if rmin - 0.05 <= r <= rmax + 0.05:
            rs.setdefault(round(r, 1), []).append(math.degrees(math.atan2(y, x)) % 360.0)
    out = []
    for r, an in sorted(rs.items()):
        an = sorted(an)
        n = len(an)
        st = 360.0 / n
        reg = all(abs(((a - an[0]) - k * st + 180) % 360 - 180) < 0.01 for k, a in enumerate(an))
        if reg:
            out.append(f"{n} × {what} en R{fm(r, 1)} a {fm(an[0], 3)}° + {fm(st, 3)}°·k (k = 0…{n - 1}) desde +x")
        else:
            out.append(f"{n} × {what} en R{fm(r, 1)} a " + ", ".join(fm(a, 2) + "°" for a in an))
    return out


def nota_anclaje(ctx):
    v = ctx.g.fila("Presión sobre losa")
    q = f"{fm(v['cap'], 0)} {v['unidad']}" if v else "la admisible del cálculo"
    return f"Equipo sin anclaje: apoyo sobre losa/mats con presión sobre la losa ≤ {q} (admisible del cálculo); verificar la superficie de apoyo por terceros."


def pintura(ctx):
    """Sistema de pintura propuesto (el cálculo no lo fija): ISO 12944 C4 alta, EPS 240 µm; rotulado PROPUESTA, CONFIRMAR."""
    return propuestas.pintura_txt()


REF_GEN_TIT = "NOTAS GENERALES: VER GEN-001"
def gen_sec(ctx):
    """Lámina con las notas y secuencias del programa de soldaduras: en TT300-BX van siempre en GEN-014 (continuación de GEN-007, rev. 9c)."""
    return "GEN-014 (notas del programa de soldaduras)" if ctx.g.opt == 4 else "GEN-007"


REF_GEN = "Tolerancias y ajustes: GEN-004 · materiales y certificados: GEN-005 · tratamientos y pintura: GEN-006 · soldaduras: GEN-007 y GEN-012 · inspección: GEN-003 · tornillería y compras: GEN-008."


def notas_gen_fab(ctx):
    return ["Tolerancias generales ISO 2768-mK (piezas soldadas ISO 13920-BF); geométricas ISO 1101; rugosidad ISO 1302 (no indicada: Ra 12,5); ajustes ISO 286-1/-2.",
            "Soldadura ISO 2553; calidad ISO 5817 en cada símbolo; WPS-P precalificados AWS D1.1:2020 cláusula 5 PROPUESTOS (GEN-012), a calificar/confirmar por el fabricante.",
            "Materiales con certificado EN 10204 3.1; punzonar la marca de colada y el código de la pieza en zona no crítica.",
            "Aristas vivas rotas 1×45° (o R1) salvo indicación; sin torno vertical: gran diámetro por corte a llama/plasma, soldadura y mandrinadora.",
            pintura(ctx)]


# ----------------------------------------------------------------------------------------------
# tablas estándar
# ----------------------------------------------------------------------------------------------
BOM_COLS = [("Pos", 10, "C"), ("Código", 34, "L"), ("Descripción", 112, "L"), ("Cant", 11, "C"), ("Material (norma y grado) / certificado", 98, "L"), ("Dimensión de partida", 62, "L"),
            ("kg unit.", 17, "R"), ("kg total", 19, "R"), ("Observaciones / tratamiento", 120, "L"), ("Plano", 34, "L")]


def partida_dict(ctx):
    import lista
    d = {}
    for r in lista.cut_rows(ctx):
        d[r[0]] = (r[2], r[3], r[6])
    return d


def tipos_txt(p, t):
    """Descripción de un tipo de pieza (H-04): qué elementos del conjunto son de ese tipo."""
    n_tot = sum(len(t_["idx"]) for t_ in p.tipos)
    if getattr(p, "lbl_solidos", None):  # TT300-BX rev. 9d: tiras de respaldo de J18 (geometría de cada tipo)
        return f"TIPO {t['suf']}: {p.lbl_solidos[t['idx'][0]]}; {len(t['idx'])} de {n_tot}"
    nums = ", ".join(str(i + 1) for i in t["idx"][:14]) + (" …" if len(t["idx"]) > 14 else "")
    return f"TIPO {t['suf']}: {len(t['idx'])} de {n_tot} (n.° {nums}, numerados desde +x en sentido antihorario)"


def bom_rows_part(ctx, p, dpart):
    """Filas del despiece de una pieza: una por tipo de geometría (H-04: un código = una geometría)."""
    code = p.code.replace(CODE + "-", "")
    forma, dim, nota = dpart.get(code, ("Comercial", "Según catálogo", ""))
    obs = "; ".join(x for x in (p.obs, (f"Tratamiento: {p.tratamiento}" if p.tratamiento and p.tratamiento != "—" else ""), nota) if x)
    plano = ctx.plano_of(p.key).replace(CODE + "-", "")
    if not p.tipos:
        return [[str(p.pos), code, p.desc, str(p.qty), f"{p.material}. Cert.: {p.cert}", f"{forma} {dim}", f(p.mass_unit, 1), f(p.mass_total, 1), obs, plano]]
    out = []
    for i, t in enumerate(p.tipos, 1):
        import modelo3d_tt300c as M3
        pl_ = plano if (i == 1 or not getattr(p, "hoja_tipos", False)) else f"INT-{M3.LAMINA_TIPOS[p.key]:03d}-{REV}"
        out.append([f"{p.pos}.{i}", p.code_suf(t["suf"]).replace(CODE + "-", ""), f"{p.desc}. {tipos_txt(p, t)}", str(t["n"]), f"{p.material}. Cert.: {p.cert}", f"{forma} {dim}",
                    f(t["masa_unit"], 1), f(t["masa_unit"] * t["n"], 1), obs, pl_])
    return out


def bom_row(ctx, p, dpart):
    return bom_rows_part(ctx, p, dpart)[0]


def tabla_despiece(ctx, s, x, y, keys, width, ymin=None, title="DESPIECE", total=True):
    """Tabla de despiece completa (sin truncar). Escala las columnas al ancho dado. Devuelve (y, filas pendientes)."""
    sc = width / sum(c[1] for c in BOM_COLS)
    cols = [(t, w * sc, a) for t, w, a in BOM_COLS]
    dpart = partida_dict(ctx)
    ps = [ctx.m.get(k) for k in keys if ctx.m.get(k)]
    rows = [r for p in ps for r in bom_rows_part(ctx, p, dpart)]
    if total:
        rows.append(["", "", "MASA TOTAL DE LAS PIEZAS LISTADAS", "", "", "", "", f(sum(p.mass_total for p in ps), 1), "", ""])
    return s.table(x, y, cols, rows, h=T_S, ymin=ymin, title=title, bold_rows=(len(rows) - 1,) if total else ())


WELD_COLS = [("Junta", 14, "C"), ("Piezas unidas", 40, "L"), ("Tipo / preparación", 55, "L"), ("Garganta a", 15, "C"), ("Cateto z", 14, "C"), ("Longitud total [mm]", 20, "R"), ("Pasadas orient.", 14, "C"),
             ("Proceso", 16, "C"), ("Aporte", 30, "L"), ("WPS", 30, "L"), ("END", 30, "L"), ("Nivel ISO 5817", 16, "C"), ("Origen del tamaño", 52, "L")]


def weld_rows(ctx, ids=None):
    out = []
    for w in ctx.welds:
        if ids is not None and w["id"] not in ids:
            continue
        tipo = w["tipo"] + ("" if w["prep"] == "Sin preparación" else f". Prep.: {w['prep']}")
        out.append([w["id"], f"{w['desc']} ({w['piezas']})", tipo, w["garganta"] if w["groove"] else w["garganta"], w["cateto"], f(w["len_total"], 0) if w["len_total"] else "—",
                    f"{w['pasadas']}", w["proceso"], w["aporte"], w["wps_corto"] + " (propuesta)", w["end"], w["nivel"].replace("ISO 5817-", ""), w["origen"] + ("" if w["modelada"] else "; no modelada en 3D")])
    return out


def tabla_soldaduras(ctx, s, x, y, ids, width, ymin=None, title="TABLA DE SOLDADURAS"):
    sc = width / sum(c[1] for c in WELD_COLS)
    cols = [(t, w * sc, a) for t, w, a in WELD_COLS]
    return s.table(x, y, cols, weld_rows(ctx, ids), h=T_S, ymin=ymin, title=title)


def leyenda_hatch(s, x, y, classes):
    """Leyenda de achurados utilizados (ISO 128-50)."""
    s.text("ACHURADOS (ISO 128-50)", (x, y), T_N, "TOP_LEFT", bold=True)
    y -= 7
    for cl in sorted(classes):
        pat, ang, sc = draw.HATCH_MAT[cl]
        s.rect(x, y - 6, x + 14, y, "FINA")
        s.hatch_poly([(x, y - 6), (x + 14, y - 6), (x + 14, y), (x, y)], scale=0.35, angle=ang, pattern=pat)
        s.text(draw.HATCH_NAME[cl], (x + 17, y - 3), T_N, "MIDDLE_LEFT")
        y -= 8
    return y
