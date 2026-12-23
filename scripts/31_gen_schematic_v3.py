#!/usr/bin/env python3
"""
31_gen_schematic_v3.py - Genera kicad/portero-bot-v3.kicad_sch (4 relevadores).

El circuito vive en CIRCUITO (este archivo): referencia -> pieza y red de cada pad.
Usa los simbolos OFICIALES de KiCad, asi que el ERC conoce la funcion de cada pin.
No lee data/ (es de la V2) y no toca ningun archivo portero-bot-v2.*

Fuente de cada pin y codigo LCSC: docs/v3-piezas-y-fuentes.md
Uso: python scripts/31_gen_schematic_v3.py ; luego scripts/32_check_v3.py
"""
import os, re, sys, uuid
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "kicad", "portero-bot-v3.kicad_sch")
SYM = os.environ.get("KICAD10_SYMBOL_DIR", "C:/Program Files/KiCad/10.0/share/kicad/symbols")
NS = uuid.UUID("6f1d3c52-0b7e-4c0e-9a51-706f7274657f")
def uid(*k): return str(uuid.uuid5(NS, "/".join(map(str, k))))   # estable entre corridas
ROOTID = uid("root")

R6, C6, C8, C12 = ("Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric",
                   "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1206_3216Metric")
C1210, SMA, L6 = "Capacitor_SMD:C_1210_3225Metric", "Diode_SMD:D_SMA", "LED_SMD:LED_0603_1608Metric"
NC = None
CIRCUITO, BLOQUE = {}, {}
_b = [""]
def bloque(n): _b[0] = n
def add(ref, sym, val, fp, lcsc, **pads):
    assert ref not in CIRCUITO, ref
    CIRCUITO[ref] = dict(sym=sym, val=val, fp=fp, lcsc=lcsc, pads={k.lstrip("p"): v for k, v in pads.items()})
    BLOQUE.setdefault(_b[0], []).append(ref)
def R(ref, val, lcsc, a, b): add(ref, "Device:R", val, R6, lcsc, p1=a, p2=b)
def C(ref, val, lcsc, a, b="GND", fp=C6): add(ref, "Device:C", val, fp, lcsc, p1=a, p2=b)

bloque("ENTRADA 9-24 V Y FUENTES")
add("J1", "Connector:Barrel_Jack_Switch", "DC-005-5A-2.0", "Connector_BarrelJack:BarrelJack_Horizontal", "C381116", p1="VIN_RAW", p2="GND", p3="GND")
add("D2", "Device:D_TVS", "SMAJ24CA", SMA, "C148223", p1="VIN_RAW", p2="GND")
add("D1", "Device:D_Schottky", "SS34", SMA, "C8678", p1="VIN_PROT", p2="VIN_RAW")
add("F1", "Device:Polyfuse", "1.1A 33V", "Fuse:Fuse_1812_4532Metric", "C495358", p1="VIN_PROT", p2="VIN_BUCK")
add("C26", "Device:C_Polarized", "100uF 50V", "Capacitor_SMD:CP_Elec_8x10", "C72480", p1="VIN_BUCK", p2="GND")
C("C24", "10uF 50V", "C13585", "VIN_BUCK", fp=C12); C("C25", "10uF 50V", "C13585", "VIN_BUCK", fp=C12)
add("PS1", "Regulator_Linear:L7805", "K7805-2000R3", "Converter_DCDC:Converter_DCDC_RECOM_R-78B-2.0_THT", "C18212380", p1="VIN_BUCK", p2="GND", p3="5V")
C("C16", "100uF", "C6120014", "5V", fp=C1210); C("C17", "100uF", "C6120014", "5V", fp=C1210)
R("R26", "1k", "C21190", "5V", "LED5_A")
add("LED5", "Device:LED", "KT-0603R", L6, "C2286", p1="GND", p2="LED5_A")
add("D7", "Device:D_Schottky", "SS34", SMA, "C8678", p1="LDO_IN", p2="5V")
add("D8", "Device:D_Schottky", "SS34", SMA, "C8678", p1="LDO_IN", p2="VBUS")
C("C33", "10uF", "C15850", "LDO_IN", fp=C8)
add("U4", "Regulator_Linear:TLV1117-33", "TLV1117LV33DCYR", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "C15578", p1="GND", p2="3V3", p3="LDO_IN")
C("C20", "100uF", "C6120014", "3V3", fp=C1210); C("C21", "100uF", "C6120014", "3V3", fp=C1210)
R("R13", "1k", "C21190", "3V3", "LED1_A")
add("LED1", "Device:LED", "KT-0603YG", L6, "C2289", p1="GND", p2="LED1_A")

