"""Brechas con el cálculo, despiece CSV/XLSX, lista de verificación del revisor e informe del paquete."""
import csv, math, sys, pathlib, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from geom import *
import lista


def vol_hub(g):
    """Longitud de arranque del buje guiado en el cubo: el buje parte en z_bush0; el cubo tiene su alesaje desde el techo del rebaje (núcleo: hPl + hHub)."""
    z_bore = g.z_techo if g.rebaje else g.z0 + g.tbo
    return max(0.0, min(g.P["L_bush"], g.z_bush0 + g.P["L_bush"] - max(z_bore, g.z_bush0)))


def brechas(ctx, rep):
    """Brechas que SIGUEN abiertas con el núcleo actual. Lo que el núcleo ya resuelve (R_i, rebaje con holguras, geometría de topes, tiempo por vuelta) no es brecha."""
    g, P, DV, D = ctx.g, ctx.P, ctx.DV, ctx.D
    G_ = []

    def add(tema, desc, decision):
        G_.append(dict(id=f"B-{len(G_) + 1:02d}", tema=tema, desc=desc, decision=decision))
    tr = DV["tRev"]
    if tr > P["t_vuelta_obj"] + 1e-9:
        add("Tiempo por vuelta", f"D['derivados'].tRev = {fm(tr, 1)} min supera el objetivo de {fm(P['t_vuelta_obj'], 0)} min (Q_pump = {fm(P['Q_pump'], 1)} L/min, Q_ret = {fm(P['Q_ret'], 0)}).", "Aumentar el caudal de bomba o revisar el objetivo.")
    if g.opt and g.removable:
        add("Posición, torque y largo de tornillos de posición", f"Adoptado por el mandante: 2 por sector. El núcleo fija solo d_tor = M{fm(P['d_tor'], 0)} y verifica la cabeza; la posición radial (S01), el largo (S11) y el torque no están definidos.", "Confirmar posición y largo; definir torque (ISO 898-1 / VDI 2230).")
    if g.opt == 2:
        add("Opción B sin engrase", "El núcleo no define ranuras ni graseras para la opción B (UHMW sobre inox «con grasa limpia»); no se dibujan.", "Definir si B lleva engrase y su geometría.")
    if g.wood:
        ab, bol = wood_residual(ctx)
        add("Cubierta de madera: residual de masa fuera del núcleo", f"El anillo de acero (pletina {fm(P['t_ring'], 0)}×{fm(P['t_wood'], 0)}, {fm(ctx.M['ring'], 1)} kg) ya está en el núcleo y en m.total (madera {fm(ctx.M['wood'], 1)} kg dentro del anillo). El modelo 3D descuenta además la abertura central Ø{fm(g.cb_D, 0)} de la tapa de inspección ({fm(ab, 1)} kg) y {g.N_pin} bolsillos de perno/arandela ({fm(bol, 1)} kg) que el núcleo no resta: residual {fm(ab + bol, 1)} kg, conservador en el núcleo.",
            "Informativo: aceptar la diferencia o descontarla en el núcleo. Disposición de tablones (ancho 200 mm) en MAD-001; fijación PROPUESTA (confirmar).")
    ev = vol_hub(g)
    if g.boss and ev < P["L_bush"] - 1e-6:
        add("Buje parcialmente sin guía en el cubo", f"El buje arranca en z = {fm(g.z_bush0, 0)} y el alesaje del cubo (Ø{fm(g.d_bush, 0)} H7) empieza en z = {fm(g.z_techo if g.rebaje else g.z0 + g.tbo, 0)}: engrane {fm(ev, 0)} de {fm(P['L_bush'], 0)} mm (con rebaje de {fm(g.h_rebaje, 0)} < t_bot, el agujero de la plancha inferior es pasante).", "Verificar la presión del buje con el engrane real o subir el buje.")
    add("Izaje de la mesa", "El cálculo solo define las 4 orejas de la base; no hay puntos de izaje de la mesa (los cáncamos M30 de la Rev. B anterior sobre plancha de 20 mm no engranan la profundidad exigible).", "A DEFINIR: orejas o cáncamos verificados para la mesa.")
    add("Retención axial del pivote", "El núcleo verifica asiento y flexión, no la extracción axial del pivote (zona p6 calada H7/p6, sin soldadura).", "A DEFINIR: tope inferior, anillo o interferencia verificada.")
    add("Torque de pernos y tornillos", "El núcleo no entrega torques (M10 de tapas, tornillos de posición y pernos del accionamiento; los pasadores de empuje van soldados, sin perno).", "Torques PROPUESTOS en GEN-008 (ISO 898-1, VDI 2230 simplificado): A CONFIRMAR POR EL CALCULISTA.")
    add("Tamaño de soldaduras sin parámetro", ("Marco, esquinas y orejas de ménsula" if g.modo == 1 else ("Marco y esquinas del marco" if (g.FPV or {}).get("soporte_E", {}).get("juntas") else "Marco, esquinas del marco y esquinas del cajón del ojal E")) + " no tienen tamaño en P; se adopta " + ("un filete ≥ el mínimo AWS D1.1:2020 Tabla 7.7 / AISC 360-22 Tabla J2.4 por la parte más delgada (procesos de bajo hidrógeno)" if g.opt == 4 else "el mínimo AWS D1.1:2020 Tabla 7.7 por la parte más gruesa") + ". Sí son parámetro (y el núcleo verifica mínimo y máximo): w_collar, w_ear, w_tope, w_br, w_web, w_bed_f.", "CONFIRMAR o parametrizar tamaños y END de las soldaduras sin parámetro.")
    if g.opt != 4:                       # TT300-BX rev. 9c: §J2.2b no aplica a los filetes en T al pie de almas y nervios (no van a lo largo de un borde)
     add("Filetes máximos AISC J2.2b de almas y nervios", f"Almas y nervios de la mesa: w_web = {fm(P['w_web'], 0)} sobre t = {fm(P['t_web'], 0)} superan el máximo de borde t − 2 = {fm(P['t_web'] - 2, 0)} mm que aplica el núcleo (AISC J2.2b) salvo que el cateto se justifique como built-up (el cordón no queda en el borde del alma). Nota para el calculista: la cláusula J2.2b literal permite w = t para bordes de t < 6,35 mm (aquí 6 mm); el criterio t − 2 es el conservador del núcleo. El núcleo exige el mínimo (fila «Filete mínimo almas/nervios–planchas», 6 mm) pero no tiene fila de máximo para esta unión.",
        "PENDIENTE DEL CALCULISTA: concluir si el cateto z6 se acepta como built-up o se reduce a z4 (con verificación de la soldadura alma/nervio–plancha del núcleo) / se espesa el alma.")
    for v in D["verificaciones"]:
        if v["estado"] == "warn":
            if v["nombre"].startswith("Soldadura mejillas–base"):
                add("Advertencia del núcleo aceptada: soldadura mejillas–base", f"«{v['nombre']}»: FU {fm(v['fu'], 3)} (demanda {fm(v['dem'], 1)} / capacidad {fm(v['cap'], 1)} MPa) en banda «warn» con w_br = {fm(P['w_br'], 0)} (mínimo AWS D1.1:2020 Tabla 7.7 = {fm(g.fila('Filete mínimo mejillas–base')['dem'], 0) if g.fila('Filete mínimo mejillas–base') else '—'} mm; máximo AISC J2.2b = t_ch − 2 = {fm(P['t_ch'] - 2, 0)} mm, ya en el tope).",
                    "ACEPTADA POR EL MANDANTE como advertencia (no se aumenta el filete: w_br ya está cerca del máximo AISC J2.2b). Dejar registro en la aprobación.")
            elif v["nombre"].startswith("Flexión en la boca del patín"):
                add("Advertencia del núcleo aceptada: flexión de la uña en la boca del patín", f"«{v['nombre']}»: FU {fm(v['fu'], 3)} (demanda {fm(v['dem'], 1)} / capacidad {fm(v['cap'], 1)} {v['unidad']}) con Fy_dog = {fm(P['Fy_dog'], 0)} MPa (34CrNiMo6+QT, EN 10083-3, 40 < t ≤ 100 mm) y Nd = 3,0 (ASME BTH-1 §3-2.3).",
                    "ACEPTADA POR EL MANDANTE el 07-11-2026 como advertencia (FU ≤ 1,0; se relaja solo para esta fila el criterio interno FU ≤ 0,90). Dejar registro en la aprobación.")
            else:
                add("Advertencia del núcleo (banda «warn»)", f"«{v['nombre']}»: FU {fm(v['fu'], 3)} (demanda {fm(v['dem'], 1)} / capacidad {fm(v['cap'], 1)} {v['unidad']}).", "A DECIDIR POR EL MANDANTE: aceptar la advertencia o reforzar la pieza.")
    for v in D["verificaciones"]:
        if v["estado"] == "pend":
            add("Pendiente declarado por el núcleo", v["nombre"], "Atender en fabricación/aprobación según el texto del núcleo.")
    if g.opt == 3 and ctx.m.info.get("n_plugs"):
        add("Tapones de grafito: patrón realizable frente a f_g del núcleo", plug_txt(ctx),
            "A DECIDIR POR EL MANDANTE: densificar el patrón (paso o zonas de exclusión) o que el núcleo use la cantidad real de tapones; el efecto sobre la presión del bronce es conservador, sobre la lubricación no.")
    if g.modo == 1:
        add("Diferencias de fórmula del patín", "La masa del patín del núcleo difiere del modelo (alojamiento abierto por la cara superior y cuello de la lengüeta): −0,3 % en la pieza.", "Informativo (dentro de tolerancia).")
    for txt in (rep or {}).get("conflictos_nucleo", []):
        add("CONFLICTO GEOMÉTRICO DEL NÚCLEO (requiere núcleo)", txt, "A DECIDIR POR EL CALCULISTA: corregir la geometría en el núcleo; las láminas afectadas quedan RETENIDAS (no fabricar) hasta su corrección.")
    pv = (ctx.m.info.get("conflictos_ids") or {}).get("plancha_E")
    if pv:
        add("REQUIERE NÚCLEO: plancha base bajo el soporte del ojal E (verificación no cumplida)", pv["texto"],
            "A DECIDIR POR EL MANDANTE Y EL CALCULISTA: anclaje a la losa o rediseño de la base (en estudio). BAS-001, BAS-012 y CON-007 quedan RETENIDAS hasta la solución.")
    for x in ((ctx.D.get("verdict") or {}).get("limitaciones_uso") or []):
        add("Limitación de uso del núcleo", x.get("texto", "") + " Motivo: " + x.get("motivo", "") + " Referencia: " + x.get("referencia", ""), "Figura en GEN-001 (notas generales) y en el instructivo (paso 9, operación); trasladar al manual de operación y a una placa junto al mando.")
    for tema, desc, dec in requiere_nucleo(ctx):
        add(tema, desc, dec)
    add("Cilindro comercial", f"Largo ojal–ojal L0 = {fm(P['L0'], 0)} mm y masa {fm(P['m_cyl'], 0)} kg son supuestos del núcleo; el modelo 3D usa la geometría de extremos del núcleo.", "Confirmar con el proveedor del cilindro.")
    RTp_ = (((getattr(g, "bx", None) or {}).get("pastillas") or {}).get("retencion")) if g.opt == 4 else None
    if isinstance(RTp_, dict):           # TT300-BX rev. 9l (Rev. M, decisión del mandante 03-12-2026): pastillas sin tornillo
        add("Rev. M: pastillas de UHMW sin tornillo (decisión del mandante 03-12-2026)",
            "Textual: «los pernos en los UHMW, son necesarios, considerando que van literalmente encajados dentro del perfil de acero en rigor no son necesarios. Van a presión. Necesito que los elimines de los planos.» "
            f"Retención por cautividad geométrica: encaje {fm(float(RTp_.get('encaje', 0)), 0)} mm en el portador, elevación libre máx. {fm(float(RTp_.get('elevacion_libre_max', 0)), 2)} mm, encaje remanente {fm(float(RTp_.get('encaje_remanente', 0)), 2)} mm; "
            f"holgura radial en frío {fm(float(RTp_.get('holgura_radial_frio', 0)), 2)} mm (la pared del agujero toma el arrastre). Sin tornillos ni roscas ciegas en la base.",
            "Adoptado por el mandante (03-12-2026). CONFIRMAR CON EL PROVEEDOR DEL UHMW el ajuste a presión para el montaje y el manejo; en transporte con el equipo volcado o sin la mesa las pastillas no quedan retenidas.")
    TPb_ = ((((getattr(g, "bx", None) or {}).get("mesa") or {}).get("soldaduras") or {}).get("topologia")) if g.opt == 4 else None
    CRb_ = ((((getattr(g, "bx", None) or {}).get("mesa") or {}).get("soldaduras") or {}).get("cierre")) if g.opt == 4 else None
    if TPb_ and CRb_ and CRb_.get("sin_ranuras"):      # TT300-BX rev. 9j (Rev. K, decisión del mandante 02-12-2026)
        AL_, ZC_ = CRb_.get("alcance") or {}, CRb_.get("zona_cubo") or {}
        add("Rev. K: mesa sin ranuras (decisión del mandante 02-12-2026)", "Textual: «Es un sandwich de elementos soldados: Base de 22mm con atiesadores de manera radial, se sueldan por ambos lados. Luego se pone la plancha superior de 22mm, se mete el brazo de un trabajador por el perímetro "
            "y se sueldan atiesadores con plancha superior por ambos lados. Luego se ponen las planchas rectas alrededor de distintos diámetros, los cuales se sueldan desde el exterior, queda soldadura por un lado.» «A3 se mantiene cilindrado, acepto lo del cubo». Implementado como: " + " ".join(TPb_.get("supuestos") or []),
            "Adoptado por el mandante (02-12-2026). Sin ranuras J18 en ninguna plancha.")
        add("Rev. K: alcance del brazo del soldador por el perímetro", f"Filetes J15s nervio–plancha superior desde R{fm(float(AL_.get('r', 300)), 0)}: canal entre nervios de {fm(float(AL_.get('canal', 0)), 0)} mm de ancho y {fm(float(AL_.get('alto', 166)), 0)} mm de alto, a {fm(float(AL_.get('profundidad', 0)), 0)} mm del borde (criterios del proyecto: ≥ {fm(float(AL_.get('canal_min', 120)), 0)} mm y ≤ {fm(float(AL_.get('alcance_max', 700)), 0)} mm).",
            "VERIFICAR EN MAQUETA antes de producción (2 nervios y tramo de plancha superior, 700 mm de profundidad): alcance, posición del soldador y sanidad (macroataque); si no se alcanza, el inicio de J15s se corre hacia afuera y se recalcula la zona sin soldar.")
        add("Rev. K: zona del cubo sin soldar a la plancha superior", f"R{fm(float(ZC_.get('r0', 155)), 0)}–R{fm(float(ZC_.get('r1', 300)), 0)}: corte ∫q = {fm(float(ZC_.get('F_nervio', 0)) / 1e3, 2)} kN por nervio (con e), sumado a los filetes J15s de la zona A1–A2 (q_eq = {fm(float(ZC_.get('q_eq', 0)), 0)} N/mm) y al disco central por J19 (σ ≈ {fm(float(ZC_.get('sigma_J19', 0)), 1)} MPa).",
            "Aceptado por el mandante (02-12-2026); verificado en las filas BX «Zona del cubo …».")
        add("Rev. K: filetes por un lado en tramos rectos y cilindro (J14, J14c)", "Uniones en T con filete por un solo lado (cara exterior): la carga vertical pasa por contacto de los cantos y el filete solo toma el corte horizontal.",
            "Separación de armado ≤ 1 mm obligatoria; ISO 5817-C; VT con espejo/boroscopio. Verificar en la edición vigente de AWS D1.1 la restricción de filetes por un lado en uniones en T con giro alrededor de la raíz.")
        add("Rev. K: FEA con almas anulares frente a tramos rectos", f"El FEA de la placa del núcleo apoya la mesa en anillos a R de A1/A2; los tramos rectos quedan a ≤ {fm(max(float(c['flecha']) for c in TPb_['cuerdas']), 1)} mm hacia adentro en el centro del vano.",
            "PENDIENTE DEL CALCULISTA: aceptar la aproximación (diferencia de radio ≤ flecha) o modelar las cuerdas en el FEA.")
    elif TPb_:                             # TT300-BX rev. 9i (Rev. J, cambio del mandante 01-12-2026): supuestos de la interpretación y conflictos abiertos
        add("Rev. J: interpretación del cambio del mandante (01-12-2026)", "Textual: «necesito que los rayos rojos (nervios radiales) sea una pieza continua … la placa de 22mm inferior del disco y la placa de 22mm superior del disco se suelde directo a los atiesadores (sin realizarle destajes a la placa superior) "
            "ya que se soldará por los costados laterales. Y los azules (almas A1 R300 y A2 R590) sean tramos rectos que se suelden por el interior. El anillo más externo (A3 R840), ese será una placa cilindrada.» Interpretado como: " + " ".join(TPb_.get("supuestos") or []),
            "CONFIRMAR CON EL MANDANTE: (1) plancha superior = base del armado con filetes por ambos costados y sin ranuras; (2) cierre por la inferior con ranuras J18 verticales desde afuera; (3) A3 de 8 mm cilindrada (respuesta del mandante: «8 mm, como hoy»).")
        add("Rev. J: FEA con almas anulares frente a tramos rectos", f"El FEA de la placa del núcleo apoya la mesa en anillos a R de A1/A2; los tramos rectos quedan a ≤ {fm(max(float(c['flecha']) for c in TPb_['cuerdas']), 1)} mm hacia adentro en el centro del vano.",
            "PENDIENTE DEL CALCULISTA: aceptar la aproximación (diferencia de radio ≤ flecha) o modelar las cuerdas en el FEA.")
        import hojas_base as HB_
        C_ = HB_.conflictos_j18_lamina(ctx)
        if C_ and (C_["n_tapones"] or C_["n_junta"] or C_["n_costura_int"]):
            add("Rev. J: ranuras J18 bajo la lámina inoxidable de la interfaz", f"{C_['n_tapones']} tapones Ø{fm(C_['d_tapon'], 0)} solapan ranuras (" + "; ".join(f"{n}: {k}, máx. {fm(v, 1)} mm" for n, k, v in C_["tapones"]) + f"); junta de paneles y = 0 sobre {C_['n_junta']} ranuras; costura interior R{fm(C_['R_costura_int'], 0)} sobre {C_['n_costura_int']} ranuras del cubo.",
                "PENDIENTE DEL CALCULISTA: aceptar tapones, junta y costura sobre la J18 llena y esmerilada a ras (MT local antes de la lámina) o desplazar los tapones afectados (separación ≥ 4·Ø); la cara de apoyo se planea después (planitud 0,20).")
        add("Rev. J: ranura J18 sin respaldo en la plancha inferior (WPS por ensayo)", f"Las {int(((g.bx.get('mesa') or {}).get('soldaduras') or {}).get('ranuras', {}).get('n_total', 0))} ranuras de cierre pasan a la cara de apoyo de la interfaz: la calidad de la raíz y el esmerilado a ras condicionan la planitud y el apoyo de la lámina.",
            "Calificar la WPS por ensayo (AWS D1.1:2020 cl. 6, PQR con macroataque) antes de producción; MT 100 % y planitud 0,20 después del planeado.")
    return G_


