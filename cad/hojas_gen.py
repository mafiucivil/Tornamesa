"""Láminas generales: notas y normas con índice, programa de soldaduras, inspección, tolerancias y ajustes, materiales, tratamientos, torques y compras,
supuestos y brechas, lista de cortes (nesting) y lista de verificación del revisor."""
import math, sys, pathlib, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hojas_util import *
import lista
import propuestas
import acc3d
import hojas_base

PLAN_GEN = []


def gen(fn):
    PLAN_GEN.append(fn.__name__)
    return fn


# números de las hojas de continuación de las tablas largas (rev. 9c): antes la hoja n + 1 tomaba el número num0 + n y pisaba la lámina siguiente
# (GEN-007 hoja 2 = GEN-008 de torques, GEN-005 hoja 2 = GEN-006 de tratamientos). Cada tabla tiene sus números libres propios; el índice de GEN-001
# los lista. GEN-014: notas y secuencia del programa de soldaduras; GEN-020 y siguientes: brechas (GEN-009); GEN-025: grados (GEN-005).
CONT_GEN = {3: [19], 5: [17, 24], 6: [18], 7: [15, 16], 9: [20]}


class Gen(Pieza):
    def __init__(self, ctx, num, titulo, fmt="A1", cont_of=None):
        self.ctx = ctx
        # (el generador puede rehacer una lámina en A2: los códigos repetidos los detecta controles.codigos sobre las láminas emitidas)
        if cont_of:
            ctx.__dict__.setdefault("gen_cont", {})[num] = cont_of
        fmt = getattr(ctx, "gen_fmt", None) or fmt
        h = Hoja(ctx, f"GEN-{num:03d}", titulo, "S/E", fmt=fmt, material="No aplica (lámina de información)", masa="—", trat="—", serie="GEN")
        self.h = h
        self.s = h.begin()
        R = dict(h.R)
        R["main"] = (R["all"][0], R["all"][1], R["left"][2], R["left"][3])      # área libre a la izquierda del cajetín, a toda la altura
        self.R = R
        h.zone = R["main"]
        self.specs, self.blocks, self.named, self.scales, self.vlist, self.post = [], [], {}, [], [], []
        self.dims_n0 = len(vistas.COTAS.rows)
        self.iso_keys = None
        self.iso_fill = False

    def table_pages(self, cols, rows, title, titulo_hoja, num0, widths=None, hh=T_S):
        """Tabla que continúa en hojas siguientes si no cabe. Devuelve lista de Hoja."""
        out = []
        n = 0
        pend = rows
        while True:
            if n:
                lib = CONT_GEN.get(num0) or []
                assert n - 1 < len(lib), f"GEN-{num0:03d}: la tabla necesita la hoja {n + 1} y no hay número de continuación libre (CONT_GEN)"
            g = self if n == 0 else Gen(self.ctx, CONT_GEN[num0][n - 1], f"{titulo_hoja} (HOJA {n + 1}, CONTINUACIÓN DE GEN-{num0:03d})", cont_of=num0)
            R = g.R["main"]
            y, left = g.s.table(R[0], R[3], cols, pend, h=hh, ymin=R[1] + 4, title=title + (f" — hoja {n + 1}" if n else ""))
            out.append(g.h)
            if not left:
                return out, g, y
            pend = left
            n += 1


def losa_txt(ctx):
    """Presión admisible sobre la losa/mats según la verificación del núcleo (valor con unidad, sin nombre de parámetro)."""
    v = ctx.g.fila("Presión sobre losa")
    return f"{fm(v['cap'], 0)} {v['unidad']}" if v else "la admisible del cálculo"


def limitaciones_uso_txt(ctx):
    """Limitaciones de uso del núcleo (verdict.limitaciones_uso[]): van en GEN-001 y en el instructivo de armado y prueba (CON-022)."""
    L = (ctx.D.get("verdict") or {}).get("limitaciones_uso") or []
    return [f"LIMITACIÓN DE USO (núcleo, verdict.limitaciones_uso): {x['texto']} Motivo y referencia en GEN-009; figura también en el instructivo (paso 9)." for x in L if x.get("texto")]


def notas_generales(ctx):
    """Notas generales del juego: se escriben UNA sola vez, en GEN-001; las demás láminas remiten a ellas (control de notas duplicadas)."""
    g = ctx.g
    return [ADVERTENCIA,
            "Estado de todas las láminas: EMITIDO PARA REVISIÓN hasta su aprobación; los campos DIBUJÓ/REVISÓ/APROBÓ del cajetín quedan A DEFINIR (firmas).",
            "Estas notas valen para todas las láminas del juego, que remiten a ellas («NOTAS GENERALES: VER GEN-001») y solo traen sus notas propias. Notas específicas por tema: GEN-003 (inspección), GEN-004 (tolerancias y ajustes), "
            "GEN-005 (materiales), GEN-006 (tratamientos, pintura y zonas sin pintura), GEN-007 y GEN-012 (soldaduras y WPS), GEN-008 (tornillería, torques y compras).",
            f"Sin anclaje ni análisis de viento (decisión del mandante): el equipo apoya sobre losa/mats con presión sobre la losa ≤ {losa_txt(ctx)} (admisible del cálculo; la verificación de la losa es de terceros). "
            + NOTA_VIENTO,
            *limitaciones_uso_txt(ctx),
            "Fuente única: todos los valores salen del JSON de diseño del núcleo de cálculo (exportado por la herramienta TT300-C); si el JSON cambia, regenerar el juego completo.",
            "Unidades: mm, kg, MPa, grados. Cotas en mm salvo indicación. No medir sobre el plano. Método de proyección E (ISO 5456-2).",
            "Tolerancias generales ISO 2768-mK (lineales y angulares, tabla en GEN-004); piezas soldadas ISO 13920-BF; rugosidad no indicada Ra 12,5 (ISO 1302 / ISO 21920-1).",
            "Soldadura: ISO 2553 (símbolos), ISO 5817 (calidad, nivel en cada símbolo), ISO 4063 (procesos 111/135/136" + (", 141 solo en J21" if g.opt == 2 else ", 141 en la CJP inoxidable J30 (AWS D1.6)" if g.opt == 4 else "") + "), AWS D1.1 (calificación, precalentamiento, END). WPS pre-calificados PROPUESTOS en GEN-012 (a calificar/confirmar por el fabricante).",
            "Materiales y elementos de unión con certificado EN 10204 3.1 (incluidos pernos 10.9 y arandelas); trazabilidad por colada; punzonar el código de la pieza y la colada en zona no crítica.",
            "Aristas vivas rotas 1×45° (ISO 13715) salvo indicación. Rosca métrica ISO 261 / ISO 262 / ISO 724; tornillería ISO 4762 / ISO 10642, clase 10.9 (ISO 898-1); agujeros pasantes ISO 273.",
            "Taller sin torno vertical: gran diámetro por oxicorte/plasma (ISO 9013), soldadura y mandrinadora; ajustes largos H7 en mandrinadora.",
            propuestas.pintura_txt() + " Zonas sin pintura: lista única en GEN-006.",
            f"Códigos de pieza: tienen el formato TT300C-SSS-NNN-{REV}, o TT300C-SSS-NNN-n-{REV} con sufijo de geometría; las piezas sin lámina propia se dibujan en la lámina indicada en la columna «Plano» del despiece (CON-002). "
            "Un código designa una sola geometría: la pieza que cambia entre variantes, o los sectores de geometría distinta de un mismo juego, llevan sufijo -n (mapa de códigos por geometría en esta lámina; control automático sobre la geometría real del modelo 3D)."]


def normas(ctx):
    """Normas citadas en el juego, filtradas por lo que la variante contiene (A-19, A-34)."""
    g = ctx.g
    N = [("ISO 128 (-20, -30, -40, -50)", "Dibujo técnico: líneas, vistas, cortes y achurado"), ("ISO 129-1", "Acotado"), ("ISO 1101 / ISO 5459", "Tolerancias geométricas / datums"),
         ("ISO 1302 / ISO 21920-1", "Indicación de la textura superficial"), ("ISO 2553 / ISO 4063", "Símbolos de soldadura / procesos"), ("ISO 5817 / ISO 9692-1", "Niveles de calidad / preparación de juntas"),
         ("ISO 5457 / ISO 7200 / ISO 5456-2", "Formatos, cajetín, método de proyección"), ("ISO 3098", "Escritura"), ("ISO 286-1/-2", "Sistema de tolerancias y ajustes ISO"),
         ("ISO 2768-1 / ISO 13920", "Tolerancias generales / tolerancias de construcciones soldadas"), ("ISO 13715", "Aristas de forma indefinida"), ("ISO 6410-1", "Representación de roscas"),
         ("ISO 9013", "Corte térmico: tolerancias"), ("ISO 261 / 262 / 724 / 273", "Roscas métricas / agujeros pasantes"), ("ISO 4762 / ISO 10642 / ISO 898-1", "Tornillos / propiedades mecánicas"),
         ("VDI 2230", "Uniones atornilladas (torques propuestos)"), ("AWS D1.1:2020", "Soldadura de acero estructural (cláusula 5 WPS precalificados, Figura 5.1 juntas CJP precalificadas, Tabla 7.7 filete mínimo, Tabla 5.8 precalentamiento, cláusula 8 END)"),
         ("AWS A5.1 / A5.18" + (" / A5.9" if g.opt == 2 else ""), "Metales de aporte"), ("ISO 9606-1 / ISO 17637", "Calificación de soldadores / inspección visual"),
         ("AISC 360-22", "Especificación (J2.2b filete máximo, D5.2 orejas)"), ("ASME BTH-1 Cat. B / ASME B30.26", "Dispositivos de izaje / grilletes"),
         ("EN 10204 3.1", "Certificados de inspección"), (("ASTM A572 Gr. 50 / ASTM A770 (calidad Z)" if g.opt == 4 else "EN 10025-2 (S355J2)") if (g.modo == 2 or ctx.m.info.get("refuerzo")) else "", "Acero del soporte del ojal E y de los refuerzos de esquina"), ("ASTM A572 Gr.50, A36 (ref.), A578, EN 10164", "Aceros estructurales, UT de planchas, propiedades en espesor"),
         ("EN 10083-3 (34CrNiMo6+QT) / EN 10228-3", "Aceros bonificados (pasadores, uña) / UT de forjas"), ("ISO 15787", "Indicación de tratamientos térmicos en los planos (pasadores)"), ("DIN 71412" if g.n_greaser and g.opt in (1, 3) else "", "Graseras"),
         ("ISO 12944-5 / ISO 8501-1 / ISO 8503 / ISO 19840 / ISO 4624", "Protección anticorrosiva (C4 alta propuesto, GEN-006), preparación, EPS y adherencia")]
    if g.opt in (1, 2):
        N.append(("ASTM A240", "Acero inoxidable (discos de la interfaz)"))
    if g.opt == 1:
        N.append(("ASTM G98", "Ensayo de excoriación (diferencia de dureza entre discos)"))
    if g.opt == 2:
        N.append(("ASTM D4020", "UHMW-PE (lámina de la interfaz)"))
    if g.opt == 3:
        N.append(("ASTM B148 / B584 / A564 (17-4PH)", "Bronce de la placa / acero del disco duro"))
    if g.opt == 4:                       # TT300-BX
        N += __import__("bx_notas").normas(ctx)
    if g.wood:
        N.append(("NCh1198", "Madera (cubierta)"))
    return [list(n) for n in N if n[0]]


