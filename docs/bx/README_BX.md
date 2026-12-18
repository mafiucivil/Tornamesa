# TT300-BX · Tornamesa con interfaz inoxidable–UHMW simplificada (módulo aparte)

> **Revisión 9b vigente (21-11-2026): carga de diseño 250 t, alivio 540 bar, alarma 480 bar, retorno limitado a 150 bar; ejes sin tratamientos térmicos de proceso; buje templado
> reemplazable en el seguidor del pasador Q (§13.6).** Las cifras de 290 t y 680/600 bar de las secciones §11 a §13.5 son el registro de las revisiones 7 y 8.

> **Revisión 5 (18-11-2026, por defecto): lámina 304 espejo de 3 mm SOLDADA a la mesa (tapones + costura), acero A36 en todas las
> planchas, pastillas de ULTRA VST de 30 mm en portador A36 de 25 mm.** Ver §9. Las revisiones 1–4 (disco macizo atornillado) quedan
> como opción: `bx_disc_modo = 0` y `BX.defaults({ a36: false })`.

Revisión 2 (16-11-2026, observaciones del revisor): disco de **304**, ΔT de servicio de la interfaz **30 K** (montaje a 20 °C, ambiente 0–50 °C),
tensión térmica tratada como **secundaria**, pastillas verificadas a **50 °C** (T_ifc_max) y 80 °C solo como **limitación de uso informativa**,
pastillas **cortadas de plancha** (router CNC o chorro de agua), sin tornear.

Módulo: `packages/core/tt300bx.js` (sobre `packages/core/tt300c.js`), agentes `packages/agents/agentes_bx.js`, exportador `tools/export_design_bx.js`,
pruebas `tests/test_tt300bx.js`. El núcleo TT300-C es bit-idéntico a `a67d98e` sin el gancho `P.__bx` (prueba JSON + subconjunto golden).

## 0. Por qué la revisión 1 pedía ≈ 1 208 tornillos con 304 (modelo corregido)

1. **ΔT = 60 K**: envolvente máx(dT del núcleo 40; 80 − 20; 20 − (−10)). Se usaron los 80 °C del sello como temperatura de la interfaz.
2. **Δα = 17,3 − 11,7 = 5,6×10⁻⁶/K** → ε = 3,4×10⁻⁴ (el doble del caso real).
3. **Mesa rígida, disco con la deformación anular impedida**, tornillos como resortes de Huth (k ≈ 2×10⁵ N/mm) y una cadena semi-infinita: toda la
   fuerza de borde caía en **un solo anillo** (el exterior).
4. Esa fuerza térmica se **sumaba vectorialmente al corte del par como carga primaria** de AISC J3.7 con FU ≤ 0,90. Como la fuerza de borde crece
   ∝ paso·√(E·t·k), el dimensionamiento redujo el paso hasta 50 mm → 1 208 tornillos. El disco de 12 mm salía del vacío «pastilla faltante»
   (radio 95 mm) calculado con el disco solo, sin el aporte de la plancha de la mesa.

Corrección (revisión 2): ΔT = 30 K y Δα = 17,3 − 12 = 5,3×10⁻⁶/K (σ = E·Δα·ΔT = 30,7 MPa uniaxial; 43,8 biaxial). La tensión térmica es secundaria
y autolimitante: se verifica como rango ≤ 2·Fy (ASME BPVC VIII-2 5.5.6.1, S_PS) y, conservador, ≤ Fy; más el pandeo del panel s × s entre tornillos.
Los tornillos se dimensionan con el corte primario del par (AISC J3.7). La componente térmica se informa aparte (franja radial con nudos en
**todos** los anillos y resortes de Huth: se reparte por rigidez entre anillos) y no entra como carga de resistencia (AISC J3.10: el disco acomoda
con la holgura del agujero y el aplastamiento local). El hueco «pastilla faltante» se calcula con disco y plancha de la mesa curvándose juntos.

## 1. Concepto (sin cambios)

Disco inoxidable Ø 2000 en dos semidiscos a plasma con CJP esmerilada (AWS D1.6), atornillado con ISO 10642 10.9 a la mesa; portador S355 a
plasma soldado a la base solo por sus bordes (filetes); pastillas de UHMW en sus agujeros, apoyadas en la base, retenidas con ISO 10642 8.8.

## 2. Criterios

Como la revisión 1 (tabla en `docs/normas/registro.md`, sección «TT300-BX»), con estos cambios:

| Elemento | Verificación | Referencia |
|---|---|---|
| Disco | Δσ térmica = E·Δα·ΔT/(1 − ν) ≤ 2·Fy y ≤ Fy | ASME VIII-2 5.5.6.1 |
| | Pandeo del panel s × s: σ ≤ 2·π²E/(12(1 − ν²))·(t_e/s)² | Timoshenko y Gere §9.5 |
| | Vacío local Ø100 (disco solo, como el núcleo); pastilla faltante o mayor hueco: el disco toma D_d/(D_d + D_mesa) del momento q·a²/8 | Timoshenko §16 |
| Tornillos | V_T = T_calado·r/Σr² ≤ Fnv·A_b/Ω (primario); térmica secundaria informativa por anillo | AISC 360-22 J3.7; J3.10; Huth (1986) |
| Pastillas | A T_ifc_max = 50 °C: presión, presión + sobrepresión (E·k_E), PV y pared con k_p = k_E = 1 − 0,60·30/60 = **0,70** (supuesto C) | registro «Temperatura» |
| | 80 °C: **limitación de uso informativa** (`verdict.limitaciones_uso`, id `BX-T-SELLO`), no afecta el veredicto | Decisión del mandante |
| | Espesor = plancha comercial (20/25/30/40/50) y h_p = H − t_portador; tolerancia de corte ± 0,2; variación de espesor entre pastillas 0,05 (suma a d_flat, C) | Criterio de taller |

## 3. Resultados con los valores por defecto (modo pivotado)

| Pieza | Adoptado | FU |
|---|---|---|
| Disco | **304, t = 8 mm** (requerido 7,2 por la cabeza M10 + 0,5 + 0,5), 2 semidiscos de 98 kg | cabeza 0,90 (geo); vacío Ø100 0,45; hueco 0,16; celda 0,31; CJP 0,36; térmica: rango/2Fy 0,11, /Fy 0,21, pandeo 0,09 |
| Tornillos del disco | **140 × ISO 10642 M10 × 25 10.9**, malla 200 mm, anillos R169/369/569/769/969 | corte primario 0,45 (8,3 kN/18,4); aplastamiento 0,27; engrane 0,78. Térmica (inf.): 1,5/3,6/6,4/10,3/14,1 kN por anillo; combinación 16,4 kN |
| (alternativa M12) | 82 × M12 10.9 a 250 mm con disco de 10 mm | — |
| Pastillas | **105 × Ø140 (corte Ø140,5)**, de plancha de **40 mm**, saliente 15, radial a paso 165, interferencia 0,5 | 20 °C: p 0,66; PV 0,93 (aviso); **p + Δp 1,00 (falla por 0,4 %)**; pared 0,76. **50 °C: p 0,95; p + Δp 1,33; PV 1,32; pared 1,08 (fallan)** |
| Tornillo de pastilla | ISO 10642 M10 × 35 8.8 | corte (redundancia) 0,90; engrane 0,95 |
| Portador | S355, 25 mm, ligamento 25, filetes z8 | torsión 0,78; filete interior 0,69 |
| Global | δ = 48 mm; masa 3 724 kg (interfaz 540 kg) | — |

Estado global: **NO CUMPLE**, solo por las pastillas de UHMW (disco, tornillos, portador, mesa, base e izaje cumplen). Ningún tamaño de la
búsqueda (Ø 60–200, portador 10–30, plancha 20–50, ligamento ≥ t) cumple a 50 °C con k_p = 0,70: el área de pastillas posible con ligamentos de
plasma (cobertura ≈ 0,52) duplica la presión de la lámina continua y PV queda ≈ 1,3. Con ligamento 10 mm tampoco (PV50 ≈ 1,17).

Palancas cuantificadas:
- **PV a 50 °C** ∝ caudal: Q_bomba ≤ 7,6 L/min (FU 1,0) o ≤ 6,8 L/min (FU 0,9) con 10 hoy.
- **Dato del proveedor a 50 °C**: con k_p y k_E ≥ 0,93 cumplen presión + sobrepresión; la pared pide k_p ≥ 0,76.
- **Planitud**: con bx_tol_H = 0 (caras de las pastillas igualadas en sitio) la fila de 20 °C pasa; a 50 °C la sobrepresión sigue en 1,14.

## 4. Fabricación (cambio de la revisión 2)

Pastillas: **router CNC (o chorro de agua) desde plancha calibrada de UHMW de 40 mm**; la interferencia se logra en el corte (± 0,2); el agujero y el
avellanado del tornillo con el router en la misma sujeción; sin torneado. Limitación: la variación de espesor de la plancha entra a la sobrepresión
(0,05 supuesto). El resto de la tabla «antes → después» no cambia (ver `bx.fabricacion` del JSON).

## 5. Pendientes

1. UHMW a 50 °C: dato del proveedor (p_adm, PV, módulo) o caudal ≤ 6,8–7,6 L/min; sin eso el concepto de pastillas no cumple a 50 °C.
2. Tolerancia de espesor de la plancha calibrada y ligamento mínimo de plasma: criterios de taller por confirmar.
3. El optimizador de masa del núcleo no conoce las filas BX; generador de planos y HTML BX los hacen otros agentes (no se tocaron).

## 7. Revisión 3 (16-11-2026): pastillas CUADRADAS (`bx_forma = 1`, por defecto; `bx_forma = 0` conserva las redondas)

Geometría: agujeros cuadrados con esquinas R = máx(5; 0,5·t_portador) cortados con plasma HD; pastillas cuadradas de plancha comercial de UHMW
(router o chorro de agua) con esquinas R + 1 (apoyan en las caras, no en las esquinas), tornillo ISO 10642 al centro. Malla cartesiana de paso
s = lado + ligamento (ligamento ≥ máx(10; t)), con tres desfases probados; en el borde, pastillas **recortadas** por la corona R_i + lig … R_o − lig
(`bx_borde = 1`) o solo enteras (`bx_borde = 0`). Verificaciones recalculadas para la cuadrada: área A = a² − (4 − π)r², factor de forma
S = a/(4h_p), pared = lado × (t − 1), núcleo central a/6, celda equivalente s², hueco de pastilla faltante = círculo circunscrito al cuadrado
2s − a, torsión del portador con la fracción de acero por muestreo angular, ajuste y dilatación con el lado, y **esquinas** con
K_t = 1 + 2√((a/2)/r) frente a la categoría B de AISC 360-22 Apéndice 3 (borde cortado térmicamente).

Resultado del barrido (lado 100–300, portador 10–30, plancha 20–50, ligamento ≥ t; k = 0,70 a 50 °C): **ningún candidato cumple FU ≤ 0,90
a 50 °C, ni todos a 20 °C**. La cobertura alcanzable con ligamento ≥ t y el borde circular es 0,62–0,68 (no 0,75–0,80); con pastillas grandes
fallan además la pared (μ·p·a/(t − 1)) y el tornillo M10 (μ·p·a²).

| Caso | Pastilla | Portador | Cobertura / p_máx | 20 °C (FU) | 50 °C (FU) | PV 50 °C: caudal para FU 0,9 |
|---|---|---|---|---|---|---|
| Por defecto (menor FU) | 100 × 100, R11, plancha 40 (h_p 20), 204 | 20 mm, paso 120 | 0,64 / 3,70 MPa | p 0,74; p + Δp **1,16**; PV **1,08**; pared 0,96 | p **1,06**; p + Δp **1,50**; PV **1,54**; pared **1,38** | 5,9 L/min |
| Lado 200, borde recortado | 200 × 200, R17, plancha 50 (h_p 20), 60 | 30 mm, paso 230 | 0,68 / 4,06 | p + Δp 1,03; PV 1,16; pared 1,39; tornillo 2,86 | p 1,16; p + Δp 1,42; PV 1,66; pared 1,99 | 5,4 L/min |
| Lado 200, solo enteras | 200 × 200, R11, plancha 40, 48 | 20 mm, paso 220 | 0,62 / 3,64 | PV 0,88; pared 1,91; tornillo 2,57; ligamento 1,87 | p 1,04; p + Δp 1,10; PV 1,26; pared 2,73 | 7,2 L/min |

El disco (304, 8 mm), los 140 tornillos M10 y el portador (torsión, filetes, esquinas en fatiga) cumplen en todos los casos. La forma redonda de la
revisión 2 sigue siendo la mejor a 20 °C (`bx_forma = 0`). El caudal por defecto no se cambió (10 L/min).

## 8. Revisión 4 (16-11-2026): vuelta a pastillas REDONDAS (`bx_forma = 0` por defecto; la cuadrada queda en `bx_forma = 1`)

Búsqueda final: Ø 60–300, portador 10–30, plancha UHMW comercial (20/25/30/40/50), ligamento ≥ espesor del portador (criterio de taller sin
relajar), patrón radial por anillos y triangular (hexagonal) con anillo de borde y relleno de la franja de unión (`bx_pat = 0`: se prueban los dos).
Sin cambios en d_flat, p_uhmw, kT ni el caudal. Selección: todos los candidatos que cumplen a 20 °C y, entre ellos, el de menor FU máximo a 50 °C.

Camino del arrastre por la cara inferior: la pastilla apoya en la base con N_i; su cara inferior seca toma μ_b·N_i y la pared y el tornillo
reciben el residual (μ_top,máx − μ_b)·N_i. μ_b = 0,10 (`bx_mu_base`): límite inferior del rango de UHMW sobre acero seco de las fichas de
fabricante (p. ej. TIVAR 1000, Mitsubishi Chemical: 0,10–0,20, ASTM D1894), confianza C; requiere asiento seco y desengrasado.
`bx_mu_base_on = 0` vuelve a «la pared toma todo». El portador (torsión y filetes) sigue con el arrastre completo con μ_ef (conservador).

| Caso | Patrón | Ø | n | Portador | Plancha / saliente | Cobertura | FU máx. 20 °C | FU a 50 °C (gobierna) | Pared 20/50 °C y tornillo con μ_b (sin μ_b) |
|---|---|---|---|---|---|---|---|---|---|
| **Adoptado (μ_b = 0,10)** | radial | **180** | 67 | 25 mm, paso 205 | 40 / 15 | 0,55 | 0,85 (PV) | **PV 1,21**; p + Δp 1,15; p 0,88 | 0,55 / 0,78; 0,84 (0,91 / 1,30; 1,39) |
| Sin μ_b (pared toma todo) | radial | 140 | 105 | 25, paso 165 | 40 / 15 | 0,52 | 1,00 (p + Δp) | p + Δp 1,33; PV 1,32 | 0,76 / 1,08; 0,90 |
| Triangular forzado | triangular | 160 | 74 | 25, paso 185 | 40 / 15 | 0,48 | 0,98 | PV 1,40; p + Δp 1,34 | 0,56 / 0,79; 0,75 |

Cumple todo a 20 °C (FU ≤ 0,90; la mayor es PV 0,85). A 50 °C, con k = 0,70, gobierna **PV = 1,21**; luego presión + planitud 1,15.
Para cumplir a 50 °C con FU ≤ 0,90 haría falta: **caudal de la bomba ≤ 7,4 L/min** (PV; con 10 hoy), o un factor del proveedor a 50 °C
**k_p ≥ 0,94** para PV (≥ 0,85 para FU 1,0) y **k_p, k_E ≥ ≈ 0,89** para presión + planitud (con 0,70 supuesto). El disco (304, 8 mm),
los 140 tornillos M10 y el portador no cambian. δ = 48 mm; masa total 3 710 kg (interfaz 526 kg).

## 9. Revisión 5 (18-11-2026): lámina de 3 mm soldada, A36 en todas las planchas, ULTRA VST de 30 mm

Decisiones del mandante (ingeniero revisor), aplicadas como valores por defecto del módulo; lo anterior queda por parámetro.

### 9.1 Hipótesis

| Tema | Hipótesis / criterio | Referencia |
|---|---|---|
| Lámina | 304 espejo de **3 mm** (única del proveedor), `bx_disc_modo = 1`; formato `bx_fmt_a × bx_fmt_b` = **1500 × 3000** (el mayor; 1219 × 2438 también da 2 paneles); paneles = franjas paralelas a x de ancho ≤ formato − 2·10 → **2 paneles de 992 × 1984**; lámina R139…R992 (retiro de 8 mm para la costura) | Proveedor |
| Junta entre paneles | **A tope** sobre y = 0, ranura de penetración completa sobre respaldo permanente (la plancha inferior de la mesa), ER309L/E309L, esmerilada a ras y pulida. **No traslapada**: el traslapo deja un escalón de 3 mm y un canto libre en la cara de deslizamiento | AWS D1.6/D1.6M:2017 (unión disímil, WPS calificada) |
| Tapones | Agujero Ø14 (AISC J2.3a con t = 3: 11 ≤ Ø ≤ máx(14; 6,75)); relleno = t; separación ≥ 4Ø; borde ≥ máx(1,5Ø; Ω·V/(F_u·t)); Ø visible ≥ 9,5 | AISC 360-22 §J2.3; AISI S100-16 §J2.2 (= ASCE 8-02 §5.2.2); AWS D1.3 (detalle en lámina ≤ 4,8 mm, referencia) |
| Resistencia del tapón | Aporte: F_w = 0,60·F_EXX/(1,20·N_d) con F_EXX = 520 (E309L, AWS A5.4) sobre el área del agujero; lámina: AISI §J2.2.2.2, d_a = Ø − t_e, Ω = 2,20; t_e = t − sobreespesor = 2,5 mm | AISC J2.4; BTH-1 §3-3.4 |
| Carga | **Par de calado** T = 685,8 kN·m (μ máx.), reparto polar elástico **solo en los tapones** (sin costura); la costura exterior **sola** con todo el par más la membrana térmica (redundancia); arrastre local de la pastilla más cargada (μ_ef·p·A) en los tapones a ≤ d/2 + a/2 (mínimo en 24 posiciones del giro), sin el roce lámina–plancha (conservador) | Equilibrio |
| Pandeo | Compresión térmica restringida σ = E·Δα·ΔT/(1 − ν), **Δα = 5,3×10⁻⁶/K, ΔT = 20 K** (servicio vigente), panel = mayor hueco radial entre anillos de tapones y costuras o paso circunferencial, k = 2; combinado con el corte del arrastre τ = 2F/(π·d·t_e), k_s = 9,34: σ/σ_cr + (τ/τ_cr)² ≤ 1 | Timoshenko y Gere §9.5, §9.7, §9.9 |
| Contacto / despegue | La lámina queda apoyada en la plancha: la presión pasa por contacto. Requisito de fabricación **g₀ ≤ 0,2 mm** (galga) entre tapones y en ventana Ø100; la pastilla menos cargada (2,2 MPa) debe cerrarla: p_cierre = 64·D·g₀/a⁴; flexión de cierre secundaria ≤ 2Fy; fatiga cat. E (N = 32 500). El vacío local Ø100 del modo 0 se reemplaza por este cierre | Timoshenko §16; AISC Apéndice 3 |
| Pastilla faltante / celda | Las toma la **plancha inferior de la mesa con la lámina** (misma curvatura; la lámina en la cara de la plancha: cota de sección compuesta σ_s = E_s·κ·(t_inf/2 + t_e)) | Timoshenko §16–17 |
| Desgaste | Sobreespesor 0,5 mm ≥ pulido de tapones y juntas 0,2 mm + desgaste del inox (despreciable; dato pendiente) | Criterio del proyecto |
| Posición de los tapones | Anillos en las **bandas libres entre las pistas** de las pastillas (holgura 2 mm): el disco gira sobre pastillas fijas, así **ningún tapón pasa nunca bajo una pastilla** (no hay coincidencia sistemática); si el pandeo pidiera más anillos, irían en las pistas, esmerilados a ras | Geometría |
| Acero | **ASTM A36 (Fy 250, Fu 400) en todas las planchas** (parámetros Fy/Fu del núcleo). Se comprobó fila por fila (Fy 345 → 250) que esos parámetros solo los usan planchas; los aceros especiales tienen parámetro propio y no cambian | Decisión del mandante |
| UHMW | **ULTRA VST de 30 mm** (Plastigen: UHMW 9×10⁶ g/mol, ρ 0,97, Shore D 63, uso ≤ 90 °C). La ficha no trae p_adm, E, μ, PV ni α: **se mantienen los supuestos (pendiente dato del proveedor)**. Pastillas de cuadrados de 190 → **Ø de corte ≤ 185** (`bx_dp_max`); plancha 30 y portador A36 de 25 fijos (`bx_H_uh`, `bx_tc`) | Proveedor |
| Base bajo el soporte E | El núcleo calibra S = σ/M con t_base = 20 y no acredita una base más gruesa. Se usó la FEA de Mindlin de la base completa de `tests/indep_plancha_base_E.py` §4 sobre el diseño BX (h = 138 mm): crédito por espesor en filas BX (las del núcleo quedan informativas, «sustituidas») | ver 9.3 |