def requiere_nucleo(ctx):
    """Datos que el dibujo necesita para fabricar y que el JSON del núcleo no entrega (o entrega de forma inconsistente): (tema, descripción, decisión)."""
    g, P, M = ctx.g, ctx.P, ctx.M
    R = []
    RN = "REQUIERE NÚCLEO"
    I = ctx.m.info.get("refuerzo")
    if I:
        pI = ctx.m.get("refuerzo")
        m_ref = I.get("masa_plancha", I.get("masa"))
        import refuerzo3d
        m3_ = pI.mass_unit + refuerzo3d.vol_bisel(I) * pI.rho       # el cordón J-R3 llena el bisel: el núcleo cuenta la plancha llena
        dif_ = (m3_ / m_ref - 1) * 100 if m_ref else float("inf")
        if abs(dif_) > 0.5:
            R.append((f"{RN}: masa del refuerzo de esquina", f"Masa del núcleo {fm(m_ref, 1)} kg por refuerzo; el sólido 3D (plancha con los agujeros vacíos sobre el relleno de los tapones, más el bisel lleno por J-R3) da {fm(m3_, 1)} kg ({fm(dif_, 2)} %), fuera de ±0,5 %.",
                      "Revisar la masa del refuerzo exportada por el núcleo."))
        if (I.get("fu_max") or 0) > 0.9:
            R.append(("ADVERTENCIA DEL NÚCLEO: refuerzo de esquina", f"FU máx. {fm(I['fu_max'], 3)} > 0,90 (objetivo interno; límite 1,0) con el refuerzo de {fm(I['t_d'], 0)} mm sobre la base de {fm(g.tb, 0)} mm "
                      f"(cara a z = {fm(I['t'], 0)}){' sin atiesador' if not (I.get('atiesadores') or {}).get('por_esquina') else ''}: el núcleo lo acepta con aviso (≤ 1).",
                      "PENDIENTE DE ACEPTACIÓN DEL MANDANTE (excepción documentada en el registro del núcleo). Las láminas se emiten para revisión con esta salvedad."))
    PE_ = ctx.m.info.get("pasadores_empuje")
    if PE_ and PE_.get("union"):
        R.append(("Pasadores de empuje soldados: WPS por ensayo", f"El núcleo exige WPS calificada por ensayo para {PE_['material'].split(';')[0]} (no precalificado, AWS D1.1:2020 Tabla 5.3) y precalentamiento del orden de 250–300 °C; "
                  "el dibujo no puede fijar los parámetros de la WPS.", "El fabricante califica el PQR (dureza ZAC ≤ 350 HV10) antes de soldar los pasadores (GEN-007, GEN-012)."))
    if g.modo == 2:
        F = g.FPV
        S, PL = F["soporte_E"], F["placas_leva"]
        t, L = S["t_pared"], S["lado"]
        if PL.get("revestimiento"):
            # familias 3/4 del núcleo: placa de respaldo con revestimiento en el canto (inox–inox o bronce) y zapata; el JSON no trae su geometría
            Rv, Z = PL["revestimiento"], PL.get("zapata") or {}
            R.append((f"{RN}: revestimiento del canto de la placa-guía", f"El núcleo declara la placa-guía con revestimiento «{Rv.get('material', '—')}» de {fm(Rv.get('t', 0), 0)} mm en el canto"
                      + (f" y zapata {fm(Z.get('largo', 0), 0)} × {fm(Z.get('alto', 0), 0)} mm" if Z else "") + " (familia " + str(PL.get("familia")) + "), pero no exporta su contorno, su fijación ni su "
                      "ubicación a lo largo del canto: el modelo 3D y las láminas dibujan la placa de respaldo sin el revestimiento (masa de las placas-leva por debajo del núcleo).",
                      "Exportar la geometría del revestimiento y de la zapata (contorno, tramo del canto, fijación) para dibujarlos."))
        if not S.get("piezas"):
            R.append((f"{RN}: piezas del soporte del ojal E", "El JSON no trae soporte_E.piezas (polígonos de paredes, muñones y tapas).", "Exportar la geometría del soporte abierto."))
        if not S.get("juntas"):
            R.append((f"{RN}: uniones del soporte del ojal E", "El JSON no trae soporte_E.juntas (tipo, tamaño y verificación).", "Exportar las juntas del soporte."))
        import contorno as _ct
        ins1 = PL["instancias"]["1_antihorario"]
        geo_ = _ct.geometrico(_ct.leer(ins1))
        if g.tb < 1.0 * PL["pernos"]["d"]:
            R.append((f"{RN}: tornillos de las placas-guía", f"M{fm(PL['pernos']['d'], 0)} roscados en la base de {fm(g.tb, 0)} mm: engrane menor que 1,0·d.", "Verificar el arranque de la rosca."))
        if not (PL.get("pasadores_posicion") or {}).get("largo"):
            R.append((f"{RN}: largo de los pasadores de posición", f"El núcleo da ISO 8734 Ø{fm((PL.get('pasadores_posicion') or {}).get('d', 0), 0)} m6 sin largo: se dibuja {fm(ctx.m.info.get('placa_pas_L', 0), 0)} (placa + base − 3 mm, supuesto S25).", "Confirmar el largo."))
        if not geo_:
            R.append((f"{RN}: perfil de la placa-leva", "El JSON no trae segmentos geométricos: contorno poligonal provisional, lámina ACC-017 RETENIDA.", "Exportar segmentos_contorno."))
        if "S355" in PL["material"]:
            R.append((f"{RN}: canto templado de la placa-leva", f"Material del núcleo: «{PL['material']}». El S355J2 no alcanza 55 HRC.", "Definir el inserto o el material templable de la placa."))
        if not ((getattr(g, "bx", None) or {}).get("buje_Q")):   # TT300-BX rev. 9: sin temple en el bloque, el pasador Q, la placa ni los pasadores de empuje
          R.append((f"{RN}: profundidad de temple (modo pivotado)", "El núcleo no entrega la fila «Profundidad mínima de temple» en el modo pivotado: cara del bloque-uña, extremo inferior del pasador Q, canto de la placa-leva y franja de los pasadores de empuje quedan con profundidad A DEFINIR.", "Agregar la fila al núcleo."))
        R.append((f"{RN}: ajuste y retención de los pasadores E y Q", f"El núcleo da H9/f8 para E; para Q solo el agujero Ø{fm(F['bloque_una']['agujero_Q'], 0)}. Se adopta H9/f8 también para Q (PROPUESTA) y retención axial por placa y tornillo de catálogo (PROPUESTA, como en el modo guiado).", "Confirmar el ajuste de Q y la retención axial de E y Q."))
        R.append((f"{RN}: ojal del vástago para el pasador Q", f"Ø exterior y cuello del ojal del vástago para Q Ø{fm(F['pasador_Q']['d'], 0)}: el modelo usa pared {fm(17.5, 1)} mm (Ø{fm(F['pasador_Q']['d'] + 35, 0)}) dentro de la horquilla R{fm(F['bloque_una']['horquilla']['R_cubo'], 0)}; el núcleo solo pide «Ø ojal ≥ d_Q».", "Confirmar con el proveedor del cilindro (supuesto S21)."))
    if g.modo == 1 and g.FLG:
        F = g.FLG
        SG, RN_ = F["seguidor"], F["ranura_tapa_patin"]
        if not SG["perno"].get("z") or not SG.get("retencion"):
            R.append((f"{RN}: largo del perno y retención del rodillo", f"seguidor.perno sin cotas z o sin retención axial del rodillo.", "Exportar perno.z y seguidor.retencion."))
        RT_ = SG.get("retencion") or {}
        if RT_.get("tornillo") and "10642" in RT_["tornillo"]:
            import re as _re
            md_ = _re.search(r"M(\d+)", RT_["tornillo"])
            if md_ and 0.62 * float(md_.group(1)) > float(RT_.get("t_arandela", 0)):
                R.append((f"{RN}: tornillo de la arandela de tope del seguidor", f"{RT_['tornillo']}: la cabeza avellanada (k ≈ {fm(0.62 * float(md_.group(1)), 1)} mm, Ø{fm(2 * float(md_.group(1)), 0)}) no cabe en la arandela de {fm(RT_['t_arandela'], 0)} mm; "
                          f"se dibuja la cabeza sobre la arandela (envolvente) y su largo M{md_.group(1)} × {fm(2 * float(md_.group(1)) + RT_['t_arandela'], 0)} (PROPUESTA). Verificar la holgura bajo el riel y la mesa.", "Definir el tornillo (o el espesor de la arandela) y su largo."))
        if not RN_.get("ajuste"):
            R.append((f"{RN}: ranura de la tapa del patín", f"Ancho {fm(RN_['ancho'], 0)} mm sin ajuste definido para el perno Ø{fm(SG['perno']['d'], 0)}.", "Definir el ajuste."))
        if not (F["porticos"].get("pernos") or {}).get("rosca"):
            R.append((f"{RN}: pernos riel–pórtico", f"M{fm(F['porticos']['d_perno'], 0)} sin rosca definida en la tapa del pórtico.", "Exportar porticos.pernos.rosca."))
        if F["porticos"].get("filete_pata_tapa") is None or not F.get("prolongacion_soldadura"):
            R.append((f"{RN}: soldaduras del pórtico sin tamaño", "Pata–tapa del pórtico o prolongación de la bancada–base sin tamaño de filete en el núcleo.", "Exportar los filetes."))
        if "42CrMo4" in F["porticos"].get("material", "").split("(")[0] and "S355" not in F["porticos"].get("material", ""):
            R.append((f"{RN}: soldadura del 42CrMo4+QT", "Patas y tapas del pórtico en 42CrMo4+QT soldadas: no es metal base precalificado AWS D1.1:2020 (Tabla 5.3).", "Confirmar el material soldable de patas y tapas."))
        if not (SG.get("rodillo") or {}).get("material"):
            R.append((f"{RN}: material del rodillo del seguidor", "El núcleo indica «rodillo de leva templado» sin grado de acero.", "Definir el grado del rodillo."))
    if g.opt == 1 and not g.removable and isinstance(g.I.get("tornillos"), dict):
        TA = g.I["tornillos"]
        if (TA.get("rosca") or {}).get("pasante", True) and not (TA.get("rosca") or {}).get("ciega"):
            R.append((f"{RN}: roscas de los tornillos AF2", f"Rosca de los tornillos AF2 sin pieza ni profundidad definidas (R{fm(TA['r'], 0)}).", "Exportar rosca.pieza, ciega y profundidades."))
    return R