def _desc_rv(d, vigente, n=60):
    """Cuadro de revisiones de GEN-001 (Rev. G): la emisión vigente va completa; las reemplazadas se resumen a su primera(s) cláusula(s) (≤ n caracteres)
    para que el índice de planos siga entrando en la lámina (Rev. H: ≤ 60 caracteres). El texto completo de cada emisión está en README_BX §13."""
    d = str(d).rstrip(".")
    if vigente or len(d) <= n:
        return d + "."
    cut = d[:n].rfind("; ")
    return (d[:cut] if cut > 40 else d[:n].rsplit(" ", 1)[0]) + " (…)."


@gen
def sheet_notas(ctx):
    g = ctx.g
    c = Gen(ctx, 1, "NOTAS GENERALES, NORMAS APLICABLES E ÍNDICE DE PLANOS")
    s = c.s
    R = c.R["main"]
    notas = notas_generales(ctx)
    ctx.notas_generales = list(notas)
    y = s.notes_block(R[0], R[3], "NOTAS GENERALES DE FABRICACIÓN", notas, h=T_N, width=0.46 * (R[2] - R[0]), numbered=True)
    x2 = R[0] + 0.48 * (R[2] - R[0])
    yn, _ = s.table(x2, R[3], [("Norma", 70, "L"), ("Aplicación", 130, "L")], normas(ctx), h=T_S, title="NORMAS APLICABLES")
    if getattr(ctx, "revisiones", None):
        # TT300-BX (README_BX §13.8): historial completo de emisiones del paquete (una letra por emisión para TODAS las láminas; vigente arriba)
        RV_ = ctx.revisiones
        rows_rv = [[r_["letra"], r_.get("fecha") or "—", ("rev. " + str(r_["rev_calculo"])) if r_.get("rev_calculo") else "—", "VIGENTE" if i_ == len(RV_) - 1 else ("reemplazada" if len(RV_) >= 6 else f"reemplazada (Rev. {RV_[i_ + 1]['letra']})"),
                    _desc_rv(r_["descripcion"], i_ == len(RV_) - 1)] for i_, r_ in reversed(list(enumerate(RV_)))]
        if len(rows_rv) > 8:             # Rev. O (77 láminas): las 7 emisiones más recientes y una fila con las anteriores, para que el índice entre en GEN-001
            ant_ = rows_rv[7:]
            rows_rv = rows_rv[:7] + [[f"{ant_[-1][0]}…{ant_[0][0]}", f"{ant_[-1][1]} a {ant_[0][1]}", "—", "reemplazadas", "Emisiones anteriores: texto completo en README_BX §13.8 (cuadro de revisiones del juego)."]]
        # rev. 9f (Rev. F): con 4 o más emisiones el cuadro va con letra mínima (ISO 3098, 2,5 mm) y la descripción más ancha, para que el índice siga entrando en GEN-001
        yn, _ = s.table(x2, yn - 6, ([("Rev", 9, "C"), ("Fecha", 22, "C"), ("Cálculo", 18, "C"), ("Estado", 26, "L"), ("Descripción de la emisión", 125, "L")] if len(RV_) >= 4 else
                                     [("Rev", 11, "C"), ("Fecha", 25, "C"), ("Cálculo", 21, "C"), ("Estado", 31, "L"), ("Descripción de la emisión", 112, "L")]), rows_rv, h=(T_MIN if len(RV_) >= 4 else T_S),
                        title=f"CUADRO DE REVISIONES DEL JUEGO TT300-BX (una letra por emisión para todas las láminas; vigente: Rev. {REV}" + ("; anteriores resumidas, texto completo en README_BX §13)" if len(RV_) >= 6 else ")"))
    # mapa de códigos por geometría (H-04: un código = una geometría; N-07: láminas de características emitidas)
    import modelo3d_tt300c as M3
    var = M3.variante_de(g)
    en_juego = {p.code_suf(t["suf"] if p.tipos else p.suf).replace(CODE + "-", "").rsplit("-", 1)[0] for p in ctx.m.parts for t in (p.tipos or [None])} | \
               {p.code.replace(CODE + "-", "").rsplit("-", 1)[0] for p in ctx.m.parts}
    CORTO = {1: "Disco de la base (sector inox.)", 2: "Disco de la mesa (sector inox.)", 3: "Tope soldado a la base", 4: "Tope soldado a la mesa", 5: "Tornillo de posición, base",
             6: "Tornillo de posición, mesa", 7: "Grasera DIN 71412 M10×1", 8: "Sector de UHMW-PE", 9: "Barra del rebaje UHMW", 10: "Sector de bronce con tapones", 11: "Pastilla de bronce con tapones",
             12: "Tapón de grafito", 13: "Disco duro de la mesa (sector)", 14: "2.ª placa de bronce (sector)", 15: "Tornillo avellanado disco de la mesa–mesa (AF2)"}
    rows = []
    por_num = {}
    INT_C, VAR_C = M3.INT_CODIGOS, M3.VAR_CODIGOS
    if g.opt != 4:
        # el registro incluye la variante TT300-BX (bloque «bx» del JSON): fuera de ese juego el mapa no la muestra (mismo mapa que antes de BX)
        INT_C = {k: v for k, v in INT_C.items() if v[2] != "BX"}
        VAR_C = {k: [(tuple(x for x in vs if not x.startswith("BX")), d_, n_) for vs, d_, n_ in cl if [x for x in vs if not x.startswith("BX")]] for k, cl in VAR_C.items()}
    for k, (n, nm, vv) in INT_C.items():
        key = k.split("/")[0]
        e = por_num.setdefault(n, dict(nm=nm, vv=vv, cl=[]))
        cl = VAR_C.get(key)
        if cl:
            o = 0
            for (vs, desc, nt) in cl:
                if M3._num_clase(key, vs) != n:
                    continue
                if not any(c_[0] == vs for c_ in e["cl"]):
                    e["cl"].append((vs, desc, o + 1, o + nt))
                o += nt
    def cods(base, cl):
        return " · ".join(f"-{a}" + (f"…-{b}" if b > a else "") + f" {'/'.join(vs)}" + ("" if "guiado" in desc else f": {desc}") for vs, desc, a, b in cl)
    for n, e in sorted(por_num.items()):
        base = f"INT-{n:03d}"
        actual = sorted({c_ for c_ in en_juego if c_.startswith(base)})
        nm_ = CORTO.get(n, e["nm"].split(" (")[0])
        act_ = [a_[4:] for a_ in actual]
        if len(act_) > 2:
            act_ = [act_[0] + "…" + act_[-1].split("-")[-1]]
        rows.append([base, nm_ + (": " + cods(base, e["cl"]) if e["cl"] else ""), e["vv"].replace("C1, C2, C3", "C1…C3"), ", ".join(act_) if act_ else "—"])
    rows += [["INT-101", "Lámina: ranuras de engrase de la cara deslizante", "A, AF2, C1…C3", "sí" if (g.opt in (1, 3) and g.h_gr > 0) else "—"],
             ["INT-102", "Lámina: patrón de tapones de grafito", "C1…C3", "sí" if g.opt == 3 else "—"]]
    vt = {103: "A, AF2", 104: "C1…C3", 105: "C1…C3"}
    for k_, n_ in sorted(M3.LAMINA_TIPOS.items(), key=lambda t: t[1]):
        if n_ in vt or any(getattr(p, "hoja_tipos", False) and p.key == k_ for p in ctx.m.parts):
            rows.append([f"INT-{n_:03d}", "Lámina de tipos: " + M3.INT_LAMINAS[n_].split(" (")[0].replace("Tipos de ", "").lower(), vt.get(n_, "—"), "sí" if any(getattr(p, "hoja_tipos", False) and p.key == k_ for p in ctx.m.parts) else "—"])
    if not g.opt:
        # juego sin interfaz: los códigos INT no se usan; una fila los resume (el mapa completo va en los juegos con interfaz)
        rows = [["INT-001…014, INT-101…107", "Piezas y láminas de la interfaz (sectores, topes, tornillos, graseras, UHMW, bronce, disco duro): no se emiten en este juego; "
                 "mapa completo con sus sufijos por variante en GEN-001 de las variantes A, AF2, B y C1…C3", "A, AF2, B, C1…C3", "—"]]
    DELTA_KEYS = ("cajon_pared_x", "cajon_pared_y", "cajon_munon", "pasador_Q", "leva_pata")
    dk_ = [ctx.m.get(k) for k in DELTA_KEYS if ctx.m.get(k)]
    if dk_:
        _gr = {}
        for p_ in dk_:
            _gr.setdefault(p_.sub, []).append(f"{p_.num:03d}")
        rows.append([" ".join(f"{sb}-{'/'.join(ns)}" for sb, ns in _gr.items()), "alto según δ de la interfaz: -1 base/W · -2 A/C1…C3 · -3 AF2 · -4 B (en «-G» con sufijo «-G» en la variante)" + (" · -5 BX · -6 BX-L (lámina soldada, rev. 7)" if g.opt == 4 else ""), "todas",
                     ", ".join(p_.code.replace(CODE + "-", "").rsplit("-", 1)[0][4:] for p_ in dk_)])
    for key, cl in VAR_C.items():
        if key.startswith("int_") or key in DELTA_KEYS or key == "placa_leva_h":
            continue
        if key == "placa_leva" and ctx.m.get("placa_leva_h"):
            # las dos placas-guía (antihoraria y simétrica) tienen las mismas clases: una sola fila (la lámina GEN-001 no da para dos)
            p0, p1 = ctx.m.get("placa_leva"), ctx.m.get("placa_leva_h")
            b0, b1 = f"{p0.sub}-{p0.num:03d}", f"{p1.sub}-{p1.num:03d}"
            o, cl2 = 0, []
            for (vs, desc, nt) in cl:
                cl2.append((vs, desc.replace(" (simétrica)", ""), o + 1, o + nt))
                o += nt
            rows.append([f"{b0} {b1}", "Placas-guía curvas (antihoraria y simétrica horaria, mismo sufijo): " + cods("", cl2).lstrip(" ·"), "todas",
                         ", ".join(q.code.replace(CODE + "-", "").rsplit("-", 1)[0][4:] for q in (p0, p1))])
            continue
        p0 = ctx.m.get(key)
        if p0 is None:
            continue
        base = f"{p0.sub}-{p0.num:03d}"
        o, cl2 = 0, []
        for (vs, desc, nt) in cl:
            cl2.append((vs, desc, o + 1, o + nt))
            o += nt
        rows.append([base, f"{p0.name}: " + cods(base, cl2), "todas", p0.code.replace(CODE + "-", "").rsplit("-", 1)[0][4:]])
    # accionamiento: números fijos por modo (un código = una geometría en todos los juegos)
    rows.append(["ACC / BAS", "Accionamiento guiado («-G»): BAS-005…007, ACC-001…012, 019; pivotado: BAS-012…017 (soporte abierto del ojal E y marco interrumpido; BAS-008…011 anulados), ACC-013…024 y 027 (bloque-uña con garra; ACC-015 y ACC-023 anulados). Refuerzo por espesor: "
                 "BAS-028 t35, 029 t45, 030 t50, 031 t30 «-G», 032 t45 «-G»; atiesador BAS-033…036 (h45, 60, 85, 100); marcos BAS-037…040 (pivotado), 041/042 «-G»; BAS-018…027 anulados"
                 + ("; TT300-BX: atiesador BAS-043/044 (30 × h65/h75), refuerzo BAS-047 (550 × 550 × 40, BX-L; el BAS-045 de 45 queda anulado desde la rev. L), atiesador BAS-046 (22 × 60, BX-L)" if g.opt == 4 else ""),
                 "todas", "pivotado" if g.modo == 2 else "guiado"])
    # el mapa lista los códigos que se usan en este juego con todas sus geometrías por variante; los números que solo existen en otras variantes van resumidos
    otros = [r_ for r_ in rows if r_[3] == "—"]
    rows = [r_ for r_ in rows if r_[3] != "—"]
    if otros:
        rows.append(["otros", "No se usan en este juego: " + "; ".join(f"{r_[0]} ({r_[2]})" for r_ in otros), "—", "—"])
    y, _ = s.table(R[0], y - 6, [("Código", 21, "L"), ("Pieza; sufijo -n, variantes y geometría", 134, "L"), ("Variantes", 27, "L"), ("En el juego", 18, "L")], rows, h=T_S,
                    title="MAPA DE CÓDIGOS POR GEOMETRÍA (un código = una geometría; sufijo -n por variante o por tipo de sector)")
    c.h.indice_pos = (R[0], y - 10, R[2] - R[0], R[1], yn - 10)      # columna 1 bajo las notas y el mapa de códigos; columna 2 bajo las normas
    return c.h


