#!/usr/bin/env bash
# Assemble les images capturees en rushes tout-image-cle, prets pour HyperFrames.
# Tout-image-cle (-g 1) parce que le rendu cherche une image precise dans le
# fichier : sans cela, il tombe sur l'image-cle precedente.
set -euo pipefail
F="${1:-capture/frames}"          # dossier des captures
A="${2:-assets}"                  # dossier des rushes
mkdir -p "$A"

enc() {   # enc <dossier> <nom> [filtre supplementaire]
  ffmpeg -y -loglevel error -framerate 30 -i "$F/$1/%04d.png" \
    -vf "${3:-}${3:+,}scale=1920:1080:flags=lanczos" \
    -c:v libx264 -preset slow -crf 14 -g 1 -keyint_min 1 -sc_threshold 0 \
    -pix_fmt yuv420p -an "$A/$2.mp4"
  echo "  $2.mp4"
}
still() { ffmpeg -y -loglevel error -i "$2" -vf "${3:-}${3:+,}scale=1920:1080:flags=lanczos" "$A/$1.png"; echo "  $1.png"; }

enc intro intro
enc hex   hex
enc alps  alps
enc drom  drom
# L'almanach est une fenetre centree : on recadre dessus dans l'image 4K
# d'origine, ce qui la remplit sans rien perdre en nettete.
enc eco eco "crop=2000:1125:921:480"

still national   "$F/intro/0000.png"
still intro_fin  "$F/intro/0119.png"
still eco_fin    "$F/eco/0119.png" "crop=2000:1125:921:480"
for n in lens-relief lens-densite lens-niveau_vie lens-t2_2022 lens-vignoble lens-emploi_dens ville dept eco_carte; do
  still "$n" "$F/$n.png"
done
echo "rushes prets dans $A"
