#!/usr/bin/env python3
"""
32_check_v3.py - Comprueba kicad/portero-bot-v3.kicad_sch con el netlist que exporta KiCad.

ESPERADO se escribio aparte del generador, por FUNCION y a partir de las hojas de datos
(docs/v3-piezas-y-fuentes.md). No importa nada de 31_gen_schematic_v3.py a proposito.
Sale con codigo 1 si algo falla.
"""
import glob, json, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "kicad", "portero-bot-v3.kicad_sch")
KI = os.environ.get("KICAD10_DIR", "C:/Program Files/KiCad/10.0")
tmp = tempfile.mkdtemp(); net = os.path.join(tmp, "n.net")
subprocess.run([f"{KI}/bin/kicad-cli.exe", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, SCH], check=True, capture_output=True)
t = open(net, encoding="utf-8").read()
fp = dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\).*?\(footprint "([^"]*)"\)', t, re.S))
N, P = {}, {}
for b in re.split(r'\(net\s*\(code', t)[1:]:
    name = re.search(r'\(name "([^"]*)"', b).group(1).lstrip("/")
    for r, p in re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', b):
        if name.startswith("unconnected-"): continue
        N.setdefault(name, set()).add(f"{r}.{p}"); P[f"{r}.{p}"] = name
malas = []; n = 0
def ok(c, msg):
    global n; n += 1
    if not c: malas.append(msg)
def red(*pads):          # todos en la misma red, y conectados
    s = {P.get(x) for x in pads}; ok(len(s) == 1 and None not in s, f"deberian estar unidos {pads}: {[P.get(x) for x in pads]}")
def aparte(a, b): ok(P.get(a) is not None and P.get(a) != P.get(b), f"no deben unirse {a} y {b}: {P.get(a)}")
def exacta(*pads): ok(N.get(P.get(pads[0])) == set(pads), f"red de {pads[0]} deberia ser {sorted(pads)} y es {sorted(N.get(P.get(pads[0])) or [])}")
def puente(ref, a, b):   # pieza de 2 pads entre las redes de a y b
    ok({P.get(ref + ".1"), P.get(ref + ".2")} == {P.get(a), P.get(b)} and P.get(a) != P.get(b), f"{ref} deberia ir de {a} a {b}")

# --- relevadores. SRD: COM 1, bobina 2/5, NO 3, NC 4. PC817: A1 K2 E3 C4. S8050: E1 B2 C3. Diodo: K1 A2.
G, V5, V3 = "U1.1", "PS1.3", "U4.2"
for i, gpio, j, ro, rc, d, led, rl in [(1, 8, "J4", "R7", "R19", "D3", "LED2", "R37"), (2, 9, "J5", "R8", "R20", "D4", "LED3", "R38"),
                                       (3, 10, "J6", "R9", "R21", "D5", "LED4", "R39"), (4, 16, "J8", "R27", "R28", "D6", "LED6", "R40")]:
    K, Q, O = f"K{i}", f"Q{i}", f"ISO{i}"
    exacta(f"U1.{gpio}", ro + ".1"); exacta(ro + ".2", O + ".1"); red(O + ".2", G)
    exacta(O + ".3", Q + ".2"); red(Q + ".1", G); puente(rc, O + ".4", V5)
    exacta(Q + ".3", K + ".2", d + ".2", led + ".1"); red(K + ".5", V5, d + ".1"); puente(rl, led + ".2", V5)
    exacta(K + ".1", j + ".1"); exacta(K + ".3", j + ".2")
    if i == 4: exacta("K4.4", "J8.3")
    else: ok(f"{K}.4" not in P, f"{K}.4 (NC) debe quedar libre")
