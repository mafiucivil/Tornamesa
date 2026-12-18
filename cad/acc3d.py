"""Modelo 3D del accionamiento según el modo del núcleo (D.modo):
  - modo 2 (por defecto): pivotado tipo KIET — cajón del ojal E soldado a la base (paredes completas, paredes con ventana y tapas), pasador E,
    bloque-uña acodado con horquilla, pasador Q (su extremo inferior es el seguidor), cuatro placas-leva empernadas a la base y cilindro E–Q;
  - modo 1 (alternativa): leva de reenganche del modo guiado — riel-leva, pórticos (patas y tapas soldadas a la prolongación de la bancada),
    prolongación de la bancada, seguidor (rodillo y perno) y ranura de la tapa del patín.
Toda la geometría sale de D.pivotado.fabricacion y D.levaGuiada.fabricacion (JSON del núcleo). Lo que el núcleo no entrega y el dibujo necesita
se declara en REQUIERE_NUCLEO (se imprime en GEN-009 y en el informe del paquete) y, si es una decisión de dibujo, en SUPUESTOS (S2x)."""
import math
import cadquery as cq
from geom import *

# números de pieza FIJOS (un código = una geometría en todos los juegos; H-04). Modo 1: 1…12; modo 2: 13…17. BAS: cajón del ojal E 8…11.
ACC_NUM = {"bancada": 1, "cilindro": 2, "patin": 3, "una": 4, "pasador_vastago": 5, "pasador_ojal": 6,
           "leva_riel": 7, "leva_pata": 8, "leva_tapa": 9, "leva_prolong": 10, "leva_rodillo": 11, "leva_perno": 12,
           "cilindro_pv": 13, "pasador_E": 14, "bloque_una": 15, "pasador_Q": 16, "placa_leva": 17,
           # placa-guía curva (núcleo 7dfd06a) y bloque-uña con cara R120 (3dab1ce): geometría nueva → números nuevos (17 y 18 quedan anulados)
           "placa_guia": 20, "pernos_placa_guia": 21, "pasadores_placa_guia": 22, "bloque_una_r": 23, "placa_guia_h": 24,
           # modo guiado (núcleo c4e12af): retención axial del rodillo del seguidor
           "leva_arandela": 25, "leva_tornillo_ret": 26,
           # bloque-uña con garra (núcleo 61fff06: asiento cóncavo, labio de retención, nariz y rampa): geometría nueva → número nuevo (23 queda anulado)
           "bloque_una_g": 27,
           # TT300-BX rev. 9: buje templado reemplazable del seguidor en el extremo rebajado del pasador Q (46: después de los del cilindro fabricado, 28…45)
           "buje_Q": 46,
           # TT300-BX rev. O (cálculo 9n, mandante 18-12-2026): placas de retención laterales de los pasadores E y Q (cabeza maciza recortada)
           "placa_ret_E": 47, "placa_ret_Q": 48}


def bx_de(g):
    """Bloques de la rev. 9 del juego TT300-BX en el JSON (bx.materiales y bx.buje_Q); vacíos fuera de BX."""
    B = getattr(g, "bx", None) or {}
    return (B.get("materiales") or {}), (B.get("buje_Q") or None)


def pin_q_bx(BQ, PQ, x, y, ch):
    """Pasador Q de la rev. 9: Ø d_Q desde el hombro hasta arriba y extremo rebajado Ø d_int (k6) dentro del buje, con el agujero roscado M12 del tornillo."""
    z1, zs, zb = PQ["z"][1], BQ["z_hombro"], BQ["rebaje_pasador"]["z"][0]
    top = _cyl(PQ["d"] / 2, z1 - zs, zs, x, y)
    if ch > 0:
        top = top.faces(">Z").edges().chamfer(ch)
    reb = _cyl(BQ["d_int"] / 2, zs - zb, zb, x, y).faces("<Z").edges().chamfer(1.0)
    return top.union(reb).cut(_cyl(10.2 / 2, 26.0, zb - 1.0, x, y))



def ret_de(g):
    """TT300-BX rev. O: bloque bx.retencion_pasadores (cabeza maciza recortada, placa de retención lateral, grasera en el eje); None fuera de BX."""
    return ((getattr(g, "bx", None) or {}).get("retencion_pasadores")) or None


def _rot_xy(so, ang, x, y):
    return so.rotate((0, 0, 0), (0, 0, 1), ang).translate((x, y, 0))



def _seam_opuesta(so, dirv):
    """Gira el sólido de revolución (eje z por el origen) para que la costura de sus caras cilíndricas quede del lado opuesto al recorte (dirv):
    el arco expuesto de la cara superior del pasador queda en un solo borde (control de completitud: extensión total exacta)."""
    return so.rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(dirv[1], dirv[0])) + 180.0)

def ret_cabeza(R, x, y, z_top, dirv):
    """Cabeza maciza Ø D × t sobre z_top, recortada en línea recta a la distancia c del eje en la dirección dirv (la placa queda del lado del recorte)."""
    D, t, c = float(R["cabeza"]["D"]), float(R["cabeza"]["t"]), float(R["cabeza"]["recorte"]["distancia_eje"])
    ang = math.degrees(math.atan2(dirv[1], dirv[0]))
    h = _cyl(D / 2, t, z_top, 0.0, 0.0).cut(_box(c, D, -D, D, z_top - 1, z_top + t + 1))
    return _rot_xy(h, ang, x, y)


def ret_rebaje(R, x, y, z_top):
    """Rebaje Ø22 × 16 de la grasera en el eje, desde la cara superior de la cabeza (solo espacio para el dado SW11)."""
    rb = R["rebaje_grasera"]
    t = float(R["cabeza"]["t"])
    return _cyl(float(rb["d"]) / 2, float(rb["prof"]) + 1.0, z_top + t - float(rb["prof"]), x, y)


def ret_placa(R, x, y, z_top, dirv):
    """Placa de retención W × L × t apoyada en z_top, desde la cuerda (c) hacia afuera; 2 agujeros Ø13 a e_out del canto exterior."""
    PL, c = R["placa"], float(R["cabeza"]["recorte"]["distancia_eje"])
    W, L, t, e, sp, dh = float(PL["W"]), float(PL["L"]), float(PL["t"]), float(PL["e_out"]), float(PL["s"]), float(PL["agujero"])
    pl = _box(c, c + W, -L / 2, L / 2, z_top, z_top + t)
    for yy in (-sp / 2, sp / 2):
        pl = pl.cut(_cyl(dh / 2, t + 2, z_top - 1, c + W - e, yy))
    ang = math.degrees(math.atan2(dirv[1], dirv[0]))
    return _rot_xy(pl, ang, x, y)


def pin_ret_local(g, nm, dirv=(0.0, 1.0), recorte=True):
    """Sólido local (eje en el origen, z del modelo) del pasador E o Q de la rev. O con el recorte de la cabeza hacia dirv (láminas: recorte hacia +y)."""
    R, F = ret_de(g), g.FPV
    if nm == "E":
        PE = F["pasador_E"]
        zt = float(F["soporte_E"]["tapas"]["z_sup"][1])
        sh = _cyl(PE["d"] / 2, zt - PE["z"][0], PE["z"][0]).faces("<Z").edges().chamfer(g.ch_pp)
    else:
        PQ, BQ = F["pasador_Q"], bx_de(g)[1]
        zt = float(PQ["z"][1])
        sh = pin_q_bx(BQ, PQ, 0.0, 0.0, 0.0)
    sh = _seam_opuesta(sh, dirv)
    hd = ret_cabeza(R[nm], 0.0, 0.0, zt, dirv) if recorte else _cyl(float(R[nm]["cabeza"]["D"]) / 2, float(R[nm]["cabeza"]["t"]), zt)
    return sh.union(hd).cut(ret_rebaje(R[nm], 0.0, 0.0, zt))