def tabla_indice(ctx, h, hojas):
    """Índice de planos en GEN-001 (se llama al final, con todas las láminas)."""
    s = h.s
    x, y, w, ymin, yR = h.indice_pos
    suf = f" — VARIANTE {ctx.g.variante}"
    rows = [[hh.plano.replace(CODE + "-", "").replace("-" + REV, ""), hh.titulo[:-len(suf)] if hh.titulo.endswith(suf) else hh.titulo, hh.fmt, hh.escala, REV] for hh in hojas]
    if ctx.g.opt == 4:                   # TT300-BX rev. 9e: en el índice, las hojas de continuación se nombran sin «, CONTINUACIÓN DE …» (el índice entra en GEN-001)
        import re as _re
        for r_ in rows:
            r_[1] = _re.sub(r" \(CONTINUACIÓN DE [A-Z]{3}-\d{3}\)", "", _re.sub(r", CONTINUACIÓN DE [A-Z]{3}-\d{3}\)", ")", r_[1]))
    wc = (w - 6) / 2
    sc = wc / 190.0
    cols = [("Plano", 30 * sc, "L"), ("Título", 105 * sc, "L"), ("Fmt", 12 * sc, "C"), ("Escala", 30 * sc, "L"), ("Rev", 13 * sc, "C")]
    tit = f"ÍNDICE DE PLANOS — VARIANTE {ctx.g.variante} (el título de cada lámina termina en «{suf.strip(' —')}»)"
    from draw import Sheet as _Sh
    # tercera columna (si hace falta): la banda derecha libre sobre la tabla de revisiones, con las mismas columnas a su ancho
    bx0, by0, bx1, by1 = h.R["right"]
    w3 = bx1 - bx0 - 2
    sc3 = w3 / 190.0
    cols3 = [("Plano", 30 * sc3 * 1.25, "L"), ("Título", 105 * sc3 * 0.8, "L"), ("Fmt", 12 * sc3 * 1.2, "C"), ("Escala", 30 * sc3 * 1.15, "L"), ("Rev", 13 * sc3 * 1.2, "C")]
    tot3 = sum(c_[1] for c_ in cols3)
    cols3 = [(a_, b_ * w3 / tot3, c_) for a_, b_, c_ in cols3]
    hh_, pd_ = T_MIN, 0.8
    for h_try, p_try in ((T_S, 1.3), (2.75, 1.3), (T_MIN, 1.3), (T_MIN, 0.8), (T_MIN, 0.5), (T_MIN, 0.3), (T_MIN, 0.15), (T_MIN, 0.0)):     # letra de tabla densa (rev. 9i: + 0,15 y 0 de relleno); mínimo absoluto 2,5 mm (ISO 3098) y celdas compactas
        sc_ = _Sh(h.fmt)
        _, lft = sc_.table(x, y, cols, rows, h=h_try, pad=p_try, ymin=ymin + 18, title=tit)
        _, lft2 = sc_.table(x + wc + 6, yR, cols, lft, h=h_try, pad=p_try, ymin=ymin + 18) if lft else (0, [])
        _, lft3 = sc_.table(bx0, by1 - 1, cols3, lft2, h=h_try, pad=p_try, ymin=by0 + 2) if lft2 else (0, [])
        if not lft3:
            hh_, pd_ = h_try, p_try
            break
    y1, l1 = s.table(x, y, cols, rows, h=hh_, pad=pd_, ymin=ymin + 18, title=tit)
    y2, l2 = s.table(x + wc + 6, yR, cols, l1, h=hh_, pad=pd_, ymin=ymin + 18) if l1 else (y1, [])
    if l2:
        _, l2 = s.table(bx0, by1 - 1, cols3, l2, h=hh_, pad=pd_, ymin=by0 + 2)
    l1 = []
    # números de lámina no emitidos en este juego (reservados para otras variantes o anulados) y hojas de continuación
    usados = {}
    for hh in hojas:
        t = hh.plano.replace(CODE + "-", "").replace("-" + REV, "")
        sr, nn = t.split("-")[0], int(t.split("-")[1])
        usados.setdefault(sr, set()).add(nn)
    res = []
    for sr in ("CON", "GEN"):
        u = usados.get(sr, set())
        lim = 23 if sr == "CON" else 13
        falt = [n for n in range(1, lim + 1) if n not in u]
        if falt:
            res.append(f"{sr}-" + ", ".join(f"{n:03d}" for n in falt))
    cont_ = getattr(ctx, "gen_cont", {}) or {}
    if cont_:
        par_ = {}
        for k_, v_ in sorted(cont_.items()):
            par_.setdefault(v_, []).append(k_)
        cont_txt = "; ".join(f"{', '.join(f'GEN-{k_:03d}' for k_ in ks_)}: continuación de GEN-{v_:03d}" for v_, ks_ in sorted(par_.items()))
    else:
        cont_txt = "GEN-021 y siguientes: continuación de GEN-009; GEN-025: continuación de GEN-005"
    txt = "Números no emitidos en este juego (reservados o anulados): " + ("; ".join(res) if res else "ninguno") + ". CON-030 y siguientes: hojas de continuación del despiece CON-002; " + cont_txt + "."
    s.notes_block(x, min(y1, y2) - 4, "NUMERACIÓN", [txt], h=T_N, width=w)
    return bool(l1 or l2)


@gen
def sheet_soldaduras_global(ctx):
    c = Gen(ctx, 7, "PROGRAMA DE SOLDADURAS: TABLA GLOBAL DE JUNTAS")
    R = c.R["main"]
    sc = (R[2] - R[0]) / sum(w for _, w, _ in WELD_COLS)
    cols = [(t, w * sc, a) for t, w, a in WELD_COLS]
    out, last, y = c.table_pages(cols, weld_rows(ctx), "PROGRAMA DE SOLDADURAS (Junta N°, piezas, tipo, preparación, garganta a, cateto z, longitud, pasadas, proceso, aporte, WPS, END)", "PROGRAMA DE SOLDADURAS", 7)
    notas = [("Tamaños: los calculados en la memoria y en el núcleo BX; donde no hay tamaño calculado se adopta un filete ≥ el mínimo de AWS D1.1:2020 Tabla 7.7 / AISC 360-22 Tabla J2.4 por la parte MÁS DELGADA "
              "(procesos de bajo hidrógeno, los únicos admitidos en GEN-012) y se rotula «adoptado …, a confirmar». AISC 360-22 §J2.2b (máximo t − 2) se aplica solo a filetes a lo largo de un borde."
              if ctx.g.opt == 4 else "Tamaños: los calculados en la memoria; donde el núcleo no fija el tamaño se adopta el mínimo AWS D1.1:2020 Tabla 7.7 por la parte más gruesa y se rotula «mínimo AWS, a confirmar»."),
             "a = 0,707·z (filete de lados iguales). Nº de pasadas: orientativo (WPS define). Aporte con resistencia a tracción ≥ %s MPa (E70xx)." % f(ctx.P["FEXX"]),
             "Todas las juntas llevan símbolo ISO 2553 con su número J## en las láminas de pieza o de subconjunto; la tabla de cada lámina repite las juntas que contiene.",
             "END: VT 100 % de todas las juntas; MT/UT/PT según columna (AWS D1.1 y BTH-1 Cat. B). Soldadores y WPS calificados por el fabricante."]
    I = ctx.m.info.get("refuerzo")
    if I:
        notas.append(f"SECUENCIA DE SOLDADURA DE LOS REFUERZOS DE ESQUINA ({', '.join(w['id'] for w in ctx.welds if w.get('refuerzo_j'))}; núcleo refuerzo.secuencia), antes de soldar cualquier otra pieza a la esquina de la base: "
                     + " ".join(I.get("secuencia") or []))
    PE_ = ctx.m.info.get("pasadores_empuje")
    jP_ = ctx.weld_find("Pasadores de empuje")
    if PE_ and jP_:
        notas.append(f"PASADORES DE EMPUJE SOLDADOS A RAS ({jP_['id']}; núcleo pasadores_empuje): {PE_['union']['tipo']}, S{f(PE_['union']['S'])}/E{f(PE_['union']['E'])}. "
                     f"Material {PE_['material'].split(';')[0]}: WPS CALIFICADA POR ENSAYO (no precalificada). {PE_.get('soldabilidad', '')} Limitación: {' '.join(PE_.get('limitaciones') or [])}")
    SMs = (((getattr(ctx.g, "bx", None) or {}).get("mesa") or {}).get("soldaduras") or {}) if ctx.g.opt == 4 else {}
    if SMs.get("secuencia"):              # rev. 9c: secuencia de la mesa cerrada (acceso de J17a, J17b, J14, J15 y J18)
        ids_ = {w["id"] for w in ctx.welds}
        notas.append("SECUENCIA DE SOLDADURA DE LA MESA (celdas cerradas; núcleo BX bx.mesa.soldaduras): " + " ".join(SMs["secuencia"]) + (" J15b (extremos de los nervios contra el cubo) con el precalentamiento de la pared del cubo." if "J15b" in ids_ else ""))
    W_ = min(700.0, R[2] - R[0] - 12.0)
    need = (T_N + 0.5) * 1.6 + sum(len(wrapw(f"{i + 1}. {n}", W_, T_N)) * T_N * 1.4 + T_N * 0.25 for i, n in enumerate(notas))
    if y - 6 - need >= R[1] + 2 and ctx.g.opt != 4:
        last.s.notes_block(R[0], y - 6, "NOTAS", notas, h=T_N, width=W_, numbered=True)
    else:
        # no caben en la última hoja de la tabla: hoja de continuación (notas y secuencia)
        # TT300-BX: las notas y secuencias van siempre en GEN-014 (las láminas de conjunto remiten a ella con un número fijo)
        c2 = Gen(ctx, 14, "PROGRAMA DE SOLDADURAS (CONTINUACIÓN DE GEN-007): NOTAS Y SECUENCIA DE SOLDADURA", cont_of=7)
        R2 = c2.R["main"]
        c2.s.notes_block(R2[0], R2[3], "NOTAS DEL PROGRAMA DE SOLDADURAS (GEN-007)", notas, h=T_N, width=W_, numbered=True)
        out = out + [c2.h]
    return out


