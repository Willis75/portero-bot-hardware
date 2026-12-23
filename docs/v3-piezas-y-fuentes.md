# V3 — piezas, pines y de dónde sale cada dato

Investigado el 2026-12-23. «Leído» = visto en la hoja de datos o en la ficha de JLCPCB; «KiCad» = solo símbolo oficial de KiCad 10.

## Fallas de la V2 encontradas en esta revisión (además de los relevadores)
- **F1:** C315895 es Littelfuse 1206L150/**12**SLYR, máx. **12 V** (leído). La entrada admite hasta 24 V. No es el 0ZCC0150BF2C rotulado.
- **CH340C a 5 V:** su TXD entrega nivel de 5 V al RX del ESP32 (3.3 V). V3 estaba sin conectar. En V3: VCC y V3 a 3V3 (hoja CH340, modo 3.3 V).
- **Cristal:** NX3225GA CL = **8 pF** (leído) con capacitores de 22 pF. En V3: 10 pF (C1634).
- **W5500:** faltaban 49.9 Ω ×4, 6.8 nF ×2 en RX, 10 Ω + 22 nF en TCT, 10 nF en RCT, 1 MΩ del cristal y ferrita 3V3A. Fuente: WIZnet `w5500_sch_v110_use_mag_.pdf`.
- **SW1/SW2:** C318884 es XKB TS-1187A-B-A-B de 5.1 mm (leído), no KH-6X6X5H-STM. Huella: `SW_Push_1P1T_XKB_TS-1187A`.
- **VBUS** del USB estaba unido directo al riel de 5 V.

## Pines
| Pieza | Pines | Fuente |
|---|---|---|
| ESP32-WROOM-32E | IO13 = 16, IO32 = 8, IO33 = 9, IO25 = 10, IO26 = 11, IO27 = 12 | Leído (Espressif) |
| W5500 | 1 TXN, 2 TXP, 5 RXN, 6 RXP, 25 LINKLED, 27 ACTLED, 30 XI, 31 XO | Leído (WIZnet) |
| HR911105A | 1 TD+, 2 TD−, 3 RD+, 4 TCT, 5 RCT, 6 RD−, 7 NC, 8 chasis; LED: 9 y 12 ánodo, 10 y 11 cátodo | KiCad + esquema independiente (mikrocontroller.net 686538). Hoja del fabricante sin conseguir; la del HR911103A NO aplica |
| SRD-05VDC-SL-C | 1 COM, 2 y 5 bobina, 3 NO, 4 NC; bobina 71.4 mA | Hoja Songle: COM y bobina coinciden con la huella. NO/NC: KiCad; confirmar con multímetro |
| CH340C | 1 GND, 2 TXD, 3 RXD, 4 V3, 5 UD+, 6 UD−, 16 VCC | KiCad |
| TLV1117LV33 | 1 GND, 2 y aleta OUT, 3 IN; entrada máx. 5.5 V (6 V absoluto) | Leído (TI) |

## Códigos leídos en JLCPCB
C23185 49.9 Ω · C22859 10 Ω · C21122 22 nF · C1631 6.8 nF · C22935 1 MΩ · C15850 10 µF 25 V 0805 · C14709 ferrita BLM18PG121SN1D ·
C23138 330 Ω · C21190 1 kΩ · C1634 10 pF · C57112 10 nF · C19666 4.7 µF · C13585 10 µF 50 V 1206 · C2286 LED rojo · C15578 TLV1117LV33DCYR ·
C132563 Amphenol 10118194-0001LF · C474882 KF301-5.0-3P · C8678 SS34 40 V · C148223 SMAJ24CA (recorta a 38.9 V)

## Decisiones de circuito V3 (aprobadas en lo general por Wumniam el 2026-12-23)
- **PS1:** MORNSUN **K7805-2000R3**, 8–36 V → 5 V 2 A, SIP-3 (1 Vin, 2 GND, 3 +Vo), 11.5 × 9 × 17.5 mm; pide 22 µF/50 V a la entrada y 22 µF a la salida,
  más electrolítico si Vin > 30 V (leído en su hoja). Sin código LCSC confirmado: C427901 (AIPULNION, 7–18 V) **no sirve** y C2931187 (DEXU) es otro diseño, hoja sin leer.
- **U4:** TLV1117LV33 en vez de AMS1117: es estable con cerámicos. Se alimenta por diodos desde los 5 V del módulo **o** desde el USB
  (red `LDO_IN`, SS34 en cada uno). Con solo USB funciona la lógica, NO los relevadores, y nada regresa corriente a la PC.
- **F1:** SMD1812P110TF/33, **C495358**, 1.1 A, 33 V, huella 1812 (dato de búsqueda en LCSC/JLCPCB).
- **Entrada:** 2 × C13585 (10 µF 50 V) + electrolítico 100 µF 50 V D8×10.2 **C72480** (dato de búsqueda) para amortiguar el enchufado.
  El SMAJ24CA recorta a 38.9 V y el módulo admite 36 V: margen corto en transitorios fuertes.
- **Relevadores:** LED del optoacoplador con 330 Ω (6 mA) en vez de 1 kΩ, porque la ficha del PC817C se contradice en CTR (100 % o 200 % mín.).
  LED indicador de 1 kΩ en paralelo con cada bobina. K4 en GPIO13 (pad 16), bornera J8 de 3: COM, NO, NC. Solo ≤ 24 V.
- **LED del RJ45:** 330 Ω a LINKLED y ACTLED (activos en bajo).
- **ERC:** una excepción registrada en `portero-bot-v3.kicad_pro`: V3 del CH340C unido a 3V3, como pide su hoja a 3.3 V.
- **GPIO13 al reiniciar:** entrada con pull-down interno (tabla IO_MUX del ESP32, texto extraído); el optoacoplador queda apagado.

## Trampas del generador
- V3: `scripts/31_gen_schematic_v3.py` (circuito) y `scripts/32_check_v3.py` (comprobación por función, escrita aparte). El 30 es solo de la V2 y escribe sobre `portero-bot-v2.kicad_sch`.
- Descarta en silencio las referencias que falten en `master.json`. Partir de las redes de la PLACA, no de `data/`.
- El ERC con símbolos «caja» casi no prueba nada: comparar `kicad-cli sch export netlist` contra la tabla pad–red prevista.

## Segunda revisión (2026-12-23)
- **D3–D6:** C8598 es B5819W en **SOD-123** (leído en JLCPCB); la V2 usaba huella SOD-323. Corregido en V3.
- **RCT (J2.5):** visto ampliado en la referencia WIZnet: va al nodo 49.9 Ω + 49.9 Ω + 10 nF, como está en V3. TCT va a 10 Ω + 22 nF.
- **GPIO13:** visto en la tabla IO_MUX: al reiniciar oe=0, ie=0; después oe=0, ie=1, pull-down.
- Leídos en JLCPCB/LCSC y correctos: C2289, C14663, C15849, C22865, C124378, C84681, C32843, C495358, C72480, C474881.
- **Sin verificar:** código de compra de PS1; hoja del fabricante del HR911105A; huella MX126 contra bornera KF301; huella R-78B-2.0 contra K7805-2000R3; existencias.
- La excepción del ERC depende de la posición de U3 y U4 en la hoja: si el dibujo cambia, `32_check_v3.py` la marcará.

## Piezas contra huella (2026-12-23, dibujos del fabricante leídos)
- **PS1:** YLPTEC K7805-2000R3 = **C18212380** (679 disponibles, 3.08 USD el 2026-12-23), mismas cotas y patas que la MORNSUN C970791, que JLCPCB retiró de su ensamble. 1 Vin, 2 GND, 3 +Vo; paso 2.54, barreno 1.2, cuerpo 11.5 × 9.0
  centrado en el pin 2, fila de patas a 2.15 mm del borde cercano. La huella R-78B-2.0 coincide (2.0 y 8.5 de fondo): el cuerpo real sale 0.15 y 0.35 mm más, sin choques.
- **Borneras KF301-5.0:** paso 5.0, pata Ø1.0 (barreno pedido 1.2, huella 1.3), fondo 7.6: 3.6 mm al frente (entrada de cable) y 4.0 atrás. La huella MX126 (3.8 y 4.0) sirve.
- **HR911105A:** pines y LED iguales a los de V3 (1 TD+, 2 TD−, 3 RD+, 4 y 5 tomas centrales, 6 RD−, 12 ánodo y 11 cátodo del amarillo); cotas 21.30 × 16.04, 10.90, 3.05 y 4.90 iguales a la huella.
- Esto reemplaza lo marcado arriba como «sin verificar» para estas tres piezas.
- **J1:** XKB DC-005-5A-2.0 = **C381116**, 5 A; 24 V según JLCPCB y 57 V según su dibujo (se toma 24 V). Reemplaza a C431533 (12 V, 0.5 A). Ranuras del dibujo a 5.9, 3.0 y 4.7 mm
  contra 6.0, 3.0 y 4.7 de la huella; ranura pedida 1.0 × 3.5 contra 1.0 × 3.0, con pata de 2.5 ± 0.15: entra.
- **C16, C17, C20, C21:** HRE CGA1210X5R107M160RT = **C6120014**, 100 µF 16 V X5R 1210 (la C2840614 no tenía existencias).
- **U3:** C84681 tiene existencias, pero JLCPCB pone solo la C7464026: elegirla a mano cada vez que se suba el BOM. **J3** se palomea a mano (pieza «difícil», posible cargo extra).

## Antes de pedir en JLCPCB (visto en su vista previa, 2026-12-23)
- **Giros del CPL: corregidos** con la tabla `GIRO` de `scripts/37_fab_v3.py` (U1, U2, U3 e ISO1–ISO4 −90°, U4 180°, J7 90°). Comprobado en su vista previa 2D: pata 1 de todos los chips, diodos, LED, C26 y Y1; por la cara de abajo, K1–K4, Q1–Q4, J1, J2, PS1 y borneras caen en sus agujeros. Si cambia un código LCSC, volver a mirarlo.
- LED2, LED3, LED4 y LED6 llevan el ánodo hacia abajo; LED1 y LED5, hacia arriba. Es a propósito.
- **Al procesar el BOM, JLCPCB cambia U3 a C7464026 y desmarca J3:** volver a elegir C84681 y marcar J3 antes de seguir.
- **Rieles: propios, arriba y abajo** (`scripts/38_panel_v3.py`, lo llama `37`): dos de 5 mm con ranura de 2 mm y 7 pestañas perforadas; panel 100 × 114, la placa sigue en 100 × 100. En JLCPCB elegir **«Edge Rails/Fiducials: Added by Customer»**; si se deja «Added by JLCPCB» agrega otras dos a los lados (110 × 114) y topan con J1, J2 y J3. Subir `portero-bot-v3-panel-gerbers.zip`. El DRC del panel da 20 avisos esperados (perforaciones sin cobre dentro de la zona de antena de U1) además de los 3 conocidos.
- **Cotización con el panel (2026-12-23, 5 placas, Standard, sin envío ni impuestos): 2 armadas 149.29 USD, 5 armadas 211.13 USD.** Colocación sobre el panel revisada. El borrador `portero-bot-v3-panel-gerbers` quedó en **2 armadas** (149.29 USD, 1.32 kg, 41 de 41 piezas). Pasado al carrito, sin pagar: 184.90 USD con DHL (35.61). Acabado OSP: las 3 placas sin armar se oxidan si se guardan mucho. Sin impuestos de importación.
- U1 y C26 obligan a ensamble Standard.

## Revisión final antes de pedir (2026-12-23)
- 🟡 **NO y NC de K1–K4: respaldado por fuentes, falta medirlo.** Songle dibuja cerrado en reposo el contacto inferior derecho (COM a la izquierda), sin decir desde qué cara. Dos relevadores con la misma disposición de patas (2 / 12.2 / 12 mm) traen el mismo dibujo rotulado «Bottom view»: Hongfa JQC-3FF (hoja, p. 48) y Omron G5LE-1 (hoja, p. 3). Así, NC = pad 4 y NO = pad 3, como en el diseño y en la huella SRD de KiCad. Es inferencia por equivalentes, no medición del Songle. **Al recibir, antes de conectar un portón:** sin energía, COM–NO de las borneras de K1–K4 debe dar abierto; en J8, COM–NC debe dar continuidad. Si sale al revés, no instalar.
- Repetido: ERC 0, 434 comprobaciones del circuito sin fallas, DRC 0 errores y los 3 avisos conocidos, 0 sin conectar, paridad 0, `36_` sin fallas. Pads de la placa = circuito. Panel = placa (piezas, redes y 968 pistas y vías). BOM y CPL con las 101 piezas; el zip coincide con `gerbers/`.
- PS1: la MORNSUN equivalente admite 1000 µF a la salida; hay 200 µF nominales.
- Mejoras opcionales, no impiden pedir: (1) U3 siempre está alimentado, así que su TXD choca con un adaptador conectado a RX de J7: usar el USB, o J7 solo para leer; (2) C10 queda a 8.8 mm de la pata 28 de U2.
- Q1–Q4 (C8327, S8050): 1 emisor, 2 base, 3 colector, leído en su hoja; coincide con la huella.
- Más mejoras opcionales: (3) DTR/RTS de U3 sin conectar, cada carga por USB pide BOOT y RESET a mano; (4) sin resistencia base-emisor (10 kΩ es lo habitual) en Q1–Q4.
- Sin verificar: funcionamiento en hardware y existencias del día del pedido.