def placa_ret_local(g, nm):
    """Placa de retención local: largo sobre x, centrada en el origen (láminas)."""
    R = ret_de(g)[nm]
    c, W = float(R["cabeza"]["recorte"]["distancia_eje"]), float(R["placa"]["W"])
    return ret_placa(R, 0.0, 0.0, 0.0, (0.0, 1.0)).translate((0, -(c + W / 2), 0))

def buje_bx(BQ, x, y):
    """Buje de copa del seguidor: Ø ext × largo, agujero Ø d_int desde el fondo de copa hasta el hombro, avellanado ISO 10642 M12 en el fondo."""
    z0, zs, tf, R = BQ["z"][0], BQ["z_hombro"], BQ["fondo"], BQ["d_ext"] / 2
    b = _cyl(R, zs - z0, z0, x, y).faces(">Z or <Z").edges().chamfer(float(BQ.get("chaflan") or 1.0))
    b = b.cut(_cyl(BQ["d_int"] / 2, zs - z0 - tf + 1.0, z0 + tf, x, y)).cut(_cyl(13.0 / 2, tf + 2.0, z0 - 1.0, x, y))
    da = float(BQ["tornillo"]["avellanado"]) / 2
    cone = cq.Solid.makeCone(da, 6.5, da - 6.5, cq.Vector(x, y, z0 - 0.01), cq.Vector(0, 0, 1))
    return b.cut(cq.Workplane("XY").newObject([cone]))


def garra_capa(BU):
    """Capa templada del asiento de la garra (mm) leída de la nota del núcleo (bloque_una.garra.nota: «… capa ≥ 3 mm»); None si no la indica."""
    import re as _re
    m_ = _re.search(r"capa\s*≥\s*([\d,\.]+)\s*mm", str((BU.get("garra") or {}).get("nota", "")))
    return float(m_.group(1).replace(",", ".")) if m_ else None


ISO10642_DK_ = {4: 8.0, 5: 10.0, 6: 12.0, 8: 16.0, 10: 20.0, 12: 24.0}
# BAS 8…11: cajón cerrado anterior (anulado). Soporte abierto (núcleo c4e12af): 12…15; marco perimetral interrumpido frente al soporte (modo 2): 16, 17
BAS_NUM = {"cajon_pared_x": 12, "cajon_pared_y": 13, "cajon_munon": 14, "cajon_tapa": 15, "marco_largo_int": 16, "marco_corto_int": 17,
           # 18…23 (inserto de esquina, núcleo e9a0eb3) y 24…27 (marcos interrumpidos a lo largo del inserto): ANULADOS por el núcleo d537dda.
           # Refuerzo cuadrado soldado sobre la base (núcleo d537dda): un número por espesor t_d y modo; atiesador tangencial por alto h
           "refuerzo_E35": 28, "refuerzo_E45": 29, "refuerzo_E50": 30, "refuerzo_G30": 31, "refuerzo_G45": 32,
           "refuerzo_ati_h45": 33, "refuerzo_ati_h60": 34, "refuerzo_ati_h85": 35, "refuerzo_ati_h100": 36,
           # marco perimetral interrumpido a lo largo del refuerzo: pivotado lado 550 (37/38), lado 545 (39/40); guiado lado 545 (41/42)
           "marco_largo_int_r550": 37, "marco_corto_int_r550": 38, "marco_largo_int_r545": 39, "marco_corto_int_r545": 40,
           "marco_largo_ins_g": 41, "marco_corto_ins_g": 42,
           # TT300-BX: atiesador del refuerzo con el alto de la interfaz BX
           "refuerzo_ati_h65": 43, "refuerzo_ati_h75": 44,
           # TT300-BX rev. 7: refuerzo de 45 con lado 550 (el 29 es de lado 545) y atiesador de 22 (clave rib_t del núcleo; los anteriores son de 30)
           "refuerzo_E45_l550": 45, "refuerzo_ati_t22_h60": 46,
           # TT300-BX rev. L (cálculo 9k, decisión del mandante 02-12-2026: no hay stock de 45): refuerzo de 40 con lado 550 (el 45 queda ANULADO)
           "refuerzo_E40_l550": 47}


def num_refuerzo(g, td, lado):
    """Número de pieza del refuerzo de esquina: por modo y espesor («refuerzo_E<t_d>»); si el registro distingue el lado, «…_l<lado>»."""
    k = "refuerzo_" + ("E" if g.modo == 2 else "G") + str(int(round(td)))
    return BAS_NUM.get(k + "_l" + str(int(round(lado))), BAS_NUM.get(k, 99))


def num_atiesador(AT):
    """Número de pieza del atiesador tangencial: por alto («refuerzo_ati_h<h>», espesor 30 del núcleo); con otro espesor, «refuerzo_ati_t<t>_h<h>»."""
    h, t = str(int(round(float(AT["h"])))), float(AT.get("t") or 30.0)
    if abs(t - 30.0) > 1e-6:
        return BAS_NUM.get("refuerzo_ati_t" + str(int(round(t))) + "_h" + h, 99)
    return BAS_NUM.get("refuerzo_ati_h" + h, 99)
# registro de la interrupción del marco del modo pivotado por lado del refuerzo (mm, redondeado a 0,1) → sufijo de BAS_NUM
MARCO_PIV_CATETO = {550.0: "_r550", 545.0: "_r545"}

EYE_WALL = 17.5          # pared del ojal comercial del cilindro (52,5 − 35 del ojal Ø70 del modelo de la Rev. B): radio exterior = d/2 + 17,5 (supuesto S21)


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def _cyl(r, h, z0=0.0, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(h)


def _compound(items):
    sol = []
    for i in items:
        sol.extend(i.vals() if hasattr(i, "vals") else [i])
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(sol)])


def _poly(pts, z0, h):
    return cq.Workplane("XY").workplane(offset=z0).polyline([tuple(p) for p in pts]).close().extrude(h)


def _frame(Q, P_, O=(0.0, 0.0)):
    """Marco local del bloque-uña (núcleo): origen en Q, x hacia el pasador tomado P, y perpendicular hacia O."""
    ux, uy = P_[0] - Q[0], P_[1] - Q[1]
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    vx, vy = -uy, ux
    if vx * (O[0] - Q[0]) + vy * (O[1] - Q[1]) < 0:
        vx, vy = -vx, -vy
    return (ux, uy), (vx, vy)


def _to_global(pt, Q, u, v):
    return (Q[0] + pt[0] * u[0] + pt[1] * v[0], Q[1] + pt[0] * u[1] + pt[1] * v[1])


# soporte del ojal E (núcleo c4e12af): cajón ABIERTO hacia la mesa; piezas del JSON (soporte_E.piezas / cilindroN.piezas) → clave de pieza del modelo
CAJON_PIEZAS = {"pared_X": "cajon_pared_x", "pared_Y": "cajon_pared_y", "munon_X": "cajon_munon", "munon_Y": "cajon_munon", "tapa_inf": "cajon_tapa", "tapa_sup": "cajon_tapa"}


def build_pivotado(m, g, D, Part, A572, parte="acc"):
    """Piezas del modo 2 (parte = «cajon»: paredes y tapas soldadas a la base; «acc»: pasadores, bloque-uña, cilindro y placas-leva).
    Devuelve dict con información para las láminas (posiciones, marcos locales)."""
    P, F, PV = g.P, g.FPV, g.PV
    S, BU, PE, PQ, PL = F["soporte_E"], F["bloque_una"], F["pasador_E"], F["pasador_Q"], F["placas_leva"]
    info = m.info.setdefault("pivotado", {})
    if parte == "cajon":
        _cajon(m, g, Part, info)
        return info
    _acc(m, g, D, Part, info)
    return info