@gen
def sheet_inspeccion(ctx):
    c = Gen(ctx, 3, "PLAN DE INSPECCIÓN Y ENSAYOS")
    R = c.R["main"]
    w = R[2] - R[0]
    rows = [[str(n), t, d, q, m_] for (n, t, d, q, m_) in inspecciones(ctx)]
    out, last, y = c.table_pages([("N°", 0.04 * w, "C"), ("Etapa", 0.09 * w, "L"), ("Verificación / criterio", 0.56 * w, "L"), ("Alcance", 0.17 * w, "L"), ("Método", 0.14 * w, "L")], rows,
                                 "PLAN DE INSPECCIÓN Y ENSAYOS (VT 100 %, MT/UT según AWS D1.1 y BTH-1 Cat. B)", "PLAN DE INSPECCIÓN", 3)
    return out


# ISO 2768-1:1989, Tabla 1 (desviaciones admisibles para cotas lineales, excepto chaflanes): rango -> (f, m, c, v) [mm]
ISO2768_LINEAL = [("0,5 a 3", ("0,05", "0,1", "0,2", "—")), ("más de 3 a 6", ("0,05", "0,1", "0,3", "0,5")), ("más de 6 a 30", ("0,1", "0,2", "0,5", "1")),
                  ("más de 30 a 120", ("0,15", "0,3", "0,8", "1,5")), ("más de 120 a 400", ("0,2", "0,5", "1,2", "2,5")), ("más de 400 a 1.000", ("0,3", "0,8", "2", "4")),
                  ("más de 1.000 a 2.000", ("0,5", "1,2", "3", "6")), ("más de 2.000 a 4.000", ("—", "2", "4", "8"))]


@gen
def sheet_tolerancias(ctx):
    P, g = ctx.P, ctx.g
    c = Gen(ctx, 4, "TOLERANCIAS Y AJUSTES (ISO 286) Y TOLERANCIAS GEOMÉTRICAS")
    s = c.s
    R = c.R["main"]
    w = R[2] - R[0]
    rows = []
    for (desc, d, ho, sh_, app) in ajustes(ctx):
        t = ajuste_txt(d, ho, sh_)
        rows.append([desc, f"Ø{fm(d, 0)}", ho, sh_, t["h_lim"], t["s_lim"], t["juego"] + " µm", t["tipo"], app])
    rows.append(["Collar en rebaje (del cálculo)", f"Ø{f(g.D_boss)}", "—", "—", f"Ø{fm(g.Drb, 1)}", f"Ø{fm(g.D_boss, 1)}", f"{fm(g.c_boss_r, 0)} mm (radial)", "con juego", f"holgura radial {fm(g.c_boss_r, 0)} mm y axial {fm(g.c_boss_a, 0)} mm (del cálculo)"])
    y, _ = s.table(R[0], R[3], [("Ajuste", 0.17 * w, "L"), ("Nom.", 0.05 * w, "C"), ("Aguj.", 0.05 * w, "C"), ("Eje", 0.05 * w, "C"), ("Límites agujero [mm]", 0.11 * w, "C"), ("Límites eje [mm]", 0.11 * w, "C"),
                                      ("Juego mín / máx", 0.10 * w, "C"), ("Tipo", 0.08 * w, "L"), ("Aplicación", 0.28 * w, "L")], rows, h=T_S, title="TABLA DE AJUSTES ISO 286-1/-2 (límites calculados)")
    gd = [["Planitud", "Cara de apoyo de la base (Ø%s)" % f(P["D_top"] + 20), "0,20", "—"], ["Planitud", "Cara inferior de la mesa", "0,20", "—"], ["Perpendicularidad", "Agujero Ø%s H7 respecto de la cara de apoyo" % f(P["D_piv"]), "0,05", "A"],
          ["Coaxialidad", "Collar – agujero de la base", "Ø0,05", "A"], *([["Coaxialidad", "Ojales de ménsula (Ø%s H9)" % f(P["d_pp"]), "Ø0,10", "A"], ["Paralelismo", "Ranura T de la bancada", "0,10", "A"]] if g.modo == 1 else
            [["Coaxialidad", "Agujeros Ø%s H9 de las tapas del cajón del ojal E (mandrinado en línea)" % f(g.FPV["pasador_E"]["d"]), "Ø0,10", "A"],
             ["Posición", "Caras exteriores del cajón del ojal E respecto de los bordes de la base (CON-007; holgura al marco aceptada por el mandante)", "1", "A, B, C"],
             ["Posición", "Eje del agujero E respecto de los bordes de la base (CON-007)", "Ø1", "A, B, C"]]),
          ["Posición", "PCD de %d pasadores Ø%s" % (g.N_pin, f(g.d_pin)), "Ø0,3", "A"], ["Coaxialidad", f"Agujeros de pasadores {'de la plancha' if g.mesa_entera else 'del anillo'} superior respecto del eje común de cada par superior–inferior (mandrinado en línea; CON-009 n.° 5)", "Ø0,05", "eje común"], ["Planitud", "Cara de empuje de la uña" if g.modo == 1 else "Cara de empuje del bloque-uña", "0,05", "—"],
          ["Cilindricidad", "Pasadores y pivote", "0,02", "—"]]
    y2, _ = s.table(R[0], y - 8, [("Característica (ISO 1101)", 0.16 * w, "L"), ("Elemento", 0.40 * w, "L"), ("Tolerancia [mm]", 0.10 * w, "C"), ("Datum", 0.07 * w, "C")], gd, h=T_S, title="TOLERANCIAS GEOMÉTRICAS PRINCIPALES")
    gen_t = [[r] + [("±" + v) if v != "—" else v for v in vals] for r, vals in ISO2768_LINEAL]
    s.table(R[0], y2 - 8, [("Rango [mm]", 0.12 * w, "L"), ("f (fina)", 0.08 * w, "C"), ("m (media)", 0.08 * w, "C"), ("c (basta)", 0.08 * w, "C"), ("v (muy basta)", 0.08 * w, "C")], gen_t, h=T_S,
            title="ISO 2768-1, TABLA 1: DESVIACIONES ADMISIBLES DE COTAS LINEALES [mm] (se aplica «m»; piezas soldadas ISO 13920-BF)")
    return c.h


@gen
def sheet_materiales(ctx):
    c = Gen(ctx, 5, "MATERIALES Y CERTIFICADOS")
    R = c.R["main"]
    w = R[2] - R[0]
    rows = []
    for p in ctx.m.parts:
        rows.append([p.code.replace(CODE + "-", ""), p.name, str(p.qty), p.material, p.cert, "Comercial" if p.comercial else "PROPUESTO por Fy del cálculo", p.tratamiento if p.tratamiento != "—" else "—"])
    out, last, y = c.table_pages([("Código", 0.07 * w, "L"), ("Pieza", 0.18 * w, "L"), ("Cant", 0.04 * w, "C"), ("Material (norma, grado, Fy del cálculo)", 0.33 * w, "L"), ("Certificado", 0.14 * w, "L"),
                                  ("Estado del grado", 0.09 * w, "L"), ("Tratamiento", 0.15 * w, "L")], rows, "MATERIALES POR PIEZA (certificado EN 10204 3.1; donde el cálculo solo fija Fy el grado es PROPUESTO por Fy, a confirmar)", "MATERIALES Y CERTIFICADOS", 5)

    g, P = ctx.g, ctx.P
    gr = [["Plancha, pletinas y barras soldadas (Fy = %s MPa)" % f(P["Fy"]), propuestas.grado(P["Fy"], 20, "plancha")], ["Pivote (Ø%s)" % f(P["D_piv"]), propuestas.grado(P["Fy_piv"], P["D_piv"], "barra")]]
    if g.modo == 1:
        gr += [["Pasadores de articulación (Ø%s)" % f(P["d_pp"]), propuestas.grado(P["Fy_pp"], P["d_pp"], "barra")], ["Patín (bloque de %s mm)" % fm(g.Hs, 0), propuestas.grado(P["Fy_shoe"], g.Hs, "barra")]]
    else:
        F_ = g.FPV
        gr += [["Pasador E (Ø%s)" % f(F_["pasador_E"]["d"]), propuestas.grado(P["Fy_pp"], F_["pasador_E"]["d"], "barra")], ["Pasador Q (Ø%s)" % f(F_["pasador_Q"]["d"]), propuestas.grado(P["Fy_pp"], F_["pasador_Q"]["d"], "barra")]]
    gr += [["Pasadores de empuje (Ø%s)" % f(g.d_pin), propuestas.grado(P["Fy_pin"], g.d_pin, "barra")]]
    gr += [["Uña (forja, %s mm)" % fm(P["dog_b"], 0), propuestas.grado(P["Fy_dog"], P["dog_b"], "barra")]] if g.modo == 1 else [["Bloque-uña (forja, %s mm)" % fm(g.FPV["bloque_una"]["cuerpo"]["b"], 0), propuestas.grado(P["Fy_dog"], g.FPV["bloque_una"]["cuerpo"]["b"], "barra")]]
    MB9 = ((getattr(g, "bx", None) or {}).get("materiales") or {})   # TT300-BX rev. 9: grados por pieza decididos por el mandante (no por Fy)
    if MB9:
        gr = [[r[0], next((MB9[k]["texto"] + " — DECISIÓN DEL MANDANTE 20-11-2026" for nm, k in (("Pivote", "pivote"), ("Pasador E", "pasador_E"), ("Pasador Q", "pasador_Q"), ("Pasadores de empuje", "pasadores_empuje"), ("Bloque-uña", "bloque_una")) if r[0].startswith(nm) and k in MB9), r[1])] for r in gr]
        if MB9.get("buje_Q") and ctx.m.get("buje_Q"):
            gr.append([f"Buje del seguidor ({_cc(ctx, 'buje_Q')})", MB9["buje_Q"]["texto"] + " — DECISIÓN DEL MANDANTE 20-11-2026"])
    cols_g = [("Elemento (parámetro del cálculo)", 0.34 * w, "L"), ("Grado comercial más económico que cumple", 0.66 * w, "L")]
    tit_g = "GRADOS PROPUESTOS POR Fy DEL CÁLCULO (" + propuestas.ROTULO_GRADO + "); el cálculo solo fija Fy"
    if y - 8 - 32 < R[1] + 3:                 # no entra ni el título con la cabecera y una fila: todo a la hoja de continuación
        left = gr
    else:
        _, left = last.s.table(R[0], y - 8, cols_g, gr, h=T_S, ymin=R[1] + 3, title=tit_g)
    if left:                                  # no cabe bajo la tabla de materiales: hoja de continuación
        g2 = Gen(ctx, 25, "MATERIALES Y CERTIFICADOS (CONTINUACIÓN): GRADOS PROPUESTOS", cont_of=5)
        R2 = g2.R["main"]
        g2.s.table(R2[0], R2[3], cols_g, left, h=T_S, ymin=R2[1] + 3, title=tit_g + " (continuación)")
        out = list(out) + [g2.h]
    return out