bloque("ESP32")
add("U1", "RF_Module:ESP32-WROOM-32E", "ESP32-WROOM-32E-N16", "RF_Module:ESP32-WROOM-32E", "C701343",
    p1="GND", p15="GND", p38="GND", p39="GND", p2="3V3", p3="EN",
    p8="RELAY1_GPIO", p9="RELAY2_GPIO", p10="RELAY3_GPIO", p16="RELAY4_GPIO",
    p11="ETH_INT", p12="ETH_RST", p25="BOOT", p29="ETH_CS", p30="SPI_SCLK", p31="SPI_MISO", p37="SPI_MOSI",
    p34="UART0_RX", p35="UART0_TX",
    **{f"p{n}": NC for n in (4,5,6,7,13,14,17,18,19,20,21,22,23,24,26,27,28,32,33,36)})
C("C2", "100nF", "C14663", "3V3"); C("C3", "100nF", "C14663", "3V3"); C("C32", "10uF", "C15850", "3V3", fp=C8)
R("R1", "10k", "C25804", "3V3", "EN"); C("C1", "1uF", "C15849", "EN"); R("R2", "10k", "C25804", "3V3", "BOOT")
SW = "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A"
add("SW1", "Switch:SW_Push", "BOOT", SW, "C318884", p1="BOOT", p2="GND")
add("SW2", "Switch:SW_Push", "RESET", SW, "C318884", p1="EN", p2="GND")
add("J7", "Connector:Conn_01x04_Pin", "UART", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "C124378",
    p1="3V3", p2="GND", p3="UART0_TX", p4="UART0_RX")

bloque("USB")
add("J3", "Connector:USB_B_Micro", "10118194-0001LF", "Connector_USB:USB_Micro-B_Amphenol_10118194-0001LF_Horizontal", "C132563",
    p1="VBUS", p2="USB_D_N", p3="USB_D_P", p4=NC, p5="GND", pSH="GND")
add("U3", "Interface_USB:CH340C", "CH340C", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "C84681",
    p1="GND", p2="UART0_RX", p3="UART0_TX", p4="3V3", p5="USB_D_P", p6="USB_D_N", p16="3V3",
    **{f"p{n}": NC for n in range(7, 16)})
C("C11", "100nF", "C14663", "3V3")

bloque("ETHERNET W5500 (segun referencia WIZnet w5500_sch_v110_use_mag)")
add("FB1", "Device:FerriteBead", "120R", "Inductor_SMD:L_0603_1608Metric", "C14709", p1="3V3", p2="3V3A")
C("C31", "10uF", "C15850", "3V3A", fp=C8)
for r in ("C6", "C7", "C8", "C9", "C34", "C35"): C(r, "100nF", "C14663", "3V3A")
C("C10", "100nF", "C14663", "3V3")
w = {n: "GND" for n in (3, 9, 14, 16, 19, 23, 29, 38, 39, 40, 41, 42, 48)}
w.update({n: "3V3A" for n in (4, 8, 11, 15, 17, 21)})
w.update({n: NC for n in (7, 12, 13, 18, 24, 26, 46, 47)})
w.update({1: "ETH_TX_N", 2: "ETH_TX_P", 5: "ETH_RX_N", 6: "ETH_RX_P", 10: "W5500_EXRES", 20: "W5500_TOCAP", 22: "W5500_1V2O",
          25: "ETH_LINKLED", 27: "ETH_ACTLED", 28: "3V3", 30: "ETH_XI", 31: "ETH_XO", 32: "ETH_CS", 33: "SPI_SCLK",
          34: "SPI_MISO", 35: "SPI_MOSI", 36: "ETH_INT", 37: "ETH_RST", 43: "3V3", 44: "3V3", 45: "3V3"})