### 9.2 Lámina, tapones y costura (por defecto)

114 tapones Ø14 en 3 anillos R357 (24), R566 (38) y R775 (52), paso 95 mm, ninguno en una pista; masa de la lámina 72 kg (2 × 36).

| Verificación | FU | | Verificación | FU |
|---|---|---|---|---|
| Tapones: corte del aporte (V = 11,4 kN) | **0,86** | | Pandeo térmico (panel 218 mm) | 0,64 |
| Tapones: lámina alrededor (AISI J2.2) | 0,77 | | Pandeo combinado con el arrastre | 0,67 |
| Tapones: arrastre local (3 tapones) | 0,70 | | Despegue entre tapones: cierre / flexión | 0,01 / 0,09 |
| Ø, separación, borde (geo) | 1,00 / 0,60 / 0,10 | | Vacío Ø100: cierre / flexión | 0,26 / 0,41 |
| Costura exterior z3 (par solo + térmica) | 0,72 | | Fatiga cat. E | 0,16 |
| Costura interior z3 (térmica) | 0,40 | | Pastilla faltante: lámina / plancha | 0,45 / 0,34 |
| Junta a tope | 0,24 | | Celda: lámina / plancha | 0,06 / 0,04 |
| Paneles en formato (geo) | 0,67 | | Sobreespesor (geo) | 0,40 |

δ = 25 + 5 + 3 = **33 mm** (antes 38); eje del cilindro h = 138 mm (antes 143).

### 9.3 Espesores A36 (antes → después)

| Pieza | Parámetro | Antes (A572) | Después (A36) | FU gobernante con A36 antes → después |
|---|---|---|---|---|
| Plancha superior de la mesa | `t_top` | 20 | **25** | global + local 1,174 → **0,782** (FEA) |
| Plancha inferior de la mesa | `t_bot` | 16 | **20** | global + local 1,164 → **0,785** (FEA) |
| Almas y nervios / filete | `t_web`, `t_rib`, `w_web` | 6 / 6 / 6 | **8 / 8 / 8** | filete mínimo con la plancha de 25 (AWS D1.1 T7.7: 8 > alma de 6) → 1,00 (geo) |
| Anillos de pasadores | `t_pr` | 27 | **30** | aplastamiento del agujero 1,045 → **0,942** (advertencia; con 32 baja a 0,88 pero la sobrepresión de las pastillas del anillo exterior sube a 0,97) |
| Plancha base | `t_base` | 20 | **25** | base bajo el soporte E (atasco del retorno) 1,055 → **0,713** (crédito FEA, núcleo 1,055 sustituido); calado 0,823 → 0,729 |
| Refuerzo de esquina + atiesador | automáticos | 65 / h 60 | 60 / h 60 | (dentro de la fila anterior) |
| Collar del pivote | `h_boss` | 60 | **70** | asiento con H·e 1,135 → **0,890** |
| Tapas del cajón E | `pv_tl` | 29 | **36** | desgarro 1,208 → **0,973**; aplastamiento 1,053 → 0,848 |
| Paredes del soporte E | `pv_tbox` | 30 | 30 | 0,888 (con δ = 33 la altura baja; con 32 el desgarro de la tapa pasa a 1,004) |
| Portador | `bx_tc` | 25 | 25 (fijo) | ver 9.4 |

FU de la FEA de Mindlin (σ a > 100 mm de la huella) de la base bajo el soporte E, diseño BX:

| t_base | nom | dis | cal | ret |
|---|---|---|---|---|
| 20 (núcleo) | 0,193 (0,201) | 0,611 (0,593) | 0,860 (0,823) | 1,002 (1,055) |
| 22 | 0,174 | 0,548 | 0,771 | 0,848 |
| 25 | 0,172 | 0,520 | 0,728 | 0,677 |

Factor aplicado a la fila del núcleo: empuje 1,045·FEA(t)/FEA(20) (la FEA supera al núcleo en 4,5 % a calado con 20 mm), retorno FEA(t)/FEA(20).
Advertencias que quedan (0,90 < FU < 1): **pasador vertical E en flexión 0,992** (acero especial, el brazo crece con la tapa) y **desgarro de la
tapa 0,973**: con el cajón limitado por la base (fila «Soporte del ojal E dentro de la base» 0,999) no hay espesor de tapa que deje ambos ≤ 0,95
(35 mm: desgarro 1,001; 38 mm: pasador 1,02). Se adopta 36 mm (plancha de 38 planeada, como las tapas de 29). Masa total **3 684 → 4 100 kg**
(mesa +229, base +260, soportes E con sus refuerzos +47, lámina −124, portador +5, pastillas +1).

### 9.4 UHMW y portador

Con A36 la torsión de la sección neta del anillo exterior de agujeros del portador pasaba a 1,15 (Ø180, 67 pastillas). Sin cambiar el espesor:
- **Tapones en los ligamentos: no caben** (Ø ≥ t + 8 = 33 mm con ligamento ≥ t = 25 a cada agujero; el mayor círculo libre en el tresbolillo es Ø76).
- Soldadura perimetral mayor o cordones intermedios: no alivian la sección neta (partir el portador en anillos soldados por ambos cantos pide ≥ d + 2·25 + 20 ≈ 250 mm entre anillos de pastillas: con Ø170 cabe pero el área de pastillas baja ≈ 8 % y la presión sube ≈ 9 % (estimación), con lo que presión + planitud pasa de 0,93).
- Agujeros de soldadura en lugar de pastillas (`bx_nw`): ligamento 1,10–1,12 y PV 1,01–1,02.
- **Adoptado: patrón radial con pastillas quitadas del anillo crítico** (más acero en su sección neta; cada paso es un candidato): Ø180, **66 pastillas** (1 menos en el anillo exterior), Ø de corte 180,5 ≤ 185.

| Verificación | FU | Verificación | FU |
|---|---|---|---|
| Presión | 0,64 | Portador: torsión de la sección neta | **0,950** (adv.) |
| Presión + planitud | **0,933** (adv.) | Portador: ligamento de entrada | **0,929** (adv.) |
| PV | 0,876 | Filetes perimetrales ext. / int. | 0,36 / 0,68 |
| Pared (residual) / tornillo | 0,57 / 0,87 | Ø de corte ≤ 185 (geo) | 0,98 |

Barrido (Ø 172–184, ligamento 25–27, con quita de pastillas): el menor FU máximo posible es ≈ 0,91 (Ø178, ligamento 26) y siempre gobiernan
presión + planitud de las pastillas o la torsión del portador; no hay combinación con todo ≤ 0,90 con plancha de 30 y portador A36 de 25.

### 9.5 Cinemática con δ = 33 mm (antes 38)

| Verificación | Antes | Después |
|---|---|---|
| Carrera requerida con margen | 0,959 | 0,959 |
| Sincronía del retorno / peor caso | 0,971 / 0,965 | 0,971 / 0,965 |
| Flanco de reenganche (α ≤ α_máx) | 0,904 | 0,904 |
| Garra: toma / labio en la aproximación / salida / retorno sin traba | 0,440 / 0,135 / 0,150 / 0,428 | sin cambio |
| Bloque-uña libre del pasador siguiente (empuje) / en el empuje guiado | 0,821 / 0,737 | sin cambio |
| Placa-guía libre del seguidor / sin autobloqueo | 0,500 / 0,037 | sin cambio |
| Pasador Q fuera de la mesa | 0,974 | 0,974 |
| Bloque-uña dentro de la luz libre entre anillos (h_disc − 2·t_anillo) | 0,962 | **1,000** (150 = 140 + 10; geo ≤ 1) |
| Bloque-uña sobre la placa-leva / cuerpo sobre la placa-guía (alzado) | 0,559 / 0,561 | 0,613 / 0,612 |
| Cuerpo del cilindro libre sobre la base / oreja inferior E sobre la base | 0,490 / 0,187 | 0,507 / 0,250 |
| Pasador E sobre el refuerzo | 0,185 | 0,500 |
| Soporte E / placas-guía dentro de la base; placas fuera de la mesa | 0,999 / 0,936 / 0,961 | sin cambio |

Gira en todos los casos (FS 0,900 de diseño; contaminada 0,900; borde 0,899: sin cambio). Las verificaciones en planta no dependen de δ; las de
alzado mejoran porque el eje baja 5 mm.

### 9.6 Pendientes

1. ULTRA VST: p_adm, E, μ, PV y α del proveedor (hoy supuestos); desgaste del inox espejo frente al UHMW.
2. WPS disímil 304–A36 con ER309L (AWS D1.6) y probeta de tapón en lámina de 3 mm; verificar g₀ ≤ 0,2 mm en la primera mesa.
3. Base > 20 mm: el núcleo no tiene calibración propia (el crédito BX sale de la FEA de Mindlin del verificador independiente sobre este diseño);
   recalibrar `DBL_CAL` con t_base = 25 si se cambia la geometría.
4. Textos de material del núcleo (exportación de planos) siguen diciendo «S355J2» con el Fy del parámetro (250); el refuerzo pide calidad Z en
   el espesor (con A36: ASTM A770). El generador de planos (`cad/bx3d.py`, `cad/bx_notas.py`) y `Tornamesa_BX_v1.0.html` no se tocaron: el
   modo 1 exporta `disco.tornillos` vacío y los bloques nuevos `disco.lamina`, `disco.tapones` y `disco.costura`.

## 10. Revisión 6 (18-11-2026): calidad de acero POR PIEZA

Decisión del mandante: ASTM A572 Gr. 50 (Fy 345, Fu 450) en las piezas que gobernaban con A36 y espesores menores; ASTM A36 (Fy 250, Fu 400)
en el resto con los espesores de la rev. 5. Aceros especiales sin cambio.

### 10.1 Implementación

- Núcleo (`tt300c.js`), aditivo: claves OPCIONALES `Fy_pr/Fu_pr` (anillos de pasadores), `Fy_base/Fu_base` (plancha base), `Fy_boxE/Fu_boxE`
  (paredes traseras, muñones y tapas del soporte del ojal E) y `Fy_dbl/Fu_dbl` (refuerzo de esquina y atiesador), leídas con `fyOf/fuOf`: sin la
  clave o con valor ≤ 0 se usa el global `Fy/Fu`. El núcleo no las define en `PARAM_GROUPS` (golden y `params_defaults.json` sin cambio); sin ellas
  los resultados son bit-idénticos (prueba contra a67d98e y subconjunto golden). `thermalP` las reduce con k_Fy solo si existen.
- Módulo BX: las define en su grupo (`Fy_pr = Fy_base = Fy_boxE = 345`, `Fu_* = 450`; `Fy_bxc/Fu_bxc` del portador = 345/450; `Fy_dbl = 0`: A36).
- Filas que usan cada calidad: anillos (aplastamiento del agujero y la fila del empotramiento); tapas E (aplastamiento y los dos desgarros);
  paredes E (flexión, corte, CJP pared–pared); base (filas sin refuerzo, modo guiado, torsión, aplastamiento de los tornillos de la placa-guía
  con `Fu_base`); portador (ligamento, torsión: `Fy_bxc`); textos de material de `designDrive` y de la tabla de fabricación.
- Criterio con piezas de distinta calidad (explícito, conservador): la MENOR Fy de las partes involucradas.
  - Flexión base + refuerzo (sección compuesta) y crédito BX de la FEA: mín(Fy_base, Fy_dbl) = 250.
  - Asiento del pivote (base + collar A36): 250.
  - CJP paredes E–asiento (J-E1, J-E2, J-E6): en la línea de fusión la tracción y el corte de la pared pasan tal cual al asiento (tracción en el
    espesor del refuerzo), así que gobierna mín(Fy_boxE, Fy_dbl) = 250 (sin refuerzo: la base).
  - Atiesador tangencial: el del refuerzo (A36, RIB_T = 30 sin cambio).
  - Izaje (σvm de la base) y tornillos del disco del modo 0 (anillo o plancha inferior): el global (A36), del lado seguro.
- Anillos de distinto espesor: el núcleo verifica el pasador de empuje con un solo anillo t = máx(t_pr, t_top, t_bot) = 25. Con t_pr = 22 < t_top = 25
  el anillo superior queda de máx(t_pr, t_top) = 25 (como la masa del núcleo) y el inferior de máx(t_pr, t_bot) = 22. BX agrega (`ringRows`):
  aplastamiento en el anillo inferior de 22 (FU 0,927), flexión del pasador con la luz entre planos medios h − (25 + 22)/2 (0,921) y bisel de la
  soldadura en el anillo de 22 (S 16 ≤ 17: 0,941). Las filas del núcleo quedan (0,817 / 0,910 / 0,800).
- Base bajo el soporte E (t_base = 22): FEA de Mindlin del verificador (copia de `tests/indep_plancha_base_E.py` §4) sobre el JSON de diseño rev. 6
  (refuerzo automático de 65 mm, paredes de 25): nom/dis/cal 0,174/0,548/0,771 y retorno 0,848 con Fy 250, frente al núcleo 0,195/0,575/0,799/1,052.
  El factor del empuje de la rev. 5 (0,937) quedaba 3 % del lado inseguro: se adopta 0,965 (cociente máx. de la FEA rev. 6); el del retorno se deja en
  0,846 (la FEA da 0,806). Pico del retorno en la base sola (t = 22, A572: con Fy 345 FU 0,614) y del calado en la franja del atiesador (A36).
  Filas BX: calado 0,771, retorno 0,890.

### 10.2 Piezas, espesor y calidad

| Pieza | Espesor (mm) | Calidad |
|---|---|---|
| Anillos de pasadores (inferior / superior = máx(t_pr, t_top)) | 22 / 25 | A572 Gr. 50 |
| Plancha base | 22 | A572 Gr. 50 |
| Soporte E: paredes traseras y muñones / tapas | 25 / 25 | A572 Gr. 50 |
| Portador de pastillas (UHMW 30 → saliente 8) | 22 | A572 Gr. 50 |
| Mesa: plancha superior / inferior / almas y nervios | 25 / 20 / 8 | A36 |
| Refuerzo de esquina (automático) / atiesador tangencial | 65 / 30 | A36 + calidad Z (A770) |
| Collar del pivote, marco, orejas | 70, … | A36 |

### 10.3 FU gobernantes (con FEA de la mesa)

| Verificación | FU |
|---|---|
| **CJP paredes E–refuerzo (metal base, mín(345; 250))** | **1,020 — NO CUMPLE** |
| Tapas E: desgarro hacia las paredes / aplastamiento | 0,943 / 0,885 |
| Asiento del pivote con H·e (base 22 + collar 70, Fy 250) | 0,930 |
| Portador: torsión / ligamento | 0,927 / 0,834 |
| BX · anillo inferior de 22: aplastamiento / pasador con luz entre planos medios | 0,927 / 0,921 |
| Pasador entre anillos (núcleo) / anillo (núcleo, t = 25) | 0,910 / 0,817 |
| Refuerzo: tapones / atiesador 30 × 60 | 0,916 / 0,887 |
| Base bajo E (BX, FEA): retorno / calado | 0,890 / 0,771 |
| Pasador vertical E / paredes E flexión | 0,824 / 0,739 |
| Pastillas p + Δp / PV | 0,767 / 0,843 |
| Mesa: plancha superior / inferior (global + local) | 0,782 / 0,785 |

Cinemática sin cambio: carrera 0,959, sincronía 0,971 (peor caso 0,965), reenganche 0,904, luz entre anillos 0,938 (h − 2·25). Masa 3 843 kg
(rev. 5: 4 100). Con `Fy_dbl = 345` (refuerzo y atiesador de A572 Gr. 50 + A770) todo cumple (CJP 0,739; refuerzo automático más delgado; 3 760 kg);
con paredes E de 28 mm también (CJP 0,935), con 30 no (desgarro de las tapas 1,016).

### 10.4 Pendientes

1. Decisión del mandante sobre la CJP paredes E–refuerzo (FU 1,02 con el criterio de la menor): refuerzo y atiesador en A572 Gr. 50 + A770
   (`Fy_dbl = 345`), o paredes de 28 mm, u otro criterio justificado.
2. `packages/web/planos_export.js` (lista de materiales) sigue con un solo texto «A572 Gr.50 (Fy global)» para todo el acero; no se tocó (fuera del alcance).
3. Recalibrar `DBL_CAL` del núcleo con t_base = 22 (hoy crédito BX por cociente de la FEA independiente).
4. Herramientas HTML sin reconstruir (`Tornamesa_v*.html`, `Tornamesa_BX_v1.0.html`).

## 11. Revisión 7 (18-11-2026; reemplazada en carga y presiones por la rev. 9, §13.6): 290 t, 680/600 bar, todas las planchas en A572 Gr. 50 y de 22 mm (reemplaza a la rev. 6)

Configuración por defecto: W_tf = 290, p_relief = 680, p_alarm = 600; global Fy/Fu = 345/450 (ASTM A572 Gr. 50) y claves por pieza en 0 (= global,
siguen disponibles); t_top = t_bot = t_pr = t_base = bx_tc = pv_tbox = pv_tl = 22; atiesador tangencial 22 (clave nueva opcional del núcleo `rib_t`:
ausente o ≤ 0 = RIB_T = 30, bit-idéntico); almas y nervios 8, collar 70, orejas 18, marco 10, refuerzo de esquina automático (45 mm). Lámina 3 mm,
ULTRA VST 30 (saliente 8), 20 °C sin cambio. Capacidad en el bloque bx exportado (`capacidad_nominal_tf`, `revision`).

FU (con FEA de la mesa; sin fallas, gira): tapas E desgarro 0,999 / aplastamiento 0,977; base bajo E (BX, FEA) calado 0,962 / retorno 0,824; anillo
0,900, bisel 0,941; pasador entre anillos 0,905; portador torsión 0,900 / ligamento 0,810; alarma 0,980; paredes E flexión y CJP 0,794; pasador E 0,756;
asiento del pivote 0,653; atiesador 22 × 60: 0,482; pastillas p + Δp 0,747 / PV 0,815; mesa superior 0,692 / inferior 0,465. F_calado 432,6 kN;
FS nom/dis/borde/cont/seco 4,124/1,396/1,118/1,117/1,320. Cinemática: carrera 0,959, sincronía 0,971, reenganche 0,904, luz entre anillos 0,904.
Masa 3 721 kg. Las tapas E son lineales en p_relief (F_calado ∝ p): 1,006 × 680/700 = 0,977.

FEA de la base bajo el soporte E: con la malla de 40 mm de la calibración el sistema es singular (paredes de 22 mm); con 20/25/30/35 mm no converge en
malla (calado 0,865/0,900/0,962/0,816; retorno 0,824/0,654/0,666/0,471; núcleo 0,831/0,785). Se reemplaza el crédito por la envolvente (factor 1,158 en el
empuje y 1,050 en el retorno sobre la fila del núcleo, con t_base ≥ 22; sin crédito por espesor). Pendiente: estudio de convergencia de malla de la FEA
de la base (máscara rígida de soportes delgados) y recalibración de `DBL_CAL` con la geometría rev. 7.

### 11.1 Planos de fabricación (cad/, 18-11-2026)

`python3 cad/generar_paquete.py <JSON BX> --out <dir>` genera el juego BX rev. 7 desde el JSON (fuente única; sin valores a mano):

- **INT-021** (pieza nueva, solo con `bx_disc_modo = 1`): lámina inoxidable espejo soldada a la mesa: planta con los paneles y la junta, tabla
  de tapones por anillo, tabla de paneles, detalles de la junta a tope CJP (J30), del tapón Ø14 relleno = t esmerilado a ras (J34) y de las
  costuras perimetrales (J35 exterior, J36 interior), secuencia de soldadura por zonas (`disco.fabricacion`), g₀ ≤ 0,2 mm, WPS disímil 309L
  calificada (AWS D1.6; D1.3 como referencia del tapón en lámina ≤ 4,8 mm) y probeta de tapón antes de producción. INT-016 (disco) e INT-017
  (tornillos) quedan para el modo 0; en el modo 1 no hay roscas del disco en MES-003 / MES-004.
