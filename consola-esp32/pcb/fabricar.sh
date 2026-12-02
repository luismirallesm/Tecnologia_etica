#!/usr/bin/env bash
# Genera los archivos de fabricación (Gerber + taladros) listos para PCBWay/JLCPCB.
set -euo pipefail
cd "$(dirname "$0")"
PCB=consola_ruteada.kicad_pcb
rm -rf gerber && mkdir -p gerber
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --no-x2 -o gerber/ "$PCB"
kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 \
    -o gerber/ "$PCB"
rm -f consola_gerber.zip
(cd gerber && zip -q ../consola_gerber.zip *)
echo "Listo: $(pwd)/consola_gerber.zip"