add("U2", "Interface_Ethernet:W5500", "W5500", "Package_QFP:LQFP-48_7x7mm_P0.5mm", "C32843", **{f"p{k}": v for k, v in w.items()})
R("R3", "12.4k", "C22865", "W5500_EXRES", "GND"); C("C4", "4.7uF", "C19666", "W5500_TOCAP"); C("C5", "10nF", "C57112", "W5500_1V2O")
R("R4", "10k", "C25804", "ETH_CS", "3V3"); R("R5", "10k", "C25804", "ETH_INT", "3V3"); R("R6", "10k", "C25804", "ETH_RST", "3V3")
add("Y1", "Device:Crystal_GND24", "25MHz CL=8pF", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "C438901", p1="ETH_XI", p2="GND", p3="ETH_XO", p4="GND")
C("C14", "10pF", "C1634", "ETH_XI"); C("C15", "10pF", "C1634", "ETH_XO"); R("R34", "1M", "C22935", "ETH_XI", "ETH_XO")
R("R29", "49.9", "C23185", "3V3A", "ETH_TX_P"); R("R30", "49.9", "C23185", "3V3A", "ETH_TX_N")
R("R33", "10", "C22859", "3V3A", "ETH_TCT"); C("C27", "22nF", "C21122", "ETH_TCT")
R("R31", "49.9", "C23185", "ETH_RX_P", "ETH_RCT"); R("R32", "49.9", "C23185", "ETH_RX_N", "ETH_RCT"); C("C28", "10nF", "C57112", "ETH_RCT")
C("C29", "6.8nF", "C1631", "ETH_RX_P", "ETH_RD_P"); C("C30", "6.8nF", "C1631", "ETH_RX_N", "ETH_RD_N")
add("J2", "Connector:RJ45_Hanrun_HR911105A_Horizontal", "HR911105A", "Connector_RJ:RJ45_Hanrun_HR911105A_Horizontal", "C12074",
    p1="ETH_TX_P", p2="ETH_TX_N", p3="ETH_RD_P", p4="ETH_TCT", p5="ETH_RCT", p6="ETH_RD_N", p7=NC, p8="GND",
    p9="3V3", p10="ETH_LED_G", p11="ETH_LED_Y", p12="3V3", pSH="GND")
R("R35", "330", "C23138", "ETH_LED_G", "ETH_LINKLED"); R("R36", "330", "C23138", "ETH_LED_Y", "ETH_ACTLED")

TB = "TerminalBlock:TerminalBlock_MaiXu_MX126-5.0-0%dP_1x0%d_P5.00mm"
#        canal nombre      J    R opto R colector D    LED     R LED
CANALES = [(1, "ENTRADA",  "J4", "R7",  "R19", "D3", "LED2", "R37"),
           (2, "SALIDA",   "J5", "R8",  "R20", "D4", "LED3", "R38"),
           (3, "PEATONAL", "J6", "R9",  "R21", "D5", "LED4", "R39"),
           (4, "RESERVA (max 24 V)", "J8", "R27", "R28", "D6", "LED6", "R40")]