def _cc(ctx, k):
    """Código corto de la pieza k (sin prefijo ni revisión) o «—» si no está en el modelo."""
    return ctx.code(k).replace(CODE + "-", "").replace("-" + REV, "") if ctx.m.get(k) else "—"


@gen
def sheet_tratamientos(ctx):
    g, P = ctx.g, ctx.P
    c = Gen(ctx, 6, "TRATAMIENTOS TÉRMICOS Y SUPERFICIALES, PINTURA")
    R = c.R["main"]
    w = R[2] - R[0]
    MB9 = ((getattr(g, "bx", None) or {}).get("materiales") or {})   # TT300-BX rev. 9: sin tratamientos térmicos de proceso en los ejes; buje del seguidor templado
    rows = [["Base soldada, mesa soldada", "Alivio de tensiones 590–620 °C (2 h/25 mm), enfriamiento lento; antes del mecanizado final", "Fabricante (registro de horno)"],
            ["Pasadores de empuje (MES-012)", f"Bonificado + temple por inducción de la franja de contacto ≥ 55 HRC (límite elástico superficial supuesto en el cálculo: {f(P['Fy_surf'])} MPa), profundidad {g.z_hard_txt}", "Dureza 10 % por lote; macrografía"],
            *([["Uña de empuje (ACC-004)", f"34CrNiMo6+QT Re ≥ {f(P['Fy_dog'])} MPa (probeta de la forja); temple por inducción de la cara ≥ 55 HRC, prof. {g.z_hard_txt}; revenido; alivio de borde {fm(RELIEF, 0)} mm", "Dureza 100 %; MT cara"]] if g.modo == 1 else
              [[f"Bloque-uña ({_cc(ctx, 'bloque_una')})", f"34CrNiMo6+QT Re ≥ {f(P['Fy_dog'])} MPa (probeta de la forja); " + (f"temple por inducción del asiento de la garra ≥ 55 HRC, capa ≥ {fm(acc3d.garra_capa(g.FPV['bloque_una']) or 0, 0)} mm (núcleo); revenido" if g.FPV['bloque_una'].get('contorno') else f"temple por inducción de la cara de empuje ≥ 55 HRC, profundidad {g.z_hard_txt}; revenido"), "Dureza 100 %; MT " + ("asiento" if g.FPV['bloque_una'].get('contorno') else "cara")],
               [f"Pasador Q ({_cc(ctx, 'pasador_Q')})", f"Bonificado según Fy ≥ {f(P['Fy_pp'])} MPa; extremo inferior (seguidor) templado por inducción ≥ 55 HRC, profundidad {g.z_hard_txt}", "Dureza 100 %"],
               [f"Placa-guía ({_cc(ctx, 'placa_leva')}/{_cc(ctx, 'placa_leva_h')})", f"Canto de contacto templado ≥ 55 HRC (núcleo: «{g.FPV['placas_leva']['material']}»; inserto o placa templable A DEFINIR)", "Dureza 100 % del canto"]]),
            ["Pivote (PIV-001)", f"Bonificado (QT) según Fy ≥ {f(P['Fy_piv'])} MPa: {propuestas.grado_corto(P['Fy_piv'], P['D_piv'], 'barra')} ({propuestas.ROTULO_GRADO})", "Certificado 3.1"],
            ["Pasadores de articulación (ACC-005)" if g.modo == 1 else "Pasadores E y Q (ACC-014, ACC-016)", f"Bonificado según Fy ≥ {f(P['Fy_pp'])} MPa: {propuestas.grado_corto(P['Fy_pp'], P['d_pp'], 'barra')} ({propuestas.ROTULO_GRADO}); 28–34 HRC de referencia", "Certificado 3.1"],
            *([["Riel-leva y pórticos (ACC-007…010)", f"Riel 42CrMo4+QT Re ≥ {f(g.FLG['riel']['Fy'])} MPa con canto de leva templado por inducción ≥ 55 HRC; patas y tapas 42CrMo4+QT soldadas (WPS calificado con PQR: requiere núcleo, GEN-009); rodillo templado ≥ 55 HRC", "Dureza 100 % del canto y del rodillo"]] if g.FLG else []),
            *([["Discos de interfaz inoxidables", "Decapado y pasivado; rectificado/lapeado de la cara deslizante Ra 0,4", "Rugosidad 100 % de caras"]] if g.opt in (1, 2) else []),
            *([["Disco duro 17-4PH", f"Condición H1025 (endurecido por precipitación); ≥ {f(P['HB_cara'])} HB, Fy ≥ {f(P['Fy_cara'])} MPa", "Dureza 100 %"]] if g.opt == 3 and g.conf != 2 else []),
            *([["Bronce con tapones de grafito", f"≥ {f(P['HB_bz'])} HB, Fy ≥ {f(P['Fy_bz'])} MPa; tapones encastrados al {fm((g.IG.get('tapon_prof_frac') or 0.7) * 100, 0)} % del espesor", "Certificado del proveedor"]] if g.opt == 3 else []),
            *([["UHMW-PE", "Sin tratamiento ni pintura; UHMW-PE PE1000 (ASTM D4020), natural; certificado del proveedor", "Certificado del proveedor"]] if g.opt == 2 else []),
            *(__import__("bx_notas").tratamientos(ctx) if g.opt == 4 else []),
            ["Estructura de acero (base, mesa, soldaduras)", pintura(ctx), "EPS (ISO 19840) y adherencia (ISO 4624): 1 medición por 10 m²"],
            ["Zonas sin pintura (lista única del juego)", propuestas.zonas_sin_pintura(ctx), "VT"],
            ["Tornillería", "Pernos 10.9 con recubrimiento zincado/dacromet (tipo exigido; marca/modelo en GEN-008)", "Certificado del lote"]]
    if MB9 and g.modo == 2:
        def _r9(r):
            k = r[0]
            if k.startswith("Pasadores de empuje"):
                return [k, MB9["pasadores_empuje"]["tratamiento"] + f" (Fy = {f(P['Fy_pin'])} MPa también en la superficie: Hertz del asiento sin temple)", "Certificado 3.1; dureza HB por lote"]
            if k.startswith("Bloque-uña"):
                return [k, MB9["bloque_una"]["texto"], "Certificado 3.1 de la forja; MT del asiento"]
            if k.startswith("Pasador Q"):
                return [k, MB9["pasador_Q"]["texto"], "Certificado 3.1"]
            if k.startswith("Placa-guía"):
                return [k, MB9["placas_guia"]["texto"], "Certificado 3.1; rugosidad del canto"]
            if k.startswith("Pivote"):
                return [k, MB9["pivote"]["texto"] + ". " + MB9["pivote"]["nota"], "Certificado 3.1"]
            if k.startswith("Pasadores E y Q"):
                return [k, MB9["pasador_E"]["texto"] + " / " + MB9["pasador_Q"]["texto"], "Certificado 3.1"]
            return r
        rows = [_r9(r) for r in rows]
        if MB9.get("buje_Q") and ctx.m.get("buje_Q"):
            rows.insert(1, [f"Buje del seguidor ({_cc(ctx, 'buje_Q')})", MB9["buje_Q"]["tratamiento"] + "; rectificado después del temple", "Dureza 3 puntos por pieza; metalografía de la capa en la 1.ª pieza"])
    out, last, y = c.table_pages([("Elemento", 0.22 * w, "L"), ("Tratamiento / especificación", 0.58 * w, "L"), ("Control", 0.20 * w, "L")], rows, "TRATAMIENTOS TÉRMICOS Y SUPERFICIALES", "TRATAMIENTOS", 6)
    prow = [[a, b_, cc] for a, b_, cc in propuestas.SISTEMA_PINTURA]
    last.s.table(R[0], y - 8, [("Capa", 0.18 * w, "L"), ("Producto / especificación", 0.64 * w, "L"), ("EPS", 0.18 * w, "R")], prow, h=T_S, bold_rows=(len(prow) - 1,),
                 title="SISTEMA DE PINTURA — " + propuestas.ROTULO_PINT + " (ISO 12944 C4 alta, epoxi-zinc 60 + epoxi 120 + PU 60 µm)")
    return out


# --------------------------------------------------------------------------- torques y compras
AS_M = {6: 20.1, 8: 36.6, 10: 58.0, 12: 84.3, 16: 157.0, 20: 245.0}


def torque_rows(ctx):
    g, P = ctx.g, ctx.P
    rows = []
    items = ([("Perno ISO 4762 M20×45 cl. 10.9 (retención de pasador)", 20, 10.9, g.N_pin)] if ctx.m.get("pernos_pasador") else []) + [(f"Tornillo ISO 10642 M10×{g.cap_L:.0f} cl. 10.9 (tapa retenedora)", 10, 10.9, 4), (f"Tornillo ISO 10642 M{fm(g.insp_d, 0)}×{g.insp_L} cl. 10.9 (tapa de inspección)", int(g.insp_d), 10.9, 6)]
    if g.opt and g.removable:
        items.append((f"Tornillo ISO 10642 M{fm(P['d_tor'], 0)} cl. 10.9 (posición de sectores; no transmiten carga)", int(P["d_tor"]), 10.9, None))
    if g.opt == 4:                       # TT300-BX: tornillos del disco (toman el par) y de las pastillas (retención, par bajo: JSON)
        items += __import__("bx_notas").torque_items(ctx)
    if ctx.m.get("int_tornillo_af2"):
        TA = g.I["tornillos"]
        items.append((f"Tornillo {TA['designacion']} (disco de la mesa, AF2; transmite el par de la interfaz)", int(TA["d"]), 10.9, int(TA["n"])))
    for k_ in ("pernos_placa_leva", "pernos_placa_guia"):
        if ctx.m.get(k_):
            cl_ = float(str(g.FPV["placas_leva"]["pernos"].get("clase", "10.9")).replace(",", "."))
            items.append((f"{ctx.m.get(k_).name} (placas-guía a la base)", int(g.FPV["placas_leva"]["pernos"]["d"]), cl_, ctx.m.get(k_).qty))
    if ctx.m.get("leva_pernos"):
        items.append((f"Perno ISO 4762 M{fm(g.FLG['porticos']['d_perno'], 0)}×{ctx.m.info.get('perno_riel_L')} cl. 10.9 (riel–pórtico)", int(g.FLG["porticos"]["d_perno"]), 10.9, ctx.m.get("leva_pernos").qty))
    for nm, d, cl, n in items:
        As = AS_M.get(d, math.pi / 4 * (0.9 * d) ** 2)
        rp = 940.0 if cl == 10.9 else 640.0       # ISO 898-1: Rp0,2 mín. 10.9 = 940; 8.8 = 640 (d ≤ 16)
        F = 0.7 * rp * As / 1000.0          # kN, precarga 70 % de Rp0,2·A_s
        K = 0.20
        T = K * F * 1000 * d / 1000.0       # N·m
        rows.append([nm, str(n if n is not None else "según cantidad"), f"M{d}", f(As, 1), f(rp, 0), f(F, 1), fm(K, 2), f(T, 0), "PROPUESTA, A CONFIRMAR POR EL CALCULISTA"])
    return rows


