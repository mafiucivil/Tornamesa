/* Pruebas del módulo TT300-BX (packages/core/tt300bx.js): disco inoxidable atornillado a la mesa (dos semidiscos con CJP) y pastillas de UHMW
   en un portador de acero soldado a la base. Corre en < 120 s:  node --test tests/test_tt300bx.js
   Incluye la verificación de que el núcleo TT300-C original sigue idéntico: (a) el subconjunto «golden» de tests/test_tt300c.js en un proceso hijo y
   (b) comparación bit a bit (JSON) del núcleo actual contra el de la base a67d98e (git show) en varias configuraciones, sin FEA. */
const test = require("node:test"), assert = require("node:assert/strict");
const fs = require("fs"), path = require("path"), os = require("os"), cp = require("child_process");
const TT = require("../packages/core/tt300c.js"), BX = require("../packages/core/tt300bx.js"), AGBX = require("../packages/agents/agentes_bx.js");
const ROOT = path.join(__dirname, "..");
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol * Math.abs(b) + 1e-12, `${msg}: ${a} vs ${b} (tol ${tol * 100} %)`);

const P0 = BX.defaults();
const A0 = BX.analyze(P0, { noFEA: true });   // análisis por defecto sin FEA (rápido); la FEA se prueba aparte una vez
const G0 = A0.bx;
let A8_ = null; const A8 = () => (A8_ = A8_ || BX.analyze(Object.assign({}, P0, { bx_disc_modo: 0 }), { noFEA: true }));   // modo 0: disco macizo atornillado (revisiones 1–4)

/* ---------- 1. El núcleo original no cambia ---------- */
test("Núcleo: el gancho P.__bx es aditivo; sin él los resultados son bit-idénticos a la base a67d98e (JSON, sin FEA)", () => {
  let src;
  try { src = cp.execFileSync("git", ["show", "a67d98e:packages/core/tt300c.js"], { cwd: ROOT, encoding: "utf8", maxBuffer: 64 << 20 }); }
  catch (e) { return; }   // sin git: la prueba del golden (abajo) cubre el caso
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "tt300c_base_"));
  fs.writeFileSync(path.join(dir, "tt300c.js"), src);
  fs.copyFileSync(path.join(ROOT, "packages/core/fea.js"), path.join(dir, "fea.js"));
  const OLD = require(path.join(dir, "tt300c.js"));
  const ser = (A) => JSON.stringify({ R: A.R, checks: A.checks, verdict: A.verdict }, (k, v) => (typeof v === "function" ? undefined : (typeof v === "number" && !isFinite(v) ? String(v) : v)));
  const cfgs = [{}, { opt_uhmw: 1 }, { opt_ss: 1 }, { opt_ss: 1, fix_mode: 2 }, { opt_bz: 1, bz_conf: 3 }, { opt_uhmw: 1, drive_mode: 1 }, { opt_uhmw: 1, opt_wood: 1 }];
  for (const o of cfgs) {
    const Pn = Object.assign(TT.defaults(), o), Po = Object.assign(OLD.defaults(), o);
    assert.equal(ser(TT.analyze(Pn, { noFEA: true })), ser(OLD.analyze(Po, { noFEA: true })), "configuración " + JSON.stringify(o));
  }
  // izaje (FEA de la base): usa la masa sobre la huella; sin BX no cambia
  const Pn = Object.assign(TT.defaults(), { opt_uhmw: 1 }), Rn = TT.compute(Pn), Ro = OLD.compute(Object.assign(OLD.defaults(), { opt_uhmw: 1 }));
  assert.equal(TT.runLift(Pn, Rn, true).vmMax, OLD.runLift(Object.assign(OLD.defaults(), { opt_uhmw: 1 }), Ro, true).vmMax, "izaje");
  assert.deepEqual(Object.keys(TT).sort(), Object.keys(OLD).sort(), "API del núcleo sin claves nuevas");
});