- Registros de códigos: variante «BX-L» (lámina soldada) en `VAR_CODIGOS` (base, placas-guía, mesa inferior y anillo, cubo, pivote, soporte E
  22, pasadores E y Q) y `VAR_REFUERZO` (BAS-045: refuerzo 550 × 550 × 45; BAS-046: atiesador 22 × 60 × 500). Rev. L: BAS-047, refuerzo 550 × 550 × 40 (BAS-045 anulado; §13.16).
- Materiales del soporte E, refuerzo (A770, calidad Z) y portador tal como los exporta el núcleo (A572 Gr. 50), sin «S355J2»; cajetín con la
  capacidad `W_tf` (290 t) y la presión de alivio `p_relief` (680 bar) del JSON.
- Sin bloque «bx» el juego TT300-C no cambia (DXF de GEN-001, GEN-003, GEN-005, GEN-008, GEN-012, CON-007, CON-009, BAS-001, BAS-012, MES-003
  y MES-011 comparados entidad por entidad con HEAD).

## 12. Revisión 7c (19-11-2026): mesa con una plancha completa por nivel (`bx_mesa_entera = 1`, por defecto)

Decisión del mandante (ingeniero revisor): cada nivel de la mesa (superior e inferior) es **una plancha completa Ø2000 × 22 de ASTM A572 Gr. 50**
con los 28 agujeros Ø85 H7 de los pasadores de empuje en la misma pieza, en lugar del disco Ø1720 (MES-001 / MES-003) más el anillo de pasadores
Ø2000/Ø1720 (MES-002 / MES-004) en 4 segmentos de 90° con empalmes CJP y unión soldada circunferencial plancha–anillo.

- Parámetro `bx_mesa_entera` (grupo BX): 1 = plancha entera (por defecto); 0 = disco + anillo (revisiones anteriores, sin cambios).
- Exige `t_pr = t_top = t_bot` (una sola plancha por nivel): si no, la fila geométrica «BX · Mesa de plancha entera: un solo espesor por nivel»
  falla (NO CUMPLE), el validador da un error y `BX.exportBX` lanza un error claro (no se emiten planos).
- Las uniones plancha–anillo y los empalmes CJP de los segmentos (que solo existían en el generador de planos: juntas J11–J13) no aplican: fila informativa.
- Masas: el núcleo (`massesMesa`) ya suma el disco Ø 2·R_anillo,int con t_top / t_bot y la corona R_anillo,int…R con máx(t_pr, t); con espesores
  iguales es exactamente la plancha completa (sin doble conteo en el traslape R860…R1000): fila informativa con el cálculo independiente.
- FEA de la mesa: sin cambio (mismos espesores y misma rigidez; la FEA del núcleo no modela la unión plancha–anillo). FU gobernante 0,999
  (tapas del cajón E, desgarro a calado), estado CUMPLE, igual con `bx_mesa_entera = 0`.
- JSON de diseño: bloque `bx.mesa = { plancha_entera, D, t, agujeros: { n, d, ajuste, R }, formato_min, masas, nota }` que el generador de planos usa para
  dibujar MES-001 / MES-003 como planchas completas y quitar MES-002 / MES-004 con sus soldaduras. Compra: plancha de 22 mm de al menos 2000 × 2000.

## 13. Revisión 7d (19-11-2026): cilindro hidráulico FABRICADO (`bx_cyl_on = 1`, por defecto)

Decisión del mandante: el cilindro deja de ser comercial (ACC-013 especificación de compra) y se fabrica según su croquis. Parámetros nuevos `bx_cyl_*`
(grupo «TT300-BX · cilindro hidráulico fabricado»); el núcleo recibe `d_rod = 65`, `pv_Fyrod = 520`, `c_rod = 84` y `m_cyl = 45` como valores por defecto
del módulo (tt300c.js sin cambios; `BX.defaults({ cyl: false })` vuelve al comercial). Verificaciones en el grupo **«Cilindro»** (58 filas, `sys = est`);
bloque **`bx.cilindro`** del JSON = fuente única de las láminas (cotas, tolerancias, Ra, alojamientos de sellos, puertos, pares, secuencia).

### 13.1 Hipótesis y criterios

| Tema | Hipótesis / criterio | Referencia |
|---|---|---|
| Presiones | Servicio a p_alivio 680 bar; prueba hidráulica a 1,25·p_alivio = **850 bar** (cada cámara, pistón a tope) | Decisión del mandante |
| Admisibles | Servicio: Fy/1,5 (corte Fy/(1,5·√3)); prueba: 0,9·Fy (corte 0,9·Fy/√3); aplastamiento de contacto 0,9·Fy en ambos (AISC J7, conservador) | Criterio del proyecto |
| Fuerzas | Calado p·A = 432,6 kN; cámara anular p·(90² − 65²)·π/4 = 207,0 kN (retorno con p_alivio, conservador frente a 200 bar); tapa delantera: el mayor entre p·A (fin de carrera con el vástago libre) y p·A_an | Equilibrio |
| Camisa | Barra hueca ST-52 (St 52-3 ≈ S355J2) 132 × 80 maquinada a Ø130 × Ø90 H8 bruñida; Fy 345, Fu 470 | Mandante |
| Fondo | Copa (placa + falda de 44) torneada de plancha de 80; con S355J2 (Fy 325 a 63 < t ≤ 80) UG-34 pide **28 mm** y el cuerpo deja c_vástago 77 < 83 (no cabe el cuello del ojal del vástago entre las mejillas del bloque-uña): se adopta **S460NL (EN 10025-3, Fy 410) de 21 mm** (UG-34 pide 20,92). La CJP con la camisa queda a 45 mm de la placa (zona de membrana) y lleva el puerto A | ASME VIII-1 UG-34 (C = 0,33·m ≥ 0,20) con S = Fy/1,5; Roark Tabla 11.2 caso 10b |
| Tapa | M110 × 2 en 30 (L_e = 23 descontando garganta, salida y chaflán); sellos y o'ring estático (espiga Ø89,5 f7) por DENTRO de la rosca: la zona roscada (pared 10) no ve presión. Por eso la tapa mide 57 (espiga 12 + rosca 30 + reborde 15) y no 45: el croquis pedía la espiga y la rosca en los mismos 30 mm, lo que no es construible (se eligió lo conservador: la rosca completa de 30) | FED-STD-H28 (áreas de arranque) |
| Pistón | 28 mm (sello de doble efecto ISO 7425-1 entre dos guías ISO 10766, resaltes de 3 mm) + tuerca ranurada M48 × 2 de 20 = 50; la tuerca es el tope del retraído contra el fondo y deja el hueco del puerto A | VDI 2230 (F_S = F_V + Φ_n·F_A, Φ_n 0,25, F_V = 207 kN, M_A 1430 N·m) |
| Vástago | Ø65 f7 cromado común (Fy 520: dato confirmado por el mandante 19-11-2026; Fu 700 supuesto, no gobierna), cromo ≥ 20 µm, Ra ≤ 0,2; ojal soldado por fricción (ISO 15620, procedimiento calificado WPS-CIL-03 aceptado por el mandante 19-11-2026) a 95 mm del eje del ojal, rectificado y cromado después | AISC 360-22 H1/E3 |
| Ojales | Trasero: orejeta R80 × 50 (S355J2) soldada al fondo (CJP en K) con rótula **GE70ES** (d 70 = pasador E, D 105, B 49 ≤ 54 entre tapas, C 40; C₀ = 1200 kN, dato confirmado por el mandante 19-11-2026). Vástago: R68 × 50 con agujero Ø90 H9 **sin rótula**: la GE90ES (D 130, B 60) no cabe en Ø ≤ 136 ni en la horquilla de 54 | ASME BTH-1 §3-3.3 (N_d = 3) |
| Puertos | G 3/8 (ISO 1179-1): el retorno saca 20,9 L/min por cilindro por el puerto A (G 1/4 con paso Ø8 daría 6,9 m/s > 5) | Criterio del proyecto (≤ 5 m/s) |
| Amortiguación | No lleva: retorno al tope a 54,8 mm/s < 0,1 m/s (criterio usual de catálogos Parker/Bosch Rexroth, confianza C); masa en movimiento ≈ 78 kg, E_c ≈ 0,12 J; el avance (10,5 mm/s) no llega a la tapa (s_usada 220,4 de 235) | ISO 4413 §5.4 |

### 13.2 Resultados (FU servicio / prueba)

Camisa Lamé 0,983 / 0,911 (Pm ASME VIII-2 0,827; p_y 1037 bar); fondo Roark 0,857 / 0,793, UG-34 0,992 / 0,846; CJP fondo–camisa 0,499 / 0,462;
rosca de la tapa (camisa / tapa) 0,468 / 0,434 y 0,574 / 0,532; tracción de la camisa en la rosca 0,499 / 0,462; vástago flexocompresión 0,846 (núcleo igual),
Euler 0,428, garganta de la rosca M48 0,468 / 0,364, filetes 0,798 / 0,621, tuerca 0,522; resalte 0,655 / 0,819; pistón (resalte de la ranura) 0,775 / 0,718;
soldadura por fricción 0,793; ojal del vástago 0,698 / 0,537 / 0,710; ojal trasero 0,721 / 0,567 / 0,738, CJP en K 0,526, cuello 0,592; rótula 0,721.
Largo: e_cuerpo 75 + cuerpo 361 (fondo 21 + interior 283 + espiga 12 + rosca 30 + reborde 15) + c_vástago 84 = 520; camisa 279 (corte 285).
Estado global con FEA: CUMPLE (FU máx. 0,999, tapas del cajón E, sin cambio).

### 13.3 Revisión 7e (19-11-2026): confirmaciones del mandante, fila térmica y esquema

- Datos confirmados por el mandante 19-11-2026: C₀ de la GE70ES = 1200 kN; sellos 680 bar de trabajo y 850 bar de prueba (la fila pendiente pasa a dos
  verificaciones: p_alivio ≤ 680 y p_prueba ≤ 850, FU 1,000); vástago cromado común Fy 520; soldadura por fricción con procedimiento calificado WPS-CIL-03.
- Escenario térmico: con el cilindro fabricado la fila «aceite atrapado tras el calado» compara con p_prueba = 1,25·p_alivio = 850 bar (gancho P.__bx.p_prueba_cil;
  sin __bx el núcleo no cambia): FU 0,648 → 0,800 a 20 °C y 1,375 → 1,698 a 80 °C (fila fuera del alcance térmico, informativa). Las filas p_hold + Δp y
  p_ret + Δp siguen con p_max_cil = 700 bar (10 000 psi); para el cilindro fabricado la presión de trabajo confirmada de los sellos es 680 bar (pendiente de decisión:
  bajar p_max_cil a 680 o mantener 700); a 80 °C la válvula de alivio térmico del tramo aislado sigue siendo necesaria.
- Lámina nueva ACC-036: esquema retraído / extendido a la misma escala (1:2,5), alineados por el eje E, con las medidas ojo a ojo 520 / 755, carrera 235,
  cuerpo 361, e_cuerpo 75 y c_vástago 84 / 319. La rótula comercial pasa al código ACC-045 (ACC-036 es la lámina del esquema).

### 13.4 Estudio del ojal del vástago (rev. 7e) y revisión 7f (19-11-2026)

En planta el mecanismo es plano (pasadores verticales E y Q): una rótula en Q no cambia la cinemática. El ojal liso H9/f8 de 50 puede tomar momento en alzado
por (i) la componente axial de la reacción H de la placa-guía por el brazo l_Q = 74,5 (máximo del empuje a calado: H = 94,0 kN con φ = 41,7°, H·sen φ = 62,5 kN,
**M_H = 4,66 kN·m**; cota con los 94 kN axiales: 7,0 kN·m) y (ii) un desnivel Δz entre los ejes E y Q (M = k_c·Δz/L).
Script del estudio: `scratchpad/bx7e/estudio_ojal.js` (no forma parte del repositorio; solo evaluación).

| Opción | FU vástago (100 % de M: 4,66 / 7,0) | FU soldadura por fricción | Cambios |
|---|---|---|---|
| **Adoptada: Ø65, ojal liso H9/f8** | 0,846 con el reparto real (el bloque-uña toma M_H) · 1,024 / 1,181 si todo fuera al vástago | 0,793 · 1,025 / 1,233 | Tolerancia Δz E–Q ≤ ±1 mm |
| GE90ES en el ojal del vástago | ≈ 0,846 | 0,793 | Ojal R 85,5, horquilla 64, R_cubo 87,5, c_vástago ≥ 91 (no cabe con 520), cajón E con b_ojal 60 (base bajo E 1,019): no cumple sin rediseño |
| GE70ES + pasador Q escalonado | ≈ 0,846 (pasador Ø70: 0,86) | 0,793 | Ojal R 75 y R_cubo ≥ 77 (parámetro nuevo en el núcleo) |
| Vástago Ø70, ojal liso | 0,677 · 0,810 / 0,927 | 0,844 / 1,011 | Alojamientos nuevos; pared de 4,7 mm bajo la espiga |

Reparto: el bloque-uña toma M_H por el contacto contra el pasador P sin despegue (F·h/6 = 466,8·140/6 = 10,9 kN·m ≥ 4,66; presión de borde × 1,43, Hertz × 1,20);
su rigidez rotacional (≈ 8×10⁹ N·mm/rad, orden de magnitud) es ≈ 4,5 veces la del cilindro articulado en E (k_c ≈ 1,8–2,2×10⁹), y con el giro libre del ajuste
H9/f8 (0,72…3,54 mrad) al vástago le llega ≈ 0 (≤ 18 % sin holgura). **Recomendación: mantener la opción adoptada con la tolerancia de desnivel.**

Revisión 7f (aprobada por el mandante 19-11-2026):
- **Tolerancia de desnivel E–Q ±1 mm** (`bx_cyl_dz`): cada eje a su cota ± 0,5 sobre la base (cota en CON-010; nota en BAS-012, ACC-020, CON-007, CON-010 y ACC-036).
  Filas geo del grupo «Cilindro»: Δz 1,0 ≤ Δz_adm = M_adm·L/k_c con holgura nula en el retraído (el más rígido) = 1,00 mm (FU 0,996; el estudio daba 1,27 mm a
  L = 544, posición del M_H máximo; con el giro libre mínimo del ajuste 1,38 mm), M_adm = 4,26 kN·m; reparto del momento M_H 4,66 ≤ F·h/6 10,89 kN·m (FU 0,427).
- **p_max_cil = 680 bar** en los valores por defecto del módulo (CYL_CORE; el núcleo sin __bx no cambia). Filas que dependen de p_max_cil (todas del escenario
  térmico, fuera del alcance térmico, informativas): p_hold + Δp 0,696 → 0,716 (20 °C) y 1,786 → 1,839 (80 °C); p_ret + Δp 0,286 → 0,294 y 1,376 → 1,417; válvula de
  alivio térmico «no hay» 0,696 → 0,716 y 1,786 → 1,839 (a 80 °C: instalar alivio térmico); «tras el calado» compara con 850 bar (sin cambio: 0,800 / 1,698).
  «Alivio dentro de la presión nominal» usa p_rated (10 000 psi = 700 bar): 0,971 sin cambio. Veredicto: CUMPLE (sin cambio).

### 13.5 Revisión 8 (20-11-2026): observaciones del fabricante hidráulico (aprobadas por el mandante)

- **Fondo rediseñado** (criterio: ningún sello del pistón pasa sobre la soldadura ni su ZAC; el pistón trabaja solo en la camisa bruñida): bloque macizo de
  **S355J2 (EN 10025-2), t = 37 mm** = pestaña Ø130 h11 × 10 + espiga Ø90 g6 × 27 que entra en la camisa (ajuste con juego; su cara es el tope del retraído,
  la tuerca del pistón apoya contra ella); torneado de plancha de 40 (Fy 345 a t ≤ 40). Sin falda. Ojal trasero (ACC-030) soldado al bloque (J38, sin cambio).
- **Soldadura fondo–camisa J37: CJP en J de un lado** (bisel J en el extremo de la camisa, hombro de la pestaña a escuadra, la espiga integral hace de
  respaldo permanente; separación de raíz 3). Se eligió CJP y no PJP + filete porque la unión retiene presión y empotra la camisa (flexión de borde P + Q):
  la CJP da sección plena, se inspecciona por UT y no deja raíz sin fundir expuesta a la fatiga; lleva un filete de refuerzo z6 en el pie del lado del bloque
  (suaviza la transición; no se cuenta en la resistencia).
  FU primaria 0,272 / 0,252 (prueba); P + Q (ASME VIII-2 §5.5.6.1, ≤ S_PS = 2·Sy; prueba ≤ 0,9·2·Sy) 0,583 / 0,809. UG-34 con C = 0,33·m ≥ 0,20 para la junta nueva (croquis (g) con espiga integral).
- **Distancia del plano de la soldadura a la cara trasera del pistón en el retraído = 47 mm** (espiga 27 + tuerca 20) ≥ 20 mm (fila geo, FU 0,426); el primer
  sello recorre solo la camisa bruñida (fila geo, FU 0,659). Bruñido del Ø90 H8 en toda la carrera DESPUÉS de soldar y del alivio de tensiones (nota en ACC-028).
- **Puerto A**: en el bloque no es factible con L0 = 520: el refrentado Ø34 de G 1/2 necesita ≥ 40 mm de bloque fuera de la camisa (cuerpo + 18 mm; e_cuerpo
  bajaría a 56 y el ligamento de la orejeta a 3,5 mm). Se dejó **en la camisa, junto al fondo**, sobre el hueco de la tuerca en el retraído (paso Ø12; refrentado
  lejos de la CJP, FU 0,876; paso libre, FU 0,800). Desviación de lo pedido: queda para decisión del mandante / fabricante.
- **Largos** (L0 = 520 y carrera 235 se mantienen): e_cuerpo 65 + cuerpo 377 (fondo 37 + interior 283 + espiga de la tapa 12 + rosca 30 + reborde 15) +
  c_vástago 78 = 520; camisa 349 (corte 355). El cajón E sigue cumpliendo (holgura sin cambio).
- **Puertos G 1/2** (ISO 228-1, ISO 1179-1, sello ED) A y B. B cabe en la pared de 20: fondo de la rosca a r 48,7 ≥ 47 (FU 0,964), el agujero roscado termina
  en x = 287,8 < 295 (inicio del refrentado de la M110, FU 0,976), paso Ø8 libre del pistón en la carrera (FU 0,996).
