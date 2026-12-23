#!/usr/bin/env python3
"""
33_gen_board_v3.py - Genera la placa V3 desde el netlist del esquematico V3.

Correr con el Python de KiCad:  "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/33_gen_board_v3.py SALIDA.kicad_pcb
Coloca las piezas (PLACE) y traza las pistas criticas (pistas()), bloqueadas. El resto lo rutea 34_route_v3.py.
Coordenadas en mm desde la esquina superior izquierda de la placa, y hacia abajo.
"""
import os, sys, subprocess, tempfile
import xml.etree.ElementTree as ET
import pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH = os.path.join(ROOT, "kicad", "portero-bot-v3.kicad_sch")
FPL = "C:/Program Files/KiCad/10.0/share/kicad/footprints/"
CLI = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
W, H, OX, OY = 100.0, 100.0, 100.0, 50.0
FM, MM = pcbnew.FromMM, pcbnew.ToMM
def V(x, y): return pcbnew.VECTOR2I(FM(OX + x), FM(OY + y))
XC = 34.5                       # a la izquierda de XC solo hay contactos y las dos pistas de cada bobina
YC = {1: 19.0, 2: 36.0, 3: 53.0, 4: 71.5}
CH = {1: ("J4","ISO1","Q1","D3","R7","R19","LED2","R37"), 2: ("J5","ISO2","Q2","D4","R8","R20","LED3","R38"),
      3: ("J6","ISO3","Q3","D5","R9","R21","LED4","R39"), 4: ("J8","ISO4","Q4","D6","R27","R28","LED6","R40")}

PLACE = {   # ref: (x, y, rotacion)
 "MH1": (4,4,0), "MH2": (4,96,0), "MH3": (96,4,0), "MH4": (96,96,0),
 # ESP32
 "U1": (65.5,13.06,0), "C2": (54.6,8.56,90), "C3": (52.9,8.56,90), "C32": (50.8,8.76,90),
 "R1": (53.6,11.66,0), "C1": (53.6,13.36,180), "R2": (76.9,23.16,90),
 # W5500 y cristal
 "U2": (65,40,180), "R34": (58.6,40,270), "Y1": (55.8,40,270), "C14": (54.95,36.1,90), "C15": (56.65,43.9,270),
 "C5": (61.8,33.2,90), "C7": (63.4,33.2,90), "C4": (65.0,33.2,90), "C8": (66.6,33.2,90), "C9": (68.2,33.2,90),
 "FB1": (63.2,30.65,0), "C31": (66.8,30.68,0),
 "C10": (65.6,46.9,270), "C6": (69.2,46.9,270), "C34": (71.3,46.9,270), "R6": (62.2,46.9,270), "R5": (60.5,46.9,270), "R4": (58.8,46.9,270),
 "C35": (71.65,39.1,0), "R3": (71.2,34.6,90),
 # red del magjack
 "J2": (83,36,90), "C30": (74,35.6,180), "C29": (74,33.0,90), "R31": (72.5,37.45,180), "R32": (76.6,37.45,0), "C28": (76.6,39.2,180),
 "R33": (76.6,34.0,0), "C27": (76.6,32.35,180), "R29": (75.4,41.2,0), "R30": (73.4,44.4,90),
 "R35": (90.5,42.3,0), "R36": (94.5,42.3,0),
 # entrada y fuentes
 "J1": (86.5,55.5,180), "D2": (82.4,55.5,90), "D1": (77.05,57.5,0), "F1": (70.35,57.5,180), "C26": (62.0,57.5,180),
 "PS1": (66,70.5,180), "C24": (71.8,66.8,90), "C25": (74.5,66.8,90), "C16": (59.4,76.6,270), "C17": (63,76.6,270),
 "D7": (68.7,75.6,180), "C33": (71,79.1,180), "U4": (77.6,76.8,0), "D8": (77.6,83,0), "C20": (83.8,75.6,270), "C21": (83.8,70.6,90),
 # USB, botones, header, indicadores
 "J3": (97.25,77.5,90), "U3": (89.4,76.2,0), "C11": (90.4,69.8,180),
 "SW1": (66,92,0), "SW2": (78,92,0), "J7": (38,94.5,90),
 "LED1": (54,95.5,90), "R13": (54,92,270), "LED5": (57.5,95.5,90), "R26": (57.5,92,270),
}
for n, yc in YC.items():
    j, iso, q, d, ro, rc, led, rl = CH[n]
    PLACE.update({j: (5.0, yc - (5.0 if n == 4 else 2.5), 270), f"K{n}": (30.0, yc, 180), q: (39.4, yc-4.6, 180), d: (36.2, yc+1.0, 90),
                  led: (39.0, yc-0.1, 270), rl: (39.0, yc+3.1, 90), iso: (51.5, yc+4.5, 180), rc: (44.2, yc+7.0, 180), ro: (53.6, yc+7.75, 90)})