def _cajon(m, g, Part, info):
    """Soporte del ojal E abierto hacia la mesa (núcleo: pivotado.fabricacion.soporte_E): paredes traseras X e Y, muñones delanteros y tapas recortadas en
    nariz, con los polígonos de cada pieza en coordenadas de la tornamesa (cilindroN.piezas[*].poligono) y sus cotas z. Agujero Ø agujero_E de las tapas en E."""
    P, F = g.P, g.FPV
    S = F["soporte_E"]
    tap = S["tapas"]
    sol = {k: [] for k in dict.fromkeys(CAJON_PIEZAS.values())}
    info["cajones"] = {}
    for lk in ("cilindro1", "cilindro2"):
        E = S[lk]["centro"]
        for pz in S[lk]["piezas"]:
            k = CAJON_PIEZAS[pz["id"]]
            z0, z1 = pz["z"]
            so = _poly(pz["poligono"], z0, z1 - z0)
            if k == "cajon_tapa":
                so = so.cut(_cyl(tap["agujero_E"] / 2, z1 - z0 + 2, z0 - 1, E[0], E[1]))
            sol[k].append(so)
        xs = [q[0] for pz in S[lk]["piezas"] for q in pz["poligono"]]
        ys = [q[1] for pz in S[lk]["piezas"] for q in pz["poligono"]]
        info["cajones"][lk] = dict(E=E, box=(min(xs), max(xs), min(ys), max(ys)), piezas={pz["id"]: pz for pz in S[lk]["piezas"]})
    loc = {pz["id"]: pz for pz in S["piezas"]}
    mS = "S355J2 (EN 10025-2), Fy ≥ 345 MPa (núcleo: «" + S["material"] + "»)"
    if g.opt == 4:                       # TT300-BX: calidad del núcleo tal cual (rev. 7: ASTM A572 Gr. 50), sin equivalencia S355J2
        mS = S["material"].split(" (paredes")[0] + " — certificado EN 10204 3.1"

    def dims(pid):
        pz = loc[pid]
        xs, ys = [q[0] for q in pz["poligono_local"]], [q[1] for q in pz["poligono_local"]]
        a, b = max(xs) - min(xs), max(ys) - min(ys)
        return max(a, b), min(a, b), pz["z"][1] - pz["z"][0]
    Lx, tx, hx = dims("pared_X")
    Ly, ty, hy = dims("pared_Y")
    Lm, tm, hm = dims("munon_X")
    obs_pos = "Posición del soporte respecto de los bordes de la base con tolerancia ajustada (CON-007)"
    # rev. 9c (TT300-BX): con el refuerzo de esquina las paredes se sueldan sobre el refuerzo (J-E1, J-E2), no sobre la base
    asiento_ = "CJP al refuerzo de esquina" if (getattr(g, "bx", None) and str((g.FPV.get("soporte_E") or {}).get("asiento", "")).startswith("sobre el refuerzo")) else "CJP a la base"
    m.add(Part("cajon_pared_x", "BAS", "Soporte del ojal E: pared trasera X", f"Plancha {f(Lx)}×{f(hx)}×{f(tx)} (pared trasera paralela al borde x de la base, prolongada hacia la mesa)",
               _compound(sol["cajon_pared_x"]), len(sol["cajon_pared_x"]), mS, f"Oxicorte/plasma; bisel 45° del canto inferior ({asiento_}) y del canto vertical (CJP pared–pared) según CON-007",
               core="brackets", color=(0.5, 0.52, 0.55), obs=obs_pos, num_fijo=BAS_NUM["cajon_pared_x"]))
    m.add(Part("cajon_pared_y", "BAS", "Soporte del ojal E: pared trasera Y", f"Plancha {f(Ly)}×{f(hy)}×{f(ty)} (pared trasera paralela al borde y de la base, prolongada hacia la mesa)",
               _compound(sol["cajon_pared_y"]), len(sol["cajon_pared_y"]), mS, f"Oxicorte/plasma; bisel 45° del canto inferior ({asiento_}) y del extremo que apoya en la pared X (CJP de esquina) según CON-007",
               core="brackets", color=(0.5, 0.52, 0.55), num_fijo=BAS_NUM["cajon_pared_y"]))
    m.add(Part("cajon_munon", "BAS", "Soporte del ojal E: muñón delantero", f"Plancha {f(Lm)}×{f(hm)}×{f(tm)} (resto de la pared delantera fuera del barrido del cilindro)",
               _compound(sol["cajon_munon"]), len(sol["cajon_munon"]), mS, "Oxicorte/plasma; bisel 45° del canto inferior y del canto que apoya en la pared trasera (CJP) según CON-007",
               core="brackets", color=(0.5, 0.52, 0.55), num_fijo=BAS_NUM["cajon_munon"]))
    m.add(Part("cajon_tapa", "BAS", "Soporte del ojal E: tapa recortada en nariz (oreja del pasador E)", f"Plancha {f(tap['lado'])}×{f(tap['lado'])}×{f(tap['t'])} recortada en nariz (polígono del núcleo), agujero Ø{f(tap['agujero_E'])} H9 (mecanizado en línea tras soldar)",
               _compound(sol["cajon_tapa"]), len(sol["cajon_tapa"]), mS, "Corte láser/plasma CNC del contorno (programa desde el polígono del JSON); bisel 45° del canto soldado (PJP); agujero H9 mecanizado en línea con la otra tapa tras soldar",
               core="brackets", color=(0.5, 0.52, 0.55), num_fijo=BAS_NUM["cajon_tapa"]))
    for k_ in ("cajon_pared_x", "cajon_pared_y", "cajon_munon"):
        m.get(k_).libre = True
        m.get(k_).volteable = True
    m.get("cajon_tapa").volteable = True