def cortes_control(ctx):
    """Control de masa de las piezas de la interfaz, por pieza, con los cortes que entrega el núcleo (interfazGeom.cortes: junta, muesca, chaflán, masa bruta,
    descontada y neta). La masa neta es la que el núcleo suma a m.total; aquí se compara con la masa de las piezas del modelo 3D. Sin fórmulas propias."""
    g, m = ctx.g, ctx.m
    rows = []
    for c in g.IG.get("cortes", []):
        k = c["n"] * c["capas"]
        kgv = lambda V: c["rho"] * V * k
        ids = {"disc0": ["int_disco_base"] + (["int_disco_mesa"] if c["capas"] == 2 else []), "disc1": ["int_disco_mesa"], "uhmw": ["int_uhmw"], "bz0": ["int_bronce", "int_tapones"], "bz1": ["int_cara"]}.get(c["id"], [])
        m3 = sum(m.get(x).mass_total for x in ids if m.get(x))
        rows.append(dict(id=c["id"], pieza=c["pieza"], k=k, t=c["t"], j=c["j"], strip=c["strip"], jun=kgv(c["V_junta"]), mue=kgv(c["V_muesca"]), cha=kgv(c["V_chaflan"]),
                         bruta=c["m_bruta"], desc=c["m_desc"], neta=c["m_neta"], m3d=m3, res=m3 - c["m_neta"], res_pct=(m3 - c["m_neta"]) / c["m_neta"] * 100 if c["m_neta"] else 0.0))
    return rows