def netlist():
    f = os.path.join(tempfile.mkdtemp(), "n.xml")
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadxml", "-o", f, SCH], check=True, capture_output=True)
    r = ET.parse(f).getroot()
    comps = {c.get("ref"): c for c in r.findall(".//components/comp")}
    nets = {n.get("name"): [(x.get("ref"), x.get("pin")) for x in n.findall("node")] for n in r.findall(".//nets/net")}
    return comps, nets

def pistas(T, VIA):
    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    # contactos (2 mm), bobinas (0.8 mm) y excitacion de cada canal
    for n, yc in YC.items():
        p = f"RELAY{n}_"
        if n < 4:
            T(p+"COM", 2, B, (30,yc), (8.3,yc), (5,yc-2.5)); T(p+"NO", 2, F, (15.85,yc-6.05), (15.85,yc-1), (12.35,yc+2.5), (5,yc+2.5))
        else:
            T(p+"COM", 2, B, (30,yc), (11.5,yc), (5,yc-5)); T(p+"NO", 2, F, (15.85,yc-6.05), (9.8,yc), (5,yc)); T(p+"NC", 2, F, (15.8,yc+6), (14.8,yc+5), (5,yc+5))
        T(p+"COIL", .8, F, (28.05,yc-6.05), (35.41,yc-6.05), (36.86,yc-4.6), (36.86,yc-2.4), (36.2,yc-1.74), (36.2,yc-.65))
        T(p+"COIL", .5, F, (36.2,yc-.65), (38.7,yc-.65), (39,yc-.89))
        T(p+"LED_A", .25, F, (39,yc+.69), (39,yc+2.28))
        T("5V", .8, F, (28.05,yc+5.95), (41.9,yc+5.95)); T("5V", .8, F, (36.2,yc+5.95), (36.2,yc+2.65)); T("5V", .5, F, (39,yc+5.95), (39,yc+3.9))
        T("5V", .5, F, (43.4,yc+7), (41.9,yc+7))
        T(p+"OPTO_C", .3, F, (43.88,yc+4.5), (45.02,yc+5.64), (45.02,yc+7))
        T(p+"OPTO_A", .3, F, (51.5,yc+4.5), (53.6,yc+6.6), (53.6,yc+6.95))
        T(p+"BASE", .3, B, (43.88,yc+1.96), (42.2,yc+1.96), (38.13,yc-2.11), (38.13,yc-4.6))
    T("5V", 1.4, F, (41.9,YC[1]+5.95), (41.9,YC[4]+7))
    T("GND", 1, F, (4,4), (36,4)); T("GND", 1, F, (4,96), (36,96)); T("GND", 1, B, (4,4), (36,4)); T("GND", 1, B, (4,96), (36,96))
    # cristal
    T("ETH_XI", .2, F, (60.84,39.75), (59.35,39.75), (59.1,39.5), (58.2,39.5), (57.7,40), (55.85,40), (54.95,39.1), (54.95,36.87)); T("ETH_XO", .2, F, (60.84,40.25), (59.2,40.25), (58.6,40.79))
    T("ETH_XO", .2, F, (58.6,40.79), (58.29,41.1), (56.65,41.1), (56.65,43.12))
    # pares del magjack: el cruce RX+/RX- se hace bajo C30; TX+ rodea el pad 2
    T("ETH_TX_P", .2, F, (69.16,42.25), (76.6,42.25), (78.35,40.5), (78.35,34.02), (78.9,33.47), (81.3,33.47), (81.73,33.9), (81.73,34.73), (83,36))
    T("ETH_TX_N", .2, F, (69.16,42.75), (76.77,42.75), (78.75,40.77), (78.75,35.4), (79.41,34.74), (80.46,34.74))
    T("ETH_TX_P", .2, F, (76.22,42.25), (76.22,41.2)); T("ETH_TX_N", .2, F, (73.4,42.75), (73.4,43.58))
    T("ETH_RX_P", .2, F, (69.16,40.25), (73,40.25), (74,39.25), (74,33.78)); T("ETH_RX_N", .2, F, (69.16,40.75), (73.5,40.75), (74.78,39.47), (74.78,35.6))
    T("ETH_RX_P", .2, F, (74,37.45), (73.32,37.45)); T("ETH_RX_N", .2, F, (74.78,37.45), (75.78,37.45))
    T("ETH_RD_N", .2, F, (73.22,35.6), (72.6,34.98), (72.6,30.9), (73.84,29.66), (80.46,29.66))
    T("ETH_RD_P", .2, F, (74,32.23), (75.3,30.93), (81.1,30.93), (81.73,31.56), (81.73,32.19), (83,33.46))
    T("ETH_TCT", .25, F, (77.38,32.35), (80.31,32.35), (80.46,32.2)); T("ETH_TCT", .25, F, (77.38,32.35), (77.42,34.0))
    T("W5500_EXRES", .2, F, (69.16,38.25), (70.1,38.25), (70.45,37.9), (70.45,36.17), (71.2,35.42))
    # USB: pasa entre los pads 10-12 del CH340C y llega por dentro a 5 y 6 (sin cruce ni vias)
    x = 89.4; T("USB_D_P", .2, F, (95.85,77.5), (x-.8,77.47), (x-1.43,76.84), (x-2.48,76.84)); T("USB_D_N", .2, F, (95.85,78.15), (94.6,78.15), (94.01,78.74), (x-.8,78.74), (x-1.43,78.11), (x-2.48,78.11))
    # alimentacion
    T("VIN_RAW", 2.5, F, (86.5,55.5), (84.5,57.5), (79.05,57.5)); T("VIN_PROT", 2.5, F, (75.05,57.5), (72.49,57.5))
    T("VIN_BUCK", 2.5, F, (68.21,57.5), (65.25,57.5)); T("VIN_BUCK", 2, F, (68.21,57.5), (68.7,58), (68.7,68.28), (66.5,70.48), (66,70.5)); T("VIN_BUCK", 1.8, F, (68.7,68.28), (74.5,68.28))
    T("5V", 2.4, F, (60.92,70.5), (41.9,70.5)); T("5V", 2.4, F, (60.92,70.5), (60.92,74.6)); T("5V", 1.8, F, (59.4,75.12), (63,75.12), (66.7,75.6))
    T("LDO_IN", 1.2, F, (70.7,75.6), (72.3,77.2), (72.3,79.1), (74.45,79.1), (75.6,80.25), (75.6,83)); T("LDO_IN", 1.0, F, (71.95,79.1), (72.3,79.1))
    T("VBUS", .4, F, (95.85,78.8), (95.05,78.8), (94.85,79), (94.85,80.4), (94.4,80.85)); T("VBUS", 1.0, F, (94.4,80.6), (94.4,81.9), (93.3,83), (79.6,83))
    T("3V3", 2, F, (80.75,76.8), (80.75,75.2), (81.9,74.12), (83.8,74.12), (83.8,72.08))
    # troncal de 3.3 V: sale del regulador, baja a B.Cu y sube bajo el ESP32
    T("3V3", 1.5, F, (81.9,74.12), (80.4,72.6), (79.6,71.8)); VIA("3V3", (80.4,72.6), (79.6,71.8), (79.6,72.7))
    T("3V3", 1, B, (80.4,72.6), (79.6,71.8), (79.6,52), (76.6,49), (57.6,49), (57.6,10.56), (58.3,9.86)); VIA("3V3", (58.3,9.86)); T("3V3", .8, F, (58.3,9.86), (57.5,9.07), (56.75,9.07))
    T("3V3", .8, F, (56.75,9.07), (54.6,9.26), (52.9,9.34), (50.8,9.71))
    T("3V3", .6, B, (66.9,49), (66.9,46.1)); VIA("3V3", (66.9,46.1)); T("3V3", .6, F, (66.9,46.1), (65.6,46.12)); T("3V3", .3, F, (65.6,46.12), (65.6,44.9))
    T("3V3", .25, F, (65.25,44.16), (66.25,44.16))
    T("3V3", .6, B, (57.6,30.65), (60.6,30.65)); VIA("3V3", (60.6,30.65)); T("3V3", .6, F, (60.6,30.65), (62.41,30.65))
    # 3V3A: ferrita, capacitores y anillo por debajo del cuerpo del W5500
    T("3V3A", .8, F, (63.99,30.65), (65.85,30.68)); T("3V3A", .25, F, (65.8,30.68), (65.8,33.5), (66.2,33.9), (66.6,33.98)); T("3V3A", .4, F, (66.6,33.98), (68.2,33.98))
    T("3V3A", .25, F, (66.75,34.1), (66.75,35.84)); T("3V3A", .25, F, (63.75,34.1), (63.75,35.84)); T("3V3A", .25, F, (64.2,30.65), (64.2,33.6), (63.82,33.98), (63.4,33.98))
    T("3V3A", .25, F, (65.8,33.5), (65.75,33.55), (65.75,38.2), (66,38.45), (67.3,38.45)); T("3V3A", .3, F, (67.3,37.75), (67.3,41.25))
    for y in (37.75, 39.25, 41.25): T("3V3A", .25, F, (67.3,y), (69.16,y))
    T("3V3A", .25, F, (69.16,39.25), (70.4,39.25), (70.88,39.1))
    T("3V3A", .4, F, (69.2,46.12), (71.3,46.12), (72.5,46.12), (73.4,45.22))
    T("3V3A", .3, F, (67.3,41.25), (66.6,41.95)); VIA("3V3A", (66.6,41.95), (70.25,45.2)); T("3V3A", .4, B, (66.6,41.95), (69.85,45.2), (70.25,45.2)); T("3V3A", .4, F, (70.25,45.2), (70.25,46.12))
    # salidas que el ruteador no encuentra solo
    T("UART0_RX", .2, F, (86.93,73.03), (85.75,73.03)); VIA("UART0_RX", (85.75,73.03)); T("ETH_RCT", .2, F, (71.68,37.45), (71.7,36.5)); VIA("ETH_RCT", (71.7,36.5))
    T("3V3", 1.5, F, (74.45,76.8), (80.75,76.8)); VIA("3V3", (79.3,79.9), (54,89.6))
    T("3V3", .5, B, (79.3,79.9), (79.3,81), (76.1,84.2), (55.5,84.2), (54,85.7), (54,89.6)); T("3V3", .5, F, (54,89.6), (54,91.18)); T("3V3", .5, F, (79.3,79.9), (79.3,77.5))
    T("UART0_TX", .2, F, (86.93,74.29), (88.6,74.29)); VIA("UART0_TX", (88.6,74.29)); T("UART0_TX", .2, B, (88.6,74.29), (88.6,95.6), (87.4,96.8), (45.38,96.8), (43.08,94.5))
    T("UART0_RX", .2, B, (85.75,73.03), (85.75,95.05), (84.6,96.2), (47.32,96.2), (45.62,94.5)); VIA("UART0_RX", (77.3,12.9))
    T("UART0_RX", .2, B, (85.75,73.03), (85.75,61.3), (83.3,58.85), (83.3,43.1), (84.15,42.25), (84.15,20.1), (77.3,13.25), (77.3,12.9)); T("UART0_RX", .2, F, (77.3,12.9), (74.25,12.88))
    T("UART0_TX", .2, B, (88.6,74.29), (88.6,62), (84.2,57.6), (84.2,43.5), (84.6,43.1), (84.6,18.91), (77.3,11.61)); VIA("UART0_TX", (77.3,11.61)); T("UART0_TX", .2, F, (77.3,11.61), (74.25,11.61))
    T("BOOT", .2, F, (74.25,24.31), (74.95,24.31), (76.9,22.36), (78.4,22.36)); VIA("BOOT", (78.4,22.36), (71,88.5))
    T("BOOT", .2, B, (78.4,22.36), (79.2,23.16), (79.2,41), (81.2,43), (81.2,84.5), (79.2,86.5), (73,86.5), (71,88.5)); T("BOOT", .2, F, (71,88.5), (69.38,90.12), (69,90.12))
    T("GND", .2, F, (69.16,38.75), (68.3,38.75), (67.9,38.5)); VIA("GND", (67.9,38.5))
    T("W5500_1V2O", .2, F, (63.25,35.84), (63.25,34.92), (63.1,34.77), (62.4,34.77), (61.8,34.17), (61.8,33.98)); T("W5500_TOCAP", .2, F, (64.25,35.84), (64.25,34.73), (65,33.98))