def _acc(m, g, D, Part, info):
    P, F, PV = g.P, g.FPV, g.PV
    S, BU, PE, PQ, PL = F["soporte_E"], F["bloque_una"], F["pasador_E"], F["pasador_Q"], F["placas_leva"]
    # pasador E
    pe, pl_e = [], []
    RT = ret_de(g)
    zE_top = float(S["tapas"]["z_sup"][1]) if RT else None
    for lk in ("cilindro1", "cilindro2"):
        E = S[lk]["centro"]
        if RT:                                         # rev. O: cabeza maciza sobre la tapa superior, recortada hacia la esquina de la base
            R_ = RT["E"]
            dv = (math.copysign(1.0, E[0]) / math.sqrt(2.0), math.copysign(1.0, E[1]) / math.sqrt(2.0))
            sh = _seam_opuesta(_cyl(PE["d"] / 2, zE_top - PE["z"][0], PE["z"][0]).faces("<Z").edges().chamfer(g.ch_pp), dv).translate((E[0], E[1], 0))
            so = sh.union(ret_cabeza(R_, E[0], E[1], zE_top, dv)).cut(ret_rebaje(R_, E[0], E[1], zE_top))
            pe.append(so)
            pl_e.append(ret_placa(R_, E[0], E[1], zE_top, dv))
        else:
            pe.append(_cyl(PE["d"] / 2, PE["z"][1] - PE["z"][0], PE["z"][0], E[0], E[1]).faces(">Z or <Z").edges().chamfer(g.ch_pp))
    import propuestas
    MBE = bx_de(g)[0].get("pasador_E")
    if RT:
        R_ = RT["E"]
        L_E = zE_top + R_["cabeza"]["t"] - PE["z"][0]
        dsc_E = (f"Pasador Ø{f(PE['d'])} f8 × {fm(zE_top - PE['z'][0], 0)} (z {f(PE['z'][0])}–{fm(zE_top, 0)}) con cabeza maciza Ø{f(R_['cabeza']['D'])} × {f(R_['cabeza']['t'])} de una pieza "
                 f"(largo total {fm(L_E, 0)}), cabeza recortada a {fm(R_['cabeza']['recorte']['distancia_eje'], 0)} del eje (A = {f(R_['cabeza']['recorte']['A'])}); rebaje Ø22 × 16 con grasera M10×1 y conductos Ø6")
        m.add(Part("pasador_E", "ACC", "Pasador E del ojal trasero (con cabeza)", dsc_E, _compound(pe), len(pe),
                   MBE["texto"] if MBE else propuestas.grado(P["Fy_pp"], PE["d"], "barra"), f"Torneado de barra Ø{fm(R_['cabeza']['D'] + 5, 0)}; recorte de la cabeza fresado; rebaje, rosca M10×1 y conductos Ø6 taladrados", core="brackets", color=(0.3, 0.3, 0.32),
                   tratamiento=MBE["tratamiento"] if MBE else "Bonificado (QT)", num_fijo=ACC_NUM["pasador_E"]))
        PLm = R_["placa"]
        m.add(Part("placa_ret_E", "ACC", "Placa de retención del pasador E", f"Plancha {f(PLm['W'])}×{f(PLm['L'])}×{f(PLm['t'])}, 2 agujeros Ø13 a {f(PLm['s'])} (2 × M12 8.8 a la tapa superior del soporte E)",
                   _compound(pl_e), len(pl_e), PLm["material"].split(" (plancha")[0] + " — certificado EN 10204 3.1", "Corte por plasma; agujeros Ø13 taladrados; cantos sin rebaba", core="brackets", color=(0.1, 0.55, 0.25), num_fijo=ACC_NUM["placa_ret_E"]))
        m.get("placa_ret_E").volteable = True
    else:
        m.add(Part("pasador_E", "ACC", "Pasador E del ojal trasero", f"Pasador Ø{f(PE['d'])} f8 × {f(PE['largo'])} (z {f(PE['z'][0])}–{f(PE['z'][1])}), chaflanes {fm(g.ch_pp, 0)}×45°", _compound(pe), len(pe),
                   MBE["texto"] if MBE else propuestas.grado(P["Fy_pp"], PE["d"], "barra"), "Barra rectificada; corte y chaflanes en torno horizontal", core="brackets", color=(0.3, 0.3, 0.32),
                   tratamiento=MBE["tratamiento"] if MBE else "Bonificado (QT)", num_fijo=ACC_NUM["pasador_E"]))
    # bloque-uña y pasador Q (posición de toma: primera posición del empuje, sentido antihorario)
    pos = PV["posiciones"]
    blocks, pins_q, cyls, bujes_q, pl_q = [], [], [], [], []
    MB_, BQ_ = bx_de(g)
    loc = BU["contorno_local"]
    z0b, z1b = BU["z"]
    hq = BU["horquilla"]
    zs0 = z0b + hq["t_mejilla"]
    zs1 = zs0 + hq["ranura_ojal"]
    Rc = hq["R_cubo"]
    R_f = float(BU["cara"].get("radio_planta") or 0.0)
    GARRA = bool(BU.get("contorno"))
    if GARRA:                                          # garra (núcleo 61fff06): contorno cerrado exacto (LINE/ARC) de bloque_una.contorno, cubo incluido
        import contorno as _ct
        base_local = _ct.solido(_ct.leer({"segmentos_contorno": BU["contorno"]}), z0b, z1b - z0b)
    else:
        cara_ = _poly(loc["cara"], z0b, z1b - z0b)
        if R_f > 0:                                    # cara cilíndrica convexa en planta (núcleo: pv_rface), vértice en el frente de la cara
            x_f = max(q[0] for q in loc["cara"])
            cara_ = cara_.intersect(_cyl(R_f, z1b - z0b + 2, z0b - 1, x_f - R_f, 0.0))
        base_local = _poly(loc["cuerpo"], z0b, z1b - z0b).union(cara_).union(_cyl(Rc, z1b - z0b, z0b))
    base_local = base_local.cut(_cyl(BU["agujero_Q"] / 2, z1b - z0b + 2, z0b - 1))
    slot = _cyl(Rc + 1.0, zs1 - zs0, zs0).union(_box(-Rc - 10, 0, -Rc - 10, Rc + 10, zs0, zs1))
    blk_local = base_local.cut(slot)
    info["bloque_local"] = blk_local
    info["slot"] = (zs0, zs1, Rc + 1.0)
    info["frames"] = {}
    zc = g.zc
    r_eye_E = PE["d"] / 2 + EYE_WALL
    r_eye_Q = PQ["d"] / 2 + EYE_WALL
    L_qp = float(PV["L_qp"])
    ang_pins = [float(a) for a in D["pasadores"]]
    th0, th1 = float(PV["theta_ini_deg"]), float(PV["theta_fin_deg"])
    for k in ("1_antihorario", "2_antihorario"):
        ps = pos[k]
        E = ps["E"]
        # posición dibujada: el pasador de la mesa del modelo (ángulos D.pasadores) que cae dentro del empuje, el más cercano a su inicio;
        # Q = P + L_qp·(E − P)/|E − P| (cinemática del núcleo, registro «Accionamiento pivotado tipo KIET»)
        rot_ = 0.0 if k.startswith("1") else 180.0
        cand = [a for a in ang_pins if 0 <= ((a - rot_ - th0) % 360.0) <= (th1 - th0) % 360.0 + 1e-9]
        a_p = min(cand, key=lambda a: (a - rot_ - th0) % 360.0) if cand else math.degrees(math.atan2(ps["P"][0][1], ps["P"][0][0]))
        P_ = (P["R_pin"] * math.cos(math.radians(a_p)), P["R_pin"] * math.sin(math.radians(a_p)))
        dE = math.hypot(E[0] - P_[0], E[1] - P_[1])
        Q = (P_[0] + L_qp * (E[0] - P_[0]) / dE, P_[1] + L_qp * (E[1] - P_[1]) / dE)
        info.setdefault("theta_dib", {})[k] = ((a_p - rot_) % 360.0)
        u, v = _frame(Q, P_)
        ang = math.degrees(math.atan2(u[1], u[0]))
        sgn = 1 if (v[0] * -u[1] + v[1] * u[0]) > 0 else -1           # +1: v = giro +90° de u (el bloque no se espeja)
        b_ = blk_local if sgn > 0 else blk_local.mirror("XZ")
        blocks.append(b_.rotate((0, 0, 0), (0, 0, 1), ang).translate((Q[0], Q[1], 0)))
        info["frames"][k] = dict(Q=Q, P=P_, E=E, u=u, v=v, ang=ang)
        if BQ_ and RT:                                 # rev. O: pasador Q con cabeza maciza sobre el brazo superior, recortada hacia el cuerpo del bloque (−v)
            R_ = RT["Q"]
            dv = (-v[0], -v[1])
            zq_top = float(PQ["z"][1])
            pq_ = _seam_opuesta(pin_q_bx(BQ_, PQ, 0.0, 0.0, 0.0), dv).translate((Q[0], Q[1], 0)).union(ret_cabeza(R_, Q[0], Q[1], zq_top, dv)).cut(ret_rebaje(R_, Q[0], Q[1], zq_top))
            pins_q.append(pq_)
            pl_q.append(ret_placa(R_, Q[0], Q[1], zq_top, dv))
            bujes_q.append(buje_bx(BQ_, Q[0], Q[1]))
        elif BQ_:                                      # TT300-BX rev. 9: pasador Q rebajado y buje del seguidor
            pins_q.append(pin_q_bx(BQ_, PQ, Q[0], Q[1], g.ch_pp))
            bujes_q.append(buje_bx(BQ_, Q[0], Q[1]))
        else:
            pins_q.append(_cyl(PQ["d"] / 2, PQ["z"][1] - PQ["z"][0], PQ["z"][0], Q[0], Q[1]).faces(">Z or <Z").edges().chamfer(g.ch_pp))
        # cilindro E–Q (comercial; geometría de extremos: e_body y c_rod del núcleo, ojales con pared EYE_WALL)
        ax, ay = Q[0] - E[0], Q[1] - E[1]
        L = math.hypot(ax, ay)
        a_ = math.degrees(math.atan2(ay, ax))
        loc_c = _cyl(r_eye_E, P["b_eye"], zc - P["b_eye"] / 2).cut(_cyl(PE["d"] / 2, P["b_eye"] + 2, zc - P["b_eye"] / 2 - 1))
        body = cq.Workplane("YZ").workplane(offset=P["e_body"]).center(0, zc).circle(P["D_body"] / 2).extrude(P["L0"] - P["c_rod"] - P["e_body"])
        x_rod0 = P["L0"] - P["c_rod"]
        x_neck = L - (Rc + 10.0)                    # el vástago termina antes de la horquilla del bloque; cuello del ojal de ancho b_ojal (supuesto S21)
        rod = cq.Workplane("YZ").workplane(offset=x_rod0).center(0, zc).circle(P["d_rod"] / 2).extrude(max(x_neck - x_rod0, 1.0))
        neck = _box(x_neck - 1.0, L - r_eye_Q + 5.0, -P["b_eye"] / 2, P["b_eye"] / 2, zc - P["b_eye"] / 2, zc + P["b_eye"] / 2)
        eyeq = _cyl(r_eye_Q, P["b_eye"], zc - P["b_eye"] / 2, L, 0).cut(_cyl(PQ["d"] / 2, P["b_eye"] + 2, zc - P["b_eye"] / 2 - 1, L, 0))
        neck = neck.cut(_cyl(PQ["d"] / 2, P["b_eye"] + 2, zc - P["b_eye"] / 2 - 1, L, 0))
        cl = loc_c.union(body).union(rod).union(neck).union(eyeq)
        cyls.append(cl.rotate((0, 0, 0), (0, 0, 1), a_).translate((E[0], E[1], 0)))
        info["frames"][k].update(L=L, a_cil=a_)
    gq = propuestas.grado(P["Fy_pp"], PQ["d"], "barra")
    m.add(Part("cilindro_pv", "ACC", "Cilindro hidráulico doble efecto (modo pivotado)",
               f"Ø{f(P['D_bore'])}/Ø{f(P['d_rod'])}, carrera {f(P['stroke'])}, {f(P['p_rated'])} psi ({fm(P['p_rated'] * 0.0689476, 0)} bar); ojal trasero Ø{f(PE['d'])} (pasador E) y ojal del vástago Ø{f(PQ['d'])} (pasador Q), ancho {f(P['b_eye'])}",
               _compound(cyls), len(cyls), "Comercial (acero; sellos)", "Comercial", mass_override=len(cyls) * P["m_cyl"], core="cyl", comercial=True,
               catalogo="A DEFINIR POR CATÁLOGO (largo ojal–ojal retraído, ojal del vástago para pasador Ø%s y geometría de extremos con el proveedor)" % f(PQ["d"]), color=(0.95, 0.78, 0.1),
               cert="Certificado de prueba hidráulica del fabricante", num_fijo=ACC_NUM["cilindro_pv"]))
    if GARRA:
        AS_, LB_ = BU["asiento"], BU["labio"]
        m.add(Part("bloque_una", "ACC", "Bloque-uña acodado con garra",
                   f"Bloque {f(BU['h'])} de alto: cuerpo {f(BU['cuerpo']['b'])} acodado {f(BU['cuerpo']['e_acodado'])}; garra con asiento cóncavo R{fm(AS_['radio'], 1)} (abrazo {fm(AS_['abrazo_total_deg'], 0)}°), labio {fm(LB_['espesor'], 0)} sobrepasa {fm(LB_['saliente_sobre_centro'], 0)}, nariz R{fm(BU['nariz']['radio'], 0)}, rampa {fm(BU['rampa']['angulo_deg'], 0)}°; cubo R{f(Rc)} con horquilla {f(hq['ranura_ojal'])} y agujero Ø{f(BU['agujero_Q'])}",
                   _compound(blocks), len(blocks), "34CrNiMo6+QT (EN 10083-3), Re ≥ %s MPa medido en la propia forja (3.1) — núcleo: «%s»" % (f(P["Fy_dog"]), BU["material"]),
                   "Forja o bloque; contorno por oxicorte CNC con sobreespesor de 2 mm en el asiento y la cara del labio; asiento fresado a R%s; horquilla fresada; agujero Q mandrinado" % fm(AS_["radio"], 1), core="dogs", color=(0.85, 0.35, 0.1),
                   tratamiento=(MB_["bloque_una"]["tratamiento"] if MB_.get("bloque_una") else f"Temple por inducción del asiento {AS_['templado'].replace('Fy_sup', 'límite elástico superficial')}, capa ≥ {fm(garra_capa(BU) or 0, 0)} mm (núcleo); revenido"), num_fijo=ACC_NUM["bloque_una_g"]))
    else:
        m.add(Part("bloque_una", "ACC", "Bloque-uña acodado",
                   f"Bloque {f(BU['h'])} de alto: cuerpo {f(BU['cuerpo']['b'])} acodado {f(BU['cuerpo']['e_acodado'])}, cara {f(BU['cara']['b'])}×{f(BU['cara']['l'])} templada" + (f" cilíndrica R{fm(R_f, 0)}" if R_f > 0 else "") + f", cubo R{f(Rc)} con horquilla {f(hq['ranura_ojal'])} y agujero Ø{f(BU['agujero_Q'])}",
                   _compound(blocks), len(blocks), "34CrNiMo6+QT (EN 10083-3), Re ≥ %s MPa medido en la propia forja (3.1) — núcleo: «%s»" % (f(P["Fy_dog"]), BU["material"]),
                   "Forja o bloque; fresado del contorno y de la horquilla en mandrinadora/fresadora; agujero Q mandrinado; rectificado de la cara templada", core="dogs", color=(0.85, 0.35, 0.1),
                   tratamiento=f"Temple por inducción de la cara {BU['cara']['templada'].replace('Fy_sup', 'límite elástico superficial')}; profundidad {g.z_hard_txt}", num_fijo=ACC_NUM["bloque_una_r"] if R_f > 0 else ACC_NUM["bloque_una"]))
    if BQ_:
        zb_, zs_ = BQ_["rebaje_pasador"]["z"][0], BQ_["z_hombro"]
        if RT:
            R_ = RT["Q"]
            dsc_Q = (f"Pasador Ø{f(PQ['d'])} f8 × {fm(PQ['z'][1] - zb_, 0)} (z {fm(zb_, 0)}–{f(PQ['z'][1])}) con cabeza maciza Ø{f(R_['cabeza']['D'])} × {f(R_['cabeza']['t'])} de una pieza (largo total {fm(PQ['z'][1] + R_['cabeza']['t'] - zb_, 0)}), "
                     f"recortada a {fm(R_['cabeza']['recorte']['distancia_eje'], 0)} del eje (A = {f(R_['cabeza']['recorte']['A'])}); extremo inferior rebajado Ø{f(BQ_['d_int'])} k6 × {fm(zs_ - zb_, 0)} con acuerdo r {fm(BQ_['radio_acuerdo_pasador'], 0)} y rosca M12 para el buje ACC-046; rebaje Ø22 × 16 con grasera M10×1 y conductos Ø6")
            m.add(Part("pasador_Q", "ACC", "Pasador Q del vástago (con cabeza y buje del seguidor)", dsc_Q, _compound(pins_q), len(pins_q),
                       MB_["pasador_Q"]["texto"], f"Torneado de barra Ø{fm(R_['cabeza']['D'] + 5, 0)}; recorte de la cabeza fresado; rebaje del extremo con acuerdo r 3, rosca M12, rebaje Ø22, rosca M10×1 y conductos Ø6; sin tratamiento térmico", core="dogs", color=(0.3, 0.3, 0.32),
                       tratamiento=MB_["pasador_Q"]["tratamiento"], num_fijo=ACC_NUM["pasador_Q"]))
            PLm = R_["placa"]
            m.add(Part("placa_ret_Q", "ACC", "Placa de retención del pasador Q", f"Plancha {f(PLm['W'])}×{f(PLm['L'])}×{f(PLm['t'])}, 2 agujeros Ø13 a {f(PLm['s'])} (2 × M12 8.8 al brazo superior de la horquilla del bloque-uña)",
                       _compound(pl_q), len(pl_q), PLm["material"].split(" (plancha")[0] + " — certificado EN 10204 3.1", "Corte por plasma; agujeros Ø13 taladrados; cantos sin rebaba", core="dogs", color=(0.1, 0.55, 0.25), num_fijo=ACC_NUM["placa_ret_Q"]))
            m.get("placa_ret_Q").volteable = True
        else:
          m.add(Part("pasador_Q", "ACC", "Pasador Q del vástago (con el buje del seguidor)", f"Pasador Ø{f(PQ['d'])} f8 × {fm(PQ['z'][1] - zb_, 0)} (z {fm(zb_, 0)}–{f(PQ['z'][1])}); extremo inferior rebajado Ø{f(BQ_['d_int'])} k6 × {fm(zs_ - zb_, 0)} con acuerdo r {fm(BQ_['radio_acuerdo_pasador'], 0)} y rosca M12 para el buje ACC-046", _compound(pins_q), len(pins_q),
                   MB_["pasador_Q"]["texto"], "Barra rectificada; corte, chaflanes, rebaje del extremo con acuerdo r 3 y rosca M12 en torno horizontal; sin tratamiento térmico", core="dogs", color=(0.3, 0.3, 0.32),
                   tratamiento=MB_["pasador_Q"]["tratamiento"], num_fijo=ACC_NUM["pasador_Q"]))
        mt_ = BQ_["material"]
        m.add(Part("buje_Q", "ACC", "Buje del seguidor del pasador Q (reemplazable)", f"Buje de copa Ø{f(BQ_['d_ext'])} {BQ_['tol_ext']} × {f(BQ_['largo'])}, agujero Ø{f(BQ_['d_int'])} {BQ_['tol_int']}, fondo {f(BQ_['fondo'])} con avellanado para {BQ_['tornillo']['designacion']}", _compound(bujes_q), len(bujes_q),
                   mt_["texto"], "Torneado de barra Ø100 bonificada; temple por inducción del Ø exterior; rectificado del Ø exterior y del agujero después del temple", core="dogs", color=(0.55, 0.55, 0.6),
                   tratamiento=mt_["tratamiento"], obs="Pieza de desgaste: reemplazable sin desmontar el bloque-uña (tornillo central)", num_fijo=ACC_NUM["buje_Q"]))
    else:
        m.add(Part("pasador_Q", "ACC", "Pasador Q del vástago (seguidor de la placa-leva)", f"Pasador Ø{f(PQ['d'])} f8 × {f(PQ['largo'])} (z {f(PQ['z'][0])}–{f(PQ['z'][1])}); extremo inferior templado (seguidor)", _compound(pins_q), len(pins_q),
                   gq, "Barra rectificada; corte y chaflanes en torno horizontal; temple por inducción del extremo inferior", core="dogs", color=(0.3, 0.3, 0.32),
                   tratamiento="Bonificado (QT); extremo inferior templado por inducción ≥ 55 HRC (seguidor de la placa-leva)", num_fijo=ACC_NUM["pasador_Q"]))
    # placas-leva: 4 (una por cilindro y sentido); se fabrican iguales: la del sentido horario es la del antihorario volteada (imagen especular, sin rasgos asimétricos en z)
    zp0, zp1 = PL["z"]
    import contorno, re as _re
    plates = []
    holes_base, holes_pas = [], []
    dh = PL["pernos"]["agujero"]
    d_b = PL["pernos"]["d"]
    m_av = _re.search(r"Ø\s*([\d,\.]+)", str(PL["pernos"].get("avellanado", "")))
    d_av = float(m_av.group(1).replace(",", ".")) if m_av else 2.0 * d_b
    m_L = _re.search(r"M\d+\s*[×x]\s*(\d+)", str(PL["pernos"].get("norma", "")))
    Lb = int(m_L.group(1)) if m_L else _perno_len(PL["t"], g.tb, d_b)
    PP = PL.get("pasadores_posicion") or {}
    d_p = float(PP.get("d", 0) or 0)
    # pasadores de posición (núcleo c4e12af): largo, enganche en base y placa y alojamientos ciegos (base desde la cara superior, placa desde la cara inferior)
    L_p = float(PP.get("largo") or (PL["t"] + g.tb - 3.0))
    e_b = float(PP.get("enganche_base") or (L_p - PL["t"]))
    prof_pl = float((PP.get("alojamiento_placa") or {}).get("prof") or (zp1 - zp0))
    prof_b = float((PP.get("alojamiento_base") or {}).get("prof") or e_b)
    h_av = (d_av - dh) / 2.0                          # avellanado de 90°
    for k in ("1_antihorario", "1_horario", "2_antihorario", "2_horario"):
        ins = PL["instancias"][k]
        pl = contorno.solido(contorno.leer(ins), zp0, zp1 - zp0)          # segmentos geométricos del núcleo (ARC/LINE exactos)
        pl = pl.cut(cq.Workplane("XY").workplane(offset=zp0 - 1).pushPoints([tuple(q) for q in ins["pernos"]]).circle(dh / 2).extrude(zp1 - zp0 + 2))
        for (x, y) in ins["pernos"]:                  # avellanado ISO 10642 a ras de la cara superior
            pl = pl.cut(cq.Workplane("XY").newObject([cq.Solid.makeCone(dh / 2, d_av / 2 + 0.5, h_av + 0.5, cq.Vector(x, y, zp1 - h_av), cq.Vector(0, 0, 1))]))
        if d_p and ins.get("pasadores_posicion"):
            pl = pl.cut(cq.Workplane("XY").workplane(offset=zp0 - 1).pushPoints([tuple(q) for q in ins["pasadores_posicion"]]).circle(d_p / 2).extrude(min(prof_pl, zp1 - zp0) + 1 + (1 if prof_pl >= zp1 - zp0 else 0)))
            holes_pas.extend([tuple(q) for q in ins["pasadores_posicion"]])
        plates.append(pl)
        holes_base.extend([tuple(q) for q in ins["pernos"]])
    # la placa del sentido horario es la imagen especular con los avellanados también en la cara superior: no se puede voltear (un código por geometría)
    desc_ = (f"Plancha e = {f(PL['t'])}, {fm(PL['marco']['largo'], 0)} × {fm(PL['marco']['ancho'], 0)} con recorte curvo (arcos tangentes del núcleo), "
             f"{int(PL['pernos']['n'])} avellanados M{f(d_b)} en la cara superior y {int(PP.get('n', 0))} alojamientos Ø{fm(d_p, 0)} H7 de pasadores" + (f" ciegos de {fm(prof_pl, 0)} desde la cara inferior" if prof_pl < zp1 - zp0 else ""))
    for key_, nm_, idx_, num_ in (("placa_leva", "Placa-guía curva, sentido antihorario", (0, 2), ACC_NUM["placa_guia"]), ("placa_leva_h", "Placa-guía curva, sentido horario (simétrica)", (1, 3), ACC_NUM["placa_guia_h"])):
        pt = Part(key_, "ACC", nm_, desc_ + ("" if key_ == "placa_leva" else "; simétrica de ACC-020"), _compound([plates[i_] for i_ in idx_]), 2, PL["material"], PL.get("corte", "Corte láser/agua y fresado CNC del canto"),
                  core="cam", color=(0.6, 0.45, 0.25), tratamiento=(PL.get("tratamiento") or {}).get("canto", "Canto templado"), num_fijo=num_)
        pt.contorno_cnc = not contorno.geometrico(contorno.leer(PL["instancias"]["1_antihorario"]))
        m.add(pt)
    # tornillos avellanados ISO 10642 (roscados en la plancha base) y pasadores ISO 8734 de posición
    bolts = []
    for (x, y) in holes_base:
        cone = cq.Workplane("XY").newObject([cq.Solid.makeCone(d_av / 2 - 0.6, d_b / 2, (d_av - 1.2 - d_b) / 2, cq.Vector(x, y, zp1), cq.Vector(0, 0, -1))])
        bolts.append(cone.union(_cyl(d_b / 2, Lb - (d_av - 1.2 - d_b) / 2, zp1 - Lb, x, y)))
    m.add(Part("pernos_placa_guia", "ACC", f"Tornillo ISO 10642 M{f(d_b)}×{Lb} cl. {PL['pernos'].get('clase', '8.8')} (placa-guía)", f"Tornillo avellanado ISO 10642 M{f(d_b)}×{Lb} cl. {PL['pernos'].get('clase', '8.8')}, roscado en la plancha base",
               _compound(bolts), len(bolts), f"ISO 898-1 cl. {PL['pernos'].get('clase', '8.8')}", "Comercial", in_core=False, comercial=True,
               catalogo=f"ISO 10642 M{f(d_b)}×{Lb} cl. {PL['pernos'].get('clase', '8.8')} (código de catálogo: A DEFINIR POR CATÁLOGO)", color=(0.3, 0.3, 0.32), num_fijo=ACC_NUM["pernos_placa_guia"]))
    if holes_pas:
        pins = [_cyl(d_p / 2, L_p, zp0 - e_b, x, y) for (x, y) in holes_pas]
        m.add(Part("pasadores_placa_guia", "ACC", f"Pasador ISO 8734 Ø{fm(d_p, 0)} m6 × {fm(L_p, 0)} (placa-guía)", f"Pasador cilíndrico templado ISO 8734 Ø{fm(d_p, 0)} m6 × {fm(L_p, 0)}, en agujeros H7 escariados en placa y base",
                   _compound(pins), len(pins), "ISO 8734 (templado)", "Comercial", in_core=False, comercial=True, catalogo=f"ISO 8734 Ø{fm(d_p, 0)} m6 × {fm(L_p, 0)} (código de catálogo: A DEFINIR POR CATÁLOGO)",
                   color=(0.3, 0.3, 0.32), num_fijo=ACC_NUM["pasadores_placa_guia"]))
    m.info["placa_leva_holes"] = holes_base
    m.info["placa_pas_holes"] = holes_pas
    m.info["placa_pas_L"] = L_p
    m.info["placa_pas_prof"] = (prof_b, prof_pl, e_b)
    m.info["perno_placa_L"] = Lb


