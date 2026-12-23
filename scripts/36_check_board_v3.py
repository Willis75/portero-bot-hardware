#!/usr/bin/env python3
"""36_check_board_v3.py PLACA.kicad_pcb - Lo que el DRC no mide: bordes, bocas, cables, barrenos, antena, pad NC y troncales anchas."""
import sys, math, itertools
import pcbnew
MM, FM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); fp = {f.GetReference(): f for f in b.GetFootprints()}
e = b.GetBoardEdgesBoundingBox(); X0, Y0 = MM(e.GetLeft())+.05, MM(e.GetTop())+.05; W, H = MM(e.GetWidth())-.1, MM(e.GetHeight())-.1
fallas = []
def di(txt, v, ok): print(f"{'OK   ' if ok else 'FALLA'} {txt}: {v}"); ok or fallas.append(txt)
def fab(r):
    q = [s.GetBoundingBox() for s in fp[r].GraphicalItems() if s.GetLayer() == pcbnew.F_Fab and s.GetClass() == "PCB_SHAPE"]
    return min(MM(k.GetLeft()) for k in q)-X0, min(MM(k.GetTop()) for k in q)-Y0, max(MM(k.GetRight()) for k in q)-X0, max(MM(k.GetBottom()) for k in q)-Y0
def rd(a, c): return math.hypot(max(a[0]-c[2], c[0]-a[2], 0), max(a[1]-c[3], c[1]-a[3], 0))
def pt(x, y, k): return rd((x, y, x, y), k)
F = {r: fab(r) for r in fp if not r.startswith("MH")}
di("contorno", f"{W:.1f} x {H:.1f} mm", abs(W-100) < .05 and abs(H-100) < .05)
di("antena U1 al borde superior", f"{F['U1'][1]:.2f} mm", 0 <= F['U1'][1] <= .6)
for r, lo, hi in (("J2", 0, 1.5), ("J1", 0, 1.5), ("J3", 0, 1.5)): v = F[r][2]-W; di(f"boca {r} sobresale", f"{v:.2f} mm", lo <= v <= hi)
for r in ("J4", "J5", "J6", "J8"): di(f"bornera {r} dentro del borde", f"{F[r][0]:.2f} mm", 0 <= F[r][0] <= 1.5)
y = {r: ((F[r][1]+F[r][3])/2) for r in ("J1", "J2", "J3")}; m = {"J2": 8, "J1": 5.5, "J3": 6}
for a, c in (("J2", "J1"), ("J1", "J3")): v = abs(y[c]-y[a])-m[a]-m[c]; di(f"hueco entre plugs {a}-{c}", f"{v:.2f} mm", v >= 10)
ant = (F["U1"][0], F["U1"][1], F["U1"][2], F["U1"][1]+6.3)
for r in ("J2", "K1", "J1", "PS1", "C26"): v = rd(ant, F[r]); di(f"antena a {r}", f"{v:.2f} mm", v >= 15)
for r in ("MH1", "MH2", "MH3", "MH4"):
    p = fp[r].GetPosition(); x, yy = MM(p.x)-X0, MM(p.y)-Y0; q, v = min((pt(x, yy, k)-3.75, o) for o, k in F.items()), 0
    di(f"cabeza de tornillo {r}", f"{q[0]:.2f} mm a {q[1]}; antena {pt(x, yy, ant):.1f}", q[0] > 0 and pt(x, yy, ant) >= 15)
for r in ("J4", "J5", "J6", "J8"):
    v = min((pt(MM(p.GetPosition().x)-X0, MM(p.GetPosition().y)-Y0, k), o) for p in fp[r].Pads() for o, k in F.items() if o != r); di(f"desarmador en {r}", f"{v[0]:.2f} mm a {v[1]}", v[0] >= 4)
