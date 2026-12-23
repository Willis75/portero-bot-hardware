#!/usr/bin/env python3
"""
34_route_v3.py - Pasos de ruteo de la placa V3 (Python de KiCad).
  dsn  ENTRADA.kicad_pcb SALIDA.dsn            exporta con franja de contactos vedada y plano GND abajo
  ses  ENTRADA.kicad_pcb RUTA.ses SALIDA.kicad_pcb   importa, comprueba que lo bloqueado no se movio, agrega planos GND y vias de cosido
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
import pcbnew
g = importlib.import_module("33_gen_board_v3"); V, FM, MM = g.V, g.FM, g.MM
def zona(b, net, lay, pts, regla=False):
    z = pcbnew.ZONE(b); o = z.Outline(); o.NewOutline()
    for p in pts: o.Append(V(*p))
    if regla:
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        s = pcbnew.LSET(); s.AddLayer(pcbnew.F_Cu); s.AddLayer(pcbnew.B_Cu); z.SetLayerSet(s)
    else:
        z.SetLayer(lay); z.SetNet(b.FindNet(net)); z.SetLocalClearance(FM(.25)); z.SetMinThickness(FM(.25)); z.SetThermalReliefGap(FM(.25)); z.SetThermalReliefSpokeWidth(FM(.4))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z); return z
PLANO = [(g.XC, .5), (99.5, .5), (99.5, 99.5), (g.XC, 99.5)]
def limpiar_dsn(ruta):
    """freerouting 2.2.4 cae en recursion infinita al unir tramos fijos: se le entregan ya unidos. Tambien corrige la separacion smd_smd."""
    import re
    t = open(ruta, encoding="utf8").read().replace("(clearance 45 (type smd_smd))", "(clearance 150 (type smd_smd))").replace("(clearance 150", "(clearance 155")
    pat = re.compile(r"\n    \(wire \(path (\S+) (\S+)\s+([-\d.\s]+)\)\(net ([^)]+)\)\(type (\w+)\)\)")
    seg = {}
    for lay, w, pts, net, ty in pat.findall(t):
        v = pts.split(); seg.setdefault((lay, w, net, ty), []).append([tuple(v[i:i+2]) for i in range(0, len(v), 2)])
    out = []
    for k, l in seg.items():
        cambio = True
        while cambio:
            cambio = False; cnt = {}
            for q in l:
                for e in (q[0], q[-1]): cnt.setdefault(e, []).append(q)
            for e, qs in cnt.items():
                if len(qs) == 2 and qs[0] is not qs[1]:
                    a, c = qs; a2 = a if a[-1] == e else a[::-1]; c2 = c if c[0] == e else c[::-1]
                    l[:] = [q for q in l if q is not a and q is not c] + [a2 + c2[1:]]; cambio = True; break
        for q in l: out.append("\n    (wire (path %s %s  %s)(net %s)(type %s))" % (k[0], k[1], "  ".join(" ".join(x) for x in q), k[2], k[3]))
    t = re.sub(r"\(net GND\s*\(pins [^)]*\)\s*\)", "(net GND)", t)      # la tierra va por vias propias y planos
    t = pat.sub("", t); i = t.index("(wiring") + len("(wiring"); open(ruta, "w", encoding="utf8").write(t[:i] + "".join(out) + t[i:])
    print("tramos unidos:", len(out))
def coser(b, paso=3.5):
    """Vias GND de cosido donde ambos planos tienen cobre y nada ajeno estorba."""
    F, B = pcbnew.F_Cu, pcbnew.B_Cu; zs = {z.GetLayer(): z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND"}
    cosas = [(p.GetEffectiveShape(F), None) for f in b.GetFootprints() for p in f.Pads()]
    cosas += [(t.GetEffectiveShape(), None) for t in b.GetTracks() if t.GetNetname() != "GND" or t.GetClass() == "PCB_VIA"]
    n = 0; y = 1.5
    while y < 99:
        x = g.XC + 1
        while x < 99:
            q = V(x, y); ok = not (41 < x < 90 and y < 7.4) and all(z.Contains(q, -1, FM(.3)) for z in zs.values())
            if ok and not any(sh.Collide(pcbnew.SEG(q, q), FM(.3 + .3)) for sh, _ in cosas):
                v = pcbnew.PCB_VIA(b); v.SetPosition(q); v.SetWidth(FM(.6)); v.SetDrill(FM(.3)); v.SetNet(b.FindNet("GND")); b.Add(v); n += 1
            x += paso
        y += paso
    print("vias de cosido:", n)
def firma(b): return sorted((t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, 0 if t.GetClass() == "PCB_VIA" else t.GetWidth(), t.GetLayer(), t.GetNetname()) for t in b.GetTracks() if t.IsLocked())
if __name__ == "__main__":
    if sys.argv[1] == "dsn":
        b = pcbnew.LoadBoard(sys.argv[2]); zona(b, None, None, [(0, 0), (g.XC, 0), (g.XC, 100), (0, 100)], True)
        z = zona(b, "GND", pcbnew.B_Cu, PLANO); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); print("DSN", pcbnew.ExportSpecctraDSN(b, sys.argv[3])); limpiar_dsn(sys.argv[3])
    else:
        b = pcbnew.LoadBoard(sys.argv[2]); antes = firma(b); print("SES", pcbnew.ImportSpecctraSES(b, sys.argv[3]))
        desp = {(t.GetNetname(), t.GetLayer(), min((t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)), max((t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y))): t for t in b.GetTracks()}
        print("pistas", len(b.GetTracks()), "bloqueadas antes/despues", len(antes), len(firma(b)), "IGUALES" if antes == firma(b) else "DISTINTAS")
        for lay in (pcbnew.F_Cu, pcbnew.B_Cu): zona(b, "GND", lay, PLANO)
        z = zona(b, "3V3", pcbnew.F_Cu, [(78.6, 69.4), (85.4, 69.4), (85.4, 81.3), (78.6, 81.3)]); z.SetAssignedPriority(1); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)   # disipador de U4
        pcbnew.ZONE_FILLER(b).Fill(b.Zones()); coser(b); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[4], b)