- **S3 (o'ring estático pistón–vástago)**: o'ring métrico **50 × 4 NBR 90 con anillo de apoyo** (ISO 3601-2), ranura en el agujero del pistón Ø56,4 H9 × 8,2
  sobre la espiga Ø50 (el vástago no se ranura). Nota: el fabricante mencionó «Ø42», a confirmar.
- **Tabla «Datos técnicos y capacidad del cilindro»** (bloque `bx.cilindro.capacidad`, 16 filas) en ACC-013, resumen en ACC-036 y especificación hidráulica en
  GEN-008: empujes 432,6 kN (680), 381,7 (600), 309,8 a 487 bar (diseño), 387,3 a 609 bar (grasa contaminada), retracción 60,9 / 207,0 kN (200 / 680), prueba
  540,7 kN (850); caudales, velocidades (10,5 / 54,8 mm/s) y volúmenes (1,495 / 0,715 L); sellos 680 / 850; mangueras 3/8" de 10 000 psi (690 ≥ 680);
  racores G 1/2 con reducción a 3/8"; línea A 4,9 m/s ≤ 5 con 3/8" (preferible 1/2"); cilindros en paralelo, alivio común, bomba con compensador de presión, SIN
  divisor de caudal (iguala desplazamientos y puede intensificar la presión en un cilindro trabado); compra comercial: ≥ 45 t a 700 bar, con 50 t regular el
  alivio para F ≤ 432,6 kN.
- Desnivel E–Q (rev. 7f) con el cuerpo nuevo: con holgura nula en el ojal la fila da 1,048 y pasa a **informativa**; la fila de verificación usa el giro libre
  mínimo garantizado del ajuste H9/f8 (0,72 mrad): Δz 1,0 ≤ 1,329 mm (FU 0,753).
- Láminas: ACC-013 con la tabla de capacidad (3 columnas de pares dato–valor) y el corte a 1:2,5 (antes 1:2) para que quepa en A1; ACC-028 con los puertos A y B
  G 1/2 (núcleo Ø18,6), ACC-029 rehecha (bloque con espiga), ACC-032 con la ranura del o'ring S3 50 × 4, ACC-036 con el resumen de capacidad, GEN-008 con la
  especificación hidráulica; par de los racores G 1/2 con sello ED 130 N·m (valor usual de catálogo, a confirmar con el racor). Paquete: exit 0, controles en 0.

| Fila (FU servicio / prueba) | Rev. 7f | Rev. 8 |
|---|---|---|
| Fondo, flexión de placa (Roark) | 0,857 / 0,793 | 0,328 / 0,304 |
| Fondo, UG-34 | 0,992 / 0,846 | 0,467 / 0,394 |
| CJP fondo–camisa (primaria) | 0,499 / 0,462 | 0,272 / 0,252 |
| CJP fondo–camisa P + Q (nueva) | — | 0,583 / 0,809 |
| Distancia soldadura → pistón (nueva, ≥ 20 mm) | — | 47 mm (0,426) |
| Puerto A, refrentado lejos de la CJP | 0,957 | 0,876 |
| Puerto A, velocidad en el paso | 0,887 | 0,616 |
| Desnivel E–Q | 0,996 | 0,753 (holgura nula 1,048, informativa) |
| Ojal trasero libre del soporte E | 0,881 | 0,806 |
| Cuello del ojal del vástago | 0,988 | 0,987 |

### 13.6 Revisión 9 (20-11-2026): carga de diseño 250 t, alivio 540 bar, ejes sin tratamiento térmico y buje templado del seguidor (decisiones del mandante)

**Valores por defecto** (`A36_DESPUES` de tt300bx.js y grupo BX): `W_tf` 250 t (rev. 7–8: 290), `p_relief` 540 bar y `p_alarm` 480 bar (rev. 7–8: 680 / 600). FS del giro en el caso
de diseño 1,267 ≥ 1,25 (FU 0,987); con 530 bar no cumple (prueba en tests/test_tt300bx.js). La geometría del cilindro (Ø130 × Ø90, vástago Ø65, L0 520, carrera 235) no cambia;
`p_max_cil` de los sellos sigue en 680 bar.

**Ganchos aditivos del núcleo** (tt300c.js lee `P.__bx`; sin `__bx` es bit-idéntico: `tests/indep_tt300c.py` «sin diferencias», prueba de la base a67d98e y golden):

| Clave de `P.__bx` | Efecto | Norma |
|---|---|---|
| `Fb_redondo` = 1,25 (`bx_Fb_red`) | Flexión de pasadores macizos Fb = 1,25·Fy/Nd: pasador E, pasador Q, pasador de empuje (biapoyado) y pivote | ASME BTH-1-2020 §3-2.3.3 (confirmado por el mandante) |
| `kFy_pQ` = Fy_Q / Fy_pp | Pasador Q con su propio Fy (315) y el E con `Fy_pp` (325); cociente: en el escenario térmico se aplica al Fy reducido a T | EN 10025-2 (S355J2+N, 63 < t ≤ 80: 325; 80 < t ≤ 100: 315) |
| `brg_min` | Aplastamiento con mín(Fy pasador, Fy plancha): tapas del cajón E, horquilla del bloque-uña en Q, asiento del pivote (y ojal del vástago en el módulo) | AISC 360-22 §J7 |
| `mq_split` | Pasador Q por combinaciones simultáneas: (a) empuje a calado F_calado + H del empuje guiado; (b) retorno F_ret + N_atasco (el atasco ocurre al retraer). Gobierna la mayor | ASME BTH-1 §3-3.3 / §3-2.3.3 |
| `k_base`, `td_min` | El refuerzo de esquina se elige con el mismo factor de la FEA de la base que aplica la fila BX y no baja del espesor de la calibración (45 mm; rev. L: 40 mm, FEA repetida, §13.16) | ASME BTH-1 §3-2.3; docs/bx §11 |

**Materiales (sin tratamientos térmicos de proceso)** — bloque `bx.materiales` del JSON (fuente única de las láminas):

| Pieza | Material | Fy de cálculo |
|---|---|---|
| Pasador E Ø70 (ACC-014) | S355J2+N barra redonda (EN 10025-2), sin bonificado ni temple | 325 (63 < t ≤ 80) |
| Pasador Q Ø90 (ACC-016) | S355J2+N barra redonda, sin tratamiento; extremo rebajado Ø70 k6 | 315 (80 < t ≤ 100) |
| Pasadores de empuje Ø85 (MES-012) | 42CrMo4+QT / AISI 4140 bonificado de stock (EN 10083-3), SIN temple por inducción | 650 (40 < d ≤ 100); Fy_surf = 650 |
| Pivote Ø120 (PIV-001) | C45+N (EN 10083-2), sin tratamiento (confirmar con el fabricante del buje autolubricado Ø150/Ø120 × 80 la dureza mínima del eje) | 275 (100 < d ≤ 250) |
| Bloque-uña (ACC-027) | 34CrNiMo6+QT; asiento SIN temple: Hertz conforme con Fy_sup = mín(650, 800) = 650 → FU 0,319 (cumple) | 800 |
| Placas-guía (ACC-020/024) | 42CrMo4+QT (pista del seguidor), canto desnudo fresado y engrasado, SIN revestimiento inoxidable | 750 |
| Buje del seguidor (ACC-046, nuevo) | 42CrMo4+QT templado por inducción 55–60 HRC, capa ≥ 4 mm, revenido 180 °C | núcleo 750 |

Pasadores de empuje soldados: CE_IIW ≈ 0,80 (composición típica; ≈ 0,90 con los máximos): no precalificado (AWS D1.1:2020 Tabla 5.3), WPS por ensayo, precalentamiento por el
método de control de hidrógeno del Anexo B (Zona III, H4, restricción alta: del orden de 250–300 °C, con el CE del certificado 3.1), interpase ≤ 300 °C y bajo la temperatura de revenido.

**Buje del seguidor** (`bx_buje = 1`): copa Ø90 f7 × 46 (fondo 8) sobre el extremo del pasador Q rebajado a Ø70 k6 (H7/k6), hombro a z = 70 con acuerdo r 3, retenida por un
tornillo ISO 10642 M12 × 25 10.9 con fijador medio; Ø exterior = d_Q, así el seguidor no cambia. Se eligió 42CrMo4 templado por inducción y no 16MnCr5 cementado: la profundidad del
corte máximo de Hertz pide capa ≥ 2·0,786·b y la cementación usual (CHD 0,8–1,2) no la da. Filas nuevas (sustituyen a las de la zapata: presión p = H/(l·t), revestimiento, largo y la
pendiente de la zapata plana sobre el canto curvo): Hertz de línea buje–canto en TODO el contorno real (61 posiciones del empuje con N = h(μ)·F_calado·η y el retorno guiado completo
con N = F_ret/sen φ(L)), radio local del canto (1/R_ef = 1/r + 1/R_c), largo de contacto t − 2 = 28 mm, p₀ ≤ 1,67·Fy del canto (750).
μ: la cinemática, la sincronía y el autobloqueo siguen con μ_A,d = 0,20 (inox–inox), mayor que el acero–acero engrasado, conservador en esas filas; las cargas del seguidor se evalúan
con 0,20 y con `bx_mu_ss` = 0,10 y cada fila toma la mayor (con 0,10 la H máxima sube 12,6 %: 80,7 → 90,9 kN; gobierna el pasador Q y el Hertz del empuje).

**Fila anómala** (plancha base bajo el soporte E, empuje a calado, FU 1,003 con 540 bar): el núcleo elige el espesor del refuerzo de esquina con su FU (objetivo ≤ 0,90) SIN el factor
1,158 de la envolvente de la FEA que aplica `baseCredit`; con menos presión el núcleo bajaba el refuerzo de 45 a 35 mm (FU núcleo 0,866) y la fila BX quedaba en 0,866 × 1,158 = 1,003.
Corrección: ganchos `k_base` (el núcleo elige con el mismo factor) y `td_min` = 45 (el factor se calibró con 45 mm; fuera de esa geometría no está validado). Resultado: 45 mm,
FU 0,764 (rev. 8: 0,962 a 680 bar; sin `td_min`, con solo `k_base`, quedaba 40 mm y 0,873).

Otros: con 540 bar el paso automático de los tapones de la lámina subía de 95 a 175 mm (232 → 133 tapones) y la separación mínima quedaba ∞ (FU 0: ningún par en la
malla de búsqueda; ahora se calcula la distancia exacta). Se fija `bx_s_tap` = 95 mm: se conserva el patrón de 232 tapones de las rev. 7–8 (INT-021 sin cambio de geometría),
más conservador (corte del aporte 0,432 → 0,343; arrastre local 0,572 → 0,454).
La curva de la placa-guía la elige el núcleo con las cargas (mín. de máx(H·F_calado, N_atasco)): con 540 bar cambia (tope del flanco 539 → 541 mm, hombro R79,1 → R75,4, cresta R221 → R286;
N_atasco 97,2 → 86,7 kN, H 74,6 → 80,7 kN): ACC-020/024 y el pasador Q pasan a la clase de geometría «BX-L9».

| Fila (FU) | Rev. 8 | Rev. 9 |
|---|---|---|
| FS del accionamiento en el caso de diseño | 0,895 | 0,987 (FS 1,267) |
| Alarma bajo el alivio / presión de diseño frente a la alarma | 0,980 / 0,812 | 0,988 / 0,888 |
| Pasador vertical E: flexión / corte | 0,756 / 0,449 | 0,961 / 0,714 |
| Pasador Q: flexión (horquilla) | 0,686 | 0,918 (μ 0,20) → **0,976** (μ 0,10, gobierna (a)) |
| Pasador Q: corte doble | 0,272 | 0,445 |
| Pasador Q: flexión / corte en el hombro del rebaje Ø70 (nuevas) | — | 0,679 / 0,520 |
| Buje–pasador Q: aplastamiento (lineal con excentricidad, nueva) | — | 0,836 |
| Tapas del cajón E: aplastamiento (pasador más blando) | 0,977 | 0,824 |
| Horquilla del bloque-uña en Q: aplastamiento | 0,168 | 0,338 |
| Ojal del vástago sobre el pasador Q: aplastamiento | 0,710 | 0,582 |
| Pasador de empuje: flexión / corte / aplastamiento en el anillo | 0,905 / 0,369 / 0,900 | 0,707 / 0,361 / 0,715 |
| Bloque-uña: Hertz conforme del asiento (sin temple) | 0,155 (templado) | 0,319 |
| Pivote: flexión / aplastamiento en el asiento / asiento con momento | 0,176 / 0,097 / 0,653 | 0,281 / 0,103 / 0,692 |
| Hertz buje–canto, empuje a calado (cresta cóncava R286, μ 0,10) | — | 0,970 |
| Hertz buje–canto, atasco del retorno (primer contacto, hombro R75,4) | — | 0,786 |
| **Hertz buje–canto, atasco del retorno en el flanco recto (envolvente)** | — | **1,145 — PENDIENTE** |
| Capa templada del buje (2·0,786·b ≤ 4 mm) | — | 0,464 |
| Plancha base bajo E, empuje a calado (BX) | 0,962 (45 mm) | 0,764 (45 mm; anómala sin corregir: 1,003 con 35) |
| Sellos: alivio / prueba frente a 680 / 850 | 1,000 / 1,000 | 0,794 / 0,794 (prueba 675 bar) |
| Camisa Lamé (servicio / prueba) | 0,983 / 0,911 | 0,781 / 0,723 |
| Vástago flexocompresión | 0,846 | 0,657 |
| Aceite atrapado tras el calado (20 / 80 °C, frente a 1,25·p_alivio) | 0,800 / 1,698 | 0,800 / 1,931 (informativa) |
| p_hold + Δp (20 / 80 °C) | 0,716 / 1,839 | 0,627 / 1,750 (a 80 °C: válvula de alivio térmico) |
| Pastillas: presión / con planitud / PV / pared | 0,834 / 0,949 / 0,884 / 0,861 | 0,720 / 0,835 / 0,763 / 0,743 |
| Portador: torsión / ligamento; costura exterior de la lámina | 0,612 / 0,523; 0,708 | 0,486 / 0,415; 0,612 |

**Decisión pendiente del mandante**: el contacto buje–canto en el atasco del retorno, en el flanco recto de reenganche (R = ∞, φ = 55,3°, N = 74,1 kN), da p₀ = 1434 MPa > 1,67·750
(FU 1,145) con el canto sin templar. La estimación a mano (R79 cóncavo, FU ≈ 0,85) corresponde al primer contacto (0,786 con la curva nueva); la envolvente encuentra el flanco.
Opciones: (a) temple por inducción del canto en el flanco y el hombro (Fy superficial ≥ 859 MPa); (b) placa-guía de 40 mm (FU ≈ 0,98); (c) p_ret ≤ 150 bar (FU ≈ 0,99).
Estado global: «NO CUMPLE / PENDIENTE DE DECISIÓN» (único pendiente crítico; giro y estructura cumplen). El Hertz del empuje (0,970) y el pasador Q (0,976) quedan en advertencia.

Planos (`python3 cad/generar_paquete_bx.py --out scratchpad/bx9/out`): ACC-046 nueva (buje: corte, vista inferior, tabla y notas); ACC-014 con el rebaje de Q y los materiales
S355J2+N; ACC-020/024 sin capa templada (detalle B del canto desnudo y nota del buje); MES-012 sin banda templada y con la soldabilidad del 42CrMo4; PIV-001 C45+N con la nota del
buje; ACC-027 asiento sin temple; GEN-005/006 (materiales y tratamientos) con los grados del mandante; GEN-008 y ACC-013 con la capacidad a 540 bar.

#### Revisión 9b (21-11-2026): presión de retorno limitada a 150 bar (opción C del mandante)

`p_ret` = 150 bar en `A36_DESPUES` (núcleo: 200), con una válvula reductora de presión y un alivio propio en la línea B del retorno, regulados y precintados
(fila «Circuito» de la tabla de capacidad en ACC-013/036 y GEN-008). Es el mayor valor redondo con el Hertz buje–canto del atasco ≤ 1: 150 bar → 0,990;
155 bar → 1,006; 200 bar → 1,145. Fuerza de retracción: 45,7 kN a 150 bar (antes 60,9 kN a 200 bar).

- La curva de la placa-guía la elige el núcleo con máx(H·F_calado, N_atasco): con 150 bar vuelve EXACTAMENTE a la curva de la rev. 8 (tope del flanco 539 mm,
  hombro R79,1, cresta R221,3; contorno idéntico al de ad59755). ACC-020/024 vuelven a su clase «BX-L»; solo el pasador Q queda en «BX-L9».
- Refuerzo de esquina: con 150 bar el núcleo pasaba a 50 mm sin atiesador (fuera de la geometría de la calibración de la FEA de la base). Gancho aditivo
  `rib_req`: con `k_base` se exige la configuración calibrada (45 mm + atiesador 22 × 60). Sin `P.__bx` el núcleo no cambia.
- **Destrabe y conducción del retorno a 150 bar** (fila nueva «BX · Retorno con p_ret 150 bar»): F_req = F_arranque de los sellos (A_anular·20 bar, conservador frente
  a los 5–10 bar de catálogo; ISO 10100) + μ·(m_bloque + m_cil)·g/η, con η = (cos φ − μ sen φ) − k_E(sen φ + μ cos φ) = 0,334 en el peor punto de la conducción
  (μ = 0,20, el mayor) → 6,73 kN ≤ 45,7 kN, FU 0,147. El bloque-uña se destraba girando libre en Q por la rampa del dorso (sin resorte): la fila geométrica
  «Garra: retorno sin traba» (0,428) y «Placa-guía sin autobloqueo» (0,037) no dependen de la presión. La mesa está detenida durante el retorno.
- FS del giro: 1,285 (curva de la rev. 8). Con ella el FS a 530 bar sería 1,261; el alivio se mantiene en 540 bar (decisión del mandante).
- Estado global: **CUMPLE** (sin pendientes críticos; FU máx. 0,990, el Hertz del atasco sobre el flanco).

| Fila (FU) | Rev. 9 | Rev. 9b |
|---|---|---|
| Hertz buje–canto, atasco del retorno (envolvente; flanco recto) | 1,145 (PENDIENTE) | 0,990 |
| Hertz buje–canto, atasco en el primer contacto (hombro) | 0,786 (R75,4) | 0,746 (R79,1) |
| Hertz buje–canto, empuje a calado (envolvente) | 0,970 | 0,956 |
| Pasador Q: flexión en la horquilla (μ 0,10) / (μ 0,20) | 0,976 / 0,918 | 0,931 / 0,885 |
| Pasador Q en el hombro: flexión / corte; aplastamiento buje–pasador | 0,679 / 0,520; 0,836 | 0,620 / 0,475; 0,764 |
| Capa templada del buje | 0,464 | 0,399 |
| FS del giro (FU) / gira contaminado / borde | 0,987 / 0,987 / 0,986 | 0,973 / 0,973 / 0,972 |
| Plancha base bajo E, atasco del retorno (BX) | 0,773 | 0,580 |
| Tapas del cajón E, desgarro hacia la nariz con el retorno | 0,474 | 0,355 |
| Atiesador tangencial: flexión | 0,416 | 0,383 |
| Tornillos de la placa-guía: corte | 0,625 | 0,569 |
| Retorno dentro de la presión nominal | 0,286 | 0,214 |
| Retorno con p_ret 150 bar: fuerza de retracción (nueva) | — | 0,147 |

### 13.7 Revisión 9c (21-11-2026): uniones soldadas (auditoría de 26 hallazgos)

Corrige las 26 observaciones de la auditoría de soldaduras de la rev. 9b. El núcleo TT300-C no cambia sin `P.__bx` (único cambio en `tt300c.js`:
gancho aditivo `juntasE_asiento`); el diámetro y el material del pasador de empuje no cambian (J-P1 sigue paramétrica en `d_pin`).

**Decisiones de la rev. 9c, por defecto, a confirmar por el mandante:**

1. **Códigos de lámina únicos.** Las hojas de continuación de las tablas ya no toman `num0 + n` (pisaban la lámina siguiente: GEN-007 h. 2 = GEN-008,
   GEN-005 h. 2 = GEN-006). Números propios: GEN-015/016 (GEN-007), GEN-017/024 (GEN-005), GEN-018 (GEN-006), GEN-019 (GEN-003), GEN-020 (GEN-009);
   GEN-014 lleva siempre (en BX) las notas y secuencias del programa de soldaduras, y las láminas de conjunto (CON-006, CON-007, BAS-001) remiten a GEN-014.
   El índice (GEN-001) lista las continuaciones; un control nuevo rechaza códigos repetidos.
2. **J17a / J17b (cubo–planchas).** No se necesita CJP: el núcleo no tenía fila de la unión y la nueva fila BX con la reacción del pivote a calado
   (H = 129,9 kN completa en cada plancha, q = H/(π·r)) pide garganta 3,3 mm. J17a: PJP en T con bisel simple 45° × 11 en la pared del cubo (27 mm junto al
   rebaje), E = 8 (= S − 3, AISC 360-22 Tabla J2.1; mínimo de la Tabla J2.3 por la parte más delgada de 22: 8) más filete de refuerzo z8, sin placa de apoyo,
   soldada desde arriba antes de cerrar: FU 0,408. J17b: el canto exterior del cubo queda dentro de la mesa cerrada; la unión pasa a un filete z10 todo
   alrededor en el agujero central Ø200 de la plancha superior, sobre la cara del cubo, hecho desde arriba con la mesa cerrada: FU 0,716 (z8 daba 0,896);
   holgura a la tapa retenedora Ø180: 3 mm. El buje se monta después de soldar y aliviar.
3. **J14 / J15.** Filetes solo a la plancha inferior y en los extremos de los nervios (longitudes a la mitad en las líneas de plancha); la plancha superior
   va solo por J18. Los extremos de los nervios del tramo 1 contra el cubo pasan a la junta J15b (precalentamiento por la pared de 80 del cubo).
   La fila del núcleo «Soldadura alma/nervio–plancha (2 filetes)» queda para la plancha inferior (anotada) y se agregan filas BX para la superior.
4. *(Reemplazado en la rev. 9g / Rev. H, §13.12: ranura 15 × L sin respaldo, no precalificada.)* **J18 (AISC 360-22 §J2.3b) — CONFIRMADO por el mandante el 21-11-2026 (detalle A, ranura rellena; se descarta la variante de lengüetas pasantes del alma).** Soldadura de ranura rellena (no CJP): ancho 30 (≥ t + 8, ≤ 2,25·22), extremos semicirculares, largo 125 (≤ 10·22),
   relleno completo 22, separación entre centros ≥ 2L = 250 en cada línea; en el tramo 1 los nervios convergen y la ranura va en nervios alternados
   (separación transversal 141 ≥ 4·30). 77 ranuras, 9618 mm. Geometría derivada de `t_top` en `bx.mesa.soldaduras.ranuras`. Filas: corte en el área de
   la ranura en el plano de contacto (FU 0,294) y traspaso del flujo de corte al canto del alma de 8 mm (franja t × L; FU 0,893, el tramo 1 con la ranura
   cada 2 nervios); seis filas geométricas de §J2.3b. Respaldo permanente INCORPORADO en la rev. 9d (ver abajo): tiras 15 × 6 a ambos
   lados del canto del alma o nervio, punteadas antes de cerrar; la WPS exige probeta de calificación con macroataque de la raíz.
5. **Precalentamiento (AWS D1.1:2020 Tabla 5.8, Grupo II, cat. B, por la parte más gruesa)** en una sola función (`propuestas.pre_of`): J10 65 °C
   (refuerzo 45 bajo 2 orejas; 10 °C en las otras), J14/J15 10 °C (plancha 22), J15b, J17a y J17b 110 °C (cubo 80), J-E1/J-E2/J-E6 65 °C (refuerzo 45, no la
   cota 67). J37 y J38: 100 °C del procedimiento del cilindro (fuente única `bx.cilindro.fondo.cjp.precalentamiento_C`; la Tabla 5.8 pediría 10 y 65 °C).
   42CrMo4 de J-P1: Anexo B.
6. **WPS.** WPS-P16 con el material del JSON (42CrMo4+QT); WPS-P20 sobre fondo S355J2+N; nota 5 de GEN-012: solo se suelda el pasador de empuje
   bonificado (J-P1, Anexo B), el bloque-uña no se suelda, E, Q y el pivote no tienen tratamiento. J16 pasa a B-U2a (V 45°, R = 6, f = 0, respaldo
   permanente 6×40). Se elimina la combinación no precalificada «raíz 2 con respaldo» (J16, J17). Las J-E van como TC-U4b sin respaldo.
7. **J-E3/J-E4/J-E5: 152 por soporte** (304 en total; antes 197): gancho aditivo `P.__bx.juntasE_asiento` (alto real de las paredes sobre el refuerzo).
8. **Destijer de los nervios contra el cubo:** 20 × 20 en la esquina inferior del tramo 1 (≥ máx(19; cordón de J17a S + 3 y z + 3 más 5 mm); AISC 360-22
   §J1.6); 15 × 15 en las demás esquinas.
9. **Textos:** inox 309L de la lámina INT-021 (J30, J34–J36) en GEN-003 y GEN-012; «CJP al refuerzo» en las paredes del soporte E; TC-U4b; WPS-P21 de
   fricción sin parámetros de arco; columna FCAW «no aplica» en las WPS inoxidables y de J-P1; filete mínimo rotulado por la parte más delgada;
   §J2.2b solo donde hay borde (se quita la observación de J14 y la brecha de GEN-009); MES-012 (enrasado bajo la lámina) y ACC-029 (hombro a escuadra);
   JSON: `t_revestimiento` = 0 y «soldado a ambas planchas».
10. **Artículos:** donde no hay certeza del número exacto de AWS D1.1:2020 (tapones y ranuras, agujeros de acceso, B-U2a-GF) se escribe «verificar … en la
    edición vigente»; no se inventan números.
11. **Pasador de empuje (estudio FEA; Ø85 y 42CrMo4+QT sin cambio).** La fila del núcleo «Flexión (biapoyado entre anillos…)» usaba c = mín(dog_h, L) = 110,
    el alto de la uña del modo guiado; en el pivotado la carga del bloque-uña se reparte en su alto pv_hu = 140 (gancho aditivo `c_pv_hu`): FU 0,707 → 0,628.
    La fila informativa «Pasadores a ras del disco… soldados» decía «34CrNiMo6+QT con temple por inducción»: en BX lee el texto de la rev. 9 (gancho
    `pin_mat_txt`: 42CrMo4+QT de stock, sin temple por inducción). Sin `P.__bx` ambas filas del núcleo no cambian.

#### Revisión 9d (21-11-2026): respaldo permanente de las ranuras J18 (detalle A confirmado por el mandante)

> **Reemplazada en la rev. 9g (Rev. H, §13.12):** las tiras MES-015, el punteo J18r, sus filas geométricas y los destijeres superiores 22 × 22 de los
> nervios quedan anulados; J18 pasa a unión en T a través de ranura 15 × L sin respaldo. Lo que sigue queda como historial.

- **Tiras de respaldo MES-015** (pieza nueva, permanente, S275JR / ASTM A36 de plancha de 6, plasma): dos por ranura, una a cada lado del canto superior del
  alma o nervio y a ras de él; sección 15 × 6 (cubre el vuelo de la ranura (30 − 8)/2 = 11 con 2 mm de apoyo); largo = L + 2 × 10 = 145 (rectas en los
  nervios de los tramos 2 y 3; en el tramo 1, 124, recortadas a 1 mm del cubo: el extremo interior de la ranura apoya 7 mm sobre la cara del cubo) y
  arcos de 145 mm (medidos en el eje del alma) en las almas (R281–296 / R304–319, R571–586 / R594–609, R821–836 / R844–859). 154 tiras, 15,6 kg (fuera del núcleo: < 0,01 % de la
  carga). Geometría paramétrica en `bx.mesa.soldaduras.ranuras.tiras` (del ancho y largo de la ranura y de t_alma); 8 geometrías → códigos MES-015-1…8.
- **Punteo J18r:** filete discontinuo z4 por debajo de cada tira contra el alma o nervio (3 tramos de 25 mm), con la mesa abierta, antes de montar la plancha
  superior (mín. 3 por la tira de 6, máx. t − 2 = 4). Sin precalentamiento (parte más gruesa 8). J18 pasa a «ranura rellena con respaldo permanente» (M) y su
  WPS exige probeta de calificación con la geometría real y macroataque de la raíz (AWS D1.1:2020 cláusula 6: verificar el artículo en la edición vigente).
- **Interferencias** (filas geométricas nuevas «BX · Tiras de respaldo J18 …» y control de interferencias del modelo 3D): las tiras de las almas cruzan los
  nervios por el destijer superior de 22 × 22 de sus extremos contra las almas (15 + 6 + 1 = 22; antes 15 × 15, ya sin filetes arriba desde la rev. 9c);
  el extremo superior del nervio contra el cubo queda sin destijer; los extremos de las ranuras de los nervios quedan fuera del destijer (a t_alma/2 + 1 + 22
  del eje del alma; tramos de 125 mm sin cambio de FU); las tiras de los nervios se recortan fuera de la zona de las tiras del alma; los filetes J14/J15 y
  los destijeres inferiores no cambian. Separación entre ranuras sin cambio (77 ranuras).

### 13.8 Revisión del juego de planos (22-11-2026): una sola letra por emisión para todo el paquete

Decisión del mandante (22-11-2026): el paquete TT300-BX lleva **una sola letra de revisión por emisión**, y la letra sube en **todas** las láminas cada vez
que hay cambios (aunque una lámina no cambie). La emisión del cálculo rev. 9d es la **Rev. D**; la Rev. C fue la emisión anterior.

- **Fuente única:** `REVISIONES_PLANOS` en `packages/core/tt300bx.js` (versionada con el cálculo; exportada como `BX.REVISIONES_PLANOS` y `BX.REV_PLANOS`):
  lista de emisiones `{letra, fecha, rev_calculo, descripcion}` en orden; **la vigente es la última**. El exportador (`tools/export_design_bx.js` y la
  herramienta HTML, misma función `BX.exportBX`) la copia en el JSON de diseño como `bx.revisiones` y `bx.rev_planos`.

  | Rev. | Fecha | Cálculo BX | Descripción |
  |---|---|---|---|
  | C | — | rev. 8 | Emisión anterior (rev. 8 del cálculo BX) |
  | D | 22-11-2026 | rev. 9d | 250 t; alivio 540 / alarma 480 / retorno 150 bar; Fb de barra redonda BTH-1 §3-2.3.3; pasadores E, Q, empuje y pivote sin tratamiento térmico de taller; buje templado del seguidor (ACC-046); corrección de 26 uniones soldadas (J14–J18, J-E, WPS, precalentamiento); ranuras J18 con respaldo permanente (MES-015) |
  | E | 23-11-2026 | rev. 9e | Disco central torneado MES-016 (J17b y tapa de inspección) soldado a la plancha superior con la CJP J19 sobre el aro MES-017 |
  | F | 23-11-2026 | rev. 9f | Disco central Ø280 sobre el cubo (respaldo = cubo); se anulan el aro de respaldo y la muesca de los nervios |
  | G | 24-11-2026 | rev. 9f | Cubo MES-011: J17b en el agujero del disco central MES-016 y cara superior del cubo como respaldo de J19 (solo textos de lámina; sin cambios de cálculo) |
  | H | 24-11-2026 | rev. 9g | Ranuras J18 de 15 × L sin respaldo (no precalificadas, WPS por ensayo; L 110 / 120 / 155 por elemento); se anulan las tiras MES-015, J18r y los destijeres superiores de los nervios; ranuras dibujadas en MES-001 |
  | I | 25-11-2026 | rev. 9h | Ranuras J18: largo mínimo por elemento con FU ≤ 1 para el corte horizontal propio, con la excentricidad e (A1 y A2 30, A3 45; nervios 30 / 55 / 115; 70 ranuras, 3850 mm); el vertical pasa por contacto |
  | J | 01-12-2026 | rev. 9i | Mesa: nervios continuos, A1/A2 en tramos rectos, A3 cilindrada; superior con filetes (sin ranuras), cierre por la plancha inferior con ranuras J18 desde afuera (mandante 01-12-2026) |
  | K | 02-12-2026 | rev. 9j | Mesa sin ranuras (se anula J18 en ambas planchas): base = plancha inferior con nervios y cubo; superior soldada por dentro desde el perímetro (desde A1; zona del cubo solo apoyada); A1/A2/A3 al final con filete por un lado desde el exterior (mandante 02-12-2026) |
  | L | 02-12-2026 | rev. 9k | Refuerzo de esquina de 40 mm (sin stock de 45; mandante 02-12-2026): 550 × 550 × 40, BAS-047 (BAS-045 anulado), 5 tapones Ø48; paredes y muñones del soporte E +5 mm (eje E sin cambio); FEA de la base repetida con 40 |
  | M | 03-12-2026 | rev. 9l | Pastillas de UHMW sin tornillo (mandante 03-12-2026): a presión en el agujero del portador y cautivas entre la base y la mesa; se eliminan los 44 tornillos ISO 10642 M12 y las roscas ciegas de la base (§13.17) |
  | N | 11-12-2026 | rev. 9m | Portador con 44 agujeros Ø180 (antes Ø184) en los mismos centros, para las pastillas ya fabricadas Ø180,5 × 30; interferencia 0,5 y saliente 8 sin cambio (§13.18) |
  | O | 18-12-2026 | rev. 9n | Retención de los pasadores E (26) y Q (45): pasadores nuevos con cabeza maciza Ø95/Ø115 × 12 recortada a 15 dentro del pasador, placa de retención lateral 50 × 100/110 × 12 con 2 × M12 8.8, grasera DIN 71412 M10×1 en el eje (§13.19) |

- **Dónde se usa** (`cad/generar_paquete.py` llama a `geom.set_rev(bx.revisiones[-1].letra)` en cuanto detecta el bloque «bx»): códigos de lámina y nombres de
  archivo (`planos/TT300C-XXX-NNN-D.pdf/.dxf`), códigos de pieza del despiece (`TT300C-ACC-016-7-D`, misma letra que la lámina), campo REV. del cajetín,
  cuadro de revisiones del cajetín de cada lámina (las 3 últimas emisiones, la vigente arriba, descripción abreviada que termina en «… Ver GEN-001» si no
  entra), cuadro de revisiones completo en GEN-001 (todas las emisiones, con su fecha, revisión del cálculo y estado), columna Rev del índice de GEN-001,
  `TT300-C_Planos_RevD.pdf`, `TT300-C_DXF_RevD.zip`, informe del paquete, JSON de diseño y la pestaña «Planos» de `Tornamesa_BX_v1.0.html`.
- **Juego TT300-C:** sin bloque «bx» no cambia nada: conserva su letra (`geom.REV = "C"`, `geom.REV_TT300C`) y sus salidas.
- **Control** `revision` del generador (solo en el juego BX; sale con código 2 si falla): todas las láminas con la misma letra, la vigente, en el código, en
  el campo REV. y en la fila vigente del cuadro de revisiones; todos los códigos de pieza con esa letra; todos los PDF/DXF de `planos/`, el PDF combinado y el
  zip con esa letra; ningún código con una letra anterior («XXX-NNN-C») en el texto de los PDF. Prueba `node tests/test_tt300bx.js` («Revisión del juego de
  planos BX»): estructura de la lista, letras consecutivas, la vigente en el JSON y sin letras fijas en `cad/`.

**Procedimiento para cada emisión nueva:**

1. Agregar **al final** de `REVISIONES_PLANOS` (`packages/core/tt300bx.js`) una entrada con la letra siguiente (D → E → …), la fecha de emisión, la
   revisión del cálculo BX y una descripción breve de los cambios. No editar ni borrar las entradas anteriores (solo completar una fecha «—» si se conoce).
2. Agregar la emisión a la tabla de arriba (§13.8).
3. Reconstruir la herramienta (`python3 tools/build_tt300bx.py`) y regenerar el paquete completo (`python3 cad/generar_paquete_bx.py --out DIR`): **todas**
   las láminas suben de letra; no se emiten láminas sueltas con otra letra.
4. Correr las pruebas (`node tests/test_tt300bx.js`, `node tests/test_html_bx.js`, `python3 -I tests/indep_tt300c.py`) y verificar que el generador sale
   con código 0, con todos los controles en 0 (incluido `revision`) y sin láminas RETENIDAS.

### 13.9 Revisión 9e (23-11-2026, emisión Rev. E): disco central torneado de la plancha superior (pedido del mandante)

> **Reemplazada por la rev. 9f (§13.10, emisión Rev. F) en el diámetro del disco (Ø700 → Ø280), la junta (bisel en la plancha, respaldo = cara
> del cubo), el aro MES-017 y su punteo J19r (anulados), la muesca de los nervios del tramo 2 (anulada), las ranuras del disco y el torneado
> completo antes de soldar.** Se conserva como historial de la Rev. E (emitida).

Pedido del mandante (23-11-2026, sobre el «CORTE POR EL EJE DEL PIVOTE», CON-011): sacar el mecanizado del centro de la plancha superior a un disco
que se pueda tornear como pieza chica («un disco de 300 mm por ejemplo») y soldarlo a la plancha Ø2000 × 22, solo en la plancha superior, para
asentar bien la tapa (ítem 26 del corte de la Rev. D: tapa de inspección PIV-004 en el rebaje Ø240 × 8; la tapa retenedora PIV-003 va dentro del
agujero Ø200). Todo el mecanizado del centro (agujero Ø200 del filete J17b, rebaje Ø240 × 8 y 6 roscas M8 de la tapa) pasa al disco; la plancha
queda con un agujero de corte térmico a escuadra. Fuente única: `discoCentralOf` en `packages/core/tt300bx.js` (constantes `DCEN`), exportada en
`bx.mesa.soldaduras.disco_central` del JSON de diseño; las láminas, el despiece, la lista de cortes, el anidado y el modelo 3D la leen de ahí
(solo en el juego BX con la mesa de plancha entera; el núcleo TT300-C no cambia: `tests/indep_tt300c.py` «sin diferencias», golden intactos).

**Decisiones de la rev. 9e — todas POR DEFECTO, A CONFIRMAR POR EL MANDANTE:**

1. **Diámetro del disco: Ø700 (no Ø300).** El generador prueba Ø300 y sube de a 10 mm hasta que (a) el ancho superior del chaflán de la junta
   [R_b − t·tan α; R_b + R] queda a ≥ t/2 = 11 mm de toda ranura J18 (la circunferencia de la junta no corta ninguna ranura), (b) el aro de
   respaldo libra en ≥ 1 mm el cubo, las almas y las tiras MES-015 y (c) el borde superior del disco queda a ≥ 20 mm del rebaje de la tapa.
   Ø300 no cumple: el cubo es Ø310 (el «Ø250» es el collar de la base) y la ranura J18 del tramo 1 apoya 7 mm sobre el cubo (R148–R273): la junta a
   R150 la corta; el aro de respaldo no cabe (choca con el cubo y con las tiras del tramo 1); con el bisel en el disco el borde superior queda a
   8 mm del rebaje Ø240. Usar el cubo como respaldo exige R_raíz ≤ 145 y el bisel del disco termina dentro del rebaje; acortar las ranuras del
   tramo 1 para dejar sitio a la junta las deja en 86–103 mm y la fila «traspaso del flujo de corte al canto del nervio» pasa de 0,893 a 1,08–1,30
   (no cumple). Entre R273 y R319 están el alma A1, sus ranuras (R285–R315) y sus tiras (R281–R319). El primer anillo libre está entre las tiras
   del alma A1 (R319) y las del tramo 2 (R372,5): **Ø700** (Ø690 deja el chaflán a 9 mm de la ranura del alma A1). Las 14 ranuras J18 del alma A1 y
   del tramo 1 quedan enteras dentro del disco y se cortan en él (misma geometría y FU; las 77 ranuras no cambian). Ø700 × 22 sigue siendo una
   pieza de torno (volteo ≥ 710); si el mandante necesita Ø300, hay que rediseñar la unión de los nervios del tramo 1 con la plancha (fuera de esta revisión).
2. **Disco MES-016:** Ø700 (cara inferior) × 22, bisel 45° hasta Ø656 en la cara superior, ASTM A572 Gr. 50 (Z35, como la plancha), del recorte
   central Ø712 de la propia plancha (misma colada y espesor; tocho Ø706) o de plancha de 22. Masa 56,1 kg (despiece, sin descontar las ranuras;
   47,5 kg con las 14 ranuras). Torneado COMPLETO antes de soldar (sin sobremedida): cara superior (A, limpieza ≤ 0,5, planitud 0,3), Ø200 H12,
   rebaje Ø240 H12 × 8 +0,2/0 (fondo paralelo a A 0,1), Ø700 ±0,5, bisel 45° +5°/0 con talón 0. Razón: la CJP queda a 208 mm del rebaje; su contracción
   tira del disco en el plano (cambio de Ø del rebaje ≤ 0,3 mm, dentro del juego de 1 mm por lado de la tapa Ø238); el disco apoya en cubo, almas y
   nervios y queda atado por las ranuras. Las 6 roscas M8 se taladran y roscan DESPUÉS de J17b y del alivio (pared de 3 mm junto al filete J17b).
   Después de soldar se verifica el asiento; si quedara fuera, se refrenta el fondo en sitio.
3. **Plancha MES-001:** agujero central Ø712 ±1,5 a plasma/oxicorte, canto a escuadra (sin bisel ni mecanizado), esmerilado a metal brillante.
4. **Junta J19 (AWS D1.1/D1.1M:2020 Figura 5.1, B-U4a; con GMAW/FCAW B-U4a-GF, verificar R y α en la edición vigente):** CJP en bisel simple
   con respaldo permanente, desde arriba en posición plana (la cara inferior queda dentro de la mesa cerrada); bisel 45° torneado en el disco,
   plancha a escuadra, R = 6 (tal como se arma +6/−2), f = 0; esmerilada a ras por arriba (sobre la plancha superior no va la lámina inoxidable
   ni las pastillas, que están entre la base y la plancha INFERIOR; la cara superior lleva la carga con planitud 0,5). Precalentamiento por
   `propuestas.pre_of` (Tabla 5.8, Grupo II, cat. B, parte más gruesa 22 mm): 10 °C. END: VT 100 % · UT 100 % (esquema del proyecto para CJP),
   ISO 5817-B. WPS propia WPS-P30 (número nuevo al final, sin renumerar las existentes); el punteo del aro (J19r, filete a 10 °C) usa la WPS-P23 existente.
5. **Aro de respaldo MES-017:** 6 × 25 (Ø732/Ø682, R341–R366), S275JR / ASTM A36 de plancha de 6 (la de las tiras MES-015), una pieza a plasma
   (si se empalma, CJP del aro antes de montarlo); 2,6 kg; margen bajo la raíz 9 (disco) y 10 (plancha). Se puntea por debajo de la plancha
   volteada, concéntrico al agujero (J19r: filete discontinuo z4, 8 × 40 en el canto exterior). El aro es continuo: los 14 nervios del tramo 2
   llevan una muesca 7 × 27 en el canto superior (R340–R367; a 13 mm del destijer superior y a 5,5 mm de las tiras del tramo 2). Se descartó
   el aro con entallas alrededor de los nervios (el respaldo de una CJP debe ser continuo) y el cubo o los cantos de los nervios como respaldo
   (no hay respaldo continuo bajo la raíz).
6. *(Tiras y destijeres superiores anulados en la Rev. H, §13.12.)* **Ranuras J18, tiras y destijeres:** sin cambios de geometría (ningún slot se mueve ni se acorta); las del alma A1 y del tramo 1 quedan en el
   disco. Los destijeres 22 × 22 de los nervios y las tiras MES-015 no se tocan.
7. **Secuencia:** (1) cortar el agujero de la plancha y puntear el aro por debajo (J19r); (2) cerrar la mesa (el aro entra en las muescas) y
   soldar J18 de la plancha; (3) presentar el disco torneado, centrarlo en el cubo con un mandril (posición del Ø200 respecto del eje del cubo Ø1),
   orientar sus ranuras con la marca de 0° (nervio 1), puntear en 8 puntos y soldar J19 por sectores opuestos, esmerilar a ras, soldar J18 del
   disco; (4) J17b en el agujero Ø200 del disco (sigue accesible desde arriba: mismo filete z10, misma holgura de 3 mm a la tapa retenedora);
   (5) alivio, roscas M8 con plantilla y montaje del buje, pivote y tapas.

**Camino de la carga y filas nuevas o cambiadas** (H = 129,9 kN, reacción del pivote a calado, completa en la plancha superior):
cubo → J17b → disco → J19 → plancha. La CJP tiene la resistencia del metal base (AISC 360-22 Tabla J2.5) y mantiene la continuidad de la
plancha superior que suponen la FEA de la mesa y las filas de la mesa (no cambian). El par de la excentricidad de H lo toman las dos planchas
con el cubo; en la junta solo actúa la fuerza en su plano.

| Fila | FU |
|---|---|
| BX · Unión disco central–plancha superior J19: τ = H/(π·r·t), r = 353, t = 22 ≤ F_y/(N_d·√3) = 66,4 MPa (BTH-1 §3-2.2) | 0,080 |
| BX · Disco central: corte del metal base en el borde del agujero Ø200 (entrada desde J17b) | 0,283 |
| BX · Disco central Ø700: la junta J19 no corta ninguna ranura J18 (13,0 ≥ 11 mm, ranura del alma A1) | 0,846 (geo) |
| BX · Disco central Ø700: aro de respaldo libre del cubo, almas y tiras (6,5 ≥ 1 mm, tiras del tramo 2) | 0,154 (geo) |
| BX · Disco central Ø700: muesca del aro fuera del destijer y de las tiras (5,5 ≥ 1) | 0,182 (geo) |
| BX · Disco central Ø700: borde superior al rebaje de la tapa (208 ≥ 20) | 0,096 (geo) |
| BX · Disco central Ø700: margen del aro a cada lado de la raíz (9 ≥ 6) | 0,667 (geo) |
| BX · Corte en los nervios del tramo 2 en la muesca 7 × 27 del aro (τ·h_w/(h_w − 7)) | 0,402 (0,385 sin muesca) |
| BX · Unión cubo–plancha superior J17b (filete z10 en el agujero Ø200, ahora del disco) | 0,716 (sin cambio) |

**Planos (Rev. E, todo el paquete; cuadro de revisiones del cajetín con la vigente en 3 renglones y las anteriores en 2):** MES-016 nueva (plano de torno del disco: planta con las ranuras y la marca de 0°, semicorte, detalle B
del agujero y del rebaje, tabla de tolerancias de torneado, detalle J19 y el aro MES-017); MES-001 (agujero Ø712 de corte térmico, sin rebaje ni
M8; tabla de ranuras sin las del disco); MES-008 (muesca de los nervios del tramo 2); CON-011 (corte por el eje del pivote con el disco, el aro
y el símbolo de J19); CON-009 (secuencia; J19/J19r se tabulan en MES-016, MES-001 y GEN-007 por espacio), GEN-007/015/014 (J19, J19r y secuencia), GEN-012 (WPS-P30; notas en la banda derecha), despiece (ítems 56 y 57 al final: los números de
la Rev. D no cambian), lista de cortes, anidado (aro; el disco sale del recorte de la plancha), masas y STEP/GLB.

### 13.10 Revisión 9f (23-11-2026, emisión Rev. F): disco central Ø280 sobre el cubo — el cubo es el respaldo de J19

**Por qué se reemplaza el Ø700.** El mandante rechaza el Ø700 de la rev. 9e: el disco debe ser **menor que Ø300**. La rev. 9e partía de un bisel en el
disco y un aro de respaldo aparte, y con eso Ø300 no cabía. El dato que se pasó por alto: el cubo es Ø310 con agujero Ø150 (D_piv + 30) y llega a la
cara inferior de la plancha superior (alto h_disc − t_top − t_bot), así que su cara superior es un **anillo macizo R75–R155 (pared 80) justo debajo
de la plancha**. Un disco a escuadra menor que Ø300 apoya entero sobre esa cara, y **la cara del cubo es el respaldo permanente continuo de la CJP J19**:
no hace falta aro, ni muescas en los nervios, ni cortar ranuras J18 en el disco. Se revisó la geometría real: entre R140 y R168 bajo la plancha solo
están la cara del cubo (hasta R155), los extremos de los nervios del tramo 1 (desde R156, con sus filetes J15b contra el cubo) y las tiras MES-015 del
tramo 1 (desde R156); todo queda fuera de la raíz (R140–R146) y debajo de la plancha, que en la cara inferior empieza en R146.

Fuente única: `discoCentralOf` en `packages/core/tt300bx.js` (constantes `DCEN`, parámetro `bx_D_disco`), exportada en `bx.mesa.soldaduras.disco_central`
(campo `rev: "9f"`); las láminas, el despiece, la lista de cortes y el modelo 3D la leen de ahí. El núcleo TT300-C no cambia (`tests/indep_tt300c.py` «sin
diferencias», golden intactos).

**Decisión confirmada:** plancha superior 22 mm ASTM A572 Gr. 50 (Fy 345 / Fu 450 MPa), CONFIRMADO por el mandante el 23-11-2026; el disco
central Ø280 sale de la misma plancha. No cambia ningún acero; en MES-001 y MES-016 el material A572 Gr. 50 deja de figurar como «PROPUESTO»
(Z35 y UT ASTM A578 nivel B siguen como propuesta).

**Decisiones de la rev. 9f — POR DEFECTO, A CONFIRMAR POR EL MANDANTE (salvo la confirmada arriba):**

1. **Diámetro: Ø280** (parámetro `bx_D_disco`, por defecto 280). El núcleo calcula el rango: Ø máximo = 2·(R_cubo − 6 − R) = 2·(155 − 6 − 6) = **Ø286**
   (la cara del cubo cubre la raíz con ≥ 6 mm de margen del lado de la plancha); Ø mínimo = Ø240 + 2·20 = **Ø280** (pared de 20 mm del canto al
   asiento de la tapa). Se adopta el menor. Con un valor fuera de [Ø280; Ø286] la fila geométrica «diámetro dentro del rango admisible» falla
   (p. ej. Ø300: la raíz queda fuera del cubo; Ø260: la pared al rebaje queda en 10 mm).
2. **Disco MES-016:** Ø280 ±0,3 × 22, **canto a escuadra** (sin bisel), ASTM A572 Gr. 50 (Z35, como la plancha), del recorte central de la propia plancha
   (Ø292 abajo / Ø336 arriba; tocho Ø286); Ø200 H12, rebaje Ø240 H12 × 8 +0,2/0 (pared 20 al canto), cara superior A con planitud 0,3; 4,3 kg. Sin
   ranuras J18 (todas empiezan en R ≥ 148 > 140 y quedan en la plancha). Las 6 roscas M8 de la tapa se taladran y roscan al final (como en la rev. 9e).
3. **Torneado y distorsión del asiento (POR DEFECTO, A CONFIRMAR):** la CJP queda a 20 mm del asiento Ø240, así que **no** se promete un valor de
   distorsión (el «≤ 0,3 mm» de la rev. 9e no aplica). El disco se tornea completo antes de soldar **salvo el rebaje Ø240 y su fondo**, que se tornean
   con sobremedida (Ø238: 1 mm por lado; profundidad 7,5: 0,5 mm en el fondo) y se **terminan después de J19, J17b y el alivio de tensiones** con un
   cabezal portátil de refrentar y mandrinar centrado en el agujero Ø200 (fondo paralelo a A 0,1). Variante, si el mandante la prefiere («para poder mecanizar
   con un torno … poner bien la tapita»): tornear completo y verificar después del alivio, refrentando en sitio si hiciera falta.
4. **Plancha MES-001:** agujero central con **bisel 45° de corte térmico** (plasma u oxicorte con cabezal de bisel): Ø292 ±1,5 en la cara inferior
   (abertura de raíz 6 con el disco), Ø336 en la superior, 45° +10°/−0°; esmerilado a metal brillante. Las ranuras J18 y las almas A1 vuelven a la
   plancha exactamente como en la Rev. D (77 ranuras, tabla de MES-001).
5. **Junta J19 (AWS D1.1/D1.1M:2020 Figura 5.1, B-U4a; con GMAW/FCAW B-U4a-GF, verificar en la edición vigente):** CJP en bisel simple con respaldo
   permanente, R = 6, α = 45°, f = 0, bisel en la PLANCHA, disco a escuadra; respaldo = **cara superior del cubo** (raíz R140–R146 sobre el anillo
   R75–R155; margen 9 mm más allá de la raíz). El cubo es ASTM A572 Gr. 50 (Grupo II de la Tabla 5.3, el mismo de la plancha y del disco): respaldo de
   acero admisible; cara limpia y en contacto (separación ≤ 2 mm). Posición plana desde arriba, **4 sectores opuestos** (paso peregrino) para
   limitar la distorsión; esmerilada a ras; VT 100 % + UT 100 % (ISO 5817-B); WPS-P30 (mismo número). **Precalentamiento:** la raíz funde la pared
   del cubo (80 mm), así que se toma la parte más gruesa = 80 mm (Tabla 5.8, como J17b y J15b sobre el mismo cubo), no los 22 de la plancha.
6. *(Rev. H, §13.12: ranura 15 × 120, R148–R268; sin tiras MES-015.)* **Ranuras J18 del tramo 1** (R148–R273 en la cara superior): no se mueven ni se acortan. Su extremo interior cae dentro del ancho superior del bisel
   de J19 (R140–R168): la ranura se abre en el bisel y ambas se rellenan en **una secuencia continua** (J19 hasta la entrada de la ranura, luego la
   ranura). El largo eficaz sobre el nervio (de la cara del cubo R155 a R273) no cambia, así que la fila J18 de traspaso (FU 0,893) no cambia.
   Las tiras MES-015 quedan como en la Rev. D (tramo 1: R156–R280), 10 mm fuera de la raíz y bajo la plancha intacta.
7. **Se anulan:** el aro MES-017 y su punteo J19r (ítem 57 del despiece, anidado y filas de WPS), la muesca 7 × 27 de los nervios del tramo 2 (MES-008
   vuelve a la geometría de la Rev. D), las ranuras del disco y el agujero Ø712. El disco conserva el ítem 56; el 57 desaparece sin renumerar los demás.
8. **Secuencia:** (1) cortar y biselar el agujero de la plancha; (2) cerrar la mesa (ranuras y tiras como en la Rev. D) y soldar J18, salvo las 7
   ranuras del tramo 1; (3) presentar el disco sobre la cara del cubo, centrado (eje del Ø200 a Ø1 del eje del cubo, mandril en el Ø150), R = 6 en todo
   el contorno, puntear en 8 puntos; (4) J19 en 4 sectores opuestos y enseguida las ranuras del tramo 1 desde su entrada en el bisel; esmerilar a ras;
   (5) J17b; (6) alivio de tensiones, terminar el asiento Ø240 en sitio, roscas M8 y montaje.

**Camino de la carga y filas** (H = 129,9 kN, reacción del pivote a calado, completa en la plancha superior; cubo → J17b → disco → J19 → plancha):

| Fila | FU |
|---|---|
| BX · Unión disco central–plancha superior J19: τ = H/(π·r·t), r = 140 (canto del disco), t = 22 → 13,4 MPa ≤ F_y/(N_d·√3) = 66,4 MPa | 0,202 |
| BX · Disco central: corte del metal base en el borde del agujero Ø200 (r = 100) | 0,283 |
| BX · Disco central Ø280: diámetro en el rango [Ø280; Ø286] | 1,000 (geo, en el límite inferior) |
| BX · Disco central Ø280: pared del canto al rebaje Ø240 (20 ≥ 20) | 1,000 (geo) |
| BX · Disco central Ø280: respaldo = cara del cubo, margen más allá de la raíz (9 ≥ 6) | 0,667 (geo) |
| BX · Disco central Ø280: raíz entera sobre la cara del cubo (R146 ≤ R155; R75 < R140) | 0,942 (geo) |
| BX · Disco central Ø280: raíz libre de las tiras MES-015 del tramo 1 (10 ≥ 6) | 0,600 (geo) |
| BX · Disco central Ø280: ranuras J18 del tramo 1 abiertas en el bisel de J19 (R148 ≤ R168) | informativa |
| BX · Unión cubo–plancha superior J17b (filete z10 en el agujero Ø200 del disco, sobre la cara del cubo R90–R100) | 0,716 (sin cambio) |

Se quitan las filas del aro, de la muesca (corte en los nervios del tramo 2) y de la separación de la junta a las ranuras. El esfuerzo de J19 se
calcula con q = H/(π·r), el flujo de corte máximo de un anillo con la carga en su plano (el mismo criterio de J17b y de la rev. 9e), en el canto
del disco (r = 140, el menor perímetro de fusión): la expresión H/(π·d·t) con d = 292 daría la mitad (FU ≈ 0,10) y no es conservadora.

**Planos (Rev. F, todo el paquete):** MES-016 (plano de torno del disco Ø280: planta, semicorte, detalle B del agujero y del rebaje terminado,
tabla de tolerancias con la sobremedida del asiento, detalle J19 con la plancha biselada, el disco a escuadra, R = 6 y la cara del cubo como
respaldo; sin la vista del aro), MES-001 (agujero Ø292/Ø336 biselado 45°, detalle B; tabla con las 77 ranuras), MES-008 (sin muesca), CON-011
(corte por el eje del pivote con el disco Ø280 sobre el cubo y el símbolo de J19), CON-009, GEN-007/012/014/015 (J19 sin J19r), despiece (sin el
ítem 57), lista de cortes, anidado (sin el aro), masas, STEP/GLB y GEN-001.

### 13.11 Emisión Rev. G (24-11-2026): lámina del cubo coherente con el disco central (sin cambios de cálculo)

Observación de la revisión de la Rev. F (lámina MES-011, cubo): el detalle J17b seguía rotulado «agujero Ø200 de la plancha superior» y la lámina
no decía que la cara superior del cubo es el respaldo permanente de la CJP J19. Correcciones (solo textos; el núcleo de cálculo no cambia y la
revisión del cálculo sigue en 9f):

1. Detalle J17b (`cad/soldadura_det.py`, `prep_hole_fillet`): con el disco central activo, el título y el rótulo dicen «agujero central Ø200
   DEL DISCO CENTRAL (MES-016)» y la cota de espesor «t = 22 (disco)». El detalle se usa en MES-011 y en las láminas que repiten J17b.
2. Nota 3 de MES-011 (`cad/pie_b.py`, `_nota_cubo_respaldo_j19`): la cara superior del cubo es el respaldo permanente de J19 (B-U4a, AWS D1.1:2020
   Figura 5.1); la raíz R140–R146 funde en ella, con 9 mm de cara del cubo más allá de la raíz (hasta R155); la franja R130–R155 se deja plana,
   limpia y a metal brillante, sin pintura ni imprimante, en contacto con la plancha y el disco (separación ≤ 2 mm); precalentamiento de J19 por la
   pared del cubo (80 mm, AWS D1.1:2020 Tabla 5.8).

Todo el paquete sube a Rev. G (§13.8).

### 13.12 Revisión 9g (24-11-2026, emisión Rev. H): ranuras J18 de 15 × L sin respaldo (decisión del mandante)

> **Largos y demanda reemplazados por la rev. 9h (Rev. I, §13.13):** los largos L = 110 / 120 / 155 y la demanda única q_h = 425 N/mm de esta sección
> ya no rigen. El ancho 15, la junta sin respaldo no precalificada, la WPS-P31, las posiciones y las cantidades siguen vigentes.

**Decisión del mandante (24-11-2026).** Las ranuras de cierre J18 de la plancha superior (MES-001, PL22) pasan a **15 mm de ancho**, extremos
semicirculares R7,5, pasantes, centradas en el canto superior del alma o nervio de 8 (holgura 3,5 por lado) y **SIN respaldo**: se sueldan en taller
desde arriba, con la ranura llena por completo y fundida al canto del PL8 y a las dos paredes, y se esmerilan a ras. Las almas y los nervios siguen en
PL8 (confirmado por el mandante) y la plancha superior en ASTM A572 Gr. 50 de 22.

**Definición de la junta.** Como 15 < t + 8 = 30 (AISC 360-22 §J2.3b), J18 **no es** una soldadura de ranura precalificada: se define como
«soldadura de penetración en ranura (unión en T a través de ranura) NO PRECALIFICADA». WPS nueva al final de la numeración (**WPS-P31**, «calificar por
ensayo»; la WPS-P12 de la ranura rellena queda sin uso y no se renumera ninguna otra): calificación por ensayo según AWS D1.1:2020 cláusula 6 (PQR)
con una probeta de taller de la misma geometría (PL22 con ranura 15 × 120 sobre un PL8, sin respaldo), seccionada transversalmente y macroatacada:
fusión completa en el canto del alma y en las dos paredes, sin falta de fusión en las esquinas de la raíz. END: VT 100 % + MT 100 % (UT no practicable);
ISO 5817-C. WPS-P01 sigue en uso (J03 y otros filetes).

**Largo y paso por elemento** (decisiones del mandante del 24-11-2026; `RAN` y `ranurasOf` de tt300bx.js, largo propio por elemento):

| Elemento | Ranuras | L [mm] | Posición | l_trib [mm] | FU traspaso |
|---|---|---|---|---|---|
| Alma A1 (R300) | 7 | **110** (decisión del mandante) | al centro del vano, vanos alternados (12,857° + 51,429°·k); extremo a 8,3 de la cara del nervio | 269 | 0,942 |
| Alma A2 (R590) | 14 | 120 | al centro de cada vano (12,857° + 25,714°·k) | 265 | 0,849 |
| Alma A3 (R840) | 14 | **155** (decisión del mandante: una por vano) | al centro de cada vano; extremo a 107 de la cara del nervio | 377 | 0,936 |
| Nervios, tramo 1 | 7 | 120 | nervios alternados, R148–R268 (7 mm sobre el cubo; se abre en el bisel de J19) | 290 | 0,930 |
| Nervios, tramo 2 | 14 | 120 | cada nervio, R385–R505 | 290 | 0,930 |
| Nervios, tramo 3 | 14 | 120 | cada nervio, R655–R775 | 250 | 0,802 |

Total **70 ranuras, 8820 mm** (Rev. G: 77 de 30 × 125). En las almas las ranuras son **curvas** (eje sobre el eje del alma: con L = 155 en R840 una
ranura recta se saldría 3,6 mm del eje, más que la holgura de 3,5). Ninguna ranura cae en un cruce alma–nervio. Con L = 120 en A3 una ranura por vano
daba FU 1,21 y 21 ranuras caían sobre los nervios; por eso el mandante fijó L = 155 en A3 y L = 110 en A1 (con 120, el extremo quedaba a 3,3 mm del
nervio, sobre el filete J15).

**Filas BX (con FEA; `BX.analyze(P, {})`):**

| Fila | Resultado |
|---|---|
| Traspaso del flujo de corte al canto del alma o nervio, una por elemento: τ = q_h·l_trib/(t_alma·L) ≤ mín(0,60·F_EXX/2,00; 0,60·F_y/1,50) = 138 MPa (q_h = 425 N/mm) | 0,942 (A1, gobierna) / 0,849 / 0,936 / 0,930 / 0,930 / 0,802 |
| Corte en las caras de fusión con la plancha: τ = √(q_h² + q_v²)·l_trib/(2·t·(L − w)), 2 paredes × 22 × (L − 15) (solo los tramos rectos) | 0,248 (A1) |
| Ancho 15 < t + 8 = 30: no precalificada, WPS calificada por ensayo (informativa, FU = 15/30) | 0,500 (info) |
| Acceso: profundidad/ancho = 22/15 = 1,47 (informativa) | info |
| Separación longitudinal entre centros ≥ 2·L del elemento (buena práctica) | 0,906 (A2: 240 ≤ 265) |
| Separación transversal entre líneas de nervios ≥ 4·w = 60 (buena práctica) | 0,452 (133 en el tramo 1) |
| Ranuras de las almas libres de la cara del nervio y del filete J15 (≥ z8) | 0,962 (A1: 8,3) |
| Ranuras de los nervios libres de la cara del alma y del filete J15 (≥ z8) | 0,286 (tramo 1: 28) |
| Disco central: raíz de J19 (R140–R146) sobre el cubo y ranura del tramo 1 (desde R148) fuera de la raíz (informativa) | info (2 mm) |
| Disco central: ranuras J18 del tramo 1 abiertas en el bisel de J19 (informativa; largo sobre el nervio R155–R268 = 113) | info |

Las filas de traspaso entre 0,90 y 0,95 quedan en «advertencia» (objetivo del mandante FU ≤ 0,95). Se quitan las filas de §J2.3b de la ranura
precalificada (ancho mínimo y máximo, largo máximo 10·t, espesor del relleno), la del área de la ranura en el plano de contacto, las cuatro de las
tiras y la de la raíz de J19 frente a las tiras.

**Se anulan:** las tiras de respaldo MES-015 (despiece, lista de cortes, anidado, masas y 3D; el ítem 22 del despiece queda «ANULADO» y no se
renumera ningún otro ítem ni código), el punteo J18r y los destijeres superiores 22 × 22 de los nervios contra las almas (el canto superior de los
nervios queda entero; abajo siguen 15 × 15, y 20 × 20 contra el cubo en el tramo 1).

**Planos (Rev. H, todo el paquete):** MES-001 con TODAS las ranuras dibujadas a escala en la planta (llamada y tabla «RANURAS DE CIERRE» con la columna
L y el largo total) y el detalle «DETALLE J18: RANURA 15 × 120 SIN RESPALDO (unión en T a través de ranura, no precalificada)» (PL22, ranura 15, PL8
centrado, holguras 3,5, relleno, esmerilado a ras, planta de la ranura con el canto en trazo oculto); MES-008…010 sin destijeres superiores; GEN-007/015
(detalle de J18), GEN-012 (WPS-P31 «calificar por ensayo» y nota de la probeta), GEN-014 (secuencia sin tiras), CON-002 (ítem 22 anulado), GEN-001 (cuadro de revisiones con la H; las emisiones reemplazadas se
resumen a ≤ 60 caracteres, sin la columna de la emisión que las reemplaza, para que el índice siga entrando). Las ranuras
no se modelan en el 3D/STEP (cortarlas en el sólido obligaría a acotar 140 extremos en la lámina y a sumar el relleno a las masas); quedan dibujadas en
MES-001.

**Valores por defecto a confirmar por el mandante:** (1) ranuras curvas en las almas (cortadas a plasma CNC sobre el eje del alma); (2) vanos de A1
con ranura: los que empiezan en 0° (12,857° + 51,429°·k); (3) holgura de armado de la plancha contra los cantos ≤ 1 mm antes de soldar; (4) en el
tramo 1, la fila de traspaso usa L = 120 aunque 7 mm de la ranura quedan sobre la cara del cubo (113 mm sobre el nervio).

Todo el paquete sube a Rev. H (revisión del cálculo 9g, §13.8).

### 13.13 Revisión 9h (25-11-2026, emisión Rev. I): largo mínimo de las ranuras J18 por elemento (decisión del mandante)

**Decisión del mandante (25-11-2026), textual:** «considera el mínimo de largo de ranura posible, incluso si se puede menos de 60mm. Lo importante es
que el FU tiene que estar cercano a 1. No seas conservador, recuerda que la placa estará siempre presionada contra los atiesadores cuando esté cargada.»

**Hipótesis.**
1. La carga vertical q_v pasa por **contacto directo** de la plancha superior sobre el canto de las almas y nervios (la plancha cargada queda apretada
   contra los atiesadores). Condición obligatoria: separación de armado ≤ 1 mm en todo el canto, controlada antes de soldar J18. Las ranuras solo
   traspasan el **corte horizontal**.
2. **Nervios:** flujo de corte del modelo sándwich axisimétrico del núcleo (`globalBending`: q_t, q_d, q_b, Q₀(r)) **más** la componente excéntrica de
   1.er armónico de la carga, M = φ·W·e = 1,1 · 2452 · 0,150 = 405 kN·m, con reacción lineal p₁ = M·r/I sobre el anillo de apoyo
   (I = π(R_d⁴ − R_i⁴)/4) y la línea −q_t·e·R_L en el borde de la carga; ambas tomadas solo por los 14 nervios (h_w = 166 mm):
   q(r) = (|Q₀| + |Q₁|)·2πr/(N·h_w). Fuerza por ranura = ∫q·dr en el tramo (tramo 1: una ranura cada 2 nervios lleva la de los 2).
   El flujo pico con e es 662 N/mm en R800, frente a 425 N/mm sin e (la fila del núcleo «Corte en nervios radiales» no incluye e; fila informativa BX).
3. **Almas:** sin flujo horizontal en el modelo axisimétrico; se asigna el corte tangencial de la componente excéntrica,
   q_h = |Q₁(R)|·faja/h_w (faja radial tributaria del alma), F = q_h·l_trib.
4. **Verificación:** τ = F/(t_alma·L_ef) ≤ mín(0,60·F_EXX/2,00; 0,60·F_y/1,50) = 138 MPa (ASME BTH-1-2020 §3-3.4; AISC 360-22 Tabla J2.5).
   L = el menor múltiplo de 5 con FU ≤ 1,00, con **L ≥ L_mín = 2·ancho = 30** (criterio del proyecto: más corta, la ranura 15 × 22 es un agujero sin
   acceso de la antorcha para fundir las paredes extremas y el canto). La probeta de calificación de la WPS-P31 se hace con L = 30.

**Resultado** (posiciones y cantidades de la Rev. H sin cambios):

| Elemento | Ranuras | L Rev. H | L Rev. I | F [kN] | FU |
|---|---|---|---|---|---|
| Alma A1 (R300) | 7 | 110 | 30 | 5,0 | 0,151 |
| Alma A2 (R590) | 14 | 120 | 30 | 25,5 | 0,769 |
| Alma A3 (R840) | 14 | 155 | 45 | 45,9 | 0,924 |
| Nervios, tramo 1 (cada 2 nervios) | 7 | 120 | 30 (L_ef 23 sobre el nervio) | 17,2 | 0,675 |
| Nervios, tramo 2 | 14 | 120 | 55 | 56,3 | 0,927 |
| Nervios, tramo 3 | 14 | 120 | 115 | 124,8 | 0,983 |
| **Total** | **70** | 8820 mm | **3850 mm** | | |

- Tramo 1: la ranura sigue empezando en R148 (dentro del bisel de J19, fuera de su raíz R146); 7 mm quedan sobre el cubo, así que la verificación usa
  L_ef = L − 7 = 23 mm sobre el nervio.
- Corte en las caras de fusión, τ = F/(2·t·(L − w)): FU 0,280 (A2, L = 30). Separación longitudinal ≥ 2L y transversal ≥ 4·ancho: cumplen con holgura.
- Las ranuras de las almas quedan a ≥ 48 mm de la cara del nervio (A1; antes 8,3 mm).
- A1, A2 y el tramo 1 quedan en el mínimo L = 30 (su demanda pediría menos).


### 13.14 Revisión 9i (01-12-2026, emisión Rev. J): nervios continuos, almas A1/A2 en tramos rectos, A3 cilindrada; cierre por la plancha inferior (cambio del mandante)

> **Reemplazada en el cierre de la mesa por la Rev. K (§13.15):** el armado sobre la plancha superior y las ranuras J18 de la plancha inferior quedan anuladas; la topología (nervios continuos, tramos rectos de A1/A2, A3 cilindrado) se mantiene. La Rev. J se conserva con `bx_mesa_cierre = 0`.

**Cambio del mandante (01-12-2026), textual:** «necesito que los rayos rojos (nervios radiales) sea una pieza continua. Esto permitirá que la placa de
22mm inferior del disco y la placa de 22mm superior del disco se suelde directo a los atiesadores (sin realizarle destajes a la placa superior) ya que
se soldará por los costados laterales. Y los azules (almas A1 R300 y A2 R590) sean tramos rectos que se suelden por el interior. El anillo más externo
(A3 R840), ese será una placa cilindrada.» Respuestas a las consultas: espesor de A3 «8 mm, como hoy»; «La plancha se suelda por el exterior, dejar
unas ranuras verticales para la plancha»; «Ranura en forma vertical para que quede soldado al atiesador vertical».

Esta sección **reemplaza a §13.12–13.13 en la topología y en la plancha que lleva las ranuras**; la regla del largo mínimo de §13.13 (L ≥ 30, FU ≤ 1,
carga vertical por contacto) se mantiene. Parámetro `bx_mesa_cont` = 1 (por defecto); `bx_mesa_cont` = 0 recupera la rev. 9h.

**Interpretación adoptada (supuestos, GEN-009):**
1. **Nervios:** 14 pletinas 8 × 166 de UNA pieza del cubo al cilindro A3 (R156–R835, 679 mm terminado), sin cortes en los cruces con A1/A2.
2. **A1/A2:** 14 tramos rectos por anillo (cuerdas entre los ejes de nervios consecutivos, vértices sobre R del alma), intercostales, soldados por
   dentro a los costados de los nervios (J14c). Flecha respecto del anillo: 7,5 mm (A1) y 14,8 mm (A2); el FEA de la placa del núcleo sigue con
   anillos (diferencia de radio ≤ flecha, se acepta; brecha en GEN-009).
3. **A3:** placa de 8 mm A572 Gr. 50 cilindrada a R840 (eje), ε = 50·t/R = 0,48 % ≤ 5 % (sin tratamiento por conformado, ASME VIII UCS-79 como
   referencia), 1 costura vertical CJP B-U2 (V 60°, resanado, ambos lados), VT + UT 100 %.
4. **Plancha superior = base del armado** (boca abajo): filetes J14/J15 a ambos costados de todos los atiesadores y J17a (filete z8 del canto
   exterior del cubo), soldados por dentro con la mesa abierta; **sin ranuras ni destajes** en la superior (J18 sale de MES-001).
5. **Plancha inferior = cierre:** «ranuras verticales» = ranuras J18 pasantes 15 × L sobre el eje de cada atiesador, soldadas desde afuera en posición
   plana con la mesa volteada, sin respaldo (WPS-P31 calificada por ensayo, como en la rev. 9g). Rectas sobre nervios y tramos rectos, curvas sobre el
   cilindro y sobre la pared del cubo (R141,5, entre el agujero R128 y el canto R155: el filete en el borde del agujero no es posible, 3 mm de ceja).
   Se llenan y esmerilan a ras ANTES de soldar la lámina inoxidable INT-021 y del planeado final de la cara de apoyo (planitud 0,20).
6. Destijeres: superiores, 20 × 20 del nervio contra el cubo (libra J17a, AISC 360-22 §J1.6) y 15 × 15 contra A3 y en los tramos rectos; abajo ninguno.

**Soldaduras de la mesa (núcleo BX, filas «BX ·»):**

| Junta | Unión | Tipo y tamaño | Demanda / capacidad | FU |
|---|---|---|---|---|
| J14 / J15 | Tramos rectos, cilindro y nervios – plancha superior | Filete z8 ambos costados, continuo | f = √(662² + q_v²)/(2·0,707·8) vs 0,60·F_EXX/2,00 | 0,441 |
| J14c | Extremos de los tramos rectos A1 / A2 – costado del nervio | Filete z8 ambos lados, vertical | V = q_v·l/2 = 21,2 / 41,7 kN | 0,077 / 0,151 |
| J15b / J15c | Nervio – cubo / nervio – cilindro A3 | Filete z8 ambos lados, vertical | (igual tamaño que J15) | — |
| J16 | Costura del cilindro A3 | CJP B-U2, VT + UT 100 % | metal base | — |
| J17a | Cubo – plancha superior (canto exterior, por dentro) | Filete z8 todo alrededor | H = 129,9 kN, q = H/(π·d) = 267 N/mm | 0,577 |
| J17b | Cubo – disco central (agujero Ø200) | Filete z10 | sin cambio | 0,716 |
| J18 | Plancha inferior – atiesadores y pared del cubo, desde afuera | Ranura 15 × L sin respaldo, relleno 22 | τ = F/(t·L_ef) ≤ 138 MPa | ≤ 0,983 |
| J19 | Disco central – plancha superior | CJP B-U4a | sin cambio | 0,202 |

**Ranuras J18 en la plancha inferior** (L mínimo por elemento con FU ≤ 1; L ≥ 30):

| Elemento | Ranuras | L [mm] | F [kN] | FU |
|---|---|---|---|---|
| Alma A1, tramos rectos (cada vano; antes vanos alternados) | 14 | 30 | 2,5 | 0,076 |
| Alma A2, tramos rectos | 14 | 30 | 25,5 | 0,769 |
| Alma A3, cilindro | 14 | 45 | 45,9 | 0,924 |
| Nervio continuo, zona cubo–A1 (cada 2 nervios, R160–R190) | 7 | 30 | 17,2 | 0,518 |
| Nervio continuo, zona A1–A2 | 14 | 55 | 56,3 | 0,927 |
| Nervio continuo, zona A2–A3 | 14 | 115 | 124,8 | 0,983 |
| Pared del cubo (R141,5, curvas; H del pivote) | 14 | 30 | 18,6 | 0,335 |
| **Total** | **91** | **4480 mm** | | |

- Zona cubo–A1: sin el bisel de J19 la ranura entera queda sobre el nervio (L_ef = 30; FU 0,518, antes 0,675 con L_ef = 23).
- Cubo: q = H/(π·r) con la reacción completa del pivote, F = q·paso, A_fusión = w(L − w) + πw²/4.

**Compatibilidad con la interfaz** (nota en MES-003 y brecha en GEN-009, calculada desde la geometría del JSON): las ranuras quedan bajo la lámina
inoxidable soldada a la cara inferior. Tapones de los anillos r = 169 / 295,75 / 566 / 709,5 solapan ranuras de la zona cubo–A1, A1, A2 y la zona
A2–A3; la junta de paneles y = 0 pasa sobre las ranuras de los nervios a 0° y 180°; la costura interior R139 cruza las 14 ranuras del cubo.
Propuesta pendiente del calculista: aceptar tapón, junta y costura sobre la J18 llena y esmerilada a ras (MT local) o desplazar los tapones.
Pasadores (R930, Ø85): la ranura más cercana (A3, R847,5) queda a 40 mm del agujero; sin conflicto.

**Piezas:** MES-005 / MES-006 = tramos rectos A1 / A2 (14 + 14), MES-007 = cilindro A3 (1), MES-008 = nervio continuo (14); MES-009 y MES-010
(tramos 2 y 3 del nervio) quedan **anulados**, sus códigos e ítems no se reutilizan. Masa de almas + nervios: 3D 208,2 kg (Rev. I: 208,8 kg).

### 13.15 Revisión 9j (02-12-2026, emisión Rev. K): mesa sin ranuras — base = plancha inferior, superior soldada por dentro desde el perímetro (decisión del mandante)

**Decisión del mandante (02-12-2026), textual:** «Es un sandwich de elementos soldados: Base de 22mm con atiesadores de manera radial, se sueldan por
ambos lados. Luego se pone la plancha superior de 22mm, se mete el brazo de un trabajador por el perímetro y se sueldan atiesadores con plancha superior
por ambos lados. Luego se ponen las planchas rectas alrededor de distintos diámetros, los cuales se sueldan desde el exterior, queda soldadura por un
lado.» Respuestas a las consultas: «A3 se mantiene cilindrado, acepto lo del cubo, procede» (zona del cubo sin soldar a la superior si el cálculo lo
permite). Antes: «El disco superior … Elimina las ranuras … se suelda por el lado (por dentro). Va sin las plaquitas de respaldo» y «La plancha inferior
de 22mm se soldará por dentro … Elimina las ranuras.»

Parámetro `bx_mesa_cierre` (1 = Rev. K, por defecto; 0 = Rev. J con ranuras J18 en la inferior). Implementación: `cierreOf`, `topoOf`, `cuboOf`,
`soldMesaOf` y `weldRows` en `packages/core/tt300bx.js`; láminas en `cad/hojas_base.py` (`_welds_mesa_k`), `cad/pie_mesa_entera.py`, `cad/pie_b.py`,
`cad/hojas_con.py`, `cad/informe.py` y `cad/modelo3d_tt300c.py` (`mesa_k`).

**Secuencia (GEN-014, CON-014):**
1. Plancha **inferior** = base del armado (cara interior arriba). Cubo y 14 nervios continuos: J17a (filete z8 del canto exterior del cubo, por dentro),
   J15 (nervio–inferior, filete z8 a ambos costados, todo el largo), J15b (nervio–cubo, vertical, ambos lados). Pasadores en la inferior.
2. Plancha **superior** apretada contra los cantos (≤ 1 mm). J15s: nervio–superior, filete z8 a ambos costados, **por dentro con el brazo del soldador por
   el perímetro**, desde R300 (A1) hasta el extremo del nervio (R835). **Zona del cubo R155–R300 sin soldar** (contacto).
3. Disco central: J19 (CJP B-U4a, respaldo = cubo) y J17b, desde arriba (sin cambios).
4. Desde el perímetro: tramos rectos de **A1 (primero)**, luego **A2** (tapan el acceso a A1) y **cilindro A3** (costura J16 antes de montarlo);
   **filete z8 por un lado** (cara exterior) a las dos planchas (J14) y en los extremos de los tramos contra los nervios (J14c). Los extremos de los nervios
   solo apoyan en la cara interior del cilindro (no accesibles; se anula J15c).
5. J-P1, alivio, planeado de la cara inferior (planitud 0,20), mandrinado en línea, lámina inoxidable (ya sin ranuras debajo).

**Verificaciones (filas BX, base de la rev. 9h: flujo de corte del sándwich axisimétrico + 1.er armónico de M = φ·W·e, q_máx = 662 N/mm en R800):**

| Junta / verificación | Fórmula | FU |
|---|---|---|
| J15 nervio–inferior, z8 ambos costados | f = √(q_h² + q_v²)/(2·0,707·z) ≤ 0,60·F_EXX/2,00 (AISC 360-22 J2.4; BTH-1 §3-3.4) | 0,441 |
| J15s nervio–superior, z8 ambos costados (R300–R835) | ídem | 0,441 |
| Zona del cubo sin soldar: ∫q = 8,57 kN/nervio sumado a J15s A1–A2 (q_eq = 335 + 8,57e3/290 = 364 N/mm) | ídem con q_eq | 0,291 |
| Zona del cubo: corte del nervio sin ala superior en R300 | τ = q/t ≤ 0,6Fy/1,50 (AISC 360-22 G2.1) | 0,080 |
| Zona del cubo: fuerza radial en J19 (informativa) | σ = N·F/(2π·r·t) ≈ 6,2 MPa | — |
| J14 tramos A1 / A2 / cilindro A3, z8 por un lado | f = q_h/(0,707·z), q_h = abs(Q₁)·faja/h_w | 0,022 / 0,116 / 0,146 |
| J14c extremos de A1 / A2, z8 por un lado | τ = V/(0,707·z·h_w), V = q_v·l/2 (conservador) | 0,154 / 0,302 |
| J17a cubo–inferior, filete z8 | f = H/(π·d·0,707·z) ≤ 0,60·F_EXX/(1,20·N_d) | 0,577 |
| Alcance: canal entre nervios en R300 ≥ 120 mm / profundidad ≤ 700 mm | 126,6 mm / 700 mm (criterio del proyecto) | 0,948 / 1,000 |

**Supuestos abiertos (GEN-009):** alcance del brazo (verificar en maqueta antes de producción: 2 nervios y tramo de plancha superior, 700 mm de
profundidad, macroataque); filetes por un lado en uniones en T (carga vertical por contacto, sin giro alrededor de la raíz: verificar en la edición
vigente de AWS D1.1); FEA de la placa con almas anulares frente a los tramos rectos (flecha 7,5 / 14,8 mm); inspección de los filetes interiores ISO
5817-C con VT por espejo o boroscopio. Se anulan J18 (ambas planchas), su WPS por ensayo y la nota de cruces de las ranuras con la lámina inoxidable.

### 13.16 Revisión 9k (02-12-2026, emisión Rev. L): refuerzo de esquina de 40 mm (decisión del mandante)

**Decisión del mandante (02-12-2026), textual:** «la placa de la esquina que actualmente está en 550x550x45mm necesito que sea de 40mm de espesor.
No hay stock de 45mm.»

**Por qué hacía falta una FEA nueva.** El núcleo elige el espesor del refuerzo de esquina con su modelo calibrado (S = σ/M); el gancho BX `k_base`
le aplica el factor de la FEA de Mindlin de la base (envolvente de mallas: empuje 1,158, retorno 1,050) y `td_min` impedía bajar del espesor con que se
obtuvo ese factor (45 mm, rev. 7). Para usar 40 se repitió la FEA (copia de `tests/indep_plancha_base_E.py` §4 sobre el JSON de diseño BX; base 22,
atiesador 22 × 60, h = 138 mm, 540/150 bar; mallas 20/25/30/35 mm, con 40 mm el sistema sigue singular), con 45 (repetición de la calibración) y con 40:

| Caso | FU FEA 45 (mallas 20/25/30/35) | núcleo 45 | cociente máx. | FU FEA 40 (mallas 20/25/30/35) | núcleo 40 | cociente máx. |
|---|---|---|---|---|---|---|
| nominal | 0,181 / 0,192 / 0,204 / 0,167 | 0,174 | 1,174 | 0,205 / 0,214 / 0,225 / 0,185 | 0,199 | 1,134 |
| diseño | 0,530 / 0,558 / 0,596 / 0,504 | 0,514 | 1,161 | 0,585 / 0,624 / 0,661 / 0,560 | 0,587 | 1,125 |
| calado | 0,685 / 0,715 / 0,764 / 0,647 | 0,660 | 1,157 | 0,747 / 0,798 / 0,846 / 0,719 | 0,755 | 1,122 |
| retorno | 0,541 / 0,427 / 0,433 / 0,305 | 0,552 | 0,981 | 0,543 / 0,429 / 0,436 / 0,308 | 0,555 | 0,978 |

Con 45 la repetición reproduce el factor de la rev. 7 a calado (1,157 frente a 1,158). Con 40 la envolvente queda bajo los factores vigentes (empuje
1,134 ≤ 1,158; retorno 0,978 ≤ 1,050): **se conservan los factores** (conservadores) y `td_cal` pasa a 40 (`BASE_FEA.fea_td` guarda los cocientes).
El núcleo elige 40 (FU de selección 0,873 ≤ 0,90). (Nota: el cociente del caso nominal con 45, 1,174, supera 1,158, pero su FU es 0,20.)

**Filas afectadas (FEA de la mesa incluida; antes → después):**

| Verificación | Norma | Rev. K (45) | Rev. L (40) |
|---|---|---|---|
| BX · Base bajo E, empuje a calado (× 1,158) | ASME BTH-1 §3-2.3.4 (F_b = 1,25·Fy/N_d) | 0,764 | **0,873** |
| BX · Base bajo E, empuje de diseño / nominal | ídem | 0,595 / 0,201 | 0,680 / 0,230 |
| BX · Base bajo E, atasco del retorno (× 1,050) | ídem | 0,580 | 0,582 |
| Refuerzo: corte rasante base–refuerzo (tapones + filetes + PJP) | AISC 360-22 §J2.3, J2.4 | 0,596 | 0,599 |
| Refuerzo: levantamiento del talón | AISC 360-22 J2.4 | 0,460 | 0,460 |
| Refuerzo: tapones (Ø, relleno, separación, borde; geo) | AISC 360-22 §J2.3b | 0,557 (3 × Ø54) | 0,946 (5 × Ø48) |
| Atiesador tangencial 22 × 60: flexión / filetes | BTH-1 §3-2.3 / AISC J2.4 | 0,383 / 0,102 | 0,325 / 0,087 |
| Soporte E: paredes (flexión, CJP pared–base, corte) | AISC 360-22 J2, BTH-1 §3-2.3 | 0,630 / 0,630 / 0,606 | sin cambio |
| Soporte E: CJP pared–pared J-E3…J-E5 (corte) | AISC 360-22 J2.5 | 0,503 | 0,503 (largo 152 → 157) |
| Holgura vertical / tapa inferior sobre el refuerzo / pasador E sobre el refuerzo (geo) | Geometría | 0,179 / 0,649 / 0,147 | 0,152 / 0,604 / 0,128 |
| Pie de oreja sobre el refuerzo (geo) | Geometría | 0,041 | 0,041 |

**Geometría:** el eje del ojal E no cambia (tapas a la misma cota; z del pasador E sin cambio): las paredes traseras y los muñones del soporte E bajan su
pie de z 67 a z 62 y crecen de 152 a 157 mm (J-E3…J-E5 de 157). El pasador E no cambia; su holgura inferior pasa de 34 a 39 mm. Tapones del refuerzo:
5 × Ø48 por esquina (relleno 20) en vez de 3 × Ø54. Pieza nueva **BAS-047** (refuerzo 550 × 550 × 40, 2 u.); **BAS-045** (45) queda anulado y su número
no se reutiliza. Masa: refuerzo 105,6 → 93,6 kg de plancha por unidad (−12,1 kg, −24,2 kg en total); equipo 3 775 → 3 752 kg. Material: ASTM A572 Gr. 50
de 40 mm, Z35 y UT ASTM A578 nivel B como antes (PROPUESTO).

### 13.17 Revisión 9l (03-12-2026, emisión Rev. M): pastillas de UHMW sin tornillo (decisión del mandante)

**Decisión del mandante (03-12-2026), textual:** «los pernos en los UHMW, son necesarios, considerando que van literalmente encajados dentro del
perfil de acero en rigor no son necesarios. Van a presión. Necesito que los elimines de los planos.»

**Cambio.** Parámetro aditivo `bx_tor_sp` (0 por defecto = sin tornillo; 1 = variante con tornillo de las rev. ≤ L, reproducible). Se eliminan los 44
tornillos ISO 10642 M12 × 35 8.8, el agujero Ø14 y el avellanado de la pastilla (pastilla maciza) y las 44 roscas ciegas M12 de la plancha base
(BAS-001). La geometría de la interfaz no cambia (portador 22, pastillas Ø184 cortadas a Ø184,5 × 30, saliente 8, interferencia 0,5 mm, 44 pastillas):
el término del tornillo no gobernaba la selección.

**Base de la retención (filas nuevas).**

| Verificación | Criterio | Valor | FU |
|---|---|---|---|
| Cautividad con la mesa montada | elevación libre máx. = h_p + tol_H ≤ t_portador/2 (encaje remanente ≥ ½ del encaje; criterio del proyecto) | 8,05 ≤ 11 mm (encaje remanente 13,95 de 22) | 0,732 |
| Holgura radial en frío (−10 °C) | informativa: la pastilla sigue cautiva en planta; el arrastre lo toma el aplastamiento contra la pared del agujero (fila sin cambio, 0,743) | 0,49 mm | — |
| Retención sin depender del ajuste a presión | informativa: el ajuste (p₂₀ = 6,9 MPa) relaja por fluencia; solo fija la posición al montar y en el manejo | — | — |

La elevación libre es una cota alta: la mesa nunca está más arriba que la pastilla más alta, aunque una pastilla quedara a ras del portador.

**Filas eliminadas (rev. L → M):** tornillo M12 al corte con el arrastre residual (0,705), tornillo fuera del camino del arrastre (0,691, geo), cabeza
bajo la cara del portador (0,213, geo), engrane del tornillo en la base (0,889, geo). Presión y PV de las pastillas: sin cambio (se calculaban ya con el
área completa A_p, sin descontar el agujero del tornillo). Masa de las pastillas 0,771 → 0,778 kg c/u (33,9 → 34,2 kg en total; sin agujero ni
avellanado); se eliminan 44 tornillos comerciales de la lista de compras (GEN-008) y sus pares de apriete.

**Supuestos (GEN-009).** Confirmar con el proveedor del UHMW el ajuste a presión para el montaje y el manejo; con la mesa izada las pastillas quedan
libres (se reemplazan a mano); en transporte con el equipo volcado o sin la mesa no hay retención.

### 13.18 Revisión 9m (11-12-2026, emisión Rev. N): portador con 44 agujeros Ø180 en los mismos centros (decisión del mandante)

Pedido del mandante (11-12-2026), textual: «necesito que generes el plano de la plancha que recibe los UHMW, con perforación de 180mm y con 44
perforaciones. No cambies nada más del resto de cosas.» Motivo: las pastillas ya se fabricaron con la medida de la emisión anterior a la rev. 7b
(Ø de corte 180,5 × 30 para agujero Ø180, interferencia 0,5).

**Qué cambia.** Parámetro aditivo `bx_d_ag` = 180 (0 = Ø de la selección automática): la selección automática sigue eligiendo el patrón de la
rev. 7b (44 pastillas, patrón radial, paso 234, ligamento mínimo 50); los CENTROS se conservan exactamente (los anillos se ubican con el Ø de la
selección, `d_lay` = 184) y solo el Ø del agujero y de la pastilla pasa a 180 (corte 180,5 ± 0,20, agujero ± 0,3). Forzar solo `bx_dp` = 180 da
otro patrón (45 pastillas): no se usa. Sin cambios: portador de 22 (A572 Gr. 50), R137–R995, soldaduras, saliente 8, interferencia 0,5, base,
mesa y el resto del equipo.

| Fila (FU) | Rev. M (Ø184) | Rev. N (Ø180) |
|---|---|---|
| Pastillas: presión máxima / presión + sobrepresión por planitud | 0,720 / 0,835 | 0,752 / 0,872 |
| Pastillas: PV en la pastilla más exigida | 0,763 | 0,797 |
| Pastillas: aplastamiento contra la pared del agujero | 0,743 | 0,760 |
| Pastillas: deformación radial por interferencia | 0,217 | 0,222 |
| Pastillas: cautividad con la mesa montada | 0,732 | 0,732 |
| Pastillas: Ø de corte ≤ 185 | 0,997 | 0,976 |
| Portador: corte por torsión en la sección neta (r = 853) | 0,486 | 0,455 |
| Portador: ligamento junto a la pastilla más cargada | 0,415 | 0,415 |
| Portador: filetes perimetrales exterior / interior | 0,276 / 0,524 | 0,277 / 0,521 |
| Lámina / plancha de la mesa: flexión de la celda entre pastillas | 0,101 / 0,056 | 0,112 / 0,062 |

Holgura radial en frío (−10 °C) 0,49 → 0,48 mm; presión del ajuste a 20 °C 6,92 → 7,07 MPa; p máx. 3,60 → 3,76 MPa. Masas: pastilla 0,778 →
0,745 kg (total 34,2 → 32,8 kg); portador 326,7 → 335,4 kg (agujeros menores). Todas las filas BX de pastillas y portador quedan ≤ 1.



### 13.19 Revisión 9n (18-12-2026, emisión Rev. O): retención de los pasadores E y Q y grasera en el eje (decisión del mandante)

**Origen.** El fabricante (Eduardo) pidió «Necesito un detalle de como van fijos los pasadores 26 y 45 … Por diseño debieran tener seguros de eje»: hasta la Rev. N la
retención solo figuraba en GEN-008 como «Placa y tornillo de retención de los pasadores E y Q (PROPUESTA) — A DEFINIR». Decisiones del mandante (textuales):

- «La placa superior tiene que ser de 115 de diámetro para el pasador de 90. Y 95mm para el pasador de 70. Espesor de 12mm … recorte … placa de retención
  rectangular con perforaciones M12 (dos perforaciones) … Esa placa de 12mm también. La distancia A … 15mm … Además agrega en el eje una grasera con un M10 y
  espacio para el dado»;
- «la distancia A es lo que se mete hacia adentro del tubo»;
- «sin el destaje central. La grasera va inserta dentro del tramo central con un pequeño destaje solamente para incorporar el dado de apriete … La placa del
  pasador de 70, debes extender la verde …»;
- «Aprobar y emitir Rev O» (esquema aprobado: cabeza maciza, rebaje Ø22 solo para el dado, placa de 50 de ancho).

**Solución (parámetros `bx_ret*`, bloque `bx.retencion_pasadores`).**

- Pasadores **nuevos** de una pieza (torneados de barra), con cabeza maciza: E Ø70 f8 con cabeza Ø95 × 12; Q Ø90 f8 con cabeza Ø115 × 12. La cabeza apoya sobre la
  cara superior de la tapa superior del soporte E (z 209) / del brazo superior de la horquilla del bloque-uña (z 230): el pasador no cae. El pasador E ya no sobresale
  10 mm de la tapa (el largo se define desde la cara de apoyo de la cabeza; extremo inferior sin cambio); el pasador Q conserva el tramo Ø90 hasta z 230, el
  rebaje Ø70 k6 y el buje ACC-046. Los pasadores lisos de la Rev. N quedan reemplazados (mismo número, sufijo de geometría nuevo: clase «BX-LO» en VAR_CODIGOS).
- Recorte recto de la cabeza a A = 15 dentro del Ø del pasador (a 20 mm del eje en E y a 30 mm en Q; 27,5 mm desde el borde de la cabeza).
- Placa de retención (plancha 12 A572 Gr. 50, plasma) ACC-047 (E, 50 × 100) y ACC-048 (Q, 50 × 110): apoya sobre la tapa/horquilla con su canto largo contra el
  recorte (no gira) y entra A = 15 sobre la cara del pasador (no sube). 2 × ISO 4017 M12 × 30 8.8 con fijador, agujeros Ø13 a 15 mm del canto exterior (64 / 80 entre
  centros). Placa E hacia la esquina de la base (lado opuesto al barrido del cilindro; agujeros M12 pasantes en la tapa superior); placa Q hacia el cuerpo del
  bloque-uña (agujeros ciegos M12 en ambas caras exteriores de la horquilla, porque el bloque se monta volteado en el sentido horario). Los agujeros roscados se marcan
  en el montaje con la placa como plantilla (la tapa del soporte E conserva su código: la inferior no los lleva).
- Grasera DIN 71412 M10×1 recta (SW11) en el eje, dentro de un rebaje Ø22 × 16 (solo para el dado; no sobresale de la cabeza). Conducto axial Ø6 y radial Ø6
  **a 18 mm sobre el plano medio del ojal** (no en el plano medio: con el radial en x = 0 la sección neta del pasador E daba FU 1,124).
- Cargas de la retención (criterio del proyecto): par de roce T = μ·F_calado·d/2 con μ = 0,10 (articulación engrasada), tomado en el extremo del recorte (brazo =
  cuerda/2); fuerza axial F_ax = 0,02·F_calado (desnivel ±1 mm y roce de la rótula).

| Fila (filas BX) | FU | Referencia |
|---|---|---|
| Pasador Q: flexión en la sección del conducto radial Ø6 de la grasera (a 18 mm sobre el plano medio del ojal, hacia la cabeza) con el axial  | 0,819 | ASME BTH-1-2020 §3-3.3 / §3-2.3.3 (barra redonda maciza en flexión: Fb = 1,25·Fy/Nd) |
| Pasador Q: flexión (horquilla del bloque) con la reacción de la leva en su extremo inferior con la H del μ bajo del contacto acero–acero eng | 0,931 | ASME BTH-1-2020 §3-3.3 / §3-2.3.3 (barra redonda maciza en flexión: Fb = 1,25·Fy/Nd) |
| Pasador vertical E: flexión (orejas del soporte) | 0,961 | ASME BTH-1 §3-3.3 / §3-2.3.3 (barra redonda maciza: Fb = 1,25·Fy/Nd) |
| Pasador E: flexión en la sección del conducto radial Ø6 de la grasera (a 18 mm sobre el plano medio del ojal, hacia la cabeza) con el axial  | 0,839 | ASME BTH-1 §3-3.3 / §3-2.3.3 (barra redonda maciza: Fb = 1,25·Fy/Nd) |
| Retención del pasador Q: grasera DIN 71412 M10×1 dentro del rebaje Ø22 × 16 (no sobresale de la cabeza) | 0,875 | DIN 71412 (catálogo) |
| Retención del pasador Q: rosca M12 en el brazo superior de la horquilla del bloque-uña (t 43,0): profundidad útil ≥ 1,5·d | 0,900 | VDI 2230-1:2015 (orientación para acero) |
| Retención del pasador Q: pared entre el agujero roscado M12 y el agujero del pasador | 0,305 | Criterio del proyecto |
| Retención del pasador Q: pernos M12 en material del brazo superior de la horquilla del bloque-uña (t 43,0) (margen al borde ≥ 8 mm) | 0,000 | Geometría |
| Retención del pasador Q: corte de la cabeza en el perímetro del pasador con F_ax (no cae / no sube) | 0,033 | ASME BTH-1-2020 §3-2.3.6 |
| Retención del pasador Q: tracción en los pernos M12 con el efecto palanca de la placa (pivote en el canto exterior) | 0,287 | AISC 360-22 §J3.6, Tabla J3.2 |
| Retención del pasador Q: flexión de la placa con la fuerza axial del pasador (entra A = 15 sobre la cara del pasador) | 0,498 | ASME BTH-1-2020 §3-2.3.4 (barra rectangular, eje menor) |
| Retención del pasador Q: aplastamiento del canto de la placa contra el recorte de la cabeza (contacto en A = 15 mm) | 0,618 | AISC 360-22 §J7 (Ec. J7-1) |
| Retención del pasador Q: aplastamiento de la placa en el agujero del perno hacia el canto exterior | 0,572 | AISC 360-22 §J3.10 (Ec. J3-6a) |
| Retención del pasador Q: par de roce que intenta girar el pasador, tomado por el recorte de la cabeza contra la placa y por los 2 pernos M12 | 0,774 | AISC 360-22 §J3.6, Tabla J3.2 (8.8 ≈ A325, rosca incluida en el plano de corte) |
| Retención del pasador E: grasera DIN 71412 M10×1 dentro del rebaje Ø22 × 16 (no sobresale de la cabeza) | 0,875 | DIN 71412 (catálogo) |
| Retención del pasador E: rosca M12 en la tapa superior del soporte E (t 22): profundidad útil ≥ 1,5·d | 0,818 | VDI 2230-1:2015 (orientación para acero) |
| Retención del pasador E: pared entre el agujero roscado M12 y el agujero del pasador | 0,340 | Criterio del proyecto |
| Retención del pasador E: pernos M12 en material de la tapa superior del soporte E (t 22) (margen al borde ≥ 8 mm) | 0,000 | Geometría |
| Retención del pasador E: corte de la cabeza en el perímetro del pasador con F_ax (no cae / no sube) | 0,042 | ASME BTH-1-2020 §3-2.3.6 |
| Retención del pasador E: tracción en los pernos M12 con el efecto palanca de la placa (pivote en el canto exterior) | 0,287 | AISC 360-22 §J3.6, Tabla J3.2 |
| Retención del pasador E: flexión de la placa con la fuerza axial del pasador (entra A = 15 sobre la cara del pasador) | 0,548 | ASME BTH-1-2020 §3-2.3.4 (barra rectangular, eje menor) |
| Retención del pasador E: aplastamiento del canto de la placa contra el recorte de la cabeza (contacto en A = 15 mm) | 0,530 | AISC 360-22 §J7 (Ec. J7-1) |
| Retención del pasador E: aplastamiento de la placa en el agujero del perno hacia el canto exterior | 0,507 | AISC 360-22 §J3.10 (Ec. J3-6a) |
| Retención del pasador E: par de roce que intenta girar el pasador, tomado por el recorte de la cabeza contra la placa y por los 2 pernos M12 | 0,685 | AISC 360-22 §J3.6, Tabla J3.2 (8.8 ≈ A325, rosca incluida en el plano de corte) |

Los conductos de la grasera no se modelan en 3D (notas en ACC-014 y CON-010). Masa: cabezas y placas suman ≈ 3 kg al equipo.