v = min((rd(F[a], F["PS1"]), a) for a in F if a != "PS1"); di("cuerpo mas cercano a PS1", f"{v[0]:.2f} mm ({v[1]})", v[0] >= 1)
for a, c, lim in (("Y1", "U2", 6), ("U2", "J2", 12), ("U3", "J3", 8)): v = rd(F[a], F[c]); di(f"{a}-{c} cerca", f"{v:.2f} mm", v <= lim)
# pad NC sin usar (en reposo esta unido a COM): distancia a todo cobre que no sea de contactos
def lim(sh, t):
    lo, hi = 0.0, 40.0
    for _ in range(18):
        k = (lo+hi)/2
        if sh.Collide(t, FM(k)): hi = k
        else: lo = k
    return hi
cont = lambda n: n.endswith(("_COM", "_NO", "_NC")) or n.startswith("unconnected-(K")
for r in ("K1", "K2", "K3"):
    p = fp[r].FindPadByNumber("4"); sg = pcbnew.SEG(p.GetPosition(), p.GetPosition()); rad = MM(p.GetSize().x)/2; mj = (99, "")
    for f in fp.values():
        for q in f.Pads():
            if not cont(q.GetNetname()): mj = min(mj, (lim(q.GetEffectiveShape(pcbnew.F_Cu), sg)-rad, f"{f.GetReference()}.{q.GetNumber()}"))
    for t in b.GetTracks():
        if not cont(t.GetNetname()): mj = min(mj, (lim(t.GetEffectiveShape(), sg)-rad, "pista "+t.GetNetname()))
    di(f"pad NC de {r} a baja tension", f"{mj[0]:.2f} mm ({mj[1]})", mj[0] >= 3)
# troncales: quitando las pistas delgadas, estos pads deben seguir unidos
def unidos(red, ancho, pads):
    it = [(t.GetEffectiveShape(), {l for l in (0, 2) if t.IsOnLayer(l)}, None) for t in b.GetTracks() if t.GetNetname() == red and (t.GetClass() == "PCB_VIA" or MM(t.GetWidth()) >= ancho-.001)]
    it += [(z.GetFilledPolysList(z.GetLayer()), {z.GetLayer()}, None) for z in b.Zones() if z.GetNetname() == red]
    it += [(p.GetEffectiveShape(pcbnew.F_Cu), {l for l in (0, 2) if p.IsOnLayer(l)}, r+"."+p.GetNumber()) for r, f in fp.items() for p in f.Pads() if p.GetNetname() == red]
    pa = list(range(len(it)))
    def ra(i):
        while pa[i] != i: i = pa[i]
        return i
    for i, j in itertools.combinations(range(len(it)), 2):
        if it[i][1] & it[j][1] and it[i][0].Collide(it[j][0], 0): pa[ra(i)] = ra(j)
    g = {ra(i) for i, k in enumerate(it) if k[2] in pads}; di(f"{red} con pista >= {ancho} mm une {' '.join(pads)}", f"{len(g)} grupo(s)", len(g) == 1)
unidos("3V3", .6, ["U4.2", "C20.1", "C21.1", "U1.2", "C32.1", "FB1.1", "C10.1"])
unidos("5V", .8, ["PS1.3", "C16.1", "C17.1", "D7.2", "K1.5", "K2.5", "K3.5", "K4.5"])
unidos("VIN_BUCK", 1.8, ["F1.2", "C26.1", "C24.1", "C25.1", "PS1.1"]); unidos("VIN_RAW", 2.4, ["J1.1", "D2.1", "D1.2"]); unidos("LDO_IN", 1.0, ["D7.1", "D8.1", "C33.1", "U4.3"])
for n in range(1, 5): unidos(f"RELAY{n}_COM", 2, [f"K{n}.1", ("J4", "J5", "J6", "J8")[n-1]+".1"]); unidos(f"RELAY{n}_COIL", .8, [f"K{n}.2", f"Q{n}.3", f"D{n+2}.2"])
print("RESULTADO:", "SIN FALLAS" if not fallas else f"{len(fallas)} FALLAS: {fallas}"); sys.exit(bool(fallas))