@gen
def sheet_torques_compras(ctx):
    P, g = ctx.P, ctx.g
    c = Gen(ctx, 8, "TORQUES DE APRIETE (PROPUESTA) Y LISTA DE COMPRAS DE ELEMENTOS COMERCIALES")
    s = c.s
    R = c.R["main"]
    w = R[2] - R[0]
    y, _ = s.table(R[0], R[3], [("Elemento", 0.30 * w, "L"), ("Cant", 0.07 * w, "C"), ("Rosca", 0.05 * w, "C"), ("A_s [mm²]", 0.07 * w, "R"), ("Rp0,2 [MPa]", 0.07 * w, "R"), ("F_pre = 0,7·Rp0,2·A_s [kN]", 0.11 * w, "R"),
                                      ("K (lubric.)", 0.06 * w, "R"), ("T = K·F·d [N·m]", 0.09 * w, "R"), ("Estado", 0.18 * w, "L")], torque_rows(ctx), h=T_S,
                   title="TORQUES DE APRIETE ORIENTATIVOS (ISO 898-1, VDI 2230 simplificado, rosca lubricada): el núcleo no los entrega")
    y = s.notes_block(R[0], y - 5, "NOTA", ["Método simplificado: precarga F = 70 % de Rp0,2·A_s (Rp0,2 mínimo ISO 898-1 clase 10.9 = 940 MPa; la carga de prueba de la clase es 830 MPa), factor de torque K = 0,20 (lubricado con grasa); T = K·F·d. Sin cálculo de la unión (rigidez, asentamiento): PROPUESTA, A CONFIRMAR POR EL CALCULISTA; usar llave dinamométrica calibrada y marca de pintura de control."], h=T_N, width=w)
    rows = propuestas.catalogo_rows(ctx)
    for (d, q, e, cat) in lista.extras(ctx):
        if not d.startswith(("Tornillo ISO 10642 M10", f"Tornillo ISO 10642 M{fm(g.insp_d, 0)}")) and not any(d.split(" (")[0][:18] in r[0] for r in rows):
            rows.append([d + f" (×{q})", e, "—", "marca/modelo A DEFINIR POR CATÁLOGO"])
    s.table(R[0], y - 6, [("Componente (tipo)", 0.20 * w, "L"), ("Características exigidas", 0.46 * w, "L"), ("Certificado / prueba", 0.16 * w, "L"), ("Marca / modelo", 0.18 * w, "L")], rows, h=T_S,
            title="COMPONENTES DE CATÁLOGO: TIPO Y CARACTERÍSTICAS EXIGIDAS (" + ", ".join(r[0].split(" (")[0].split(" DIN")[0].lower() for r in rows[:6]) + "…)")
    return c.h


# --------------------------------------------------------------------------- nesting
STOCK = [(1500, 6000), (2000, 6000), (2440, 6000), (2440, 12000), (3000, 12000)]


def shelf_pack(items, W_, H_):
    """Empaque por estantes (rectángulos w×h con rotación). Devuelve (n_planchas, posiciones[(plancha,x,y,w,h,label)])."""
    items = sorted(items, key=lambda r: -max(r[0], r[1]))
    sheets, pos = [], []
    for (w, h, lab) in items:
        placed = False
        for rot in ((w, h), (h, w)):
            if rot[0] > W_ or rot[1] > H_:
                continue
            for si, sh in enumerate(sheets):
                for shelf in sh["shelves"]:
                    if shelf["h"] >= rot[1] and shelf["x"] + rot[0] <= W_:
                        pos.append((si, shelf["x"], shelf["y"], rot[0], rot[1], lab)); shelf["x"] += rot[0]; placed = True; break
                if placed: break
                if sh["y"] + rot[1] <= H_:
                    sh["shelves"].append(dict(y=sh["y"], h=rot[1], x=rot[0])); pos.append((si, 0, sh["y"], rot[0], rot[1], lab)); sh["y"] += rot[1]; placed = True; break
            if placed: break
        if not placed:
            r = rot if rot[0] <= W_ and rot[1] <= H_ else None
            r = (w, h) if (w <= W_ and h <= H_) else (h, w) if (h <= W_ and w <= H_) else None
            if r is None:
                return None, None
            sheets.append(dict(y=r[1], shelves=[dict(y=0, h=r[1], x=r[0])])); pos.append((len(sheets) - 1, 0, 0, r[0], r[1], lab))
    return len(sheets), pos


def nest_items(ctx):
    """Piezas de plancha: (clave, etiqueta, ancho, alto, espesor, cantidad, masa neta unitaria)."""
    g, P, D, BR, KG, m = ctx.g, ctx.P, ctx.D, ctx.g.BR, ctx.g.KG, ctx.m
    B = g.B
    L = []

    def add(k, lab, w, h, t, q=None):
        p = m.get(k)
        if p:
            L.append((k, lab, w, h, t, q if q is not None else p.qty, p.mass_unit if q is None else p.mass_total / q))
    add("base_plancha", "Plancha base", B + 10, B + 10, g.tb)
    add("collar", "Collar (disco)", g.D_boss + 10, g.D_boss + 10, g.h_boss + 5)
    if g.modo == 1:
        add("mensula_mejilla", "Mejilla", P["L_ch"], BR["H"] + 5, P["t_ch"])
        add("mensula_oreja_sup", "Oreja sup. ménsula", BR["Win"] + lista.SOBRE_MEC, BR["Llug"] + 5, P["t_ch"])
        add("mensula_oreja_inf", "Oreja inf. ménsula", BR["Win"] + lista.SOBRE_MEC, BR["Llug"] + 5, BR["spacer"] + P["t_ch"] + 2)
    add("orejas", "Oreja de izaje", 2 * P["R_ear"] + 10, P["h_ear"] + P["R_ear"] + 10, P["t_ear"])
    if g.modo == 1:
        add("bancada", "Bancada", P["w_bed"] + 10, KG["L_bed"] + 10, P["t_bed"] + 5)
    # piezas de plancha del accionamiento (cajón del ojal E, placas-leva; leva de reenganche del modo guiado): partida de la lista de cortes
    for r_ in lista.cut_rows(ctx):
        k_ = next((p.key for p in m.parts if p.code.replace(CODE + "-", "") == r_[0]), None)
        if k_ in ("cajon_pared_x", "cajon_pared_y", "cajon_munon", "cajon_tapa", "placa_leva", "placa_leva_h", "leva_riel", "leva_pata", "leva_tapa", "leva_prolong"):
            d_ = [float(x.replace(".", "").replace(",", ".")) for x in r_[3].split("×")]
            add(k_, m.get(k_).name, d_[0], d_[1], d_[2])
    if g.mesa_entera:                    # TT300-BX rev. 7c: plancha entera Ø D_top por nivel (cortada a su contorno final: plancha ≥ D_top × D_top)
        add("mesa_plancha_sup", "Mesa: plancha superior (entera)", P["D_top"], P["D_top"], g.tt)
        add("mesa_plancha_inf", "Mesa: plancha inferior (entera)", P["D_top"], P["D_top"], g.tbo)
    else:
        add("mesa_plancha_sup", "Mesa: plancha superior", 2 * g.prIn + 5, 2 * g.prIn + 5, g.tt)
        add("mesa_plancha_inf", "Mesa: plancha inferior", 2 * g.prIn + 5, 2 * g.prIn + 5, g.tbo + 3)
    add("mesa_anillo_sup", "Anillo sup. (segm. 90°)", g.Rt + 10, g.Rt + 10, g.tpr + 3, 4)
    add("mesa_anillo_inf", "Anillo inf. (segm. 90°)", g.Rt + 10, g.Rt + 10, g.tpr + 3, 4)
    for p in m.parts:
        if p.key.startswith("mesa_nervio"):
            Lr = lista.rib_len(ctx, p)                   # largo terminado del tramo; partida = terminado + 2 × 2 (misma partida que la lista de cortes)
            L.append((p.key, p.name, Lr + 4, g.hw + 4, P["t_rib"], p.qty, p.mass_unit))
    TPn_ = __import__("modelo3d_tt300c").topo_mesa(g)
    if TPn_:                             # rev. 9i (Rev. J): tramos rectos de A1/A2 anidados en plancha de 8; A3 cortada de plancha y cilindrada
        for i_, c_ in enumerate(TPn_["cuerdas"]):
            p_ = m.get(f"mesa_alma{i_}")
            if p_:
                L.append((p_.key, p_.name, float(c_["largo"]) + 4, g.hw + 4, P["t_web"], p_.qty, p_.mass_unit))
        p_ = m.get(f"mesa_alma{len(TPn_['cuerdas'])}")
        if p_:
            L.append((p_.key, p_.name, float(TPn_["cilindro"]["desarrollo"]) + 20, g.hw, P["t_web"], 1, p_.mass_unit))
    if g.modo == 1:
        add("patin", "Patín (bloque)", KG["L_s"] + 10, P["w_s"] + KG["inset"] + 10, max(g.z_shoe, g.zc + P["dog_h"] / 2 + 10) - (g.zT0 + 1) + 10)
    # TT300-BX rev. 9f: el disco central MES-016 sale del recorte central de la plancha superior (dentro de su formato D_top × D_top): no se anida aparte
    add("tapa_ret", "Tapa retenedora", g.cap_D + 5, g.cap_D + 5, g.cap_t + 2)
    add("tapa_insp", "Tapa de inspección", g.cb_D + 3, g.cb_D + 3, g.cb_t + 2)
    if g.opt == 4:                       # TT300-BX: portador y semidiscos (bloque «bx» del JSON)
        __import__("bx_notas").nest(ctx, add)
    if g.opt and g.opt != 4:
        env = (g.Ro - g.Ri * math.cos(math.radians(180.0 / g.n_sec)) + 10, 2 * g.Ro * math.sin(math.radians(180.0 / g.n_sec)) + 10)
        for k in ("int_disco_base", "int_disco_mesa", "int_cara", "int_bronce", "int_uhmw"):
            p = m.get(k)
            if p:
                t = p.solid.vals()[0].BoundingBox().zlen
                L.append((k, p.name, env[0], env[1], t + 1, p.qty, p.mass_unit))
    return L


KERF = 6.0          # separación entre piezas (corte por plasma/oxicorte) [mm]
BORDE = 10.0        # borde de plancha descartado [mm]
WIDTHS = [(1500, 6000), (2000, 6000), (2440, 12000), (3000, 12000)]
PASO_L = 500.0      # largo de compra en múltiplos de 500 mm (corte a medida por el proveedor)