for n, nombre, j, ro, rc, d, led, rl in CANALES:
    bloque(f"RELEVADOR {n} {nombre}")
    p = f"RELAY{n}_"
    R(ro, "330", "C23138", p + "GPIO", p + "OPTO_A")
    add(f"ISO{n}", "Isolator:PC817", "PC817C", "Package_DIP:DIP-4_W7.62mm", "C3025068", p1=p + "OPTO_A", p2="GND", p3=p + "BASE", p4=p + "OPTO_C")
    R(rc, "330", "C23138", p + "OPTO_C", "5V")
    add(f"Q{n}", "Transistor_BJT:Q_NPN_EBC", "S8050", "Package_TO_SOT_THT:TO-92_Inline", "C8327", p1="GND", p2=p + "BASE", p3=p + "COIL")
    add(d, "Device:D_Schottky", "B5819W", "Diode_SMD:D_SOD-123", "C8598", p1="5V", p2=p + "COIL")
    R(rl, "1k", "C21190", "5V", p + "LED_A")
    add(led, "Device:LED", "KT-0603R", L6, "C2286", p1=p + "COIL", p2=p + "LED_A")
    add(f"K{n}", "Relay:SANYOU_SRD_Form_C", "SRD-05VDC-SL-C", "Relay_THT:Relay_SPDT_SANYOU_SRD_Series_Form_C", "C35449",
        p1=p + "COM", p2=p + "COIL", p3=p + "NO", p4=(p + "NC" if n == 4 else NC), p5="5V")
    if n == 4: add(j, "Connector:Screw_Terminal_01x03", nombre, TB % (3, 3), "C474882", p1=p + "COM", p2=p + "NO", p3=p + "NC")
    else: add(j, "Connector:Screw_Terminal_01x02", nombre, TB % (2, 2), "C474881", p1=p + "COM", p2=p + "NO")

bloque("MECANICA")
for i in range(1, 5): add(f"MH{i}", "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad", "", p1="GND")
# Redes alimentadas a traves de diodo, fusible o ferrita: el ERC necesita saber que si traen energia.
FLAGS = ["VIN_BUCK", "LDO_IN", "3V3A"]

# ---------------------------------------------------------------- simbolos
def blocks(t):
    for m in re.finditer(r'\n\t\(symbol "([^"]+)"', t):
        i = j = m.start() + 2; d = 0; q = False
        while True:
            c = t[j]
            if c == '"' and t[j-1] != "\\": q = not q
            elif not q:
                d += (c == "(") - (c == ")")
                if d == 0: break
            j += 1
        yield m.group(1), t[i:j+1]
_libs = {}
def simbolo(q):
    lib, name = q.split(":")
    if lib not in _libs: _libs[lib] = dict(blocks(open(f"{SYM}/{lib}.kicad_sym", encoding="utf-8").read()))
    b = _libs[lib][name]; e = re.search(r'\(extends "([^"]+)"', b)
    if e:
        padre, hijo = e.group(1), b
        b = _libs[lib][padre].replace(f'(symbol "{padre}', f'(symbol "{name}')
        for k, v in re.findall(r'\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', hijo):   # el hijo manda en las propiedades
            b = re.sub(r'\(property "%s" "(?:[^"\\]|\\.)*"' % re.escape(k), lambda m: f'(property "{k}" "{v}"', b, count=1)
    return b.replace(f'(symbol "{name}"', f'(symbol "{q}"', 1)
def expande(num):
    """KiCad 10 apila pads como [1,15,38-39]."""
    if not num.startswith("["): return [num]
    out = []
    for x in num[1:-1].split(","):
        a, _, z = x.partition("-"); out += [str(i) for i in range(int(a), int(z) + 1)] if z else [a]
    return out
