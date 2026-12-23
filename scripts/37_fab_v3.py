#!/usr/bin/env python3
"""37_fab_v3.py - Gerbers, BOM y posiciones de la V3 para JLCPCB en fabricacion-v3/ (Python de KiCad). Las rotaciones se revisan en la vista previa de JLCPCB."""
import os, sys, csv, subprocess, zipfile, glob, collections
import pcbnew
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(R, "kicad", "portero-bot-v3.kicad_pcb"); O = os.path.join(R, "fabricacion-v3"); T = os.path.join(O, "gerbers")
C = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"; os.makedirs(T, exist_ok=True)
# Los Gerbers salen del panel con tiras (38); BOM y CPL, de la placa sola: comparten origen.
N = os.path.join(O, "portero-bot-v3-panel.kicad_pcb"); subprocess.run([sys.executable, os.path.join(R, "scripts", "38_panel_v3.py"), P, N], check=True)
subprocess.run([C, "pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts", "--no-protel-ext", "-o", T, N], check=True, capture_output=True)
subprocess.run([C, "pcb", "export", "drill", "--excellon-separate-th", "-o", T + "/", N], check=True, capture_output=True)
for f in glob.glob(T + "/portero-bot-v3-*"):
    if "-panel-" not in f: os.remove(f)   # Gerbers de antes de las tiras
with zipfile.ZipFile(os.path.join(O, "portero-bot-v3-panel-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob(T + "/*")): z.write(f, os.path.basename(f))
# Giro extra (grados, antihorario) por diferencia entre la huella de KiCad y la de JLCPCB; medido en su vista previa contra la pata 1 (2026-12-23).
# Es por codigo LCSC: si cambia la pieza hay que volver a mirarla. Las que no estan aqui se vieron bien con 0.
GIRO = {"C701343": -90, "C32843": -90, "C84681": -90, "C3025068": -90, "C15578": 180, "C124378": 90}; usados = set()
b = pcbnew.LoadBoard(P); g = collections.defaultdict(list); pos = []
for f in b.GetFootprints():
    r = f.GetReference()
    if r.startswith("MH"): continue
    c = f.GetField("LCSC").GetText(); assert c, r
    g[c, "TS-1187A" if r.startswith("SW") else f.GetValue() if r[0] not in "JK" or r[1:] in "1237" else "bornera KF301" if r[0] == "J" else f.GetValue(), f.GetFPID().GetUniStringLibItemName()].append(r)
    xs = [p.GetPosition() for p in f.Pads()]; q = pcbnew.VECTOR2I((min(p.x for p in xs)+max(p.x for p in xs))//2, (min(p.y for p in xs)+max(p.y for p in xs))//2)
    pos.append([r, f"{pcbnew.ToMM(q.x):.3f}mm", f"{-pcbnew.ToMM(q.y):.3f}mm", "Top", f"{(f.GetOrientationDegrees() + GIRO.get(c, 0)) % 360:.0f}"]); usados.add(c)
assert set(GIRO) <= usados, ("giro de una pieza que ya no esta en la placa", set(GIRO) - usados)
with open(os.path.join(O, "portero-bot-v3-BOM.csv"), "w", newline="", encoding="utf-8") as h:
    w = csv.writer(h); w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"]); [w.writerow([v, ",".join(sorted(rs)), fp, c]) for (c, v, fp), rs in sorted(g.items(), key=lambda k: k[1])]
with open(os.path.join(O, "portero-bot-v3-CPL.csv"), "w", newline="", encoding="utf-8") as h:
    w = csv.writer(h); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]); w.writerows(sorted(pos))
print("piezas BOM", sum(map(len, g.values())), "renglones", len(g), "posiciones", len(pos)); print(sorted(os.listdir(T)))
