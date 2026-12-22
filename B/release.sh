#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
out=${1:?supply fresh absolute output directory}
mkdir "$out"
kicad-cli version > "$out/version.txt"
kicad-cli sch erc --exit-code-violations -o "$out/ERC.txt" Noel.kicad_sch
kicad-cli sch export pdf -o "$out/Noel.pdf" Noel.kicad_sch
kicad-cli sch export netlist -o "$out/Noel.net" Noel.kicad_sch
ngspice -b blink.cir > "$out/simulation.txt"
for name in Noel Solstice; do
 board=$name.kicad_pcb
 layers=F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts
 opts=()
 if [[ $name = Noel ]]; then
   layers=$layers,In1.Cu,In2.Cu,F.Paste
   opts=(--schematic-parity)
 fi
 kicad-cli pcb drc --all-track-errors --exit-code-violations "${opts[@]}" -o "$out/$name-drc.txt" "$board"
 fab=$out/$name-B
 mkdir "$fab"
 kicad-cli pcb export gerbers --no-protel-ext -l "$layers" -o "$fab/" "$board"
 kicad-cli pcb export drill --excellon-separate-th -o "$fab/" "$board"
 kicad-cli pcb render --width 750 --height 2100 -o "$out/$name.png" "$board"
done
python3 verify.py "$out" > "$out/checks.txt"