PIN = re.compile(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(name "([^"]*)".*?\(number "([^"]*)"', re.S)
def pines(q): return [(t, float(x), float(y), int(a), n, num) for t, x, y, a, n, num in PIN.findall(simbolo(q))]

G = 1.27
def snap(v): return round(round(v / G) * G, 4)
ANG = {0: 180, 180: 0, 90: 270, 270: 90}   # angulo del pin -> angulo de la etiqueta
def ef(s=1.27, extra=""): return f"(effects (font (size {s} {s})){extra})"

def main():
    usados = sorted({c["sym"] for c in CIRCUITO.values()} | {"power:PWR_FLAG"})
    cuerpo = []; W = 560.0; y = 30.0
    def poner(ref, c, X, Y):
        pp = pines(c["sym"]); cubiertos = set(); vistos = {}
        for t, px, py, a, n, num in pp:
            for k in expande(num):
                assert k in c["pads"], f"{ref}: el pin {k} ({n}) del simbolo no tiene red ni NC"
                cubiertos.add(k)
                net = c["pads"][k]; pos = (round(X + px, 4), round(Y - py, 4))
                if pos in vistos: assert vistos[pos] == net, (ref, k, net, vistos[pos]); continue
                vistos[pos] = net
                if net is None:
                    if t != "no_connect": cuerpo.append(f'(no_connect (at {pos[0]} {pos[1]}) (uuid "{uid(ref,k,"nc")}"))')
                else:
                    j = "right" if ANG[a] in (180, 270) else "left"
                    cuerpo.append(f'(global_label "{net}" (shape passive) (at {pos[0]} {pos[1]} {ANG[a]}) {ef(1.0, f" (justify {j})")} (uuid "{uid(ref,k,"lbl")}"))')
        assert cubiertos == set(c["pads"]), f"{ref}: pads que el simbolo no tiene: {set(c['pads']) - cubiertos}"
        ys = [p[2] for p in pp]; top = Y - max(ys) - 5.08; bot = Y - min(ys) + 5.08
        pr = [("Reference", ref, X, top - 2, ""), ("Value", c["val"], X, top, ""), ("Footprint", c["fp"], X, bot, " (hide yes)"),
              ("Datasheet", "", X, bot, " (hide yes)"), ("LCSC", c["lcsc"], X, bot, " (hide yes)")]
        s = [f'(symbol (lib_id "{c["sym"]}") (at {X} {Y} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if ref[:2] in ("MH","#F") else "yes"}) (on_board {"no" if ref[0]=="#" else "yes"}) (dnp no) (uuid "{uid(ref)}")']
        for k, v, a, b, h in pr: s.append(f'(property "{k}" "{v}" (at {round(a,3)} {round(b,3)} 0){h} {ef()})')
        for *_, num in pp: s.append(f'(pin "{num}" (uuid "{uid(ref,num)}"))')
        s.append(f'(instances (project "portero-bot-v3" (path "/{ROOTID}" (reference "{ref}") (unit 1)))))')
        cuerpo.append("\n".join(s))
    def caja(c):
        pp = pines(c["sym"]); izq = der = arr = aba = 5.0
        for t, px, py, a, n, num in pp:
            l = max([len(c["pads"].get(k) or "") for k in expande(num)]) * 0.95 + 4
            izq = max(izq, -px + (l if a == 0 else 2)); der = max(der, px + (l if a == 180 else 2))
            arr = max(arr, py + (l if a == 270 else 2)); aba = max(aba, -py + (l if a == 90 else 2))
        return izq, der, arr + 8, aba
    for nombre, refs in list(BLOQUE.items()) + [("BANDERAS DE ENERGIA (ERC)", None)]:
        cuerpo.append(f'(text "{nombre}" (exclude_from_sim no) (at 20 {round(y,2)} 0) {ef(3, " (justify left)")} (uuid "{uid("t",nombre)}"))')
        y += 8; x = 20.0; alto = 0
        items = [(r, CIRCUITO[r]) for r in refs] if refs else [(f"#FLG{i+1}", dict(sym="power:PWR_FLAG", val="PWR_FLAG", fp="", lcsc="", pads={"1": n})) for i, n in enumerate(FLAGS)]
        for r, c in items:
            l, d, a, b = caja(c)
            if x + l + d > W: x = 20.0; y += alto + 4; alto = 0
            poner(r, c, snap(x + l), snap(y + a)); x += l + d + 3; alto = max(alto, a + b)
        y += alto + 12
    doc = ['(kicad_sch (version 20250610) (generator "portero_v3") (generator_version "10.0")', f'(uuid "{ROOTID}")', f'(paper "User" {W+30:.0f} {y+20:.0f})',
           '(title_block (title "Portero Bot V3") (rev "3.0") (comment 1 "Generado por scripts/31_gen_schematic_v3.py"))', "(lib_symbols"]
    doc += [simbolo(q) for q in usados] + [")"] + cuerpo + ['(sheet_instances (path "/" (page "1")))', "(embedded_fonts no)", ")"]
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(doc) + "\n")
    print(f"OK {len(CIRCUITO)} piezas -> {OUT}")

if __name__ == "__main__": main()