def _perno_len(t_plate, t_base, d):
    """Largo ISO 4762 del perno de la placa-leva roscado en la base: el mayor largo comercial que no sobresale bajo la base (la base apoya en la losa)."""
    serie = [30, 35, 40, 45, 50, 55, 60]
    ok = [L for L in serie if L <= t_plate + t_base - 1.0]
    return max(ok) if ok else serie[0]


def build_leva_guiada(m, g, D, Part, A572):
    """Piezas de la leva de reenganche del modo 1 (Tarea 1 del núcleo), en la posición del sentido antihorario."""
    P, F, LG = g.P, g.FLG, g.LG
    import propuestas
    R, PO, PB, SG = F["riel"], F["porticos"], F["prolongacion_bancada_local"], F["seguidor"]
    inst = F["instancias"]
    rieles, patas, tapas, prol, rod, pern, aran, tret = [], [], [], [], [], [], [], []
    RT = SG.get("retencion") or {}
    m_ret = __import__("re").search(r"M(\d+)", str(RT.get("tornillo", "")))
    d_ret = float(m_ret.group(1)) if m_ret else 0.0
    dh = PO["agujero"]
    for k in ("1_antihorario", "2_antihorario"):
        I = inst[k]
        sx = I["lado"]
        r_ = _poly(I["riel"], R["z"][0], R["z"][1] - R["z"][0])
        r_ = r_.cut(cq.Workplane("XY").workplane(offset=R["z"][0] - 1).pushPoints([tuple(q) for q in I["pernos"]]).circle(dh / 2).extrude(R["z"][1] - R["z"][0] + 2))
        rieles.append(r_)
        for pa in I["patas"]:
            patas.append(_box(pa["x"][0], pa["x"][1], pa["y"][0], pa["y"][1], pa["z"][0], pa["z"][1]))
        # tapas, prolongaciones: locales del lado +x (cilindro 1); el cilindro 2 es el giro de 180°
        rot = 0.0 if sx > 0 else 180.0
        for tp in PO["tapas_local"]:
            tb_ = _box(tp["x"][0], tp["x"][1], tp["y"][0], tp["y"][1], tp["z"][0], tp["z"][1])
            pts = [tuple(q) for q in PO["pernos_local"] if tp["x"][0] < q[0] < tp["x"][1] and tp["y"][0] < q[1] < tp["y"][1]]
            RSp = (PO.get("pernos") or {}).get("rosca") or {}
            if pts:
                if RSp.get("ciega"):           # rosca ciega desde la cara superior de la tapa (núcleo: porticos.pernos.rosca.prof_taladro)
                    hp_ = float(RSp["prof_taladro"])
                    tb_ = tb_.cut(cq.Workplane("XY").workplane(offset=tp["z"][1] - hp_).pushPoints(pts).circle(PO["d_perno"] / 2).extrude(hp_ + 1))
                else:
                    tb_ = tb_.cut(cq.Workplane("XY").workplane(offset=tp["z"][0] - 1).pushPoints(pts).circle(PO["d_perno"] / 2).extrude(tp["z"][1] - tp["z"][0] + 2))   # rosca M (Ø nominal en el modelo)
            tapas.append(tb_.rotate((0, 0, 0), (0, 0, 1), rot))
        for pr in PB:
            prol.append(_box(pr["x"][0], pr["x"][1], pr["y"][0], pr["y"][1], pr["z"][0], pr["z"][1]).rotate((0, 0, 0), (0, 0, 1), rot))
    # seguidor: perno empotrado en la uña y rodillo; posición de toma (x_eje_toma) a y del pasador del vástago + sentido·y_rel
    for c in D["cilindros"]["antihorario"]:
        sx, dy = c["side"], c["dir"]
        xs = sx * SG["x_eje_toma"]
        ys = c["rodEngage"][1] + dy * SG["y_respecto_pasador_vastago"]
        if SG["perno"].get("z"):                        # núcleo c4e12af: perno hasta la cara superior del rodillo (z del JSON)
            pz0, pz1 = SG["perno"]["z"]
        else:
            pz0 = SG["perno"]["z_cara_sup_una"] - SG["perno"]["empotrado_en_una"]
            pz1 = SG["rodillo"]["z"][1]
        pe_ = _cyl(SG["perno"]["d"] / 2, pz1 - pz0, pz0, xs, ys)
        if RT.get("z") and d_ret:
            za, zb = RT["z"]
            # arandela de tope Ø d_arandela × t sobre el perno y el rodillo; tornillo axial ISO 10642 (núcleo, hipótesis) roscado en el perno
            k_av = 0.62 * d_ret                          # altura de la cabeza ISO 10642 (k ≈ 0,62·d)
            dk = ISO10642_DK_.get(int(d_ret), 2 * d_ret)
            ar_ = _cyl(RT["d_arandela"] / 2, zb - za, za, xs, ys).cut(_cyl(d_ret / 2 + 0.5, zb - za + 2, za - 1, xs, ys))
            aran.append(ar_)
            Lt = 2 * d_ret + (zb - za)
            pe_ = pe_.cut(_cyl(d_ret / 2, 2 * d_ret + 3, pz1 - 2 * d_ret - 3, xs, ys))
            tret.append(_cyl(d_ret / 2, Lt, zb - Lt, xs, ys).union(_cyl(dk / 2, k_av, zb, xs, ys)))
        pern.append(pe_)
        rz0, rz1 = SG["rodillo"]["z"]
        rod.append(_cyl(SG["rodillo"]["d"] / 2, rz1 - rz0, rz0, xs, ys).cut(_cyl(SG["perno"]["d"] / 2, rz1 - rz0 + 2, rz0 - 1, xs, ys)))
    mR = R.get("material") or "42CrMo4+QT (EN 10083-3), Re ≥ %s MPa; canto templado ≥ 55 HRC" % f(R["Fy"])
    mPO = (PO["material"].split(",")[0].strip() + " — PROPUESTO") if "S355" in PO.get("material", "") else "42CrMo4+QT (EN 10083-3) (núcleo: «%s»)" % PO["material"]
    m.add(Part("leva_riel", "ACC", "Riel-leva", f"Pletina e = {f(R['t'])}, contorno del núcleo (toma, bolsillo y rampa en el canto interior; aletas de apoyo), {len(inst['1_antihorario']['pernos'])} agujeros Ø{f(dh)}",
               _compound(rieles), len(rieles), mR, "Oxicorte/plasma CNC desde plancha con sobremetal; canto de leva fresado y templado por inducción; agujeros taladrados", core="cam", color=(0.6, 0.45, 0.25),
               tratamiento="QT; canto templado ≥ 55 HRC", obs="Una por cilindro: se voltea para el otro sentido de giro", num_fijo=ACC_NUM["leva_riel"]))
    m.get("leva_riel").volteable = True
    m.add(Part("leva_pata", "ACC", "Pórtico del riel: pata", f"Plancha {f(PO['patas_local'][0]['x'][1] - PO['patas_local'][0]['x'][0])}×{f(PO['patas_local'][0]['y'][1] - PO['patas_local'][0]['y'][0])}×{f(PO['patas_local'][0]['z'][1] - PO['patas_local'][0]['z'][0])}",
               _compound(patas), len(patas), mPO, "Oxicorte y fresado de caras; soldadura a la prolongación de la bancada y a la tapa", core="cam", color=(0.5, 0.52, 0.55),
               num_fijo=ACC_NUM["leva_pata"]))
    tp0 = PO["tapas_local"][0]
    m.add(Part("leva_tapa", "ACC", "Pórtico del riel: tapa", f"Plancha {f(tp0['x'][1] - tp0['x'][0])}×{f(tp0['y'][1] - tp0['y'][0])}×{f(tp0['z'][1] - tp0['z'][0])}, 2 roscas M{f(PO['d_perno'])}",
               _compound(tapas), len(tapas), mPO, "Oxicorte; caras fresadas; roscas M%s %s tras soldar" % (f(PO["d_perno"]), "ciegas" if ((PO.get("pernos") or {}).get("rosca") or {}).get("ciega") else "pasantes"), core="cam", color=(0.5, 0.52, 0.55),
               num_fijo=ACC_NUM["leva_tapa"]))
    pr0 = PB[0]
    m.add(Part("leva_prolong", "ACC", "Prolongación de la bancada (asiento del pórtico)", f"Plancha {f(pr0['x'][1] - pr0['x'][0])}×{f(pr0['y'][1] - pr0['y'][0])}×{f(pr0['z'][1] - pr0['z'][0])}",
               _compound(prol), len(prol), A572, "Oxicorte/plasma; soldadura a la plancha base a continuación de la bancada", core="cam", color=(0.45, 0.47, 0.5), num_fijo=ACC_NUM["leva_prolong"]))
    m.add(Part("leva_rodillo", "ACC", "Seguidor: rodillo", f"Rodillo Ø{f(SG['rodillo']['d'])}/Ø{f(SG['perno']['d'])}×{f(SG['rodillo']['b'])} templado",
               _compound(rod), len(rod), SG["rodillo"].get("material") or "Acero templado ≥ 55 HRC (núcleo: «rodillo de leva templado»; grado A DEFINIR POR EL CALCULISTA)", "Torneado; temple y rectificado", core="cam", color=(0.3, 0.3, 0.32),
               tratamiento=("Temple total 58–64 HRC; rectificado" if "58" in str(SG["rodillo"].get("material", "")) else "Temple ≥ 55 HRC; rectificado"), num_fijo=ACC_NUM["leva_rodillo"]))
    Lpe = (SG["perno"]["z"][1] - SG["perno"]["z"][0]) if SG["perno"].get("z") else (SG["rodillo"]["z"][1] - SG["perno"]["z_cara_sup_una"] + SG["perno"]["empotrado_en_una"])
    m.add(Part("leva_perno", "ACC", "Seguidor: perno", f"Perno {SG['perno'].get('ajuste') or 'Ø' + f(SG['perno']['d'])} × {f(Lpe)}, empotrado {f(SG['perno']['empotrado_en_una'])} en la uña" + (f"; rosca axial M{fm(d_ret, 0)} para la arandela de tope" if aran else ""),
               _compound(pern), len(pern), propuestas.grado(P["Fy_pp"], SG["perno"]["d"], "barra"), "Barra rectificada; torno horizontal", core="cam", color=(0.3, 0.3, 0.32),
               tratamiento="Bonificado (QT)", num_fijo=ACC_NUM["leva_perno"]))
    if aran:
        m.add(Part("leva_arandela", "ACC", "Seguidor: arandela de tope", f"Disco Ø{f(RT['d_arandela'])} × {f(RT['t_arandela'])}, agujero Ø{fm(d_ret + 1, 0)} (retención axial del rodillo, núcleo)", _compound(aran), len(aran),
                   "S355J2 (EN 10025-2) — PROPUESTO", "Corte y torneado; caras planas", core=None, in_core=False, color=(0.4, 0.4, 0.42), num_fijo=ACC_NUM["leva_arandela"]))
        m.add(Part("leva_tornillo_ret", "ACC", f"Tornillo {RT['tornillo']} (arandela de tope)", f"{RT['tornillo']} × {fm(2 * d_ret + RT['t_arandela'], 0)} cl. 8.8, roscado en el extremo del perno", _compound(tret), len(tret),
                   "ISO 898-1 cl. 8.8", "Comercial", in_core=False, comercial=True, catalogo=f"{RT['tornillo']} (código de catálogo: A DEFINIR POR CATÁLOGO)", color=(0.3, 0.3, 0.32), num_fijo=ACC_NUM["leva_tornillo_ret"]))
    # pernos riel–pórtico (comerciales): roscados en la tapa del pórtico
    d_b = PO["d_perno"]
    t_tapa = tp0["z"][1] - tp0["z"][0]
    m_L = __import__("re").search(r"M\d+\s*[×x]\s*(\d+)", str((PO.get("pernos") or {}).get("norma", "")))
    Lr = int(m_L.group(1)) if m_L else max(L for L in (40, 45, 50, 55, 60) if L <= R["t"] + t_tapa - 1.0)
    bl = []
    for k in ("1_antihorario", "2_antihorario"):
        for (x, y) in inst[k]["pernos"]:
            bl.append(_cyl(1.5 * d_b / 2, d_b, R["z"][1], x, y).union(_cyl(d_b / 2, Lr, R["z"][1] - Lr, x, y)))
    m.add(Part("leva_pernos", "ACC", f"Perno ISO 4762 M{f(d_b)}×{Lr} cl. 10.9 (riel–pórtico)", f"Perno ISO 4762 M{f(d_b)}×{Lr} cl. 10.9 roscado en la tapa del pórtico", _compound(bl), len(bl),
               "Perno ISO 898-1 cl. 10.9", "Comercial", in_core=False, comercial=True, catalogo=f"ISO 4762 M{f(d_b)}×{Lr} cl. 10.9 (código de catálogo: A DEFINIR POR CATÁLOGO)", color=(0.3, 0.3, 0.32),
               num_fijo=19))
    m.info["perno_riel_L"] = Lr
    for k_ in ("leva_pata", "leva_tapa", "leva_prolong"):
        m.get(k_).libre = True
        m.get(k_).volteable = True
    return dict(ranura=F["ranura_tapa_patin"], seguidor=SG)


def ranura_patin(g, D):
    """Cortadores de la ranura de la tapa del patín (guía del perno del seguidor) en la posición del sentido antihorario."""
    F = g.FLG
    rn = F["ranura_tapa_patin"]
    out = []
    for c in D["cilindros"]["antihorario"]:
        sx, dy = c["side"], c["dir"]
        ys = c["rodEngage"][1] + dy * rn["y_respecto_pasador_vastago"]
        x0, x1 = sorted((sx * rn["x"][0], sx * rn["x"][1]))
        w = rn["ancho"]
        # extremos redondeados (ranura de fresa Ø ancho)
        xa, xb = x0 + w / 2, x1 - w / 2
        sl = _box(xa, xb, ys - w / 2, ys + w / 2, g.pk_top - 1, g.KG["shoeTop"] + 1).union(_cyl(w / 2, g.KG["shoeTop"] - g.pk_top + 2, g.pk_top - 1, xa, ys)).union(_cyl(w / 2, g.KG["shoeTop"] - g.pk_top + 2, g.pk_top - 1, xb, ys))
        out.append(sl)
    return out
