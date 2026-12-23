#!/usr/bin/env python3
"""38_panel_v3.py ENTRADA.kicad_pcb SALIDA.kicad_pcb - Agrega las tiras de ensamble de JLCPCB (Python de KiCad). Lo llama 37_fab_v3.py.

Dos tiras de 5 mm, arriba y abajo (panel 100 x 114): a los lados sobresalen J1, J2 y J3. Van separadas por una ranura de 2 mm
porque la antena de U1 queda a 0.26 mm del borde y un V-cut pasaria pegado a ella. No mueve la placa: el CPL sigue valiendo.
Reglas JLCPCB: pestana >= 5 mm, 5 a 8 agujeros de 0.6 con 0.35-0.4 entre ellos, un juego cada 50-60 mm, piezas a >= 3 mm,
fiduciales de 1 mm (mascara 2 mm) a 3.85 del borde y agujeros guia de 2 mm.
Coordenadas en mm desde la esquina superior izquierda de la placa.
"""
import sys, math
import pcbnew
OX, OY, W, H = 100.0, 50.0, 100.0, 100.0
TIRA, RANURA, PEST, RAD = 5.0, 2.0, 5.0, 0.5
ARRIBA, ABAJO = (14.0, 48.0, 84.0), (14.0, 30.0, 64.0, 87.0)      # centros de las pestanas
N, PASO, DIA, FUERA = 5, 1.0, 0.6, 0.1                            # agujeros por pestana; FUERA: centro fuera del borde de la placa
FM = pcbnew.FromMM
def V(x, y): return pcbnew.VECTOR2I(FM(OX + x), FM(OY + y))

b = pcbnew.LoadBoard(sys.argv[1])
borde = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
assert len(borde) == 1 and borde[0].GetShape() == pcbnew.SHAPE_T_RECT, "contorno inesperado"
b.Delete(borde[0])

def linea(p, q):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FM(0.05)); s.SetStart(V(*p)); s.SetEnd(V(*q)); b.Add(s)
def arco(p, m, q):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FM(0.05)); s.SetArcGeometry(V(*p), V(*m), V(*q)); b.Add(s)
def punta(x, y0, y1, d):
    """Extremo de ranura en x, con esquinas redondeadas; d=+1 si la ranura queda a la derecha de x."""
    k = RAD * (1 - math.sqrt(.5)); c = x + d * RAD
    arco((c, y0), (x + d * k, y0 + k), (x, y0 + RAD)); linea((x, y0 + RAD), (x, y1 - RAD)); arco((x, y1 - RAD), (x + d * k, y1 - k), (c, y1)); return c

for ys, y0, y1 in ((ARRIBA, -RANURA, 0.0), (ABAJO, H, H + RANURA)):
    cortes = [(None, ys[0])] + list(zip(ys, ys[1:])) + [(ys[-1], None)]
    for a, z in cortes:                                           # ranura entre la pestana a y la z; None = abierta al costado
        xa = 0.0 if a is None else punta(a + PEST / 2, y0, y1, +1)
        xz = W if z is None else punta(z - PEST / 2, y0, y1, -1)
        linea((xa, y0), (xz, y0)); linea((xa, y1), (xz, y1))
R = RANURA + TIRA
linea((0, 0), (0, H)); linea((W, 0), (W, H))
for y0, y1 in ((-R, -RANURA), (H + R, H + RANURA)):
    linea((0, y0), (W, y0)); linea((0, y0), (0, y1)); linea((W, y0), (W, y1))

def huella(ref, x, y):
    f = pcbnew.FOOTPRINT(b); f.SetReference(ref); f.SetPosition(V(x, y)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES); b.Add(f); return f
def agujero(f, x, y, dia):
    p = pcbnew.PAD(f); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(pcbnew.VECTOR2I(FM(dia), FM(dia)))
    p.SetDrillSize(pcbnew.VECTOR2I(FM(dia), FM(dia))); p.SetLayerSet(p.UnplatedHoleMask()); f.Add(p); p.SetPosition(V(x, y))
i = 0
for ys, y in ((ARRIBA, -FUERA), (ABAJO, H + FUERA)):
    for x in ys:
        i += 1; f = huella(f"MB{i}", x, y)
        for k in range(N): agujero(f, x + (k - (N - 1) / 2) * PASO, y, DIA)
for i, (x, y) in enumerate(((4, -4.5), (W - 4, -4.5), (4, H + 4.5), (W - 4, H + 4.5)), 1): agujero(huella(f"TH{i}", x, y), x, y, 2.0)
for i, (x, y) in enumerate(((9, -3.15), (W - 9, -3.15), (9, H + 3.15), (W - 22, H + 3.15)), 1):   # el cuarto, corrido: delata una placa girada
    f = huella(f"FID{i}", x, y); p = pcbnew.PAD(f); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(pcbnew.VECTOR2I(FM(1), FM(1))); p.SetLocalSolderMaskMargin(FM(0.5)); s = pcbnew.LSET(); s.AddLayer(pcbnew.F_Cu); s.AddLayer(pcbnew.F_Mask)
    p.SetLayerSet(s); f.Add(p); p.SetPosition(V(x, y))

# Comprobaciones: contorno cerrado, pestanas lejos de piezas y agujeros lejos del cobre
o = pcbnew.SHAPE_POLY_SET(); assert b.GetBoardPolygonOutlines(o, False) if b.GetBoardPolygonOutlines.__doc__ and "aInferOutline" in b.GetBoardPolygonOutlines.__doc__ else b.GetBoardPolygonOutlines(o), "contorno abierto"
bb = b.GetBoardEdgesBoundingBox(); ancho, alto = pcbnew.ToMM(bb.GetWidth()) - .05, pcbnew.ToMM(bb.GetHeight()) - .05
assert o.OutlineCount() == 1 and o.HoleCount(0) == len(ARRIBA) + len(ABAJO) - 2, ("contorno", o.OutlineCount(), o.HoleCount(0))
assert abs(ancho - W) < .02 and abs(alto - H - 2 * R) < .02, (ancho, alto)
peor = (99, "")
for f in b.GetFootprints():
    if f.GetReference()[:2] in ("MB", "TH", "FI"): continue
    for g in [p.GetBoundingBox() for p in f.Pads()] + [g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == "PCB_SHAPE"]:
        x0, x1, y0, y1 = pcbnew.ToMM(g.GetLeft()) - OX, pcbnew.ToMM(g.GetRight()) - OX, pcbnew.ToMM(g.GetTop()) - OY, pcbnew.ToMM(g.GetBottom()) - OY
        for ys, y in ((ARRIBA, 0), (ABAJO, H)):
            for x in ys:
                d = math.hypot(max(x0 - x - PEST / 2, x - PEST / 2 - x1, 0), max(y0 - y, y - y1, 0)); peor = min(peor, (d, f"{f.GetReference()} a la pestana x={x} y={y}"))
assert peor[0] >= 3, peor
b.Save(sys.argv[2]); print(f"panel {ancho:.1f} x {alto:.1f} mm, contorno cerrado, {len(ARRIBA)+len(ABAJO)} pestanas; pieza mas cercana: {peor[0]:.2f} mm, {peor[1]}")
