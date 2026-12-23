#!/usr/bin/env python3
"""35_silk_v3.py ENTRADA.kicad_pcb SALIDA.kicad_pcb - Serigrafia de la V3: acomoda referencias sin encimarlas y rotula conectores."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
import pcbnew
g = importlib.import_module("33_gen_board_v3"); V, FM, MM = g.V, g.FM, g.MM
def caja(o, m=0.0):
    b = o.GetBoundingBox(); return (MM(b.GetLeft())-g.OX-m, MM(b.GetTop())-g.OY-m, MM(b.GetRight())-g.OX+m, MM(b.GetBottom())-g.OY+m)
def choca(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def dist(x, y, k): return (max(k[0]-x, 0, x-k[2])**2 + max(k[1]-y, 0, y-k[3])**2) ** .5
def estilo(t, h=.8): t.SetTextSize(pcbnew.VECTOR2I(FM(h), FM(h))); t.SetTextThickness(FM(.13 if h < 1 else .16))
ROT = [("ENTRADA", 7, 11.7, 0, 1.2), ("SALIDA", 7, 28.7, 0, 1.2), ("PEATONAL", 5.7, 45.7, 0, 1.1), ("RESERVA", 5.7, 61.2, 0, 1.2),
       ("ETHERNET", 90, 20.9, 0, 1), ("9-24V CC  centro +", 90.5, 62.0, 0, 1), ("USB", 95.5, 71.6, 0, 1), ("BOOT", 66, 88.0, 0, 1), ("RESET", 78, 88.0, 0, 1),
       ("3V3", 54, 97.9, 0, .8), ("5V", 57.5, 97.9, 0, .8), ("PORTERO BOT V3", 22, 87.5, 0, 1.8), ("Contactos: solo hasta 24 V", 22, 90.5, 0, 1)]
ROT += [(n, 38 + 2.54*i, 91.9, 0, .8) for i, n in enumerate(("3V3", "GND", "TX", "RX"))]
for n, yc in g.YC.items():
    ps = [("COM", yc-5), ("NO", yc), ("NC", yc+5)] if n == 4 else [("COM", yc-2.5), ("NO", yc+2.5)]
    ROT += [(t, 10.45, y, 90, .9) for t, y in ps]
def main(ent, sal):
    b = pcbnew.LoadBoard(ent); ocup = []; fps = list(b.GetFootprints())
    for s, x, y, a, h in ROT:
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(V(x, y)); t.SetTextAngleDegrees(a); estilo(t, h); b.Add(t); ocup.append((s, caja(t, .1)))
    pads = [caja(p, .12) for f in fps for p in f.Pads()]; cuerpos = {}
    for f in fps:
        cs = [caja(i) for i in f.GraphicalItems() if i.GetLayer() == pcbnew.F_Fab and i.GetClass() == "PCB_SHAPE"] + [caja(i, .05) for i in f.GraphicalItems() if i.GetLayer() == pcbnew.F_SilkS and i.GetClass() == "PCB_SHAPE"] + [caja(p) for p in f.Pads()]
        cuerpos[f.GetReference()] = (min(c[0] for c in cs), min(c[1] for c in cs), max(c[2] for c in cs), max(c[3] for c in cs))
    for s, c in ocup:
        for r, k in cuerpos.items():
            if choca(c, k): print("  rotulo", s, "toca", r)
    vias = [caja(t) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]; sin = []
    for f in sorted(fps, key=lambda f: len(list(f.Pads())) < 3):
        r = f.Reference(); ref = f.GetReference(); k = cuerpos[ref]; r.SetVisible(True); r.SetKeepUpright(True); estilo(r); mejor = None
        for conv in (vias, []):
            for ang in (0, 90):
                r.SetTextAngleDegrees(ang); r.SetPosition(V(50, 50)); q = caja(r); w, h = q[2]-q[0], q[3]-q[1]
                cx0, cy0 = (k[0]+k[2])/2, (k[1]+k[3])/2; dx, dy = (k[2]-k[0]+w)/2, (k[3]-k[1]+h)/2
                for ex in (.12, .4, .8, 1.3):
                    for u in (0, .5, -.5, 1, -1):
                        for px, py in ((cx0+u*dx, cy0-dy-ex), (cx0+u*dx, cy0+dy+ex), (cx0-dx-ex, cy0+u*dy), (cx0+dx+ex, cy0+u*dy)):
                            c = (px-w/2, py-h/2, px+w/2, py+h/2)
                            if c[0] < .6 or c[1] < .6 or c[2] > 99.4 or c[3] > 99.4: continue
                            if any(choca(c, z) for z in pads) or any(choca(c, z) for z in cuerpos.values()) or any(choca(c, z) for _, z in ocup) or any(choca(c, z) for z in conv): continue
                            if any(dist(px, py, z) < dist(px, py, k) - .01 for o, z in cuerpos.items() if o != ref): continue   # mas cerca de otra pieza: confunde
                            co = abs(px-cx0)+abs(py-cy0)
                            if mejor is None or co < mejor[0]: mejor = (co, px, py, ang, c)
            if mejor: break
        if mejor: r.SetTextAngleDegrees(mejor[3]); r.SetPosition(V(mejor[1], mejor[2])); ocup.append((ref, (mejor[4][0]-.08, mejor[4][1]-.08, mejor[4][2]+.08, mejor[4][3]+.08)))
        else: r.SetVisible(False); sin.append(ref)
    print("referencias sin lugar (ocultas, siguen en el archivo de montaje):", sin); pcbnew.SaveBoard(sal, b)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