# --- fuentes
exacta("J1.1", "D2.1", "D1.2"); red("J1.2", "J1.3", "D2.2", G); exacta("D1.1", "F1.1")
exacta("F1.2", "PS1.1", "C24.1", "C25.1", "C26.1"); red("PS1.2", "C24.2", "C25.2", "C26.2", G); red(V5, "C16.1", "C17.1", "D7.2")
exacta("D7.1", "D8.1", "U4.3", "C33.1"); exacta("J3.1", "D8.2"); red("U4.1", "C33.2", G); red(V3, "U1.2", "C20.1", "C21.1")
for a, b in [("J3.1", V5), (V5, V3), ("PS1.1", V5), (V5, "U4.3")]: aparte(a, b)
for p in N[P[V5]]: ok(p.split(".")[0] in {"PS1","C16","C17","D7","R26","R19","R20","R21","R28","R37","R38","R39","R40","D3","D4","D5","D6","K1","K2","K3","K4"}, f"{p} no deberia recibir 5 V")
# --- ESP32, USB
for p in (15, 38, 39): red(f"U1.{p}", G)
exacta("U1.3", "R1.2", "C1.1", "SW2.1"); red("R1.1", V3); red("C1.2", "SW2.2", G); exacta("U1.25", "R2.2", "SW1.1"); red("R2.1", V3); red("SW1.2", G)
exacta("U3.2", "U1.34", "J7.4"); exacta("U3.3", "U1.35", "J7.3"); red("U3.16", "U3.4", "C11.1", "J7.1", V3); red("U3.1", "J7.2", "J3.5", "J3.SH", G)
exacta("U3.5", "J3.3"); exacta("U3.6", "J3.2")
# --- W5500: pines leidos en la referencia WIZnet
exacta("U2.32", "U1.29", "R4.1"); exacta("U2.33", "U1.30"); exacta("U2.34", "U1.31"); exacta("U2.35", "U1.37"); exacta("U2.36", "U1.11", "R5.1"); exacta("U2.37", "U1.12", "R6.1")
for r in ("R4.2", "R5.2", "R6.2", "U2.28", "U2.43", "U2.44", "U2.45", "J2.9", "J2.12", "C10.1"): red(r, V3)
for p in (3, 9, 14, 16, 19, 23, 29, 38, 39, 40, 41, 42, 48): red(f"U2.{p}", G)
red("FB1.2", *[f"U2.{p}" for p in (4, 8, 11, 15, 17, 21)], *[f"C{c}.1" for c in (6, 7, 8, 9, 31, 34, 35)]); red("FB1.1", V3); aparte("FB1.1", "FB1.2")
exacta("U2.10", "R3.1"); exacta("U2.20", "C4.1"); exacta("U2.22", "C5.1"); red("R3.2", "C4.2", "C5.2", G)
exacta("U2.30", "Y1.1", "C14.1", "R34.1"); exacta("U2.31", "Y1.3", "C15.1", "R34.2"); red("Y1.2", "Y1.4", "C14.2", "C15.2", G)
exacta("U2.2", "J2.1", "R29.2"); exacta("U2.1", "J2.2", "R30.2"); red("R29.1", "R30.1", "R33.1", "FB1.2"); exacta("J2.4", "R33.2", "C27.1")
exacta("U2.6", "R31.1", "C29.1"); exacta("J2.3", "C29.2"); exacta("U2.5", "R32.1", "C30.1"); exacta("J2.6", "C30.2"); exacta("J2.5", "R31.2", "R32.2", "C28.1")
red("J2.8", "J2.SH", "C27.2", "C28.2", G); exacta("J2.10", "R35.1"); exacta("R35.2", "U2.25"); exacta("J2.11", "R36.1"); exacta("R36.2", "U2.27")
# --- general
for k, v in N.items(): ok(len(v) > 1, f"red de un solo pad: {k} {v}")
for r, f in fp.items():
    lib, name = f.split(":"); ruta = f"{KI}/share/kicad/footprints/{lib}.pretty/{name}.kicad_mod"
    ok(os.path.exists(ruta), f"{r}: no existe la huella {f}")
    if os.path.exists(ruta):
        pads = set(re.findall(r'\(pad "([^"]+)"', open(ruta, encoding="utf-8").read()))
        usados = {p.split(".")[1] for p in P if p.split(".")[0] == r}
        ok(usados <= pads, f"{r}: la huella {name} no tiene los pads {usados - pads}")
erc = os.path.join(tmp, "e.json")
subprocess.run([f"{KI}/bin/kicad-cli.exe", "sch", "erc", "--severity-error", "--severity-warning", "--format", "json", "-o", erc, SCH], check=True, capture_output=True)
v = [x for s in json.load(open(erc, encoding="utf-8"))["sheets"] for x in s["violations"]]
for x in v: ok(False, f"ERC {x['severity']} {x['type']}: " + " / ".join(i["description"] for i in x["items"]))
print(f"piezas {len(fp)}, redes {len(N)}, comprobaciones {n}, fallas {len(malas)}")
for m in malas: print("  FALLA", m)
sys.exit(bool(malas))