def strip_pack(rects, W):
    """Empaque por franjas transversales: cada franja ocupa todo el ancho W de la plancha y avanza a lo largo.
    rects: [(w, h, etiqueta)] de piezas (envolvente con sobremetal). Devuelve (largo usado, posiciones, franjas) o None.
    posiciones: (franja, x, y, w, h, etiqueta) con origen en la esquina inferior izquierda (x a lo ancho, y a lo largo)."""
    Wu = W - 2 * BORDE
    items = []
    for (w, h, lab) in rects:
        a, b = max(w, h), min(w, h)
        if a + KERF <= Wu:
            items.append((a, b, lab))
        elif b + KERF <= Wu:
            items.append((b, a, lab))
        else:
            return None
    items.sort(key=lambda r: (-r[1], -r[0]))
    shelves, pos = [], []
    for (w, h, lab) in items:
        for sh in shelves:
            if sh["x"] + w + KERF <= Wu + 1e-6 and h <= sh["h"] + 1e-6:
                pos.append((sh["i"], BORDE + sh["x"], sh["y"], w, h, lab))
                sh["x"] += w + KERF
                sh["n"].append(lab)
                break
        else:
            y = BORDE + sum(s_["h"] + KERF for s_ in shelves)
            sh = dict(i=len(shelves), y=y, h=h, x=w + KERF, n=[lab], w0=w)
            shelves.append(sh)
            pos.append((sh["i"], BORDE, y, w, h, lab))
    L = BORDE + sum(s_["h"] + KERF for s_ in shelves) + BORDE - KERF
    return L, pos, shelves


def plan_espesor(rects):
    """Mejor ancho comercial y partición en planchas de largo de compra (múltiplo de 500 mm, ≤ largo máximo del ancho)."""
    best = None
    smin = max(min(w, h) for (w, h, _) in rects) + 2 * BORDE + KERF
    custom = [(int(math.ceil(smin / 100.0) * 100 + 100 * k), 6000, True) for k in range(6)]
    for (W, Lmax, *cu) in [wl + (False,) for wl in WIDTHS] + custom:
        cu = bool(cu and cu[0])
        if cu and W >= 1500:
            continue
        paso = 100.0 if cu else PASO_L
        r = strip_pack(rects, W)
        if r is None:
            continue
        L, pos, shelves = r
        # partición por franjas en planchas de largo ≤ Lmax
        plates, cur, y0 = [], [], BORDE
        for sh in shelves:
            if cur and (sh["y"] + sh["h"] + BORDE - y0 + BORDE) > Lmax:
                plates.append((cur, y0))
                cur, y0 = [], sh["y"]
            cur.append(sh)
        plates.append((cur, y0))
        out = []
        area = 0.0
        for k, (shs, y0) in enumerate(plates):
            ids = {s_["i"] for s_ in shs}
            Lu = max(s_["y"] + s_["h"] for s_ in shs) - y0 + 2 * BORDE
            Lb = min(Lmax, math.ceil(Lu / paso) * paso)
            pp = [(i, x, y - y0 + BORDE, w, h, lab) for (i, x, y, w, h, lab) in pos if i in ids]
            sh2 = [dict(s_, y=s_["y"] - y0 + BORDE) for s_ in shs]
            out.append(dict(W=W, L=Lb, Lu=Lu, pos=pp, shelves=sh2, custom=cu))
            area += W * Lb
        if best is None or area < best[0] - 1e-6:
            best = (area, out)
    return best[1] if best else None


@gen
def sheet_cortes(ctx):
    """GEN-010: plan de corte de planchas por espesor (ancho comercial, largo de compra, franjas acotadas, aprovechamiento) y GEN-013: posiciones."""
    from vistas import snap_scale, scale_txt
    P, g = ctx.P, ctx.g
    c = Gen(ctx, 10, "PLAN DE CORTE DE PLANCHAS: ANCHO COMERCIAL, LARGO DE COMPRA, FRANJAS Y APROVECHAMIENTO")
    s = c.s
    R = c.R["main"]
    w = R[2] - R[0]
    items = nest_items(ctx)
    groups = {}
    for it in items:
        groups.setdefault(round(it[4], 1), []).append(it)
    rows, nests, prow = [], [], []
    tot_buy = tot_net = 0.0
    nid = 0
    for t in sorted(groups):
        its = groups[t]
        rects = [(a[2], a[3], ctx.code(a[0]).replace(CODE + "-", "")) for a in its for _ in range(int(a[5]))]
        net = sum(a[6] * a[5] for a in its)
        pl = plan_espesor(rects)
        if pl is None:
            rows.append([fm(t, 1), "; ".join(f"{a[1]} ×{a[5]}" for a in its), "plancha especial (no cabe en 3.000 de ancho): A DEFINIR con el proveedor", "—", "—", f(net, 0), "—"])
            continue
        buy = sum(q["W"] * q["L"] for q in pl) * t * RHO
        tot_buy += buy; tot_net += net
        rows.append([fm(t, 1), "; ".join(f"{a[1]} ×{a[5]} ({fm(a[2], 0)}×{fm(a[3], 0)})" for a in its), " + ".join(f"{q['W']}×{fm(q['L'], 0)}" + (" (a medida)" if q["custom"] else "") for q in pl), str(len(pl)), f(buy, 0), f(net, 0), f(net / buy * 100, 1) + " %"])
        for k, q in enumerate(pl):
            nid += 1
            q.update(t=t, id=f"P{nid}", k=k + 1, n=len(pl))
            nests.append(q)
            for sh in q["shelves"]:
                cnt = {}
                for lab in sh["n"]:
                    cnt[lab] = cnt.get(lab, 0) + 1
                prow.append([q["id"], fm(t, 1), f"F{sh['i'] + 1}", fm(sh["y"], 0), fm(sh["h"], 0), ", ".join(f"{lb} ×{n}" for lb, n in cnt.items()),
                             fm(BORDE, 0), fm(sh["w0"] + KERF, 0) if len(sh["n"]) > 1 else "—"])
    rows.append(["", "TOTAL (planchas)", "", str(len(nests)), f(tot_buy, 0), f(tot_net, 0), f(tot_net / max(tot_buy, 1) * 100, 1) + " %"])
    y, _ = s.table(R[0], R[3], [("Espesor [mm]", 0.06 * w, "R"), ("Piezas (cant., rectángulo envolvente con sobremetal)", 0.45 * w, "L"), ("Planchas de compra ancho × largo [mm]", 0.14 * w, "C"), ("N°", 0.04 * w, "C"),
                                ("Masa comprada [kg]", 0.10 * w, "R"), ("Masa neta [kg]", 0.10 * w, "R"), ("Aprovech.", 0.11 * w, "R")], rows, h=T_S,
                   title="PLANCHAS POR ESPESOR: ANCHO COMERCIAL Y LARGO DE COMPRA A MEDIDA (múltiplo de 500 mm); aprovechamiento = masa neta / masa comprada", bold_rows=(len(rows) - 1,))
    # esquemas de corte: una celda por plancha, escala normalizada; largo de la plancha en horizontal
    y -= 8
    xn_ = 12 if g.mesa_entera else 0     # TT300-BX rev. 7c: renglones de la nota de la plancha entera
    ytop, ybot = y, R[1] + 26 + xn_
    n = len(nests)
    ncol = 4 if n > 6 else 3
    nrow = math.ceil(n / ncol)
    cw, ch = (w - 6 * (ncol - 1)) / ncol, (ytop - ybot - 6 * (nrow - 1)) / max(nrow, 1)
    for i, q in enumerate(nests):
        col, row = i % ncol, i // ncol
        bx, by1 = R[0] + col * (cw + 6), ytop - row * (ch + 6)
        sc = snap_scale(min((cw - 26) / q["L"], (ch - 38) / q["W"]))
        Ld, Wd = q["L"] * sc, q["W"] * sc
        x0, y0 = bx + 14, by1 - 12 - Wd
        s.text(f"{q['id']} · e = {fm(q['t'], 1)} mm · {q['W']} × {fm(q['L'], 0)} ({q['k']}/{q['n']}) · ESC {scale_txt(sc)}", (bx, by1), T_N, "TOP_LEFT", bold=True)
        s.rect(x0, y0, x0 + Ld, y0 + Wd, "VIS")
        for (si, px, py, pw, ph, lab) in q["pos"]:
            # plancha dibujada con el largo en horizontal: x de papel = largo (py), y de papel = ancho (px)
            ax, ay = x0 + py * sc, y0 + px * sc
            s.rect(ax, ay, ax + ph * sc, ay + pw * sc, "FINA")
            lb_ = lab.split("-")[0] + "-" + lab.split("-")[1] if "-" in lab else lab
            if ph * sc > tw(lb_, 2.5) + 1.5 and pw * sc > 4:
                s.text(lb_, (ax + ph * sc / 2, ay + pw * sc / 2), 2.5, "MIDDLE_CENTER")
        s.dim((x0, y0), (x0 + Ld, y0), -6, f"{fm(q['L'], 0)}", "h")
        s.dim((x0, y0), (x0, y0 + Wd), -6, f"{q['W']}", "v", txt_shift=(0.0 if Wd > 16 else -(Wd / 2 + 8)), outside=Wd <= 16)
        Lu = q["Lu"]
        if q["L"] - Lu > 20:
            s.line((x0 + Lu * sc, y0), (x0 + Lu * sc, y0 + Wd), "FANT")
            s.dim((x0, y0), (x0 + Lu * sc, y0), -13, f"{fm(Lu, 0)} usado", "h")
    s.notes_block(R[0], R[1] + 22 + xn_, "NOTAS", [f"Empaque por franjas transversales sobre el ancho comercial; separación entre piezas {fm(KERF, 0)} mm (sangría de corte) y borde de plancha {fm(BORDE, 0)} mm. Posición de cada franja y piezas por franja: GEN-013.",
                                              "Largo de compra: corte a medida por el proveedor en múltiplos de 500 mm sobre ancho comercial; en espesores gruesos con pocas piezas, «a medida» = trozo oxicortado por el proveedor (múltiplos de 100 mm). Discos y segmentos de anillo se anidan por su rectángulo envolvente (los segmentos pueden anidarse por pares girados 180°: aprovechamiento real mayor). Pletinas y barras: largos comerciales de 6 m (despiece).".replace("Discos y segmentos de anillo se anidan por su rectángulo envolvente (los segmentos pueden anidarse por pares girados 180°: aprovechamiento real mayor)", "Discos y planchas enteras se anidan por su rectángulo envolvente" if g.mesa_entera else "Discos y segmentos de anillo se anidan por su rectángulo envolvente (los segmentos pueden anidarse por pares girados 180°: aprovechamiento real mayor)")] + ([f"Mesa de plancha entera (TT300-BX rev. 7c): las planchas superior ({ctx.code('mesa_plancha_sup').replace(CODE + '-', '')}) e inferior ({ctx.code('mesa_plancha_inf').replace(CODE + '-', '')}) son de una pieza Ø{f(P['D_top'])} × {f(g.tt)}: se requiere plancha de {f(g.tt)} mm de AL MENOS {f(P['D_top'])} × {f(P['D_top'])} (con el borde de plancha y la sangría el plan usa el ancho comercial siguiente); sin anillos de pasadores ni segmentos."] if g.mesa_entera else []), h=T_N, width=w)
    hs = [c.h]
    # GEN-013: tabla de franjas
    c2 = Gen(ctx, 13, "PLAN DE CORTE DE PLANCHAS: POSICIÓN DE FRANJAS Y PIEZAS (ORIGEN EN LA ESQUINA DE LA PLANCHA)")
    R2 = c2.R["main"]
    w2 = R2[2] - R2[0]
    s2 = c2.s
    cols = [("Plancha", 0.07 * w2, "C"), ("e [mm]", 0.06 * w2, "R"), ("Franja", 0.06 * w2, "C"), ("y inicio [mm]", 0.09 * w2, "R"), ("Ancho de franja [mm]", 0.10 * w2, "R"),
            ("Piezas en la franja (código ×n, en orden desde x = borde)", 0.42 * w2, "L"), ("x 1.ª pieza [mm]", 0.09 * w2, "R"), ("Paso en x [mm]", 0.09 * w2, "R")]
    y2, left = s2.table(R2[0], R2[3], cols, prow, h=T_S, ymin=R2[1] + 30,
                        title="FRANJAS DE CORTE: y = posición a lo largo de la plancha desde el borde de origen; x = a lo ancho; las piezas de una franja se cortan en el orden listado")
    s2.notes_block(R2[0], R2[1] + 22, "NOTAS", [f"Borde de plancha {fm(BORDE, 0)} mm y sangría {fm(KERF, 0)} mm incluidos en las posiciones. Marcar con el código de la pieza y la colada antes de separar (trazabilidad EN 10204 3.1).",
                                                "Plan orientativo para la compra; el fabricante puede reordenar con su software de anidado manteniendo la orientación de laminación indicada en los planos de pieza."], h=T_N, width=w2)
    hs.append(c2.h)
    return hs


