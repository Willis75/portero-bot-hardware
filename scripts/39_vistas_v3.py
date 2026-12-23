"""Vistas 3D de la V3 -> docs/v3/. No toca la placa: trabaja sobre una copia temporal.

Correr con el Python de KiCad:
  "/c/Program Files/KiCad/10.0/bin/python.exe" scripts/39_vistas_v3.py

KiCad no trae modelo de RJ45, USB, botones ni fusible: se sustituyen por cajas de medidas aproximadas.
Las borneras usan un modelo Phoenix parecido. Sirven para ver el acomodo, no para medir.
"""
import os, pathlib, subprocess, sys, tempfile
import pcbnew

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PLACA = RAIZ / "kicad/portero-bot-v3.kicad_pcb"
SALIDA = RAIZ / "docs/v3"
CLI = pathlib.Path(sys.executable).with_name("kicad-cli.exe")
METAL, NEGRO, VERDE = ".78 .78 .8", ".05 .05 .05", ".1 .35 .2"
PHOENIX = ("${KICAD10_3DMODEL_DIR}/TerminalBlock_Phoenix.3dshapes/"
           "TerminalBlock_Phoenix_MKDS-1,5-%d_1x0%d_P5.00mm_Horizontal.step")
VISTAS = {
    "v3-conectores": ["--perspective", "--rotate", "-45,0,30", "--zoom", "0.85", "-w", "1800", "-h", "1300"],
    "v3-borneras": ["--perspective", "--rotate", "-45,0,-30", "--zoom", "0.85", "-w", "1800", "-h", "1300"],
    "v3-arriba": ["--side", "top", "-w", "1600", "-h", "1600"],
    "v3-abajo": ["--side", "bottom", "-w", "1300", "-h", "1300"],
}


def cajas(ruta, lista):
    k = 1 / 2.54
    o = "#VRML V2.0 utf8\n"
    for (x0, y0, z0, x1, y1, z1), color in lista:
        o += (f"Transform {{ translation {(x0+x1)/2*k} {-(y0+y1)/2*k} {(z0+z1)/2*k} children Shape {{ "
              f"appearance Appearance {{ material Material {{ diffuseColor {color} }} }} "
              f"geometry Box {{ size {(x1-x0)*k} {(y1-y0)*k} {(z1-z0)*k} }} }} }}\n")
    ruta.write_text(o)
    return ruta.as_posix()


with tempfile.TemporaryDirectory() as tmp:
    t = pathlib.Path(tmp)
    boton = cajas(t / "sw.wrl", [((-2.55, -2.55, 0, 2.55, 2.55, 1), METAL), ((-1, -1, 1, 1, 1, 1.5), NEGRO)])
    modelos = {
        "J2": cajas(t / "rj45.wrl", [((-3.6, -4.1, 0, 12.5, 17, 13.3), METAL), ((-1.4, 16.9, 2, 10.3, 17.3, 10.5), NEGRO)]),
        "J3": cajas(t / "usb.wrl", [((-3.7, -1.5, 0, 3.7, 3.95, 2.6), METAL), ((-3.2, 3.8, .5, 3.2, 4.02, 2.1), NEGRO)]),
        "F1": cajas(t / "ptc.wrl", [((-2.2, -1.6, 0, 2.2, 1.6, .9), VERDE)]),
        "SW1": boton, "SW2": boton,
        "J4": PHOENIX % (2, 2), "J5": PHOENIX % (2, 2), "J6": PHOENIX % (2, 2), "J8": PHOENIX % (3, 3),
    }
    b = pcbnew.LoadBoard(str(PLACA))
    for f in b.GetFootprints():
        ruta = modelos.pop(f.GetReference(), None)
        if ruta:
            f.Models().clear()
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = ruta
            f.Models().push_back(m)
    if modelos:
        sys.exit(f"No están en la placa: {sorted(modelos)}")
    copia = t / "v3d.kicad_pcb"
    pcbnew.SaveBoard(str(copia), b)
    SALIDA.mkdir(parents=True, exist_ok=True)
    procesos = [subprocess.Popen([str(CLI), "pcb", "render", str(copia), *op, "-o", str(SALIDA / f"{n}.png")],
                                 stdout=subprocess.DEVNULL) for n, op in VISTAS.items()]
    if any([p.wait() for p in procesos]):
        sys.exit("Falló alguna vista")
print("Listo:", ", ".join(VISTAS))