def abanico_gnd(b, nobj):
    """Una via a GND junto a cada pad SMD de tierra (mas en los grandes), donde no estorbe a pads, pistas ni barrenos ajenos."""
    import math
    gnd = nobj["GND"]; F, B = pcbnew.F_Cu, pcbnew.B_Cu; RV = .3
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    ajenos = [(p.GetEffectiveShape(F), p.GetPosition().x, p.GetPosition().y, {l for l in (F, B) if p.IsOnLayer(l)}) for p in pads if p.GetNetname() != "GND"]
    propios = [p for p in pads if p.GetNetname() == "GND"]
    huecos = [(p.GetPosition(), max(p.GetDrillSize().x, p.GetDrillSize().y) / 2) for p in pads if p.GetDrillSize().x]
    pistas_ = [({l for l in (F, B) if t.IsOnLayer(l)}, t.GetEffectiveShape()) for t in b.GetTracks() if t.GetNetname() != "GND"]
    vias, malos = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA"], []
    def libre(a, q, r, lados):
        sg = pcbnew.SEG(a, q)
        for sh, x, y, ls in ajenos:
            if abs(x - q.x) < R9 and abs(y - q.y) < R9 and ls & lados and sh.Collide(sg, FM(r + .16)): return False
        return not any(ls & lados and sh.Collide(sg, FM(r + .21 if r > .25 else r + .16)) for ls, sh in pistas_)
    R9 = FM(9); formas = [(k, k.GetEffectiveShape(F)) for k in propios if k.IsOnLayer(F)]
    for p in propios:
        if p.GetDrillSize().x or p.GetParentFootprint().GetReference() == "U1" and p.GetNumber() == "39": continue
        if (p.GetParentFootprint().GetReference(), p.GetNumber()) == ("U2", "9"): continue     # lleva via puesta a mano
        c = p.GetPosition(); bb = p.GetBoundingBox(); area = MM(bb.GetWidth()) * MM(bb.GetHeight()); n = 3 if area > 3 else 1; puestas = 0
        m = MM(min(bb.GetWidth(), bb.GetHeight())); w = .4 if m > .5 else .2
        cand = []
        for d in [x * .1 for x in range(5, 34)]:
            for a in range(0, 360, 6):
                cand.append((d, a))
        for d, a in cand:
            q = pcbnew.VECTOR2I(c.x + FM(d * math.cos(math.radians(a))), c.y + FM(d * math.sin(math.radians(a))))
            x, y = MM(q.x) - OX, MM(q.y) - OY
            if not (XC + .6 < x < 99 and 1 < y < 99) or (41 < x < 90 and y < 7.2): continue
            if p.GetEffectiveShape(F).Collide(q, FM(RV + .05)): continue            # nada de via dentro del pad
            if any(math.hypot(q.x - h.x, q.y - h.y) < r + FM(.15 + .3) for h, r in huecos): continue
            if any(math.hypot(q.x - v.x, q.y - v.y) < FM(.7) for v in vias): continue
            if any(k is not p and sh.Collide(q, FM(RV)) for k, sh in formas): continue
            if not libre(q, q, RV, {F, B}): continue
            if not libre(c, q, w / 2, {F}): continue
            v = pcbnew.PCB_VIA(b); v.SetPosition(q); v.SetWidth(FM(.6)); v.SetDrill(FM(.3)); v.SetNet(gnd); v.SetLocked(True); b.Add(v); vias.append(q)
            t = pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(q); t.SetWidth(FM(w)); t.SetLayer(F); t.SetNet(gnd); t.SetLocked(True); b.Add(t); puestas += 1
            if puestas == n: break
        if not puestas: malos.append(p.GetParentFootprint().GetReference() + "." + p.GetNumber())
    print("vias GND:", len(vias), "pads sin via:", malos)