@gen
def sheet_supuestos(ctx):
    c = Gen(ctx, 9, "SUPUESTOS DEL DIBUJANTE Y BRECHAS CON EL CÁLCULO")
    R = c.R["main"]
    w = R[2] - R[0]
    rows = [[x["id"], x["tema"], x["valor"], x["motivo"]] for x in ctx.sup]
    out, last, y = c.table_pages([("Id", 0.05 * w, "L"), ("Tema", 0.2 * w, "L"), ("Valor adoptado", 0.38 * w, "L"), ("Motivo", 0.37 * w, "L")], rows, "SUPUESTOS DEL DIBUJANTE (PROVISORIO) Y DECISIONES ADOPTADAS (ADOPTADO)", "SUPUESTOS Y BRECHAS", 9)
    rows2 = [[x["id"], x["tema"], x["desc"], x["decision"]] for x in ctx.gaps]
    y2, left = last.s.table(R[0], y - 8, [("Id", 0.05 * w, "L"), ("Tema", 0.2 * w, "L"), ("Descripción", 0.40 * w, "L"), ("Decisión requerida", 0.35 * w, "L")], rows2, h=T_S, ymin=R[1] + 3, title="BRECHAS CON EL CÁLCULO Y DECISIONES REQUERIDAS")
    pend = left
    n = 0
    while pend:
        n += 1
        g2 = Gen(ctx, 20 + n, f"BRECHAS CON EL CÁLCULO (CONTINUACIÓN {n})", cont_of=9)
        R2 = g2.R["main"]
        _, pend = g2.s.table(R2[0], R2[3], [("Id", 0.05 * w, "L"), ("Tema", 0.2 * w, "L"), ("Descripción", 0.40 * w, "L"), ("Decisión requerida", 0.35 * w, "L")], pend, h=T_S, ymin=R2[1] + 3, title="BRECHAS (continuación)")
        out.append(g2.h)
    return out


@gen
def sheet_verificacion(ctx):
    c = Gen(ctx, 11, "LISTA DE VERIFICACIÓN DEL REVISOR")
    R = c.R["main"]
    w = R[2] - R[0]
    ver = ["Cotas de cada lámina verificadas contra el sólido 3D (chequeo_cotas.csv): 0 fallas.", "Masa 3D frente al núcleo ≤ 0,5 % y 0 interferencias (informe_paquete.md).",
           "Cada pieza del despiece tiene plano o referencia a catálogo; cada código del despiece aparece con globo en un plano de conjunto/subconjunto.",
           "Cada junta soldada J## tiene símbolo ISO 2553 y fila en la tabla de soldaduras (GEN-007).", "Cada plano de pieza trae material, dimensión de partida y masa.",
           "Tamaños de filete: confirmar los marcados «mínimo AWS, a confirmar» y el caso w_web > t − 2 (AISC J2.2b).", "Grados de material PROPUESTOS por Fy del cálculo (GEN-005): aprobar o fijar el grado.",
           "Torques propuestos (GEN-008): confirmar o reemplazar por cálculo VDI 2230.", "WPS-P y sistema de pintura PROPUESTOS (GEN-012, GEN-006): confirmar; marca/modelo de los componentes de catálogo (GEN-008): A DEFINIR POR CATÁLOGO.", "Supuestos S## y brechas B-## (GEN-009): aceptar o corregir antes de aprobar.",
           "Texto negro sobre fondo blanco; letra ≥ 3,5 mm en el plot A1 (tablas densas 3,0 mm; mínimo absoluto 2,5 mm).", "Estado EMITIDO PARA REVISIÓN en todas las láminas hasta su aprobación; completar DIBUJÓ/REVISÓ/APROBÓ."]
    rows = [[str(i + 1), v, "", ""] for i, v in enumerate(ver)]
    c.s.table(R[0], R[3], [("N°", 0.04 * w, "C"), ("Verificación", 0.74 * w, "L"), ("Cumple (sí/no)", 0.10 * w, "C"), ("Observación", 0.12 * w, "L")], rows, h=T_S, title="VERIFICACIONES TRANSVERSALES DEL JUEGO DE PLANOS")
    return c.h


def _nota_bonificados_bx(ctx):
    """TT300-BX rev. 9c (GEN-012): en la rev. 9 los pasadores E y Q y el pivote no tienen tratamiento térmico; el único acero bonificado que se suelda es el
    pasador de empuje (J-P1, WPS calificada por el Anexo B); el bloque-uña 34CrNiMo6+QT no se suelda. Textos de material del JSON (bx.materiales)."""
    MB = ((getattr(ctx.g, "bx", None) or {}).get("materiales") or {})
    if not MB or ctx.g.modo != 2:
        return None
    jP = ctx.weld_find("Pasadores de empuje")
    gr = lambda k, d: str((MB.get(k) or {}).get("grado") or d).split(" (")[0]
    t = (f"Acero bonificado soldado: solo los pasadores de empuje {gr('pasadores_empuje', '42CrMo4+QT')} ({jP['id'] if jP else 'J-P1'}), con WPS calificada por ensayo y precalentamiento por AWS D1.1:2020 Anexo B. "
         f"El bloque-uña {gr('bloque_una', '34CrNiMo6+QT')} NO se suelda. Pasadores E y Q ({gr('pasador_E', 'S355J2+N')}) y pivote ({gr('pivote', 'C45+N')}) sin tratamiento térmico: no llevan soldadura en este juego.")
    return t


@gen
def sheet_wps(ctx):
    c = Gen(ctx, 12, "WPS PRECALIFICADOS PROPUESTOS POR TIPO DE JUNTA (AWS D1.1:2020 CLÁUSULA 5) Y PRECALENTAMIENTO")
    g = ctx.g
    s = c.s
    R = c.R["main"]
    w = R[2] - R[0]
    cols = [(t, a * w / sum(x[1] for x in propuestas.WPS_COLS), al) for t, a, al in propuestas.WPS_COLS]
    y, _ = s.table(R[0], R[3], cols, propuestas.wps_rows(ctx), h=T_S, title=propuestas.ROTULO_WPS)
    # N-16: el A572 Gr.50 (Grupo II) solo admite procesos de bajo hidrógeno (categoría B); la categoría A (SMAW sin bajo hidrógeno) no se aplica
    pre = [["≤ 19 (3/4 in)", "sin precalentar (T ≥ 10 °C)"], ["> 19 a 38 (1½ in)", "10 °C"], ["> 38 a 65 (2½ in)", "65 °C"], ["> 65", "110 °C"]]
    # tabla de precalentamiento (izquierda) y notas (derecha) lado a lado: la tabla de WPS crece con los juegos que tienen más familias de junta
    y2, _ = s.table(R[0], y - 8, [("Espesor de la parte más gruesa [mm]", 0.16 * w, "L"), ("Categoría B: E7018, ER70S-6, E71T-1 (procesos de bajo hidrógeno, los únicos admitidos)", 0.30 * w, "C")], pre, h=T_S,
                    title="PRECALENTAMIENTO MÍNIMO — AWS D1.1:2020 TABLA 5.8, acero Grupo II (ASTM A572 Gr.50), por el espesor de la parte más gruesa de la junta (no se admiten electrodos que no sean de bajo hidrógeno)")
    # TT300-BX rev. 9e: con las juntas del disco central la tabla de WPS crece; las notas van a la banda derecha libre (sobre el cuadro de revisiones)
    Rr_ = c.R.get("right") if (g.opt == 4 and isinstance(getattr(c, "R", None), dict)) else None
    nx_, ny_, nw_ = (Rr_[0] + 1, Rr_[3] - 1, Rr_[2] - Rr_[0] - 2) if Rr_ else (R[0] + 0.50 * w, y - 8, 0.49 * w)
    s.notes_block(nx_, ny_, "NOTAS", [propuestas.ROTULO_WPS + ": los WPS de esta lámina son una propuesta del dibujante; el fabricante debe calificarlos o confirmarlos y emitir los PQR/WPS definitivos.",
                                       "Procesos ISO 4063: 135 (GMAW, ER70S-6, Ar 75 %% / CO₂ 25 %%), 111 (SMAW, E7018 de bajo hidrógeno, secado según el fabricante del electrodo), 136 (FCAW, E71T-1). Aporte con resistencia a tracción ≥ %s MPa." % f(ctx.P["FEXX"]),
                                       "Rangos de corriente: típicos de fabricante, a ajustar en la calificación según espesor, posición y longitud de arco; interpase máximo 250 °C (propuesta). Tamaños de filete y símbolos: GEN-007 y láminas de pieza.",
                                       *([f"Soldadura con aporte inoxidable 309L ({hojas_base.inox_juntas_txt(ctx) if g.opt == 4 else 'barras del rebaje UHMW'}): sin precalentamiento del inoxidable; interpase ≤ 150 °C; PT 100 %."] if any("ER309L" in w["aporte"] for w in ctx.welds) else []), (_nota_bonificados_bx(ctx) if g.opt == 4 else None) or (("Aceros bonificados (pasadores, pivote, uña) NO se sueldan" + ("; excepción del núcleo: patas y tapas del pórtico de la leva en 42CrMo4+QT (J26/J27), solo con WPS calificado con PQR (requiere núcleo, GEN-009)." if g.FLG else ".")) if g.modo == 1 else "Aceros bonificados (pasadores E y Q, pivote, bloque-uña) NO se sueldan."),
                                       *([f"{', '.join(sorted({w['wps_corto'] for w in ctx.welds if w.get('wps_ensayo')}))} ({', '.join(w['id'] for w in ctx.welds if w.get('wps_ensayo'))}): {propuestas.ROTULO_WPS_ENSAYO}; la probeta de taller reproduce la junta real (plancha, ancho y largo de la ranura, alma, sin respaldo) y se secciona transversalmente con macroataque; la calificación precede a la producción."]
                                         if any(w.get("wps_ensayo") for w in ctx.welds) else []),
                                       "Soldadores calificados según AWS D1.1:2020 cláusula 6 o ISO 9606-1 para las posiciones indicadas; END según la tabla de soldaduras (VT, MT, UT, PT)."], h=T_N, width=nw_, numbered=True)
    return c.h
