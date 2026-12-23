#!/usr/bin/env bash
# Regenera la placa V3 desde el esquematico. Uso (Git Bash, en la raiz del repo): scripts/v3_placa.sh TRABAJO [rutear]
# Sin "rutear" reutiliza kicad/portero-bot-v3.ses (freerouting no repite el mismo resultado; si cambia la colocacion hay que rutear).
# El resultado queda en TRABAJO/final/; copiarlo a kicad/ solo si el DRC y 36_check salen limpios.
set -e
K="/c/Program Files/KiCad/10.0/bin"; T="$1"; mkdir -p "$T/final"; N=portero-bot-v3
for e in pro dru sch; do cp "kicad/$N.kicad_$e" "$T/"; cp "kicad/$N.kicad_$e" "$T/final/"; done
"$K/python.exe" scripts/33_gen_board_v3.py "$T/$N.kicad_pcb"; cp "kicad/$N.kicad_pro" "$T/"
cp "kicad/$N.ses" "$T/ruta.ses"
if [ "$2" = rutear ]; then
  "$K/python.exe" scripts/34_route_v3.py dsn "$T/$N.kicad_pcb" "$T/ruta.dsn"
  "/c/Program Files/Eclipse Adoptium/jre-25.0.3.9-hotspot/bin/java.exe" -Djava.awt.headless=true -jar "$USERPROFILE/OneDrive/Documentos/KiCad/10.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-2.2.4.jar" -de "$T/ruta.dsn" -do "$T/ruta.ses" -mp 10 --gui.enabled=false
fi
"$K/python.exe" scripts/34_route_v3.py ses "$T/$N.kicad_pcb" "$T/ruta.ses" "$T/ruteada.kicad_pcb"
"$K/python.exe" scripts/35_silk_v3.py "$T/ruteada.kicad_pcb" "$T/final/$N.kicad_pcb"
"$K/kicad-cli.exe" pcb drc --refill-zones --schematic-parity --severity-all -o "$T/final/drc.txt" "$T/final/$N.kicad_pcb"
"$K/python.exe" scripts/36_check_board_v3.py "$T/final/$N.kicad_pcb"