test("Núcleo: subconjunto golden de tests/test_tt300c.js sin cambios (proceso hijo)", () => {
  const env = Object.assign({}, process.env, { UPDATE_GOLDEN: "" }); delete env.NODE_TEST_CONTEXT; delete env.UPDATE_GOLDEN;   // proceso hijo independiente del ejecutor de pruebas; nunca regenera el golden
  const r = cp.spawnSync(process.execPath, ["--test", "--test-reporter=tap", "--test-name-pattern=[Gg]olden", path.join(ROOT, "tests/test_tt300c.js")], { cwd: ROOT, encoding: "utf8", timeout: 110000, env });
  assert.equal(r.status, 0, (r.stdout || "").slice(-3000) + (r.stderr || ""));
  assert.match(r.stdout, /# pass 6/);
  assert.match(r.stdout, /# fail 0/);
});

/* ---------- 2. Módulo BX: activación, gancho y masas ---------- */
test("BX: valores por defecto activan la opción B con el gancho; A y C pasan al núcleo sin tocar", () => {
  assert.equal(P0.opt_uhmw, 1); assert.equal(P0.opt_ss, 0); assert.equal(P0.opt_bz, 0);
  assert.ok(BX.active(P0));
  const I = A0.R.ifc;
  assert.equal(I.bx, true);
  assert.equal(I.topes.length, 0, "sin topes ni sectores");
  assert.equal(I.cortes.length, 0);
  near(I.delta, G0.portador.t + G0.pastillas.h_p + G0.disco.t, 1e-12, "δ = t_portador + saliente + t_disco");
  near(A0.R.m.ssTop, G0.disco.masa, 1e-12, "masa rotatoria = disco inoxidable");
  near(A0.R.m.uhmw, G0.pastillas.masa_total, 1e-12, "m.uhmw = pastillas");
  near(A0.R.m.bxPortador, G0.portador.masa, 1e-12, "portador en m.total");
  assert.ok(!A0.checks.some((c) => /sectores\)|Lámina UHMW|Disco de la base/.test(c.name)), "sin filas de los sectores de la opción B");
  // A y C: el módulo devuelve el análisis del núcleo
  const Aa = BX.analyze(Object.assign({}, P0, { opt_uhmw: 0, opt_ss: 1 }), { noFEA: true }), Ta = TT.analyze(Object.assign(TT.defaults(), BX.A36.despues, BX.CYL.core, { opt_ss: 1 }), { noFEA: true });   // rev. 7d: vástago, c_rod y m_cyl del cilindro fabricado
  assert.equal(Aa.bx, null);
  assert.equal(Aa.R.m.total, Ta.R.m.total);
});

test("BX: dimensiones adoptadas por defecto (lámina 304 de 3 mm soldada; en modo 0 disco de 6 u 8 mm con 60–200 tornillos M10/M12) y estado de cada parte", () => {
  const D = G0.disco, U = G0.pastillas, C = G0.portador;
  assert.match(D.material, /304/);
  assert.equal(D.t, 3, "lámina " + D.t + " mm");
  assert.ok(D.t >= D.t_req - 1e-9);
  const D8 = A8().bx.disco, T = D8.tornillos;
  assert.ok([6, 8].includes(D8.t), "disco modo 0 " + D8.t + " mm"); assert.ok(D8.t >= D8.t_req - 1e-9);
  assert.ok([10, 12].includes(T.d) && T.n >= 60 && T.n <= 200 && T.paso_malla >= 150, "tornillos " + T.n + " M" + T.d + " a " + T.paso_malla);
  A8().checks.filter((c) => c.bx && /Disco|Tornillos del disco/.test(c.name) && !/Disco central/.test(c.name) && (c.kind === "fu" || c.kind === "geo")).forEach((c) => assert.ok(c.st !== "fail" && c.fu < 1, "modo 0: " + c.name + " FU " + c.fu));   // modo 0 (alternativa): con 44 pastillas la celda queda en advertencia (0,93); el disco central de la mesa (rev. 9f, geometría en el límite: FU 1) tiene su propia prueba
  assert.ok(U.n > 30 && U.n < 2000, "n pastillas " + U.n);
  assert.equal(U.forma, "redonda"); assert.equal(U.lado, null); assert.ok(U.d >= 60 && U.d <= 300);
  assert.equal(C.agujeros.forma, "redonda"); assert.equal(C.agujeros.d, U.d);
  // a 20 °C cumple todo (FU ≤ 0,90; geométricas ≤ 1)
  // rev. 5 a 7 (UHMW de 30 mm, portador fijo de 22 mm A572, Ø ≤ 185): todo FU ≤ 1; sobre 0,90 (advertencia) solo la planitud de las pastillas, la torsión y el
  // ligamento del portador, las filas BX de anillos distintos y la base bajo E con el factor de la FEA (≤ 0,965) (docs/bx/README_BX.md §9 a §11)
  const WARN_OK = /^BX · (Pastillas( a \d+ °C)?: presión más sobrepresión por (falta de )?planitud|Portador: corte por torsión|Portador: ligamento junto a la pastilla|Aplastamiento en el agujero del anillo inferior|Pasador de empuje: flexión con la luz entre los planos medios|Plancha base bajo el soporte del ojal E: .* ajuste por la FEA|Pasador Q: flexión \(horquilla del bloque\).* μ bajo|Placa-guía: contacto de Hertz de línea buje–canto en el (empuje a calado|atasco del retorno))/;
  // rev. 9 (250 t, 540 bar, buje del seguidor): pasador Q con la H del μ bajo (0,976) y el Hertz buje–canto del empuje (0,970) en advertencia; el Hertz del
  // atasco del retorno en el flanco recto daba 1,145 con 200 bar; rev. 9b (opción C del mandante): p_ret = 150 bar → 0,990 (advertencia, sin pendientes)
  const PEND_OK = /^BX · Placa-guía: contacto de Hertz de línea buje–canto en el atasco del retorno/;
  A0.checks.filter((c) => c.bx && c.grp !== "Cilindro" && (c.kind === "fu" || c.kind === "geo") && !/a 50 °C/.test(c.name)).forEach((c) => assert.ok(c.st === "ok" || (c.st === "warn" && WARN_OK.test(c.name) && c.fu < 0.995), "20 °C: " + c.name + " FU " + c.fu));
  assert.equal(A0.checks.filter((c) => c.bx && c.st === "pend" && c.fu > 1).length, 0, "rev. 9b: sin pendientes críticos");
  const jam = A0.checks.find((c) => PEND_OK.test(c.name)); assert.equal(P0.p_ret, 150); near(jam.fu, 0.990, 0.005, "Hertz del atasco en el flanco con 150 bar");
  assert.ok(BX.analyze(Object.assign({}, P0, { p_ret: 155 }), { noFEA: true }).checks.find((c) => PEND_OK.test(c.name)).fu > 1, "con 155 bar no cumple: 150 es el mayor valor redondo");
  // rev. 9b: la retracción a 150 bar alcanza para el destrabe y la conducción por el canto (arranque de sellos + roce por peso propio / η)
  const rt = A0.checks.find((c) => /^BX · Retorno con p_ret 150 bar/.test(c.name)); near(rt.cap, Math.PI / 4 * (90 ** 2 - 65 ** 2) * 15 / 1e3, 1e-9, "F_ret 150 bar"); assert.ok(rt.fu < 0.2 && rt.st === "ok", "destrabe " + rt.fu);   // el grupo «Cilindro» se prueba aparte
  // camino del arrastre por la cara inferior (μ_b): la pared y el tornillo usan el residual; la fila informa el FU sin μ_b
  const w = A0.checks.find((c) => /pared del agujero del portador \(arrastre residual/.test(c.name)), sinMu = +/sin μ_b: FU ([\d,]+)/.exec(w.formula)[1].replace(",", ".");
  near(w.fu * (0.25 / (0.25 - P0.bx_mu_base)), sinMu, 0.01, "FU sin μ_b = FU·μ_máx/(μ_máx − μ_b)");
  assert.ok([20, 25, 30, 40, 50].includes(U.H), "pastilla cortada de plancha comercial: H = " + U.H);
  near(U.H, C.t + U.h_p, 1e-12, "H = t_portador + saliente");
  assert.ok(C.paso - U.d >= C.ligamento - 1e-9, "ligamento");
  assert.equal(A0.verdict.gira, true);
  const bxRows = A0.checks.filter((c) => c.bx);
  assert.ok(bxRows.length >= 40, "filas BX " + bxRows.length);
  bxRows.forEach((c) => { assert.ok(c.ref && c.formula && c.grp && c.sys, "fila completa: " + c.name); });
  // disco, tornillos y portador cumplen con margen (FU ≤ 0,90 o geométricas ≤ 1)
  bxRows.filter((c) => /Disco|Tornillos del disco|Portador|Lámina|Tapones|Costura|Plancha inferior/.test(c.name) && (c.kind === "fu" || c.kind === "geo")).forEach((c) => assert.ok(c.st === "ok" || (WARN_OK.test(c.name) && c.fu < 0.955), c.name + " FU " + c.fu));
  // lo que no cumple es solo el UHMW (pastillas): documentado en docs/bx/README_BX.md
  A0.checks.filter((c) => c.st === "fail").forEach((c) => assert.match(c.name, /^BX · Pastillas/, "falla no prevista: " + c.name));
  // 80 °C: limitación de uso informativa (no pendiente crítico)
  assert.ok(A0.verdict.limitaciones_uso.some((l) => l.id === "BX-T-SELLO"));
  assert.ok(!A0.verdict.pendientes_criticos.some((c) => /80 °C/.test(c.nombre)));
  assert.ok(A0.checks.some((c) => c.bx && c.name.includes("Pastillas a " + P0.T_ifc_max + " °C: valor PV")));   // fila a la temperatura de uso (17-11-2026: 20 °C)
});

test("BX: lámina inox 304 espejo de 3 mm soldada a la mesa con tapones y costura perimetral (bx_disc_modo = 1, por defecto)", () => {
  const D = G0.disco, Lm = D.lamina, T = D.tapones;
  assert.equal(P0.bx_disc_modo, 1); assert.equal(D.modo, 1);
  assert.equal(D.t, 3); assert.match(D.material, /304/);
  assert.equal(D.tornillos.n, 0, "sin tornillos avellanados");
  near(A0.R.ifc.delta, G0.portador.t + G0.pastillas.h_p + 3, 1e-12, "δ con la lámina de 3 mm");
  // paneles: caben en el formato comercial (el mayor por defecto, 1500 × 3000), juntas a tope
  assert.ok(Lm.paneles.length >= 2);
  Lm.paneles.forEach((p) => assert.ok(p.ancho <= P0.bx_fmt_a - 2 * Lm.margen_corte + 1e-9 && p.largo <= P0.bx_fmt_b - 2 * Lm.margen_corte + 1e-9, JSON.stringify(p)));
  assert.match(Lm.junta.tipo, /tope/); assert.match(Lm.junta.aporte, /309L/);
  // tapones: Ø entre t + 8 y máx(Ø_mín + 3; 2,25·t) (AISC J2.3a), separación ≥ 4·Ø, borde ≥ 1,5·Ø, relleno = t
  assert.ok(T.d >= D.t + 8 - 1e-9 && T.d <= Math.max(D.t + 8 + 3, 2.25 * D.t) + 1e-9, "Ø tapón " + T.d);
  assert.ok(T.n >= 20, "n tapones " + T.n);
  let m = Infinity; for (let i = 0; i < T.lista.length; i++) for (let j = i + 1; j < T.lista.length; j++) m = Math.min(m, Math.hypot(T.lista[i].x - T.lista[j].x, T.lista[i].y - T.lista[j].y));
  assert.ok(m >= 4 * T.d - 1e-6, "separación " + m);
  T.lista.forEach((q) => { assert.ok(q.r <= Lm.R_ext - 1.5 * T.d + 1e-6 && q.r >= Lm.R_int + 1.5 * T.d - 1e-6, "borde " + q.r); assert.ok(Math.abs(q.y) >= P0.bx_c_cjp - 1e-9, "fuera de la junta"); });
  // Σ V·r de los tapones = par de calado (reparto polar elástico)
  near(T.lista.reduce((s, q) => s + q.V * q.r, 0) / 1e6, A0.R.TmaxTopes || A0.R.Tmax, 1e-9, "Σ V·r = T_calado");
  // filas propias de la lámina, todas cumplen con margen
  const L = (k) => A0.checks.find((c) => c.bx && c.name.includes(k));
  ["Tapones: corte del metal de aporte", "Tapones: aplastamiento y desgarro de la lámina", "Tapones: arrastre local de la pastilla más cargada", "Costura perimetral exterior",
   "pandeo por la compresión térmica", "pandeo combinado", "despegue entre tapones", "vacío local", "pastilla faltante", "celda entre pastillas", "sobreespesor", "Tapones: separación", "Tapones: distancia al borde", "Tapones: Ø"].forEach((k) => {
    const c = L(k); assert.ok(c, "fila " + k); assert.ok(c.st === "ok", k + " FU " + c.fu); });
  assert.ok(L("pistas de las pastillas"), "fila de coincidencia tapones–pistas");
  assert.ok(A0.checks.some((c) => c.bx && /Lámina: planitud después de soldar/.test(c.name)), "nota de fabricación de planitud");
  assert.ok(!A0.checks.some((c) => c.bx && /Tornillos del disco/.test(c.name)), "sin filas de tornillos del disco");
  // modo 0 (disco macizo atornillado) sigue disponible
  const G8 = BX.design(Object.assign({}, P0, { bx_disc_modo: 0 }));
  assert.equal(G8.disco.modo, 0); assert.ok([6, 8, 10].includes(G8.disco.t)); assert.ok(G8.disco.tornillos.n >= 60);   // rev. 7 (680 bar, mesa A572): 82 M10; las filas del modo 0 se verifican con FU arriba
});

test("BX: pastillas de ULTRA VST de 30 mm (Ø ≤ 185, cortadas de cuadrados de 190) en portador A572 Gr. 50 de 22 mm fijo (rev. 6/7)", () => {
  const U = G0.pastillas, C = G0.portador;
  assert.equal(P0.bx_H_uh, 30); assert.equal(P0.bx_tc, 22); assert.equal(P0.bx_dp_max, 185); assert.equal(P0.bx_rho_uh, 0.97);
  assert.equal(P0.Fy_bxc, 0); assert.equal(P0.Fu_bxc, 0); assert.equal(P0.Fy, 345);   // rev. 7: el global (A572 Gr. 50)
  assert.equal(U.H, 30); assert.equal(C.t, 22); near(U.h_p, 8, 1e-12, "saliente = 30 − 22");
  assert.ok(U.d <= 185 + 1e-9 && U.d_torneado <= 185 + 1e-9, "Ø " + U.d + " (corte " + U.d_torneado + ") ≤ 185");
  assert.ok(U.d_torneado <= P0.bx_cuad_uh - 2 * 2.5 + 1e-9, "cabe en el cuadrado de " + P0.bx_cuad_uh);
  assert.match(U.material, /ULTRA VST/); assert.match(U.material, /pendiente/i);
  // masa de las pastillas con la densidad de la ficha (0,97)
  assert.equal(U.densidad, 0.97);
  const Hc = U.H, dC = U.d_torneado, hs = P0.bx_d_sp + 2 * P0.bx_c_sp;
  assert.ok(U.masa_unit < 0.97e-6 * Math.PI / 4 * dC * dC * Hc && U.masa_unit > 0.97e-6 * Math.PI / 4 * (dC * dC - 4 * hs * hs) * Hc, "masa unitaria con ρ = 0,97");
  assert.match(C.material, /A572 Gr\. 50/);
  // portador de 22 mm: torsión y ligamento con Fy 345 cumplen (FU < 1; rev. 7: 0,900 y 0,810; rev. 7b con ligamento 50: 0,612 y 0,523); con A36 (Fy_bxc = 250) el ligamento no cumple
  const tor = A0.checks.find((c) => /Portador: corte por torsión/.test(c.name)), lig = A0.checks.find((c) => /Portador: ligamento junto a la pastilla/.test(c.name));
  assert.ok(tor.fu < 0.95 && lig.fu < 0.90, "torsión " + tor.fu + ", ligamento " + lig.fu);
  near(tor.cap, 345 / (P0.Nd * Math.sqrt(3)), 1e-12, "torsión con Fy 345");
  A0.checks.filter((c) => c.bx && /Portador|Pastillas/.test(c.name) && (c.kind === "fu" || c.kind === "geo")).forEach((c) => assert.ok(c.fu <= 1 + 1e-9, "A572: " + c.name + " FU " + c.fu));
  const Aa = BX.analyze(Object.assign({}, P0, { Fy_bxc: 250, Fu_bxc: 400, bx_lig: 0 }), { noFEA: true });   // con el ligamento automático (22 mm) de la rev. 7
  // rev. 9 (250 t, 540 bar): con A36 y el ligamento automático la fila queda en ≈ 0,77 (rev. 7–8 con 290 t y 680 bar: > 1, no cumplía)
  const ligA = Aa.checks.find((c) => c.bx && /Portador: ligamento junto a la pastilla/.test(c.name)); near(ligA.fu, 0.773, 0.01, "ligamento con A36");
  assert.match(Aa.bx.portador.material, /A36/);
  assert.equal(Aa.bx.portador.t, 22); assert.equal(Aa.bx.pastillas.H, 30);
});

test("BX: rev. 9 (250 t, 540/480 bar, todas las planchas A572 Gr. 50 y de 22 mm, atiesador 22, ejes sin tratamiento térmico): valores por defecto, filas y FU", () => {
  const TD = TT.defaults(), A = BX.A36, Nd = P0.Nd;
  assert.deepEqual([P0.W_tf, P0.p_relief, P0.p_alarm, P0.Fy, P0.Fu], [250, 540, 480, 345, 450]);
  // rev. 9: E S355J2+N (325), Q S355J2+N (315, bx_Fy_pQ), empuje 42CrMo4+QT de stock (650, sin temple: Fy_surf 650), pivote C45+N (275)
  assert.deepEqual([P0.Fy_pp, P0.bx_Fy_pQ, P0.Fy_pin, P0.Fy_surf, P0.Fy_piv, P0.bx_Fb_red], [325, 315, 650, 650, 275, 1.25]);
  for (const k of ["Fy_dog", "Fy_shoe", "Fy_cara", "Fy_cam", "Fy_camP", "Fu_bolt"]) assert.equal(P0[k], TD[k], "acero especial sin cambio: " + k);
  for (const k of ["pr", "base", "boxE", "bxc", "dbl"]) { assert.equal(P0["Fy_" + k], 0, "Fy_" + k + " = global"); assert.equal(P0["Fu_" + k], 0, "Fu_" + k); }
  for (const [k, v] of Object.entries(A.despues)) { assert.equal(P0[k], v, k); assert.equal(A.antes[k], TD[k], "antes = núcleo: " + k); }
  assert.deepEqual([P0.t_top, P0.t_bot, P0.t_pr, P0.t_base, P0.bx_tc, P0.pv_tbox, P0.pv_tl, P0.rib_t], [22, 22, 22, 22, 22, 22, 22, 22], "planchas de 22 mm");
  assert.deepEqual([P0.t_web, P0.t_rib, P0.h_boss, P0.t_ear, P0.rim_t], [8, 8, 70, 18, 10]);
  const Pold = BX.defaults({ a36: false }); for (const k of Object.keys(A.despues)) assert.equal(Pold[k], TD[k], "opción anterior: " + k);
  const by = (re) => A0.checks.find((c) => re.test(c.name));
  // atiesador de 22 (clave rib_t del núcleo) y refuerzo automático (≈ 45 mm en A572)
  assert.ok(by(/^Plancha base bajo el soporte del ojal E: atiesador tangencial 22 × \d+ mm: flexión/), "atiesador de 22");
  const tdM = /refuerzo de (\d+) mm/.exec(A0.checks.find((c) => /base de 22 mm con refuerzo de/.test(c.name)).name); assert.ok(tdM && +tdM[1] >= 40 && +tdM[1] <= 50, "refuerzo " + (tdM && tdM[1]));
  near(A0.R.Fstall, 343.5, 0.001, "fuerza de calado con 540 bar");
  const FS = Object.fromEntries(A0.R.cases.map((c) => [c.id, c.FS]));
  // rev. 9: FS de diseño 1,267 ≥ 1,25 con 250 t a 540 bar (a 530 bar no cumple); rev. 9b: con p_ret 150 bar el núcleo vuelve a la curva de la placa-guía de la
  // rev. 8 (la elige con máx(H·F_calado, N_atasco)) y el brazo efectivo mejora: FS de diseño 1,285
  [["nom", 3.795], ["dis", 1.285], ["borde", 1.029], ["cont", 1.028], ["seco", 1.2145]].forEach(([k, v]) => near(FS[k], v, 0.001, "FS " + k));
  // rev. 9: con 200 bar de retorno, a 530 bar el FS de diseño no llegaba a 1,25; rev. 9b (curva de la rev. 8) da 1,261 a 530 bar: el alivio queda en 540 por decisión del mandante
  assert.ok(BX.analyze(Object.assign({}, P0, { p_relief: 530, p_ret: 200 }), { noFEA: true }).R.cases.find((c) => c.id === "dis").FS < 1.25, "rev. 9 (p_ret 200): a 530 bar no cumple");
  near(BX.analyze(Object.assign({}, P0, { p_relief: 530 }), { noFEA: true }).R.cases.find((c) => c.id === "dis").FS, 1.261, 0.001, "rev. 9b: 530 bar");
  // valores de la rev. 9 (sin FEA; docs/bx/README_BX.md §13.6): lineales en p_relief salvo los ejes (Fb = 1,25·Fy/Nd de barra redonda, aplastamiento con el
  // Fy del pasador más blando: tapas 0,977·540/680·345/325 = 0,824)
  [[/^Tapas del cajón E: desgarro por corte hacia las paredes/, 0.794], [/^Tapas del cajón E \(orejas del pasador\): aplastamiento/, 0.824], [/^Alarma bajo el alivio/, 0.988],
   [/^Aplastamiento en el agujero del anillo$/, 0.715], [/bisel dentro del anillo/, 0.765], [/^Flexión \(biapoyado entre anillos/, 0.628]   /* rev. 9c: c = alto del bloque-uña pv_hu = 140 (gancho c_pv_hu; antes dog_h = 110 del modo guiado: 0,707) */, [/^Pasador vertical E: flexión/, 0.961],
   [/^Soporte del ojal E: flexión de las paredes/, 0.631], [/^Soporte del ojal E: CJP paredes–base/, 0.631], [/^BX · Portador: corte por torsión/, 0.455]   /* rev. N: agujeros Ø180 (rev. M Ø184: 0,486) */, [/^BX · Portador: ligamento junto/, 0.415],
   [/^BX · Pastillas: presión más sobrepresión por falta de planitud/, 0.872], [/^BX · Pastillas: valor PV en la pastilla más exigida/, 0.797]   /* rev. N: Ø180 (rev. M Ø184: 0,835 / 0,763) */,
   [/^Plancha base bajo el soporte del ojal E: atiesador tangencial 22/, 0.325]   /* rev. L: refuerzo 40 (rev. 9 con 45: 0,383) */, [/^Asiento del pivote con momento/, 0.692]].forEach(([re, v]) => {
    const c = by(re); assert.ok(c, String(re)); near(c.fu, v, 0.006, c.name.slice(0, 60)); });
  assert.equal(A0.checks.filter((c) => c.st === "fail").length, 0, "sin fallas");
  assert.equal(A0.verdict.estructura, true); assert.equal(A0.verdict.gira, true);
  // un solo espesor de anillo (22): sin filas BX de anillos distintos; con t_pr < t_top vuelven
  assert.equal(BX._int.ringRows(P0, A0.R, A0.checks).length, 0);
  assert.equal(BX._int.ringRows(Object.assign({}, P0, { t_top: 25 }), A0.R, A0.checks).length, 3);
  // base bajo el soporte E: la FEA independiente (mallas 20–35 mm; con 40 el sistema es singular) supera al núcleo: factor de penalización, no crédito
  const cr = A0.checks.filter((c) => c.bx && /ajuste por la FEA de Mindlin de la base/.test(c.name));
  assert.equal(cr.length, 4, "nom, dis, cal y retorno");
  const crC = cr.find((c) => /empuje a calado/.test(c.name)), crR = cr.find((c) => /atasco del retorno/.test(c.name));
  near(crC.k_tb, 0.962 / 0.831, 1e-9, "empuje"); near(crR.k_tb, 0.824 / 0.785, 1e-9, "retorno");
  near(crC.fu, 0.873, 0.006, "calado = envolvente de la FEA (rev. L: 540 bar, refuerzo 40 = el de la calibración repetida; rev. 9 con 45: 0,764)");
  // rev. 9: fila anómala corregida. Sin td_min ni k_base el núcleo bajaba el refuerzo a 35 mm (FU núcleo 0,866 ≤ 0,90) y la fila BX × 1,158 daba 1,003
  assert.match(crC.name, /refuerzo de 40 mm/); assert.equal(BX._int.pinHooks(P0).td_min, 40, "rev. L: td_min = 40 (FEA de la base repetida con 40)"); assert.deepEqual(Object.keys(BX._int.pinHooks(P0)).sort(), ["Fb_redondo", "brg_min", "c_pv_hu", "juntasE_asiento", "kFy_pQ", "k_base", "mq_split", "pin_mat_txt", "rib_req", "td_min"]); const kAn = (90 ** 2 - P0.d_rod ** 2) / (90 ** 2 - 63 ** 2) * P0.p_ret / 200;   // rev. 9b: F_ret con p_ret 150 bar (la FEA se calibró con 200) assert.ok(crR.fu >= 0.824 * kAn - 0.003, "retorno ≥ FEA (escalada a la fuerza de retorno con el vástago Ø" + P0.d_rod + ": × " + kAn.toFixed(3) + ") " + crR.fu);
  cr.forEach((c) => { assert.ok(c.fu < 1, c.name + " " + c.fu); near(c.cap, 1.25 * 345 / Nd, 1e-12, "Fy 345"); });
  const sub = A0.checks.filter((c) => c.sustituida && c.grp !== "Giro" && c.grp !== "Placas-leva" && c.grp !== "Articulaciones"); assert.equal(sub.length, cr.length);   // rev. 9: además la zapata (Placas-leva) y el pasador Q con la H del μ bajo (Articulaciones)   // rev. 7d: más la fila informativa del ojal comercial (grupo Giro) sub.forEach((c) => assert.equal(c.st, "info"));
  // con t_base = 21 se interpola entre 20 (1,045 / 1,0) y 22; sin factor con t_base = 20
  const A21 = BX.analyze(Object.assign({}, P0, { t_base: 21 }), { noFEA: true }), r21 = A21.checks.find((c) => c.bx && /atasco del retorno/.test(c.name) && /FEA de Mindlin de la base/.test(c.name));
  near(r21.k_tb, (1 + 0.824 / 0.785) / 2, 1e-9, "interpolado");
  const A20 = BX.analyze(Object.assign({}, P0, { t_base: 20 }), { noFEA: true });
  assert.ok(!A20.checks.some((c) => (c.sustituida && c.grp === "Soporte del ojal E") || /FEA de Mindlin de la base/.test(c.name)));
  // la calidad por pieza sigue disponible (rev. 6): con el refuerzo A36 la CJP de las paredes E usa la menor
  const A6 = BX.analyze(Object.assign({}, P0, { Fy_dbl: 250, Fu_dbl: 400 }), { noFEA: true });
  near(A6.checks.find((c) => /^Soporte del ojal E: CJP paredes–base/.test(c.name)).fu, by(/^Soporte del ojal E: CJP paredes–base/).fu * 345 / 250, 1e-9, "CJP con refuerzo A36");
  // capacidad en el bloque bx exportado y en la tabla de fabricación
  const X = BX.exportBX(P0); assert.equal(X.capacidad_nominal_tf, 250); assert.match(X.revision, /250 t/);
  assert.ok(G0.fabricacion.some((f) => /Calidad del acero/.test(f.pieza) && /A572 Gr\. 50/.test(f.despues) && !/A36 \(Fy/.test(f.despues)));
  // masa (rev. 5: 4100 kg; rev. 6: 3843 kg; rev. 7: ≈ 3721 kg; rev. 7b, ligamento 50 y 44 pastillas: ≈ 3798 kg; rev. 7d, cilindros fabricados de 45 kg en vez de 55: ≈ 3778 kg)
  near(A0.R.m.total, 3752, 0.003, "masa (rev. L: refuerzo 40 en vez de 45, −24 kg; antes ≈ 3776)"); near(A0.R.m.total, BX.analyze(Object.assign(BX.defaults({ cyl: false }), { e_body: P0.e_body }), { noFEA: true }).R.m.total - 2 * (55 - P0.m_cyl), 1e-9, "solo cambia la masa de los cilindros (con el mismo e_cuerpo: las tapas del soporte E se recortan con él)");
});

test("BX: mesa de plancha entera por nivel Ø2000 × 22 con los 28 agujeros Ø85 H7 (rev. 7c, bx_mesa_entera = 1 por defecto)", () => {
  assert.equal(P0.bx_mesa_entera, 1);
  const X = BX.exportBX(P0, A0), M = X.mesa;
  assert.equal(M.plancha_entera, true); assert.deepEqual([M.D, M.t, M.t_sup, M.t_inf], [2000, 22, 22, 22]);
  assert.deepEqual([M.agujeros.n, M.agujeros.d, M.agujeros.ajuste, M.agujeros.R], [28, 85, "H7", P0.R_pin]);
  assert.deepEqual(M.formato_min, [2000, 2000]); assert.match(X.revision, /rev\. 7c/);
  near(M.masa_sup, A0.R.m.top, 1e-12, "masa sup = núcleo"); near(M.masa_inf, A0.R.m.bot, 1e-12, "masa inf = núcleo");
  const row = (re, A) => (A || A0).checks.filter((c) => c.bx && re.test(c.name));
  const ce = row(/^BX · Mesa de plancha entera: un solo espesor/); assert.equal(ce.length, 1); assert.equal(ce[0].st, "ok"); assert.equal(ce[0].fu, 1);
  const na = row(/^BX · Mesa de plancha entera: uniones soldadas plancha–anillo .* no aplica$/); assert.equal(na.length, 1); assert.equal(na[0].st, "info");
  // masa: el núcleo (disco Ø1720 + corona R860…R1000) = plancha completa calculada aparte (sin doble conteo en el traslape)
  const cm = row(/^BX · Mesa de plancha entera: masa de las planchas/); assert.equal(cm.length, 1); near(cm[0].dem, cm[0].cap, 1e-9, "masa del disco completo");
  const Rt = 1000, hole = P0.D_piv + 80, aH = 28 * Math.PI / 4 * 85 ** 2;
  near(A0.R.m.top, 7.85e-6 * 22 * (Math.PI * Rt * Rt - Math.PI / 4 * hole ** 2 - aH), 1e-9, "plancha superior Ø2000 con 28 agujeros");
  assert.ok(G0.fabricacion.some((f) => /Planchas de la mesa/.test(f.pieza) && /Ø2000 × 22/.test(f.despues) && /2000 × 2000/.test(f.despues) && f.estado === "simplificada"));
  // con bx_mesa_entera = 0 (disco + anillo) no hay filas de la mesa entera y nada más cambia (mismas masas y FU)
  const P1 = Object.assign({}, P0, { bx_mesa_entera: 0 }), A1 = BX.analyze(P1, { noFEA: true });
  assert.equal(row(/Mesa de plancha entera/, A1).length, 0); assert.equal(BX.exportBX(P1, A1).mesa.plancha_entera, false);
  assert.equal(A1.R.m.total, A0.R.m.total);
  const k = (A) => A.checks.filter((c) => !/Mesa de plancha entera|J17[ab]|J19|BX · Disco central|Ranuras( de cierre)? J18|Tiras de respaldo J18|Destijer de los nervios del tramo 1/.test(c.name)).map((c) => c.grp + "|" + c.name.replace(/ \[TT300-BX rev\. 9[a-z]:[^\]]*\]$/, "") + "|" + c.fu + "|" + c.st).join("\n");   // rev. 9c: filas de las soldaduras de la mesa entera
  assert.equal(k(A1), k(A0), "mismas filas y FU fuera de las de la mesa entera");
  assert.ok(!BX.design(P1).fabricacion.some((f) => /Planchas de la mesa/.test(f.pieza)));
  // espesores distintos con la plancha entera: fila geométrica que falla, error del validador y error claro al exportar
  const P2 = Object.assign({}, P0, { t_top: 25 }), A2 = BX.analyze(P2, { noFEA: true }), c2 = row(/^BX · Mesa de plancha entera: un solo espesor/, A2)[0];
  assert.equal(c2.st, "fail"); near(c2.fu, 25 / 22, 1e-12, "25/22"); assert.equal(A2.verdict.estado_global, "NO CUMPLE");
  assert.ok(AGBX.validate(P2).some((v) => v.lvl === "error" && /t_pr = t_top = t_bot/.test(v.msg)));
  assert.throws(() => BX.exportBX(P2, A2), /exige t_pr = t_top = t_bot/);
  assert.equal(BX.analyze(Object.assign({}, P2, { bx_mesa_entera: 0 }), { noFEA: true }).verdict.estado_global, "CUMPLE", "con disco + anillo los espesores distintos siguen permitidos");
});

test("BX: cinemática y reenganche con la nueva δ (lámina de 3 mm) y las alturas de la rev. 5", () => {
  assert.ok(A0.R.K.ok); assert.equal(A0.verdict.gira, true);
  near(A0.R.hax, P0.h_disc / 2 + A0.R.ifc.delta, 1e-12, "eje del cilindro = h_disc/2 + δ");
  const giro = A0.checks.filter((c) => (c.sys === "giro" || /Uña|Placas-leva/.test(c.grp)) && (c.kind === "fu" || c.kind === "geo"));
  giro.forEach((c) => assert.ok(c.fu <= 1 + 1e-9 && c.st !== "fail", c.grp + " | " + c.name + " FU " + c.fu));
  ["Carrera requerida con margen", "Sincronía del retorno", "Flanco de reenganche", "Garra: en la toma", "Garra: salida del pasador", "Garra: retorno sin traba", "Bloque-uña libre del pasador siguiente",
   "Bloque-uña libre de los pasadores en el empuje guiado", "Placa-guía libre del seguidor", "Pasador Q fuera de la mesa", "Bloque-uña dentro de la luz libre", "Cuerpo del cilindro sobre la placa-guía (alzado)"].forEach((k) =>
    assert.ok(giro.some((c) => c.name.includes(k)), "fila de cinemática: " + k));
});

/* ---------- 3. Fórmulas ---------- */
test("BX: celda anular (borde interior empotrado, exterior guiado) frente a diferencias finitas", () => {
  const q = 1.7, a = 50, b = 80, D = 200000 * 8 ** 3 / (12 * (1 - 0.09)), nu = 0.3;
  const c = BX.cellPlate(q, a, b, D, nu);
  // Ecuación axisimétrica en la pendiente θ = w' por diferencias finitas centradas (tridiagonal), θ(a) = θ(b) = 0; M_r = −D(θ' + νθ/r); w(b) − w(a) = ∫θ dr.
  const n = 4000, h = (b - a) / n, A = [], B = [], Cc = [], Rhs = [];
  for (let i = 1; i < n; i++) { const r = a + i * h, Q = q * (r * r - b * b) / (2 * r);   // D·d/dr[(1/r)·d(rθ)/dr] = q·(r² − b²)/(2r) (corte nulo en el borde guiado b)
    // θ'' + θ'/r − θ/r² = Q/D
    A.push(1 / (h * h) - 1 / (2 * r * h)); B.push(-2 / (h * h) - 1 / (r * r)); Cc.push(1 / (h * h) + 1 / (2 * r * h)); Rhs.push(Q / D); }
  const m = n - 1, cp_ = new Array(m), dp = new Array(m), th = new Array(m);
  for (let i = 0; i < m; i++) { const den = B[i] - (i ? A[i] * cp_[i - 1] : 0); cp_[i] = Cc[i] / den; dp[i] = (Rhs[i] - (i ? A[i] * dp[i - 1] : 0)) / den; }
  for (let i = m - 1; i >= 0; i--) th[i] = dp[i] - (i < m - 1 ? cp_[i] * th[i + 1] : 0);
  const thAt = (i) => (i <= 0 || i >= n ? 0 : th[i - 1]);
  const Mr = (i) => { const r = a + i * h, d = (i === 0 ? (-3 * thAt(0) + 4 * thAt(1) - thAt(2)) / (2 * h) : i === n ? (3 * thAt(n) - 4 * thAt(n - 1) + thAt(n - 2)) / (2 * h) : (thAt(i + 1) - thAt(i - 1)) / (2 * h)); return -D * (d + nu * thAt(i) / r); };
  let w = 0; for (let i = 0; i < n; i++) w += (thAt(i) + thAt(i + 1)) / 2 * h;
  near(Math.abs(c.Ma), Math.abs(Mr(0)), 0.01, "M_r en el borde empotrado");
  near(Math.abs(c.Mb), Math.abs(Mr(n)), 0.01, "M_r en el borde guiado");
  near(Math.abs(c.w), Math.abs(w), 0.01, "flecha relativa");
});

test("BX: rigidez de Huth y fuerza térmica de borde frente a una cadena discreta de resortes", () => {
  const k = BX.huth(8, 193000, 16, 200000, 10);
  assert.ok(k > 1e5 && k < 4e5, "rigidez " + k);
  // franja radial: barra E·t·s/(1−ν²) sobre resortes k cada s_r; deformación libre ε(1+ν); semi-infinita (n grande): fuerza en el último resorte
  const E = 200000, t = 8, nu = 0.3, s = 150, sr = 150, eps = 1.3e-6 * 60, kb = k;
  const F = BX.edgeForce({ E, t, nu, eps, kb, st: s, sr });
  const EA = E * t * s / (1 - nu * nu), n = 200, kbar = EA / sr, e0 = eps * (1 + nu);
  // equilibrio de nudos: u_i, barra entre i e i+1 con fuerza kbar·(u_{i+1} − u_i − e0·sr); resorte k·u_i; nudo 0 en el centro (u = 0), nudo n en el borde libre
  const a = [], b = [], c = [], r = [];
  for (let i = 1; i <= n; i++) { const last = i === n; a.push(-kbar); b.push((last ? kbar : 2 * kbar) + kb); c.push(last ? 0 : -kbar); r.push(last ? kbar * e0 * sr : 0); }
  const m = n, cp_ = [], dp = [], u = new Array(m);
  for (let i = 0; i < m; i++) { const den = b[i] - (i ? a[i] * cp_[i - 1] : 0); cp_[i] = c[i] / den; dp[i] = (r[i] - (i ? a[i] * dp[i - 1] : 0)) / den; }
  for (let i = m - 1; i >= 0; i--) u[i] = dp[i] - (i < m - 1 ? cp_[i] * u[i + 1] : 0);
  near(F, kb * u[m - 1], 0.01, "fuerza del resorte de borde (fórmula cerrada de la cadena frente a la solución numérica)");
});

test("BX: equilibrio de presiones de las pastillas, presión ≥ q y PV con la velocidad del núcleo", () => {
  const U = G0.pastillas, Rr = A0.R;
  near(U.suma_N_kN, Rr.ND, 0.01, "Σ q·dA sobre las pastillas = N_D");
  assert.ok(U.p_max > Rr.q_max, "p_pastilla > q_máx (cobertura < 1)");
  assert.ok(U.cobertura > 0.3 && U.cobertura < 0.9)   // rev. 7b: 0,38 (ligamento 50 mm, más acero en el portador);
  const vcyl = P0.Q_pump * 1e6 / 60 / (P0.n_cyl * Rr.A), w = vcyl / Rr.K.armMin;
  near(U.PV_max, Math.max(...U.lista.map((q) => q.p * q.r * w / 1000)), 1e-9, "PV");
});

test("BX: patrón radial con transferencia perimetral; la variante con agujeros de soldadura cumple la regla de un salto", () => {
  const Gr = G0, C = Gr.portador;   // por defecto: redondas, patrón elegido entre radial y triangular
  const Gq = BX.design(Object.assign({}, P0, { bx_forma: 1 }));   // la forma cuadrada queda disponible
  assert.equal(Gq.pastillas.forma, "cuadrada"); assert.equal(Gq.pastillas.d, null); assert.ok(Gq.pastillas.lado > 0 && Gq.pastillas.r_esquina > 0);
  assert.equal(Gr.pastillas.forma, "redonda"); assert.ok(Gr.pastillas.d > 0); assert.equal(Gr.pastillas.lado, null);
  assert.equal(C.patron.tipo, "radial");
  assert.equal(C.tapones.n, 0, "sin agujeros de soldadura por defecto");
  // separación mínima entre centros ≥ paso (ligamento ≥ lig)
  const L = Gr.pastillas.lista; let m = Infinity;
  for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) m = Math.min(m, Math.hypot(L[i].x - L[j].x, L[i].y - L[j].y));
  assert.ok(m >= C.paso - 1e-6, "separación " + m + " < paso " + C.paso);
  // variante triangular con agujeros de soldadura √7: un salto como máximo
  const Gt = BX.design(Object.assign({}, P0, { bx_forma: 0, bx_pat: 1, bx_nw: 7 }));
  assert.equal(Gt.portador.patron.tipo, "triangular");
  assert.equal(Gt.portador.patron.saltos_max, 1);
  assert.ok(Gt.portador.tapones.n > 0);
});

test("BX: interferencia en frío, montaje y caliente; pastilla sin tornillo cautiva entre la base y la mesa (rev. M)", () => {
  const U = G0.pastillas, f = U.ajuste;
  assert.ok(f.delta_min_20 >= -1e-9, "interferencia mínima a 20 °C ≥ 0");
  // rev. M (decisión del mandante 03-12-2026): sin tornillo; la retención es geométrica (encaje en el portador frente a la elevación libre)
  assert.equal(U.tornillo, null); assert.equal(U.cabeza, null); assert.equal(U.agujero_tornillo, null); assert.equal(P0.bx_tor_sp, 0);
  const RT = U.retencion; near(RT.encaje, G0.portador.t, 1e-12, "encaje = espesor del portador"); near(RT.elevacion_libre_max, U.h_p + P0.bx_tol_H, 1e-12);
  assert.ok(RT.encaje_remanente >= G0.portador.t / 2, "encaje remanente ≥ ½ del encaje");
  assert.ok(!A0.checks.some((c) => /^BX · Pastillas: (tornillo|el tornillo|cabeza del tornillo|engrane del tornillo)/.test(c.name)), "sin filas del tornillo de la pastilla");
  const cv = A0.checks.find((c) => /^BX · Pastillas sin tornillo \(rev\. M\): cautividad/.test(c.name)); assert.ok(cv && cv.st === "ok" && cv.fu < 1, "cautividad " + (cv && cv.fu));
  assert.match(f.montaje, /cautividad geométrica/);
  // la variante con tornillo (rev. ≤ L) sigue reproducible con bx_tor_sp = 1
  const G1 = BX.analyze(Object.assign({}, P0, { bx_tor_sp: 1 }), { noFEA: true }).bx;
  assert.ok(G1.pastillas.tornillo && G1.pastillas.tornillo.d === P0.bx_d_sp); assert.ok(G1.pastillas.ajuste.holgura_frio <= P0.bx_c_sp - 0.2 + 1e-9, "con tornillo: holgura en frío ≤ holgura del agujero del tornillo − 0,2");
  assert.ok(f.eps_caliente <= P0.bx_eps_max / 100 + 1e-12);
  near(f.d_dil_caliente, (P0.bx_al_uh * 1e-6 - P0.bx_al_st * 1e-6) * (P0.T_ifc_max - P0.T_ref) * (U.lado || U.d), 1e-9, "Δd caliente con α_UHMW = 190×10⁻⁶");
});

test("BX: tornillos del disco (modo 0): corte primario por el par (J3.7); térmica secundaria repartida por rigidez; membrana y pandeo del disco", () => {
  const A0 = A8(), G0 = A0.bx, T = G0.disco.tornillos;
  near(T.lista.reduce((s, b) => s + b.VT * b.r, 0) / 1e6, A0.R.TmaxTopes, 1e-9, "Σ V_T·r = T_calado");
  assert.ok(T.V_primario <= 0.9 * T.capV);
  assert.equal(T.dT_diseno, Math.max(P0.T_ifc_max - P0.T_ref, P0.T_ref - P0.T_ifc_min), "ΔT de servicio = máx(T_ifc,máx − T_ref; T_ref − T_ifc,mín) (20 °C de uso y 0 °C mínimo: 20 K)");
  assert.equal(T.Vth_anillos.length, T.anillos.length);
  assert.ok(T.Vth_anillos[T.Vth_anillos.length - 1] >= T.Vth_anillos[0], "el anillo exterior toma más");
  const prim = A0.checks.find((c) => /corte de diseño por el par/.test(c.name)), sec = A0.checks.find((c) => /componente térmica secundaria/.test(c.name));
  assert.equal(prim.kind, "fu"); assert.equal(sec.kind, "info");
  const th = G0.disco.termico; near(th.sigma_uniaxial, 193000 * 5.3e-6 * T.dT_diseno, 1e-9, "σ = E·Δα·ΔT (≈ 20 MPa con ΔT = 20 K)");
  ["rango frente a 2·Fy", "frente a Fy", "pandeo por la compresión térmica"].forEach((k) => { const c = A0.checks.find((x) => x.bx && x.name.includes(k)); assert.ok(c && c.st === "ok", k); });
  T.lista.forEach((b) => { assert.ok(Math.abs(b.y) >= P0.bx_c_cjp - 1e-9); });
});

test("BX: tabla de fabricación (antes → después, motivo y verificación) y JSON puro", () => {
  const F = G0.fabricacion;
  assert.ok(F.length >= 12);
  F.forEach((f) => { assert.ok(f.pieza && f.antes && f.despues && f.motivo && f.verificacion && f.estado, JSON.stringify(f)); });
  assert.ok(F.some((f) => f.estado === "se mantiene") && F.some((f) => f.estado === "simplificada") && F.some((f) => f.estado === "eliminada"));
  JSON.stringify(G0);
});

/* ---------- Cilindro hidráulico fabricado (rev. 7d, decisión del mandante 19-11-2026) ---------- */
test("BX · Cilindro: valores por defecto (vástago Ø65 cromado Fy 520, c_rod del cuerpo resultante, m_cyl) y opción comercial", () => {
  assert.equal(P0.bx_cyl_on, 1); assert.equal(P0.d_rod, 65); assert.equal(P0.pv_Fyrod, 520); assert.equal(P0.p_relief, 540);
  const g = BX._int.cylGeo(P0);
  assert.equal(g.tf, 37, "rev. 8: fondo macizo de 37 = pestaña 10 + espiga 27 (S355J2 Fy 345)"); assert.ok(g.tReq < 30, "UG-34 / Roark " + g.tReq);
  assert.equal(g.Lb + g.Lesp, g.tf); assert.ok(g.U1.t < g.tf && g.U2.t < g.tf, "UG-34 con S355J2");
  assert.equal(g.Lint, 283, "interior = pistón 28 + tuerca 20 + carrera 235"); assert.equal(g.Lbody, 37 + 283 + 12 + 30 + 15);
  assert.equal(P0.c_rod, 78); assert.equal(P0.e_body, 65, "rev. 8: e_cuerpo 65"); assert.ok(P0.c_rod >= P0.pv_dq / 2 + 25 + 4 + 3, "cuello del ojal (R_cubo + 4) fuera de la tapa"); assert.equal(P0.e_body + g.Lbody + P0.c_rod, P0.L0, "largo ojal–ojal retraído = L0");
  assert.ok(P0.m_cyl >= g.mTot && P0.m_cyl <= g.mTot + 2, "m_cyl " + P0.m_cyl + " frente a " + g.mTot);
  const Pc = BX.defaults({ cyl: false }), Ac = BX.analyze(Pc, { noFEA: true }), TD = TT.defaults();
  for (const k of ["d_rod", "pv_Fyrod", "c_rod", "m_cyl"]) assert.equal(Pc[k], TD[k], "comercial: " + k);
  assert.equal(Ac.checks.filter((c) => c.grp === "Cilindro").length, 0); assert.equal(BX.exportBX(Pc, Ac).cilindro, null);
  assert.ok(AGBX.validate(Object.assign({}, P0, { c_rod: 90 })).some((v) => v.lvl === "error" && /más largo que L0/.test(v.msg)));
});

test("BX · Cilindro: filas del grupo «Cilindro» (servicio a p_alivio y prueba a 1,25·p_alivio) frente a cálculo manual", () => {
  const C = A0.checks.filter((c) => c.grp === "Cilindro"), by = (re) => { const c = C.find((x) => re.test(x.name)); assert.ok(c, String(re)); return c; };
  assert.ok(C.length >= 45, "filas " + C.length);
  C.forEach((c) => { assert.ok(c.bx && c.sys === "est" && c.ref && c.formula, "fila completa: " + c.name); if (c.kind === "fu" || c.kind === "geo") assert.ok(c.fu <= 1 + 1e-9 && c.st !== "fail", c.name + " FU " + c.fu); });
  C.filter((c) => c.st === "warn").forEach((c) => assert.match(c.name, /von Mises de Lamé|UG-34 a p_alivio/, "advertencia no prevista: " + c.name));
  const a = 45, b = 65, p = 54, Fy = 345, vm = Math.sqrt(3) * p * b * b / (b * b - a * a);
  near(by(/von Mises de Lamé en el radio interior/).dem, vm, 1e-12, "Lamé"); near(by(/von Mises de Lamé en el radio interior/).fu, vm / (Fy / 1.5), 1e-12, "FU servicio");
  near(by(/von Mises de Lamé en la prueba/).fu, 1.25 * vm / (0.9 * Fy), 1e-12, "FU prueba"); near(vm, 179.62, 1e-4, "≈ 180 MPa (rev. 9: 540 bar)");
  near(by(/presión de inicio de fluencia/).dem, Fy * (b * b - a * a) / (Math.sqrt(3) * b * b) * 10, 1e-12, "p_y");
  near(by(/fondo macizo t = 37/).dem, 0.75 * p * a * a / 37 ** 2, 1e-12, "Roark");
  // UG-34 a mano: S = 325/1,5, t_r = P·R/(S − 0,6P), m = t_r/20, C = máx(0,2; 0,33·m)
  { const S = 345 / 1.5, tr = p * a / (S - 0.6 * p), Cc = Math.max(0.2, 0.33 * tr / 20); near(by(/UG-34 a p_alivio/).dem, Cc * p * 90 ** 2 / 37 ** 2, 1e-12, "UG-34"); }
  // rev. 8: la soldadura del fondo queda detrás del tope; distancia al pistón ≥ 20 y ningún sello sobre la espiga ni la ZAC
  { const d = by(/soldadura del fondo lejos de los sellos/); assert.equal(d.cap, 47); assert.equal(d.st, "ok"); assert.equal(by(/ningún sello recorre la espiga/).st, "ok"); near(by(/^BX · Cilindro: CJP en J fondo–camisa en el hombro/).dem, p * Math.PI * a * a / (Math.PI * (65 ** 2 - 45 ** 2)), 1e-9, "CJP primaria"); }
  const Fcal = p * Math.PI * a * a, Fan = p * Math.PI / 4 * (90 ** 2 - 65 ** 2);
  near(Fcal / 1e3, 343.5, 1e-3, "F calado (540 bar)"); near(Fan / 1e3, 164.34, 1e-3, "F anular con Ø65 (540 bar)");
  { const Le = 23, An = Math.PI * Le * 110 * (0.5 + 0.57735 * 0.649519), r = by(/rosca M110 × 2 de la tapa delantera/); near(r.dem, Fcal / An, 1e-9, "arranque de la camisa con F = p·A (fin de carrera)"); near(r.cap, 345 / (1.5 * Math.sqrt(3)), 1e-12); }
  near(by(/camisa en la zona roscada \(pared 10/).dem, Fcal / (Math.PI / 4 * (130 ** 2 - 110 ** 2)), 1e-12, "tracción en la raíz");
  { const d3 = 48 - 1.226869 * 2 - 0.5, r = by(/garganta de la rosca M48 × 2 de la tuerca/); near(r.dem, (Fan + 0.25 * Fan) / (Math.PI / 4 * d3 * d3), 1e-9, "garganta"); }
  { const r = by(/ojal del vástago \(R68 × 50/), be = 68 - 45, Cr = 1 - 0.275 * Math.sqrt(1 - (89.9 / 90) ** 2), beff = Math.min(200, be, 0.6 * 470 / 335 * Math.sqrt(90 / be) * be); near(r.cap, Cr * 470 * 2 * 50 * beff / (1.2 * 3) / 1e3, 1e-12, "BTH-1 tracción"); }
  { const r = by(/flexocompresión a calado \(como el núcleo\)/), core = A0.checks.find((c) => c.grp === "Giro" && /^Vástago: flexocompresión/.test(c.name)); near(r.fu, core.fu, 1e-12, "igual al núcleo"); assert.ok(r.fu < 0.9, "Ø65 Fy 520: " + r.fu); }
  assert.ok(by(/rótula GE70ES del ojal trasero: carga estática/).fu < 0.8);
  assert.equal(by(/sellos de la tapa DENTRO de la rosca/).st, "ok");
  const am = by(/amortiguación de fin de carrera: NO se requiere/); near(am.dem, 20 / 60000 / (2 * (Math.PI / 4 * (90 ** 2 - 65 ** 2)) * 1e-6), 1e-12, "v retorno"); assert.ok(am.dem < 0.1);
  assert.ok(A0.checks.some((c) => c.grp === "Giro" && c.sustituida && /^Ojal comercial del vástago/.test(c.name) && c.st === "info"));
  near(by(/sellos: presión de prueba hidráulica/).fu, 675 / 850, 1e-12, "675 / 850 bar (rev. 9; sellos 680/850 confirmados por el mandante)"); near(by(/sellos: presión de trabajo/).fu, 540 / 680, 1e-12);
  assert.ok(!C.some((c) => c.st === "pend"), "sin pendientes del cilindro (rev. 7e)");
  // rev. 7f: desnivel E–Q ±1 mm (aprobado) frente al admisible del vástago con holgura nula, y reparto del momento de la placa-guía al bloque-uña
  const dz = by(/desnivel especificado entre los ejes E y Q/); assert.equal(dz.dem, 1); assert.ok(dz.fu < 1 && dz.cap > 0.99 && dz.cap < 2.0, "Δz adm " + dz.cap);   // rev. 9: con 540 bar M_adm crece (1,92 mm)
  const rp = by(/reparto del momento en alzado/); near(rp.dem, 3.70, 0.01, "M_H (rev. 9b: curva de la rev. 8)"); near(rp.cap, 8.65, 0.01, "F·h/6 (rev. 9b)"); assert.equal(P0.p_max_cil, 680);
  assert.ok(!C.some((c) => /onfirmar|de memoria|confianza C/.test(c.name + c.formula) && !/amortiguación/.test(c.name)), "sin textos «confirmar / de memoria» (rev. 7e)");
  // rev. 9b: con p_ret = 150 bar el Hertz del flanco cumple (0,990): sin pendientes críticos (README §13.6, 9b)
  assert.equal(A0.verdict.estado_global, "CUMPLE"); assert.equal(A0.verdict.pendientes_criticos.length, 0);
  assert.equal(A0.verdict.estructura, true); assert.equal(A0.verdict.gira, true);
});

test("BX · Cilindro: bloque «cilindro» del JSON (fuente única de las láminas) coherente con la geometría y las filas", () => {
  const X = BX.exportBX(P0, A0).cilindro, g = BX._int.cylGeo(P0);
  assert.equal(X.modo, "fabricado"); assert.equal(X.p_prueba, 675); assert.equal(X.d_vastago, 65); assert.equal(X.L_ext, 755);
  near(X.s.cuerpo_fin, P0.L0 - P0.c_rod, 1e-12, "fin del cuerpo"); near(X.camisa.largo + X.camisa.separacion_raiz, X.s.camisa_fin - X.s.cjp, 1e-12, "camisa + raíz"); assert.equal(X.fondo.espiga.largo, 27); assert.match(X.camisa.puerto_A.rosca, /G 1\/2/); assert.match(X.camisa.puerto_B.rosca, /G 1\/2/);
  assert.match(X.sellos.find((q) => q.pos === "S3").designacion, /50 × 4/); assert.equal(X.capacidad.filas.length, 16); near(X.capacidad.v_linea_A_3_8, 4.9, 0.01, "línea A");
  assert.equal(X.tapa.largo, 57); assert.equal(X.tapa.espiga.d, 89.5); assert.match(X.tapa.rosca.designacion, /^M110 × 2-6g$/); assert.match(X.camisa.rosca.designacion, /^M110 × 2-6H$/);
  assert.equal(X.sellos.length, 8); X.sellos.forEach((q) => assert.ok(q.norma && q.designacion && q.alojamiento && q.alojamiento.d_fondo > 0 && q.material, q.pos));
  ["ISO 7425-1", "ISO 7425-2", "ISO 5597", "ISO 6195", "ISO 10766", "ISO 3601-1"].forEach((n) => assert.ok(X.sellos.some((q) => q.norma.includes(n)), n));
  assert.equal(X.tapa.agujero.d, 65); assert.equal(X.tapa.alojamientos_vastago.find((q) => q.ref === "S5").d, 76); assert.equal(X.tapa.alojamientos_vastago.find((q) => q.ref === "S8").d, 75);
  X.tapa.alojamientos_vastago.forEach((q, i, L) => { assert.ok(q.w[1] <= X.tapa.largo + 1e-9); if (i) assert.ok(q.w[0] >= L[i - 1].w[1] + 2 - 1e-9, "resalte ≥ 2 mm"); });
  assert.ok(X.tapa.espiga.ranura_oring.w[1] + 1.5 <= X.tapa.espiga.w[1], "o'ring dentro de la espiga");
  assert.equal(X.verificaciones.length, A0.checks.filter((c) => c.grp === "Cilindro").length);
  near(X.masa_total, g.mTot, 1e-12); JSON.stringify(X);
  assert.ok(!BX.exportBX(P0, A0).verificaciones.some((v) => /^BX · Cilindro/.test(v.nombre)), "filas del cilindro solo en bx.cilindro");
});

test("BX: agentes (validador, auditor, revisor cruzado y escenarios) sobre el módulo", () => {
  assert.equal(AGBX.validate(P0).filter((v) => v.lvl === "error").length, 0);
  const au = AGBX.audit(A0.checks); assert.ok(au.ok, JSON.stringify(au.missing.map((c) => c.name)));
  const cc = AGBX.crossCheck(A0); assert.ok(cc.length >= 5); cc.filter((c) => c.bx).forEach((c) => assert.ok(c.ok, c.name + " " + c.tool + " / " + c.indep));
  const sc = AGBX.scenarios(A0); assert.match(sc.ifaces[2].name, /BX/);
  assert.ok(AGBX.validate(Object.assign({}, P0, { bx_pat: 3 })).some((v) => v.lvl === "error"));
});

test("BX: análisis con FEA (mesa, flexión global, izaje con el portador) y escenario térmico a 80 °C", () => {
  const A = BX.analyze(P0);
  assert.ok(A.fea && A.fea.lift.vmMax > 0);
  assert.equal(A.verdict.gira, true);
  A.checks.filter((c) => c.st === "fail").forEach((c) => assert.fail("con FEA, falla: " + c.grp + " | " + c.name + " FU " + c.fu));   // rev. 7: todo cumple
  assert.equal(A.verdict.estructura, true);
  [[/^Plancha superior: global \+ local/, 0.597], [/^Plancha inferior: global \+ local/, 0.401]]   /* rev. 9: 250 t (rev. 7–8: 0,692 / 0,465) */.forEach(([re, v]) => near(A.checks.find((c) => re.test(c.name)).fu, v, 0.006, String(re)));
  A.checks.filter((c) => /^Mesa/.test(c.grp) && c.kind === "fu" && isFinite(c.fu)).forEach((c) => assert.ok(c.fu <= (/^BX · Ranuras de cierre J18/.test(c.name) ? 1.0 : 0.9) + 1e-9, "mesa A36: " + c.name + " FU " + c.fu));   // rev. 9h: J18 con FU ≤ 1,00 y L mínimo (decisión del mandante 25-11-2026)
  // rev. 7c: la plancha entera (t_pr = t_top = t_bot) no cambia la FEA de la mesa: mismas FU con disco + anillo (bx_mesa_entera = 0)
  const A1 = BX.analyze(Object.assign({}, P0, { bx_mesa_entera: 0 })), fm = (X) => X.checks.filter((c) => /^Mesa/.test(c.grp) && c.kind === "fu" && !c.bx).map((c) => c.name.replace(/ \[TT300-BX rev\. 9[a-z]:[^\]]*\]$/, "") + "|" + c.fu).join("\n");   // rev. 9c: sin las filas BX de las ranuras J18
  assert.equal(fm(A1), fm(A)); assert.equal(A1.verdict.fuMax, A.verdict.fuMax); assert.equal(A.verdict.estado_global, "CUMPLE");   // rev. 9b: p_ret 150 bar (README §13.6)
  const th = BX.thermal(P0, { T: [20, 80] });
  const b = th.alternativas[0], b80 = b.byT.find((x) => x.T === 80), b20 = b.byT.find((x) => x.T === 20);
  assert.ok(b80.bx && b80.bx.filas.length > 10);
  assert.ok(b80.bx.fuEst >= b20.bx.fuEst, "a 80 °C empeora");
  // rev. 7e: aceite atrapado tras el calado frente a la prueba del cilindro fabricado (850 bar, gancho P.__bx) en lugar de 1,5·p_max
  const oil = (bt) => (bt.fuera_alcance || []).concat(bt.filas || []).find((r) => /^Aceite atrapado tras el calado/.test(r.nombre));
  assert.equal(oil(b20).cap, 675); assert.match(oil(b20).nombre, /675 bar = 1,25 × p_alivio/); near(oil(b20).fu, 540 / 675, 1e-12, "20 °C (rev. 9: 540 bar)");
  const p80 = b80.bx.filas.find((r) => /presión máxima/.test(r.nombre));
  near(p80.cap, P0.p_uhmw * P0.kT_p_uh, 1e-9, "p_adm a 80 °C = k_p·p_adm");
});

// rev. 9i (Rev. J): las pruebas de la mesa de la rev. 9h se conservan con bx_mesa_cont = 0 (topología anterior: almas anulares y ranuras en la superior)
const P9h = Object.assign({}, P0, { bx_mesa_cont: 0 }), A9h = BX.analyze(P9h, { noFEA: true });

test("BX rev. 9g: soldaduras de la mesa cerrada (J14/J15 solo abajo, J18 unión en T a través de ranura 15 × L sin respaldo, no precalificada; J17a PJP, J17b por el agujero) y largo de J-E3…J-E5", () => {
  const X = BX.exportBX(P9h, A9h), SM = X.mesa.soldaduras, RG = SM.ranuras, CB = SM.cubo;
  // rev. 9g (decisión del mandante 24-11-2026): ancho 15 < t + 8 = 30 → no precalificada; holgura 3,5 por lado; sin respaldo ni tiras
  assert.equal(RG.ancho, 15); assert.equal(RG.precalificada, false); assert.equal(RG.ancho_precal_min, P0.t_top + 8); assert.ok(RG.ancho < RG.ancho_precal_min);
  assert.equal(RG.holgura_lado, (15 - P0.t_web) / 2); assert.equal(RG.relleno, P0.t_top); assert.ok(!("tiras" in RG), "sin tiras de respaldo MES-015");
  assert.match(RG.tipo, /NO PRECALIFICADA/); assert.match(RG.calificacion, /cláusula 6/); assert.match(RG.calificacion, /macroatacada/); assert.match(RG.END, /MT 100 %/);
  // rev. 9h (decisión del mandante 25-11-2026): L mínimo por elemento (múltiplo de 5, ≥ 30) con FU ≤ 1 para su corte horizontal (con e):
  // A1 7 × 30 (vanos alternados), A2 14 × 30, A3 14 × 45, tramo 1 7 × 30 desde R148, tramo 2 14 × 55, tramo 3 14 × 115
  assert.deepEqual(RG.almas.map((a) => [a.n, a.L, a.cada_k_vanos]), [[7, 30, 2], [14, 30, 1], [14, 45, 1]]);
  assert.deepEqual(RG.tramos.map((q) => [q.n, q.L, q.cada_k_nervios]), [[7, 30, 2], [14, 55, 1], [14, 115, 1]]);
  assert.equal(RG.tramos[0].r_int, 148); assert.equal(RG.tramos[0].L_ef, 23); assert.equal(RG.n_total, 70); assert.equal(RG.largo_total, 3850); assert.equal(RG.L_min, 30);
  RG.almas.concat(RG.tramos).forEach((e) => { assert.ok(e.fu <= 1 + 1e-9, e.elemento + " FU ≤ 1"); assert.ok(e.L === 30 || (e.L_ef - 5 < e.F / (P0.t_web * RG.cap)), e.elemento + ": L − 5 ya no cumple (L mínimo)"); });
  near(RG.demanda.q_pico, 662, 1, "flujo pico en los nervios con e (R800)"); near(RG.demanda.q_pico_sin_e, 425, 1, "sin e = fila del núcleo");
  // ninguna ranura de alma en un cruce con un nervio: al centro del vano, con el extremo libre de la cara del nervio ≥ z del filete J15
  RG.almas.forEach((a) => { near(a.a0_deg, 180 / P0.N_rib, 1e-12, a.elemento + " al centro del vano"); assert.ok(a.libre_nervio >= P0.w_web, a.elemento + " libre del nervio"); });
  near(RG.almas[0].libre_nervio, (2 * Math.PI * 300 / 14 - 8) / 2 - 15, 1e-9, "A1: 48,3 mm");
  RG.almas.concat(RG.tramos.filter((q) => q.m > 1)).forEach((q) => assert.ok(q.paso >= 2 * q.L - 1e-9, q.elemento + ": separación ≥ 2L"));
  assert.ok(RG.sep_transversal >= 4 * RG.ancho - 1e-9, "separación transversal ≥ 4·ancho");
  assert.deepEqual([CB.J17a.S, CB.J17a.E, CB.J17a.z_refuerzo, CB.J17b.z], [11, 8, 8, 10]); assert.ok(CB.J17b.holgura_tapa >= 2); assert.ok(CB.destijer_cubo >= CB.destijer_req);
  const A = BX.analyze(P9h), rows = A.checks.filter((c) => c.bx && /J17[ab]|Ranuras( de cierre)? J18|Destijer de los nervios/.test(c.name) && !/J19|BX · Disco central/.test(c.name));   // rev. 9e: filas del disco central aparte
  assert.equal(rows.length, 21); rows.forEach((c) => assert.ok(c.st === "ok" || c.st === "info" || (c.st === "warn" && /^BX · Ranuras de cierre J18/.test(c.name)), c.name + " FU " + c.fu));
  const tr = rows.filter((c) => /^BX · Ranuras de cierre J18 .*traspaso del corte horizontal/.test(c.name)); assert.equal(tr.length, 6);
  tr.forEach((c) => assert.ok(c.fu <= 1 + 1e-9, c.name + " FU " + c.fu));
  near(Math.max(...tr.map((c) => c.fu)), 0.983, 2e-3, "tramo 3 L = 115 gobierna"); assert.ok(tr.some((c) => /Alma A3 \(L = 45/.test(c.name) && Math.abs(c.fu - 0.924) < 2e-3), "A3 L = 45");
  const pw = rows.find((c) => /caras de fusión con la plancha superior/.test(c.name)); assert.ok(pw && pw.fu < 0.5);
  const inf = rows.filter((c) => c.kind === "info"); assert.equal(inf.length, 4); assert.ok(inf.some((c) => /contacto directo/.test(c.name)), "q_v por contacto"); assert.ok(inf.some((c) => /excentricidad e/.test(c.name)), "fila de e"); assert.ok(inf.some((c) => /NO es soldadura de ranura precalificada/.test(c.name) && Math.abs(c.fu - 0.5) < 1e-12), "ancho 15 < 30: informativa, FU = 15/30");
  assert.equal(A.checks.filter((c) => /Tiras de respaldo J18|ancho mínimo \(t \+ 8|ancho máximo \(2,25|largo máximo \(10/.test(c.name)).length, 0, "sin filas de las tiras ni de los límites de §J2.3b");
  // gancho aditivo juntasE_asiento: J-E3…J-E5 con el alto real de las paredes sobre el refuerzo (152), sin cambiar el núcleo sin P.__bx
  const Pc = BX.coreP(P0), Rc = TT.compute(Pc), F = TT.designDrive(Pc, Rc).pivotado.fabricacion.soporte_E, J = Object.fromEntries(F.juntas.map((j) => [j.id, j]));
  ["J-E3", "J-E4", "J-E5"].forEach((id) => near(J[id].largo, F.alto_paredes, 1e-12, id + " = alto de las paredes sobre el refuerzo"));
  near(F.alto_paredes, 157, 1e-9, "alto 157 (z 62…219; rev. L: refuerzo 40, antes 152 con 45)");
  const Pn = Object.assign({}, Pc); delete Pn.__bx; const Fn = TT.designDrive(Pn, TT.compute(Pn)).pivotado.fabricacion.soporte_E;
  // gancho c_pv_hu (estudio FEA del pasador de empuje): M = F_r·(L − c/2)/4 con c = pv_hu; sin P.__bx el núcleo usa dog_h
  const fl = (A) => A.checks.find((c) => /^Flexión \(biapoyado entre anillos/.test(c.name)).dem, Ab = BX.analyze(P0, { noFEA: true }), An = TT.analyze(Pn, { noFEA: true }), L = P0.h_disc - P0.t_top;   // L = h − (t_sup + t_inf)/2
  near(fl(Ab) / fl(An), (L - Math.min(P0.pv_hu, L) / 2) / (L - Math.min(P0.dog_h, L) / 2), 1e-9, "c = pv_hu frente a dog_h");
  assert.match(Ab.checks.find((c) => /^Pasadores a ras del disco y soldados/.test(c.name)).formula, /42CrMo4\+QT .*SIN temple/);
  assert.match(An.checks.find((c) => /^Pasadores a ras del disco y soldados/.test(c.name)).formula, /34CrNiMo6\+QT con temple/);
  near(Fn.juntas.find((j) => j.id === "J-E3").largo, Fn.z_paredes[1] - Pn.t_base, 1e-9, "sin P.__bx el núcleo conserva su largo (z_paredes − t_base)");
});

test("BX rev. 9f: disco central torneado Ø280 (MES-016) a escuadra sobre la cara del cubo, CJP J19 B-U4a con bisel en la plancha y respaldo = cubo; geometría, rango y filas", () => {
  const X = BX.exportBX(P9h, A9h), SM = X.mesa.soldaduras, DC = SM.disco_central, RG = SM.ranuras, t = P0.t_top, rh = P0.D_hub / 2;
  assert.ok(DC && DC.ok); assert.equal(DC.rev, "9f");
  // rango calculado aparte: Ø rebaje + 2·20 ≤ D ≤ 2·(R_cubo − 6 − R); por defecto el menor (Ø280 < Ø300 del mandante)
  assert.equal(DC.D_min, P0.D_piv + 120 + 40); assert.equal(DC.D_max, 2 * (rh - 6 - 6)); assert.deepEqual([DC.D, DC.D_def, DC.D_min, DC.D_max], [280, 280, 280, 286]);
  assert.ok(DC.D < 300 && DC.en_rango); assert.equal(DC.R_sup, DC.R_inf, "canto a escuadra (sin bisel en el disco)");
  assert.deepEqual([DC.junta.alfa, DC.junta.R, DC.junta.f, DC.junta.id], [45, 6, 0, "J19"]); assert.match(DC.junta.tipo, /B-U4a/); assert.match(DC.junta.respaldo, /cubo/);
  assert.equal(DC.plancha.agujero, DC.D + 2 * DC.junta.R); assert.equal(DC.plancha.agujero_sup, DC.plancha.agujero + 2 * t, "bisel 45° en la plancha: Ø336 arriba");
  assert.deepEqual([DC.plancha.agujero, DC.plancha.agujero_sup], [292, 336]);
  assert.equal(DC.agujero.d, P0.D_piv + 80); assert.deepEqual([DC.rebaje.d, DC.rebaje.prof], [P0.D_piv + 120, 8]); assert.equal(DC.borde_rebaje, 20);
  assert.equal(DC.t, t); assert.equal(DC.material, X.mesa.material, "mismo material que la plancha");
  // respaldo = cara del cubo (anillo R75–R155): raíz entera encima, margen 9 ≥ 6; rev. 9g: sin tiras, la ranura del tramo 1 (R148) queda fuera de la raíz (R146)
  assert.equal(DC.cubo.R_int, (P0.D_piv + 30) / 2); assert.equal(DC.cubo.margen, rh - (DC.R_inf + 6)); assert.equal(DC.cubo.margen, 9);
  assert.ok(DC.cubo.R_int < DC.R_inf && DC.junta.r_raiz <= rh);
  assert.ok(!("tiras" in DC)); assert.equal(DC.ranura_tramo1.libre_raiz, 148 - DC.junta.r_raiz); assert.ok(DC.ranura_tramo1.libre_raiz > 0);
  // ranuras J18 del tramo 1 (rev. 9h: 15 × 30): empiezan dentro del bisel de J19; no hay aro, muesca ni ranuras en el disco
  assert.equal(RG.tramos[0].L, 30); assert.equal(DC.ranura_tramo1.ancho, 15); assert.equal(DC.ranura_tramo1.r0, 148); assert.ok(DC.ranura_tramo1.r0 < DC.junta.r_sup && DC.ranura_tramo1.r0 > DC.R_inf);
  assert.equal(DC.ranura_tramo1.L_sobre_nervio, DC.ranura_tramo1.r1 - rh);
  ["aro", "muesca", "ranuras_en_disco", "n_ranuras_disco"].forEach((k) => assert.ok(!(k in DC), "sin " + k));
  assert.ok(DC.masa > 4 && DC.masa < 5); assert.match(DC.torneado.decision, /A CONFIRMAR POR EL MANDANTE/); assert.equal(DC.torneado.sm_lado, 1); assert.equal(DC.torneado.sm_fondo, 0.5);
  assert.ok(!/0,3 mm/.test(DC.torneado.razon), "sin valor de distorsión prometido"); assert.match(DC.motivo, /Ø280/);
  assert.equal(DC.junta.precalentamiento_t, (P0.D_hub - P0.D_piv - 30) / 2, "precalentamiento por la pared del cubo (fundida por la raíz)");
  // filas: J19 (CJP = metal base, q = H/(π·r) en el canto del disco), corte junto al agujero, 4 geométricas y 2 informativas; J17b sin cambio de FU
  const A = BX.analyze(P9h), rw = A.checks.filter((c) => c.bx && /J19|Disco central/.test(c.name));
  assert.equal(rw.length, 8); rw.forEach((c) => assert.ok(c.st === "ok" || (c.kind === "info" && c.st === "info"), c.name + " FU " + c.fu));
  const r19 = rw.find((c) => /^BX · Unión disco central–plancha superior J19/.test(c.name)), H = DC.H_kN;
  near(r19.dem, H * 1e3 / (Math.PI * DC.R_inf * t), 1e-12, "τ de J19"); near(r19.cap, P0.Fy / (P0.Nd * Math.sqrt(3)), 1e-12, "F_v BTH-1"); near(r19.fu, 0.202, 2e-3, "FU J19");
  const j17 = A.checks.find((c) => c.bx && /^BX · Unión cubo–plancha superior J17b \(filete/.test(c.name)); near(j17.fu, 0.716, 2e-3, "J17b FU"); assert.match(j17.name, /disco central/);
  assert.equal(A.checks.filter((c) => /muesca .* aro de respaldo|aro de respaldo/.test(c.name)).length, 0, "sin filas del aro ni de la muesca");
  // diámetro del mandante fuera de rango: la fila geométrica falla (Ø300 no apoya entero en el cubo; Ø260 deja < 20 mm al rebaje)
  [300, 260].forEach((d) => {
    const Pd = Object.assign({}, P9h, { bx_D_disco: d }), Ad = BX.analyze(Pd, { noFEA: true });
    assert.equal(Ad.checks.find((c) => /Disco central Ø\d+: diámetro dentro del rango/.test(c.name)).st, "fail", "Ø" + d);
  });
  const P2 = Object.assign({}, P9h, { bx_D_disco: 286 }), D2 = BX.exportBX(P2, BX.analyze(P2, { noFEA: true })).mesa.soldaduras.disco_central;
  assert.equal(D2.D, 286); assert.equal(D2.cubo.margen, 6);
});

// rev. 9j (Rev. K): la Rev. J (cierre por la inferior con ranuras J18) se conserva con bx_mesa_cierre = 0
const P9i = Object.assign({}, P0, { bx_mesa_cierre: 0 });
test("BX rev. 9i (Rev. J, cambio del mandante 01-12-2026): nervios continuos, A1/A2 en tramos rectos, A3 cilindrada; superior con filetes y cierre por la inferior con ranuras J18 (incluida la pared del cubo)", () => {
  const A9i = BX.analyze(P9i), X = BX.exportBX(P9i, A9i), SM = X.mesa.soldaduras, RG = SM.ranuras, CB = SM.cubo, TP = SM.topologia, N = P0.N_rib;
  assert.equal(P0.bx_mesa_cont, 1, "por defecto la topología del mandante");
  assert.equal(RG.plancha, "inferior"); assert.equal(RG.t_plancha, P0.t_bot); assert.equal(RG.relleno, P0.t_bot); assert.match(RG.ejecucion, /desde afuera/); assert.match(RG.ejecucion, /ANTES de soldar la lámina/);
  // L mínimo por elemento con FU ≤ 1 (regla de la rev. 9h): A1/A2 rectas en cada vano, A3 curva, nervio por zonas, pared del cubo curva entre R128 y R155
  assert.deepEqual(RG.almas.map((a) => [a.n, a.L, !!a.recta]), [[N, 30, true], [N, 30, true], [N, 45, false]]);
  assert.deepEqual(RG.tramos.map((q) => [q.n, q.L]), [[7, 30], [14, 55], [14, 115]]);
  assert.deepEqual([RG.cubo.n, RG.cubo.L, RG.cubo.r], [N, 30, (P0.D_hub / 2 + RG.cubo.r_agujero) / 2]); assert.ok(RG.cubo.borde_int >= 5 && RG.cubo.borde_ext >= 5);
  assert.deepEqual([RG.n_total, RG.largo_total], [91, 4480]);
  RG.almas.concat(RG.tramos, [RG.cubo]).forEach((e) => assert.ok(e.fu <= 1 + 1e-9, e.elemento + " FU " + e.fu));
  RG.almas.filter((a) => a.recta).forEach((a) => { near(a.r_eje, a.r * Math.cos(Math.PI / N), 1e-9, a.elemento + " eje de la cuerda"); assert.ok(a.libre_nervio >= P0.w_web, a.elemento + " libre del nervio"); });
  near(RG.cubo.F / RG.cubo.area, 0.335 * RG.cap, 0.002 * RG.cap, "J18 del cubo: τ = F/A_fusión");
  // topología: nervio de una pieza, cuerdas, cilindro (ε = 50 t / R)
  assert.equal(TP.nervio.una_pieza, true); assert.deepEqual([TP.nervio.r0, TP.nervio.r1], [P0.D_hub / 2 + 1, P0.R_rib - P0.t_web / 2 - 1]);
  assert.deepEqual(TP.cuerdas.map((c) => [c.alma, c.n]), [["A1", N], ["A2", N]]); TP.cuerdas.forEach((c) => near(c.cuerda_ejes, 2 * c.r * Math.sin(Math.PI / N), 1e-9, c.alma));
  near(TP.cuerdas[0].flecha, 7.52, 0.01, "A1"); near(TP.cuerdas[1].flecha, 14.79, 0.01, "A2");
  near(TP.cilindro.eps_pct, 50 * P0.t_web / P0.R_rib, 1e-9, "ε"); assert.equal(TP.cilindro.costuras, 1); assert.match(TP.cilindro.costura, /B-U2/); assert.match(TP.cilindro.costura, /UT 100 %/);
  // cubo: J17a pasa a filete del canto exterior a la plancha superior; destijer SUPERIOR del nervio
  assert.equal(CB.cont, true); assert.match(CB.J17a.tipo, /^filete/); assert.ok(CB.J17a.z >= CB.J17a.z_min && CB.J17a.fu <= 1); assert.equal(CB.destijer_esquina, "superior"); assert.ok(CB.destijer_cubo >= CB.destijer_req);
  assert.equal(SM.disco_central.ranura_tramo1, null, "sin ranuras en la plancha superior ni en el bisel de J19");
  assert.equal(SM.secuencia.length, 6); assert.match(SM.secuencia[0], /boca abajo/);
  // filas BX nuevas, todas cumplen
  const A = A9i, ok = (re, n) => { const r = A.checks.filter((c) => c.bx && re.test(c.name)); assert.equal(r.length, n, String(re)); r.forEach((c) => assert.ok(c.st !== "fail" && (!isFinite(c.fu) || c.fu <= 1 + 1e-9), c.name + " FU " + c.fu)); return r; };
  ok(/^BX · Filetes J14\/J15 .*plancha superior/, 1); ok(/^BX · Tramos rectos de A[12] .*J14c/, 2); ok(/^BX · Cilindro A3/, 1); ok(/^BX · Unión cubo–plancha superior J17a/, 2); ok(/^BX · Ranuras de cierre J18 sobre la pared del cubo/, 1);
  assert.equal(A.checks.filter((c) => c.st === "fail").length, 0);
  // bx_mesa_cont = 0 recupera la rev. 9h (ranuras en la superior, almas anulares)
  const Xh = BX.exportBX(P9h, A9h); assert.equal(Xh.mesa.soldaduras.ranuras.plancha, "superior"); assert.ok(!Xh.mesa.soldaduras.topologia); assert.equal(Xh.mesa.soldaduras.ranuras.n_total, 70);
});

test("BX rev. 9j (Rev. K, decisión del mandante 02-12-2026): mesa SIN RANURAS; base = plancha inferior, superior por dentro desde el perímetro (zona del cubo solo apoyada), cuerdas y cilindro por un lado", () => {
  const X = BX.exportBX(P0, A0), SM = X.mesa.soldaduras, CI = SM.cierre, CB = SM.cubo, TP = SM.topologia, N = P0.N_rib;
  assert.equal(P0.bx_mesa_cierre, 1, "por defecto la Rev. K");
  assert.equal(SM.ranuras, null, "sin ranuras J18 en ninguna plancha"); assert.equal(CI.sin_ranuras, true); assert.equal(SM.disco_central.ranura_tramo1, null);
  assert.equal(TP.plancha_base_armado, "inferior"); assert.equal(TP.rev, "9j");
  // nervio–plancha superior desde A1 (R300) hasta el extremo; zona del cubo R155–R300 sin soldar: ∫q ≈ 8,6 kN por nervio
  assert.deepEqual([CI.nervio_superior.r0, CI.nervio_superior.r1], [300, TP.nervio.r1]); near(CI.zona_cubo.F_nervio, 8573, 30, "∫q R155–R300 con e");
  near(CI.zona_cubo.q_eq, CI.zona_cubo.q_A1A2 + CI.zona_cubo.F_nervio / (590 - 300), 1e-9, "q_eq"); near(CI.zona_cubo.tau_nervio, CI.zona_cubo.q_A1 / P0.t_rib, 1e-12, "τ del nervio sin ala");
  near(CI.alcance.canal, 2 * Math.PI * 300 / N - P0.t_rib, 1e-9, "canal en R300"); assert.equal(CI.alcance.profundidad, 700);
  assert.deepEqual(CI.un_lado.map((u) => [u.alma, u.cilindro]), [["A1", false], ["A2", false], ["A3", true]]);
  // cubo: J17a filete contra la plancha INFERIOR; destijer inferior
  assert.equal(CB.base, "inferior"); assert.equal(CB.J17a.plancha, "inferior"); assert.equal(CB.destijer_esquina, "inferior"); assert.ok(CB.J17a.fu <= 1);
  assert.equal(SM.secuencia.length, 6); assert.match(SM.secuencia[0], /Plancha inferior \(base\)/); assert.match(SM.secuencia[4], /perímetro/);
  const A = BX.analyze(P0), ok = (re, n) => { const r = A.checks.filter((c) => c.bx && re.test(c.name)); assert.equal(r.length, n, String(re)); r.forEach((c) => assert.ok(c.st !== "fail" && (!isFinite(c.fu) || c.fu <= 1 + 1e-9), c.name + " FU " + c.fu)); return r; };
  near(ok(/^BX · Filetes J15 nervios continuos – plancha inferior/, 1)[0].fu, 0.441, 2e-3, "J15"); near(ok(/^BX · Filetes J15s /, 1)[0].fu, 0.441, 2e-3, "J15s");
  ok(/^BX · Zona del cubo .*sin soldar/, 3); ok(/POR UN LADO/, 5); ok(/^BX · Alcance del brazo/, 2); ok(/^BX · Unión cubo–plancha inferior J17a/, 2); ok(/^BX · Cilindro A3 \(placa/, 1);
  assert.equal(A.checks.filter((c) => c.bx && /Ranuras( de cierre)? J18/.test(c.name)).length, 0, "sin filas J18");
  assert.equal(A.checks.filter((c) => c.st === "fail").length, 0);
});

test("Revisión del juego de planos BX (README_BX §13.8): una letra por emisión, vigente = última; el JSON y el generador la usan en todas las láminas", () => {
  const RV = BX.REVISIONES_PLANOS, L = RV[RV.length - 1];
  assert.ok(Array.isArray(RV) && RV.length >= 2 && Object.isFrozen(RV));
  RV.forEach((r) => { assert.match(r.letra, /^[A-Z]$/); assert.ok(r.fecha && r.rev_calculo && r.descripcion, JSON.stringify(r)); });
  RV.slice(1).forEach((r, i) => assert.equal(r.letra.charCodeAt(0), RV[i].letra.charCodeAt(0) + 1, `letras consecutivas (${RV[i].letra} → ${r.letra})`));
  assert.equal(BX.REV_PLANOS, L.letra);
  assert.deepEqual([RV[0].letra, RV[0].fecha, RV[0].descripcion], ["C", "—", "Emisión anterior (rev. 8 del cálculo BX)"]);
  const RD = RV.find((r) => r.letra === "D");
  assert.deepEqual([RD.letra, RD.fecha, RD.rev_calculo], ["D", "22-11-2026", "9d"], "decisión del mandante 22-11-2026: la emisión del cálculo 9d es la Rev. D");
  assert.match(RD.descripcion, /250 t; alivio 540 \/ alarma 480 \/ retorno 150 bar/); assert.match(RD.descripcion, /ACC-046/); assert.match(RD.descripcion, /MES-015/);
  const RE = RV.find((r) => r.letra === "E");
  assert.deepEqual([RE.fecha, RE.rev_calculo], ["23-11-2026", "9e"], "emisión E (disco Ø700, emitida) en el historial"); assert.match(RE.descripcion, /MES-017/);
  const RF = RV.find((r) => r.letra === "F");
  assert.deepEqual([RF.fecha, RF.rev_calculo], ["23-11-2026", "9f"], "emisión F: disco central Ø280 sobre el cubo (el mandante rechaza el Ø700)");
  assert.match(RF.descripcion, /Ø280/); assert.match(RF.descripcion, /cubo/); assert.match(RF.descripcion, /aro de respaldo/);
  const RG_ = RV.find((r) => r.letra === "G");
  assert.deepEqual([RG_.fecha, RG_.rev_calculo], ["24-11-2026", "9f"], "emisión G: textos de la lámina del cubo (J17b en el disco, respaldo de J19), sin cambios de cálculo");
  assert.match(RG_.descripcion, /MES-011/); assert.match(RG_.descripcion, /J19/);
  const RH = RV.find((r) => r.letra === "H");
  assert.deepEqual([RH.fecha, RH.rev_calculo], ["24-11-2026", "9g"], "emisión H: J18 de 15 × L sin respaldo (no precalificada), sin tiras MES-015 ni J18r");
  assert.match(RH.descripcion, /15 × L sin respaldo/); assert.match(RH.descripcion, /MES-015/); assert.match(RH.descripcion, /J18r/); assert.match(RH.descripcion, /MES-001/);
  const RI = RV.find((r) => r.letra === "I");
  assert.deepEqual([RI.fecha, RI.rev_calculo], ["25-11-2026", "9h"], "emisión I: J18 con el largo mínimo por elemento (FU ≤ 1, con e); vertical por contacto");
  assert.match(RI.descripcion, /J18/); assert.match(RI.descripcion, /3850/); assert.match(RI.descripcion, /contacto/);
  const RJ = RV.find((r) => r.letra === "J");
  assert.deepEqual([RJ.letra, RJ.fecha, RJ.rev_calculo], ["J", "01-12-2026", "9i"], "emisión J: nervios continuos, A1/A2 en tramos rectos, A3 cilindrada; cierre por la plancha inferior (cambio del mandante 01-12-2026)");
  assert.match(RJ.descripcion, /nervios continuos/); assert.match(RJ.descripcion, /plancha inferior/); assert.match(RJ.descripcion, /J18/);
  const RK = RV.find((r) => r.letra === "K");
  assert.deepEqual([RK.letra, RK.fecha, RK.rev_calculo], ["K", "02-12-2026", "9j"], "emisión K: mesa sin ranuras (decisión del mandante 02-12-2026)");
  assert.match(RK.descripcion, /sin ranuras/); assert.match(RK.descripcion, /perímetro/); assert.match(RK.descripcion, /por un lado/);
  const RL = RV.find((r) => r.letra === "L");
  assert.deepEqual([RL.letra, RL.fecha, RL.rev_calculo], ["L", "02-12-2026", "9k"], "emisión L: refuerzo de esquina de 40 mm (sin stock de 45, mandante 02-12-2026)");
  assert.match(RL.descripcion, /550 × 550 × 40/); assert.match(RL.descripcion, /BAS-047/); assert.match(RL.descripcion, /eje E sin cambio/);
  const RM = RV.find((r) => r.letra === "M");
  assert.deepEqual([RM.letra, RM.fecha, RM.rev_calculo], ["M", "03-12-2026", "9l"], "emisión M: pastillas de UHMW sin tornillo (mandante 03-12-2026)");
  assert.match(RM.descripcion, /sin tornillo/); assert.match(RM.descripcion, /cautivas/);
  const RN = RV.find((r) => r.letra === "N");
  assert.deepEqual([RN.letra, RN.fecha, RN.rev_calculo], ["N", "11-12-2026", "9m"], "emisión N: portador con 44 agujeros Ø180 en los mismos centros (mandante 11-12-2026)");
  assert.match(RN.descripcion, /44 agujeros Ø180/); assert.match(RN.descripcion, /mismos centros/); assert.match(RN.descripcion, /180,5/);
  assert.deepEqual([L.letra, L.fecha, L.rev_calculo], ["O", "18-12-2026", "9n"], "emisión O: retención de los pasadores E y Q con cabeza y placa lateral; grasera M10 (mandante 18-12-2026)");
  assert.match(L.descripcion, /Ø95\/Ø115 × 12/); assert.match(L.descripcion, /M12/); assert.match(L.descripcion, /M10×1/);
  const X = BX.exportBX(P0, A0);
  assert.equal(X.rev_planos, L.letra); assert.deepEqual(X.revisiones, RV.map((r) => Object.assign({}, r)));
  // el generador (cad/) no lleva letras fijas: la letra sale de geom.REV (TT300-C: «C») o de bx.revisiones (geom.set_rev) en el juego BX
  const cad = path.join(ROOT, "cad");
  const fijas = [];
  for (const f of fs.readdirSync(cad).filter((n) => n.endsWith(".py"))) {
    fs.readFileSync(path.join(cad, f), "utf8").split("\n").forEach((ln, i) => {
      if (/replace\("-C"|[A-Z]{3}-\d{3}-C"|^REV = "[A-Z]"/.test(ln) && !(f === "geom.py" && /^REV = "C"/.test(ln))) fijas.push(`${f}:${i + 1}: ${ln.trim().slice(0, 80)}`);
    });
  }
  assert.deepEqual(fijas, [], "letras de revisión fijas en cad/");
  const gen = fs.readFileSync(path.join(cad, "generar_paquete.py"), "utf8"), ctl = fs.readFileSync(path.join(cad, "controles.py"), "utf8");
  assert.match(gen, /set_rev\(revisiones_bx\(D\)\[-1\]\["letra"\]\)/, "generar_paquete.py fija la letra BX desde bx.revisiones");
  assert.match(gen, /CTL\["revision"\] = controles\.revision\(ctx, hojas, out\)/, "control «revision» del juego BX");
  assert.match(ctl, /def revision\(ctx, hojas, out\)/);
});

test("BX rev. N: portador con 44 agujeros Ø180 en los mismos centros de la selección (pastillas ya fabricadas Ø180,5; mandante 11-12-2026)", () => {
  assert.equal(P0.bx_d_ag, 180);
  const U = G0.pastillas, Gm = BX.design(Object.assign({}, P0, { bx_d_ag: 0 })), Um = Gm.pastillas;
  assert.equal(U.n, 44); assert.equal(Um.n, 44); assert.equal(U.d, 180); near(U.d_torneado, 180.5, 1e-9, "Ø de corte 180,5");
  assert.equal(Um.d, 184); near(U.interferencia, 0.5, 1e-12, "interferencia"); near(U.h_p, 8, 1e-12, "saliente");
  U.lista.forEach((q, i) => { near(q.centro_agujero[0], Um.lista[i].centro_agujero[0], 1e-9, "x " + i); near(q.centro_agujero[1], Um.lista[i].centro_agujero[1], 1e-9, "y " + i); });
  assert.equal(G0.portador.t, Gm.portador.t); assert.equal(G0.portador.R_int, Gm.portador.R_int); assert.equal(G0.portador.R_ext, Gm.portador.R_ext);
  A0.checks.filter((c) => c.bx && /Portador|Pastillas/.test(c.name) && (c.kind === "fu" || c.kind === "geo")).forEach((c) => assert.ok(c.fu <= 1 + 1e-9, "rev. N: " + c.name + " FU " + c.fu));
});

test("BX rev. O: retención de los pasadores E y Q (cabeza maciza recortada, placa lateral 2 × M12, grasera M10×1; mandante 18-12-2026)", () => {
  assert.equal(P0.bx_ret, 1);
  const X = BX.exportBX(P0, A0), R = X.retencion_pasadores;
  assert.ok(R && R.E && R.Q, "bloque bx.retencion_pasadores");
  assert.deepEqual([R.E.cabeza.D, R.Q.cabeza.D, R.E.cabeza.t, R.Q.cabeza.t], [95, 115, 12, 12]);
  near(R.E.cabeza.recorte.distancia_eje, 20, 1e-9, "E: recorte a d/2 − A"); near(R.Q.cabeza.recorte.distancia_eje, 30, 1e-9, "Q: recorte a d/2 − A");
  assert.deepEqual([R.E.placa.W, R.E.placa.L, R.Q.placa.W, R.Q.placa.L, R.E.placa.s, R.Q.placa.s], [50, 100, 50, 110, 64, 80]);
  assert.deepEqual([R.E.rebaje_grasera.d, R.E.rebaje_grasera.prof], [22, 16]);
  assert.ok(R.E.ligamento >= 8 && R.Q.ligamento >= 8, "pared al agujero del pasador ≥ 8");
  assert.ok(R.E.margen_material >= 0 && R.Q.margen_material >= 0, "pernos en material");
  const rows = A0.checks.filter((c) => c.bx && /Retención del pasador|conducto radial/.test(c.name) && (c.kind === "fu" || c.kind === "geo"));
  assert.ok(rows.length >= 20, "filas de la retención: " + rows.length);
  rows.forEach((c) => assert.ok(c.fu <= 1 + 1e-9, "rev. O: " + c.name + " FU " + c.fu));
  assert.ok(A0.checks.some((c) => /el conducto radial NO va en el plano medio/.test(c.name)), "fila informativa del conducto radial");
});