def residual_txt(ctx, grupo):
    """Qué no descuenta el núcleo en cada grupo (explica el residual 3D − núcleo; no se compensa con fórmulas)."""
    g, P = ctx.g, ctx.P
    if grupo == "ss" and g.opt == 4 and int((g.bx["disco"].get("modo") or 0)) == 1:
        return f"agujeros Ø{fm(g.bx['disco']['tapones']['d'], 0)} de los {g.bx['disco']['tapones']['n']} tapones de la lámina (el núcleo calcula la lámina llena; el aporte es soldadura)"
    if grupo == "ss" and g.opt == 4:
        return f"avellanados de los {g.bx['disco']['tornillos']['n']} tornillos del disco (el núcleo calcula el disco lleno)"
    if grupo == "ss" and g.opt and not g.removable:
        jk = g.n_sec * g.junta("disc") * (g.Ro - g.Ri) * (g.I["tss"] + g.I["tss2"]) * RHO_SS
        return (f"fijación pegada: el núcleo calcula discos completos (sin juntas ni muescas), el modelo 3D conserva {g.n_sec} sectores con junta de {fm(g.junta('disc'), 1)} mm ({fm(jk, 1)} kg) "
                "y además las ranuras de engrase y los taladros de las graseras (el resto del residual)")
    if grupo == "ss":
        return "ranuras de engrase, agujeros avellanados de los tornillos de posición y taladros de las graseras (el núcleo solo descuenta juntas, muescas y chaflanes)"
    if grupo == "bz":
        return "tapones de grafito, ranuras de engrase, tornillos de posición y taladros de las graseras. " + plug_txt(ctx)
    if grupo == "uhmw":
        return "redondeos y tolerancias de corte de los sectores de lámina"
    if grupo == "wood":
        return "abertura central Ø%s de la tapa de inspección (el núcleo usa Ø%s) y %d bolsillos de perno y arandela Ø%s×31 (el núcleo calcula el anulo completo)" % (fm(g.cb_D, 0), fm(g.hole_top, 0), g.N_pin, fm(g.washer_D + 4, 0))
    if grupo == "shoes":
        return "alojamiento abierto por la cara superior y cuello de la lengüeta del patín (fórmula del núcleo frente a la geometría)"
    if grupo == "mesa":
        return "rebaje del cubo, agujeros de pasadores y empalmes (fórmula del núcleo)"
    I = ctx.m.info.get("refuerzo")
    if grupo == "base":
        return "agujero del pivote, redondeos y chaflanes de las orejas (fórmula del núcleo)"
    if grupo == "brackets" and I:
        return ("el refuerzo de esquina figura como plancha con los agujeros vacíos sobre el relleno de los tapones (igual que el núcleo), cortada con el bisel de la PJP; "
                "la comparación suma el metal de aporte que llena los biseles (J-R3), porque el núcleo cuenta la plancha llena; los filetes no se modelan")
    if grupo == "dogs" and g.modo == 2 and (g.FPV.get("bloque_una") or {}).get("contorno") and ctx.m.get("bloque_una"):
        BU, F = g.FPV["bloque_una"], g.FPV
        hq = BU["horquilla"]
        m3 = ctx.m.get("bloque_una").mass_unit
        k_hole = math.pi / 4 * BU["agujero_Q"] ** 2 * (BU["h"] - hq["ranura_ojal"]) * RHO
        k_slot_n = hq["ranura_ojal"] * 2 * hq["R_cubo"] ** 2 * RHO
        k_slot_3 = RHO * BU["h"] * BU["garra"]["area_planta"] - k_hole - m3
        return (f"bloque-uña con garra: el núcleo (bloque_una.masa_bloque = {fm(BU['masa_bloque'], 2)} kg) toma ρ·h·área de la planta ({fm(BU['garra']['area_planta'], 0)} mm², igual a la del modelo) "
                f"menos la horquilla como rectángulo 2·R_cubo² × ranura ({fm(k_slot_n, 2)} kg) y NO descuenta el agujero Ø{fm(BU['agujero_Q'], 0)} H9 de las mejillas ({fm(k_hole, 2)} kg); "
                f"el modelo abre la horquilla en R{fm(hq['R_cubo'] + 1, 0)} alrededor de Q y hacia atrás para el giro del ojal ({fm(k_slot_3, 2)} kg). "
                f"Bloque del modelo {fm(m3, 2)} kg frente a {fm(BU['masa_bloque'], 2)} kg ({fm(m3 - BU['masa_bloque'], 2)} kg por bloque, × 2). "
                "Pasador Q igual al núcleo. Se informa al núcleo (simplificación de la fórmula de masa); no se compensa")
    return "fórmula del núcleo frente a geometría"


