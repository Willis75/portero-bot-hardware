# Portero Bot V3: ficha de la placa y cómo pedirla

**Estado (2026-12-23): diseño terminado, compra en pausa.** Nada pagado, ninguna placa fabricada, nada probado en hardware.
La V2 **no se fabrica**. Fuentes de cada dato y revisiones: [`../v3-piezas-y-fuentes.md`](../v3-piezas-y-fuentes.md).

## Qué hay guardado
| Qué | Dónde |
|---|---|
| Esquemático y placa de KiCad 10 | `kicad/portero-bot-v3.*` (salen de `scripts/31_` a `35_`, no se editan a mano) |
| Esquemático y capas en PDF | `docs/v3/portero-bot-v3-esquematico.pdf`, `portero-bot-v3-capas.pdf` |
| Modelo 3D para el gabinete | `docs/v3/portero-bot-v3.step` (**faltan J2, J3, J4–J6, J8, F1, SW1 y SW2**: KiCad no trae su modelo) |
| Vistas 3D | `docs/v3/v3-*.png` (`scripts/39_vistas_v3.py`; conectores, botones y fusible son aproximados) |
| Archivos para fabricar | `fabricacion-v3/`: zip de Gerbers del panel, BOM y CPL (`scripts/37_` y `38_`) |
| Programa | `firmware/` (compila; sin probar en hardware) |

## Datos principales
- 100 × 100 mm, 2 capas, 1.6 mm, 105 referencias (101 piezas a montar y 4 barrenos).
- Entrada: barril 9–24 V CC, centro positivo. 5 V 2 A (PS1) y 3.3 V (U4). Con solo USB funciona la lógica, no los relevadores.
- ESP32-WROOM-32E-N16, Ethernet W5500 y WiFi. Carga inicial por micro USB; después, por red.

| Relevador | Bornera | Uso | GPIO | Pulso |
|---|---|---|---|---|
| K1 | J4 (COM, NO) | Entrada | 32 | 2 s |
| K2 | J5 (COM, NO) | Salida | 33 | 2 s |
| K3 | J6 (COM, NO) | Peatonal | 25 | 5 s |
| K4 | J8 (COM, NO, NC) | Reserva, sin ruta en la API | 13 | — |

**Contactos: solo hasta 24 V.** Nunca 127/220 V.

## Medidas para el gabinete
Milímetros desde la esquina superior izquierda, vista por arriba.
- Barrenos M3 (Ø3.2): (4, 4), (96, 4), (4, 96), (96, 96).
- Lado izquierdo, centro de cada bornera en Y: J4 19, J5 36, J6 53, J8 71.
- Lado derecho, centro en Y: red J2 32, corriente J1 55, USB J3 78.
- Pieza más alta: PS1, 17.5 mm sobre la placa. Relevadores, 15.6 mm (modelo 3D).
- Antena del ESP32 en el borde superior: gabinete de **plástico**, sin metal cerca. Sugerido por dentro: ~180 × 130 × 50 mm.

## Cómo pedirla en JLCPCB desde cero
El carrito y el borrador pueden caducar; con estos pasos no hacen falta.
1. Subir `fabricacion-v3/portero-bot-v3-panel-gerbers.zip`. Debe leer 2 capas y 100 × 114 mm (la placa más dos tiras de ensamble).
2. 5 placas, 1.6 mm, verde. Acabado: la cotización quedó en OSP; alcanza para armar las 2. Si las otras 3 se van a guardar mucho tiempo, cotizar HASL sin plomo o ENIG.
3. Activar el ensamble: **Standard**, cara superior, **2 piezas**, y **«Edge Rails/Fiducials: Added by Customer»**. Con «Added by JLCPCB» sus tiras topan con J1, J2 y J3.
4. Subir `portero-bot-v3-BOM.csv` y `portero-bot-v3-CPL.csv`.
5. JLCPCB cambia **U3** a C7464026 y desmarca **J3**: volver a elegir **C84681** y marcar J3 (C132563).
6. Deben quedar **41 de 41** líneas confirmadas. Si falta existencia, no aceptar un sustituto sin comparar hoja de datos y huella; los más delicados son PS1, J1, J2, F1 y K1–K4.
7. Revisar la colocación en la vista previa: pata 1 de los chips, diodos y LED. LED2, LED3, LED4 y LED6 van al revés que LED1 y LED5 a propósito.
8. Aduana usada: «Circuit Control», 853890.

**Precio del 2026-12-23, solo como referencia (cambia con existencias y envío):** 2 armadas 149.29 USD + DHL 35.61 = **184.90 USD**, sin impuestos de importación.
5 armadas: 211.13 USD sin envío.

## Antes de pagar
- Volver a revisar existencias y precio.
- Decidir si se aplican las mejoras opcionales; después de fabricar ya no se puede: reinicio automático por USB (DTR/RTS de U3), 10 kΩ base-emisor en Q1–Q4, C10 más cerca de U2 y evitar el choque de TXD entre U3 y J7.
  Cambiar algo obliga a regenerar (`scripts/v3_placa.sh`, `37_`, `39_`, PDF y STEP) y repetir las comprobaciones.

## Al recibirlas
1. 🔴 Sin energía y sin conectar portones, con multímetro: **COM–NO de K1–K4 sin continuidad**; en J8, **COM–NC con continuidad**. Si sale al revés, **no instalar**.
   NO/NC se dedujo de relevadores equivalentes; no se ha medido uno.
2. Alimentar y medir 5 V y 3.3 V antes de cargar el programa.
3. Cargar el programa (`firmware/README.md`): BOOT y RESET se pulsan a mano.
4. Probar en banco red, WiFi, actualización por red y los cuatro relevadores (K4 debe quedar apagado).
5. Adaptar el bot: la API responde al **iniciar** el pulso y da 429 durante 4 s (vehicular) o 7 s (peatonal).

## Repetir los PDF y el STEP
```bash
K="/c/Program Files/KiCad/10.0/bin/kicad-cli"
"$K" sch export pdf -o docs/v3/portero-bot-v3-esquematico.pdf kicad/portero-bot-v3.kicad_sch
"$K" pcb export pdf --mode-multipage -l F.Cu,B.Cu,F.Silkscreen,F.Fab --common-layers Edge.Cuts -o docs/v3/portero-bot-v3-capas.pdf kicad/portero-bot-v3.kicad_pcb
"$K" pcb export step --subst-models -f -o docs/v3/portero-bot-v3.step kicad/portero-bot-v3.kicad_pcb
```