def main(out):
    comps, nets = netlist()
    b = pcbnew.CreateEmptyBoard() if hasattr(pcbnew, "CreateEmptyBoard") else pcbnew.BOARD()
    r = pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetStart(V(0,0)); r.SetEnd(V(W,H)); r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(FM(.1)); b.Add(r)
    nobj = {}
    for n in nets: nobj[n] = pcbnew.NETINFO_ITEM(b, n); b.Add(nobj[n])
    padnet = {(ref, pin): n for n, l in nets.items() for ref, pin in l}
    assert set(PLACE) == set(comps), (set(PLACE) ^ set(comps))
    sin = []
    for ref, c in comps.items():
        lib, name = c.findtext("footprint").split(":")
        f = pcbnew.FootprintLoad(FPL + lib + ".pretty", name)
        f.SetFPID(pcbnew.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(c.findtext("value"))
        f.SetPath(pcbnew.KIID_PATH("/" + c.findtext("tstamps")))
        for fd in c.findall("fields/field"):
            if fd.get("name") == "LCSC": f.SetField("LCSC", fd.text or ""); f.GetField("LCSC").SetVisible(False)
        x, y, rot = PLACE[ref]; f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot); b.Add(f)
        for p in f.Pads():
            if p.GetNumber() and (ref, p.GetNumber()) in padnet: p.SetNet(nobj[padnet[ref, p.GetNumber()]])
            else: sin.append(f"{ref}.{p.GetNumber() or '(mecanico)'}")
            if ref == "J2" and p.GetNumber() == "8": p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)   # rodeado de pistas: no caben los rayos termicos
            if ref == "U1" and p.GetNumber() == "39" and p.GetDrillSize().x: p.SetDrillSize(pcbnew.VECTOR2I(FM(.3), FM(.3)))  # 0.2 -> 0.3 mm: barreno estandar
    print("pads sin red en el esquematico:", sorted(set(sin)))
    def T(net, w, lay, *pts):
        for p, q in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetWidth(FM(w)); t.SetLayer(lay); t.SetNet(nobj[net]); t.SetLocked(True); b.Add(t)
    def VIA(net, *pts):
        for p in pts:
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(*p)); v.SetWidth(FM(.7 if net == "3V3" else .6)); v.SetDrill(FM(.35 if net == "3V3" else .3)); v.SetNet(nobj[net]); v.SetLocked(True); b.Add(v)
    pistas(T, VIA)
    abanico_gnd(b, nobj)
    pcbnew.SaveBoard(out, b); print("OK", len(comps), "piezas ->", out)

if __name__ == "__main__": main(sys.argv[1])