def plug_txt(ctx):
    """Tapones de grafito: el núcleo trata la placa como mezcla homogénea con f_g sobre toda el área; el 3D coloca el patrón S09 (menos tapones)."""
    g, P, m = ctx.g, ctx.P, ctx.m
    n3 = m.info.get("n_plugs")
    T = g.IG.get("tapones")
    if n3 and T:
        return (f"Núcleo v1.2 (interfazGeom.tapones): N_real = {f(T['N_real'])} tapones (malla {f(T['N_malla'])}, N_ideal {f(T['N_ideal'])}), f_g real = {fm(T['fg_real'], 3)} (ideal {fm(T['fg_ideal'], 3)}, usado {fm(T['fg_usado'], 3)}); "
                f"el 3D coloca {f(n3)} ({n3 - T['N_real']:+d} respecto del núcleo). Cumple lubricación (f_g ≥ {fm(T['fg_min'], 2)}): {'sí' if T['cumple_lubricacion'] else 'NO (decisión del calculista)'}.")
    fgv = g.fila("Tapones de grafito: fracción de área")
    if not n3 or not fgv:
        return ""
    cov = P["bz_cover"] if g.conf == 3 else 1.0
    A = math.pi * (g.Ro ** 2 - g.Ri ** 2) * cov
    ap = math.pi / 4 * P["bz_plug_d"] ** 2
    neq = fgv["dem"] * A / ap
    prof = m.info.get("plug_prof", 0.0)
    dm = (neq - n3) * ap * prof * (P["rho_bz"] - RHO_GR * 1e6) * 1e-6
    return (f"El núcleo toma f_g = {fm(fgv['dem'], 3)} sobre toda el área (equivale a ≈ {f(neq)} tapones Ø{fm(P['bz_plug_d'], 0)}×{fm(prof, 1)}); el 3D coloca {f(n3)} (patrón S09: se omiten los tapones a menos de 4 mm de bordes, muescas, tornillos y ranuras). "
            f"Con {f(neq - n3)} tapones menos hay más bronce y menos grafito: ≈ {fm(dm, 1)} kg de más en el 3D (la placa real queda con f_g ≈ {fm(fgv['dem'] * n3 / neq, 3)}: menos grafito lubricante que el supuesto del núcleo).")


def wood_residual(ctx):
    """Residual de la madera por geometría (kg): abertura Ø cb_D frente a Ø hole_top y bolsillos. Solo informativo (explica el residual del 3D)."""
    g, P = ctx.g, ctx.P
    rho = P["rho_wood"] * 1e-9
    ab = math.pi / 4 * (g.cb_D ** 2 - g.hole_top ** 2) * P["t_wood"] * rho if g.cb_D > g.hole_top else 0.0
    bol = g.N_pin * math.pi / 4 * (g.washer_D + 4) ** 2 * 31 * rho
    return ab, bol


def explicar_masas(ctx, rep):
    g, P = ctx.g, ctx.P
    L = []
    ms = rep["masas"]
    for r in ms["comp"]:
        gr = r["grupo"]
        if abs(r["dif_pct"]) < 0.05 and abs(r["dif"]) < 0.5:
            continue
        t = f"{r['pieza']}: 3D {fm(r['modelo3d'], 1)} kg frente a {fm(r['nucleo'], 1)} kg del núcleo ({fm(r['dif_pct'], 2)} %; residual {fm(r['dif'], 2)} kg). Residual no descontado en el núcleo: {residual_txt(ctx, gr)}."
        if gr == "wood":
            ab, bol = wood_residual(ctx)
            t += f" Por geometría: abertura {fm(ab, 1)} kg + bolsillos {fm(bol, 1)} kg = {fm(ab + bol, 1)} kg."
        L.append(t)
    if abs(ms["dif_pct"]) > ms["tol_pct"]:
        L.append(f"TOTAL comparable {fm(ms['dif_pct'], 2)} %: FUERA de ±{fm(ms['tol_pct'], 1)} %. Revisar por pieza (tabla de control de la interfaz) y corregir el modelo 3D o el núcleo.")
    return L


# ----------------------------------------------------------------------------------------------
def escribir_bom(ctx, rep, out):
    rows = lista.bom_rows(ctx)
    ex = lista.extras(ctx)
    cols = ["Pos", "Código", "Descripción", "Cantidad", "Material / norma", "Masa unitaria (kg)", "Masa total (kg)", "Proceso", "Observación", "Código de catálogo"]
    with open(out / "TT300-C_despiece.csv", "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.writer(fh, delimiter=";")
        wr.writerow(cols)
        for r in rows:
            wr.writerow([r["pos"], r["code"], f"{r['nombre']}: {r['desc']}", r["qty"], r["material"], f"{r['unit']:.3f}", f"{r['total']:.2f}", r["proceso"], r["obs"], r["catalogo"]])
        for (d, q, e, c) in ex:
            wr.writerow(["—", "—", d, q, e, "", "", "", "No modelado", c])
        wr.writerow([])
        wr.writerow(["MASA TOTAL (kg)", "", "", "", "", "", f"{rep['masa_total_ensamble']:.1f}"])
        wr.writerow(["CENTRO DE GRAVEDAD x; y; z (mm)", "", "", "", "", "", "", "", f"{rep['cg'][0]:.1f}; {rep['cg'][1]:.1f}; {rep['cg'][2]:.1f}"])
        ms = rep["masas"]
        wr.writerow(["Comparable con el núcleo (kg)", f"3D {ms['total_3d']:.1f}", f"núcleo {ms['total_nucleo']:.1f}", f"dif {ms['dif']:.1f} kg", f"{ms['dif_pct']:+.2f} %", f"tolerancia {ms['tol_pct']} %"])
    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Despiece"
        ws.append(cols)
        for r in rows:
            ws.append([r["pos"], r["code"], f"{r['nombre']}: {r['desc']}", r["qty"], r["material"], round(r["unit"], 3), round(r["total"], 2), r["proceso"], r["obs"], r["catalogo"]])
        for (d, q, e, c) in ex:
            ws.append(["—", "—", d, q, e, None, None, "", "No modelado", c])
        ws.append([])
        ws.append(["MASA TOTAL (kg)", None, None, None, None, None, round(rep["masa_total_ensamble"], 1)])
        ws.append(["CENTRO DE GRAVEDAD x; y; z (mm)", None, None, None, None, None, None, None, f"{rep['cg'][0]:.1f}; {rep['cg'][1]:.1f}; {rep['cg'][2]:.1f}"])
        for c in ws[1]:
            c.font = Font(bold=True)
        for col, w in zip("ABCDEFGHIJ", (6, 18, 70, 9, 40, 12, 12, 60, 50, 40)):
            ws.column_dimensions[col].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        w2 = wb.create_sheet("Masas")
        w2.append(["Grupo", "Masa 3D (kg)", "Núcleo (kg)", "Diferencia (kg)", "Diferencia (%)"])
        for r in ms["comp"]:
            w2.append([r["pieza"], round(r["modelo3d"], 2), round(r["nucleo"], 2), round(r["dif"], 2), round(r["dif_pct"], 2)])
        w2.append(["TOTAL comparable", round(ms["total_3d"], 2), round(ms["total_nucleo"], 2), round(ms["dif"], 2), round(ms["dif_pct"], 2)])
        w2.append(["Piezas fuera del núcleo", round(ms["masa_fuera"], 2)])
        w2.append(["MASA TOTAL del ensamble", round(rep["masa_total_ensamble"], 2)])
        w2.append(["CG x (mm)", round(rep["cg"][0], 1)]); w2.append(["CG y (mm)", round(rep["cg"][1], 1)]); w2.append(["CG z (mm)", round(rep["cg"][2], 1)])
        w3 = wb.create_sheet("Corte")
        w3.append(["Pos", "Pieza", "Forma", "Dimensión bruta (mm)", "Cant", "Material", "Observación"])
        for r in lista.cut_rows(ctx):
            w3.append(r)
        w4 = wb.create_sheet("Soldaduras")
        w4.append(["Id", "Juntas", "Tipo", "Tamaño", "Origen", "Proceso", "Calidad ISO 5817", "END", "WPS"])
        for w in ctx.welds:
            w4.append([w["id"], w["desc"], w["tipo"] + ("" if w["prep"] == "Sin preparación" else ". " + w["prep"]), w["size_txt"] + (f" (a = {w['a']})" if w["a"] else ""), w["origen"], w["proceso"], w["nivel"], w["end"], w["wps"]])
        w5 = wb.create_sheet("Supuestos y brechas")
        w5.append(["Id", "Tema", "Valor / descripción", "Motivo / decisión"])
        for x in ctx.sup:
            w5.append([x["id"], x["tema"], x["valor"], x["motivo"]])
        for x in ctx.gaps:
            w5.append([x["id"], x["tema"], x["desc"], x["decision"]])
        wb.save(out / "TT300-C_despiece.xlsx")
    except ImportError:
        _xlsx_minimo(out / "TT300-C_despiece.xlsx", cols, rows, rep)


def _xlsx_minimo(path, cols, rows, rep):
    """xlsx mínimo escrito a mano (si openpyxl no está instalado)."""
    import zipfile
    from xml.sax.saxutils import escape
    data = [cols] + [[r["pos"], r["code"], r["desc"], r["qty"], r["material"], round(r["unit"], 3), round(r["total"], 2), r["proceso"], r["obs"], r["catalogo"]] for r in rows]
    data.append(["MASA TOTAL (kg)", "", "", "", "", "", round(rep["masa_total_ensamble"], 1)])
    colname = lambda i: "ABCDEFGHIJ"[i]
    xml = ['<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
    for ri, row in enumerate(data, 1):
        xml.append(f'<row r="{ri}">')
        for ci, v in enumerate(row):
            ref = f"{colname(ci)}{ri}"
            if isinstance(v, (int, float)):
                xml.append(f'<c r="{ref}"><v>{v}</v></c>')
            else:
                xml.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>')
        xml.append("</row>")
    xml.append("</sheetData></worksheet>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Despiece" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", "".join(xml))


# ----------------------------------------------------------------------------------------------
VERIF = {
    "GEN-001": ("Advertencia obligatoria, notas de viento y anclaje, presión máxima de trabajo, normas, procedimiento de limpieza y engrase.", "Decisiones del mandante; P.p_rated, p_relief, p_alarm; D['derivados'].tRev"),
    "GEN-002": ("Planta, corte A-A y datos técnicos coinciden con el núcleo (masa, WLL, presiones, altura total).", "D['derivados'] (masas, Fstall, q_max); verificación «Altura total sobre el piso»"),
    "GEN-003": ("Todas las posiciones del despiece tienen globo; el sentido de montaje de cada pieza es coherente.", "Despiece GEN-005; geometría del ensamble 3D"),
    "GEN-004": ("Secuencia constructible: topes antes del rectificado, mesa izada por medios del montajista, cilindros al final.", "Notas de la interfaz del núcleo (soldar topes antes del alivio); brecha de izaje de la mesa"),
    "GEN-005": ("Cantidades, materiales y masas; masa total y CG; diferencia con el núcleo dentro de la tolerancia o explicada.", "D['derivados'].masas; verificaciones de materiales"),
    "GEN-006": ("Dimensiones brutas con sobremetal razonable y cantidades iguales al despiece.", "Parámetros P (B, t_base, t_pr, d_pin, …)"),
    "GEN-007": ("Tipo, tamaño y END de cada soldadura; tamaños de P frente a los de las láminas; mínimos AWS donde P no fija.", "Verificaciones «Soldaduras» y filetes de collar, orejas y topes (w_web, w_br, w_bed_f, w_collar, w_ear, w_tope)"),
    "GEN-008": ("Ajustes ISO 286, tolerancias, materiales con certificado, puntos de inspección y torques PROPUESTOS.", "Registro de normas (docs/normas/registro.md); verificaciones de pasadores y uña"),
    "GEN-009": ("Supuestos de dibujo y decisiones adoptadas por el mandante; brechas abiertas (decisiones pendientes): el calculista debe aceptarlas o corregir el cálculo.", "Informe de brechas del paquete"),
    "BAS-001": ("Base soldada: B, t_base, marco, collar Ø D_boss × h_boss con agujero H7, bancadas, planitud 0,20, filetes.", "P.B, t_base, rim_*, h_boss, D_boss; verificaciones «Pivote» (collar) y «Base»"),
    "BAS-005": ("Ménsula: L_ch, saliente trasera, luz Win, altura H, orejas H9, filetes w_br.", "D['derivados'].bracket; verificaciones «Articulaciones»"),
    "IZA-001": ("Oreja R92: e, 2R × h + semicírculo, Ø agujero, altura del centro, filete w_ear, ubicación, plano radial; nota de ramales (L ≥ d/cos 60°).", "Verificaciones «Orejas de izaje» (AISC D5.2, filetes mínimo y máximo, ramales) y «Base» (izaje)"),
    "ACC-001": ("Bancada: ancho, espesor, ranura T (cuello H8, cabeza), fondo, largo L_bed.", "D['derivados'].K (L_bed, Y_bed); P.w_slot, h_slot, w_tee, h_tee"),
    "ACC-002": ("Patín: L_s, w_s, lengüeta T, alojamiento de la uña, marco de boca e = t_fw.", "D['derivados'].K; verificaciones «Patín y guía»"),
    "ACC-003": ("Uña: largo, b, h, chaflán de retorno β, temple por inducción ≥ 55 HRC (Fy_sup), alivio de borde 10 mm con cota (k_edge).", "Verificaciones «Uña» (Hertz con k_borde, profundidad de temple); P.Fy_surf, P.k_edge"),
    "ACC-004": ("Pasadores de articulación f8, cilindro (Ø, carrera, presión de trabajo), circuito.", "P.D_bore, d_rod, stroke, p_rated; verificaciones «Articulaciones»"),
    "MES-001": ("Mesa: Ø, altura, almas, nervios, pasadores (PCD, paso), corte radial.", "P.D_top, h_disc, rings, N_rib, N_pin, R_pin; verificaciones «Mesa»"),
    "MES-002": ("Planchas y anillos: espesores t_top, t_bot, t_pr, agujero Ø200, rebaje Ø240, agujero pasante Ø D_rebaje_bot (collar + 2 c_boss_r), agujeros de pasadores.", "Verificaciones «Mesa (FEA)»; P.t_top, t_bot, t_pr"),
    "MES-003": ("Cubo con rebaje inferior Ø D_rebaje × h_rebaje_cubo (holguras c_boss_r, c_boss_a); almas y nervios (largos de tramo; anillos del JSON).", "interfazGeom (D_rebaje_bot, h_rebaje_cubo); verificación del collar «pared del rebaje ≥ 25 mm»; masas de almas y nervios"),
    "MES-004": ("Pasador Ø85 m6 × h_disc a ras, soldado a los anillos (PJP 45° S/E del núcleo), temple por inducción ≥ 55 HRC solo en la banda de contacto (Fy_sup), alivio de borde; sin perno ni arandela.", "Verificaciones «Pasadores de empuje»; pasadores_empuje.union; P.Fy_surf, P.k_edge"),
    "PIV-001": ("Pivote, buje, tapas: asiento t_base + h_boss, buje desde t_base + h_boss + g_buje, holguras reales del collar (radial c_boss_r, axial al techo), brazo e = 42, ajustes H7/p6 (zona de calado) y F7/f7 (zona del buje).", "Verificaciones «Pivote» (asiento, brazo efectivo, buje, flexión, rebaje del collar)"),
    "INT-001": ("Capas de la interfaz y alturas (Δ); topes, tornillos y ranuras según la alternativa; NO desmontable si fix_mode = 2.", "D['apoyo'].interfaz; D['interfazChecks']; verificaciones «Interfaz inox/bronce»"),
    "INT-002": ("Sectores: ángulo, juntas, muescas, tornillos, ranuras de engrase, rugosidad y planitud.", "P.n_sec, d_tor, h_gr, w_gr, n_gr_rad, n_gr_circ; verificaciones de sector y tornillo"),
    "INT-003": ("Barras de tope: L, b_tope, h = t − a_sup, a_inf, h_c, w_tope ≥ w_mín; secciones A-A/B-B(/C-C en B); tornillos ISO 10642, graseras, UHMW/bronce con tapones.", "interfazGeom.topes (geometría resuelta) y verificaciones de tope «alivio inferior», «filete dentro de la altura de barra», «filete mínimo»"),
    "MAD-001": ("Madera: espesor, abertura, bolsillos, anillo de acero (pletina t_ring×t_wood, en el núcleo), tablones de 200, f_apoyo.", "Verificaciones «Cubierta» (aplastamiento, espesor mínimo)"),
}


def lista_verificacion(ctx, hojas, out):
    lines = ["# Lista de verificación para el revisor · TT300-C", "",
             f"Fecha de emisión: {ctx.g.FECHA} · Interfaz: {ctx.g.interfaz_nombre}", "", f"**{ADVERTENCIA}**", "",
             "| N° | Plano | Título | Qué verificar | Contra qué cálculo |", "|---|---|---|---|---|"]
    rows = []
    for i, h in enumerate(hojas, 1):
        tag = h.tag
        q, c = VERIF.get(tag, ("Verificar contenido y cotas.", "Núcleo de cálculo"))
        lines.append(f"| {i} | {h.plano} | {h.titulo} | {q} | {c} |")
        rows.append((i, h.plano, h.titulo, q, c))
    lines += ["", "## Verificaciones transversales", "- Todas las láminas llevan la advertencia obligatoria, cajetín completo, estado «EMITIDO PARA REVISIÓN» y tabla de revisiones.",
              "- Cotas verificadas automáticamente contra el modelo 3D: ver `chequeo_cotas.csv` y el informe del paquete.",
              "- Masas 3D frente al núcleo, centro de gravedad e interferencias: ver `informe_paquete.md`.",
              "- Supuestos S## y brechas B-## de GEN-009: aceptar o corregir antes de aprobar."]
    (out / "lista_verificacion_revisor.md").write_text("\n".join(lines), encoding="utf-8")
    try:
        import pymupdf
        css = "body{font-family:sans-serif;color:#000;font-size:8pt} th,td{border:0.5pt solid #000;padding:2pt;vertical-align:top} table{border-collapse:collapse;width:100%} h1{font-size:13pt} h2{font-size:10pt}"
        html = f"<h1>Lista de verificación para el revisor · TT300-C</h1><p>Fecha de emisión: {ctx.g.FECHA} · Interfaz: {ctx.g.interfaz_nombre}</p><p><b>{ADVERTENCIA}</b></p><table><tr><th>N°</th><th>Plano</th><th>Título</th><th>Qué verificar</th><th>Contra qué cálculo</th></tr>"
        for r in rows:
            html += "<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>"
        html += "</table><h2>Verificaciones transversales</h2><ul><li>Todas las láminas llevan advertencia, cajetín, estado y tabla de revisiones.</li><li>Cotas verificadas contra el modelo 3D (chequeo_cotas.csv).</li><li>Masas, CG e interferencias: informe_paquete.md.</li><li>Supuestos y brechas de GEN-009: aceptar o corregir.</li></ul>"
        story = pymupdf.Story(html=html, user_css=css)
        w = pymupdf.DocumentWriter(str(out / "lista_verificacion_revisor.pdf"))
        mediabox = pymupdf.paper_rect("a4-l")
        where = mediabox + (30, 30, -30, -30)
        more = 1
        while more:
            dev = w.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev)
            w.end_page()
        w.close()
    except Exception as ex:
        print("   (lista de verificación PDF no generada:", ex, ")")


def escribir_informe(ctx, rep, hojas, gaps, fuera, cr, out, dt):
    g = ctx.g
    ms = rep["masas"]
    L = [f"# Informe del paquete de planos TT300-C · Rev. {REV}", "", f"Generado el {g.FECHA} desde `TT300-C_design.json` (fuente única) en {dt:.0f} s.", f"Interfaz dibujada: **{g.interfaz_nombre}**" + ("" if g.removable or not g.opt else " (fijación pegada: NO desmontable)"),
         f"Cubierta de madera: {'sí' if g.wood else 'no'}. Collar del pivote: {'sí' if g.boss else 'no'}. Estado: EMITIDO PARA REVISIÓN.", "", f"**{ADVERTENCIA}**", "",
         f"## Láminas ({len(hojas)})", "", "| N° | Plano | Título | Escala |", "|---|---|---|---|"]
    for i, h in enumerate(hojas, 1):
        L.append(f"| {i} | {h.plano} | {h.titulo} | {h.escala} |")
    L += ["", f"## Ítems ({len(ctx.m.parts)})", "", "| Pos | Código | Ítem | Cant | Masa unit. kg | Masa total kg | En núcleo |", "|---|---|---|---|---|---|---|"]
    for p in ctx.m.parts:
        L.append(f"| {p.pos} | {p.code} | {p.name} | {p.qty} | {p.mass_unit:.2f} | {p.mass_total:.1f} | {'sí' if p.core else 'no'} |")
    L += ["", "## Masas: modelo 3D frente al núcleo", "", "| Grupo | 3D kg | Núcleo kg | Δ kg | Δ % |", "|---|---|---|---|---|"]
    for r in ms["comp"]:
        L.append(f"| {r['pieza']} | {r['modelo3d']:.1f} | {r['nucleo']:.1f} | {r['dif']:+.1f} | {r['dif_pct']:+.2f} |")
    ok = abs(ms["dif_pct"]) <= ms["tol_pct"]
    L += ["", f"**Total comparable:** 3D {ms['total_3d']:.1f} kg frente a {ms['total_nucleo']:.1f} kg del núcleo: Δ {ms['dif']:+.1f} kg ({ms['dif_pct']:+.2f} %), tolerancia ±{ms['tol_pct']} % → {'DENTRO' if ok else 'FUERA'}.",
          f"Piezas no incluidas en el núcleo (pernos, buje, tapas, tornillos, graseras, pasadores de articulación; las barras de los topes SÍ están en m.total/m.stopBars): {ms['masa_fuera']:.1f} kg. **Masa total del ensamble: {rep['masa_total_ensamble']:.1f} kg.**",
          f"**Centro de gravedad (x, y, z):** ({rep['cg'][0]:.1f}; {rep['cg'][1]:.1f}; {rep['cg'][2]:.1f}) mm (origen en el eje de la mesa y la cara inferior de la base).", ""]
    cc = cortes_control(ctx)
    if cc:
        L += ["### Control de masa de la interfaz por pieza (cortes del núcleo, `interfazGeom.cortes`)", "",
              "| Pieza | Piezas (n × capas) | t mm | Junta mm | Juntas kg | Muescas kg | Chaflanes kg | Bruta kg | Neta del núcleo kg | 3D kg | Residual kg | Residual % |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in cc:
            L.append(f"| {r['pieza']} | {r['k']} | {fm(r['t'], 0)} | {fm(r['j'], 1)}{' (franja libre)' if r['strip'] else ''} | {r['jun']:.1f} | {r['mue']:.1f} | {r['cha']:.1f} | {r['bruta']:.1f} | {r['neta']:.1f} | {r['m3d']:.1f} | {r['res']:+.2f} | {r['res_pct']:+.2f} |")
        L += ["", "La masa neta es la del núcleo (m_neta = bruta − juntas − muescas − chaflanes). No hay conciliación manual: el 3D se compara directamente con ella. El residual corresponde a lo que el núcleo no descuenta "
              "(ranuras de engrase, agujeros avellanados de tornillos, taladros de graseras; tapones de grafito en la opción C).", ""]
    ex = explicar_masas(ctx, rep)
    if ex:
        L += ["### Diferencias explicadas por pieza"] + [f"- {x}" for x in ex] + [""]
    n_dec = sum(1 for r in rep["interferencias"] if not r["ok"] and r.get("declarado"))
    L += ["## Interferencias", "", f"{sum(1 for r in rep['interferencias'] if not r['ok'] and not r.get('declarado'))} pares con volumen común > 1 mm³ (no declarados) de {rep['pares_evaluados']} pares evaluados con cajas envolventes solapadas (total de pares {rep['pares_totales']}); "
          f"{n_dec} pares son conflictos geométricos del propio núcleo, declarados (requiere núcleo; brechas de GEN-009; láminas afectadas RETENIDAS).", ""]
    for r in rep["interferencias"]:
        if not r["ok"]:
            L.append(f"- {'CONFLICTO DEL NÚCLEO' if r.get('declarado') else 'XX'} {r['a']} × {r['b']}: {r['vol_mm3']} mm³" + (f" — {r['declarado']}" if r.get("declarado") else ""))
    nf = sum(1 for r in cr if not r["ok"])
    L += ["", "## Chequeo automático de cotas (dibujo frente a modelo 3D)", "",
          f"{len(cr)} cotas registradas; {len(cr) - nf} verificadas (extremos sobre la superficie del sólido o ejes de superficies cilíndricas reales, tolerancia 0,05 mm); **{nf} fallas**. Detalle en `chequeo_cotas.csv`."]
    for r in cr:
        if not r["ok"]:
            L.append(f"- FALLA [{r['sheet']}] {r['texto']} ({r['extremo_a']} / {r['extremo_b']})")
    L += ["", "## Control de marco", "", (("Todas las láminas dentro de su formato (" + ", ".join(f"{k}: {v}" for k, v in sorted({fm_: sum(1 for h in hojas if h.fmt == fm_) for fm_ in {h.fmt for h in hojas}}.items())) + ").") if not fuera else "Láminas con entidades fuera del formato: " + "; ".join(f"{a} {b}" for a, b in fuera))]
    L += ["", "## Supuestos del dibujante (PROVISORIO) y decisiones adoptadas por el mandante (ADOPTADO)", "", "| Id | Tema | Valor | Motivo |", "|---|---|---|---|"]
    for x in ctx.sup:
        L.append(f"| {x['id']} | {x['tema']} | {x['valor']} | {x['motivo']} |")
    L += ["", "## Brechas con el cálculo y decisiones requeridas", "", "| Id | Tema | Descripción | Decisión requerida |", "|---|---|---|---|"]
    for x in gaps:
        L.append(f"| {x['id']} | {x['tema']} | {x['desc']} | {x['decision']} |")
    L += ["", "## Reproducción", "", "```", "python3 cad/generar_paquete.py [design.json] [--out DIR] [--entrega DIR]", "```",
          "Dependencias: cadquery, ezdxf, pymupdf, shapely, openpyxl (opcional; sin él se escribe un .xlsx mínimo), Node.js para `tools/export_design.js`."]
    (out / "informe_paquete.md").write_text("\n".join(L), encoding="utf-8")


def copiar_entrega(out, dest, pdfs, con_dxf=True, extra=()):
    dest.mkdir(parents=True, exist_ok=True)
    if (dest / "planos").exists():
        shutil.rmtree(dest / "planos")                     # elimina láminas obsoletas
    for old in list(dest.glob("TT300-C_Planos_Rev*.pdf")) + list(dest.glob("TT300-C_DXF_Rev*.zip")):
        old.unlink()
    for nm in (f"TT300-C_Planos_Rev{REV}.pdf", f"TT300-C_DXF_Rev{REV}.zip", "TT300-C.step", "TT300-C.glb", "TT300-C_despiece.csv", "TT300-C_despiece.xlsx", "lista_verificacion_revisor.md",
               "lista_verificacion_revisor.pdf", "informe_paquete.md", "chequeo_cotas.csv", "TT300-C_masas3d.json", "TT300-C_design.json", "metricas_laminas.csv", "soldaduras.csv", "lista_de_cortes.csv", "checklist_piezas.csv", "control_cadenas.csv", "control_cadenas_cerradas.csv", "completitud_piezas.csv", "TT300-C_firmas.json", "estado_laminas.csv", *extra):
        if (out / nm).exists():
            shutil.copy(out / nm, dest / nm)
    pd = dest / "planos"
    pd.mkdir(exist_ok=True)
    for p in pdfs:
        shutil.copy(p, pd / pathlib.Path(p).name)
        if con_dxf:
            shutil.copy(str(p).replace(".pdf", ".dxf"), pd / pathlib.Path(p).name.replace(".pdf", ".dxf"))
    if not con_dxf and (dest / f"TT300-C_DXF_Rev{REV}.zip").exists():
        (dest / f"TT300-C_DXF_Rev{REV}.zip").unlink()
