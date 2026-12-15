#!/usr/bin/env bash
# Geri uyumluluk. Klip işlemleri yerel, sor komutu yalnız Astra'ya gider.
# sor <istem.txt> <yanit.md> | yavas | yanyana | izleme
set -euo pipefail
FONT=${EDIT_FONT:-DejaVuSans.ttf}
et(){ echo "drawtext=fontfile=$FONT:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.55:x=10:y=10:text='$1'"; }
case "${1:-}" in
  sor) exec python3 "$(dirname "$(realpath "$0")")/astra.py" "$@" ;;
  yavas)
    V=${2:?}; B=${3:?}; S=${4:?}; O=${5:?}; K=${6:-10}
    ffmpeg -hide_banner -v error -y -threads 4 -ss "$B" -t "$S" -i "$V" -an -vf "scale=1280:-2:flags=area,setpts=${K}*PTS,fps=30,$(et "${K}x YAVAS  t0=${B}s")" \
      -c:v libx264 -crf 20 -preset fast -pix_fmt yuv420p -movflags +faststart "$O"
    echo "yavaş: $O ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$O") sn)" ;;
  yanyana)
    U=${2:?}; UB=${3:?}; A=${4:?}; AB=${5:?}; S=${6:?}; O=${7:?}; K=${8:-10}; G=${9:-1280}
    ffmpeg -hide_banner -v error -y -threads 4 -ss "$UB" -t "$S" -i "$U" -ss "$AB" -t "$S" -i "$A" -an -filter_complex \
      "[0:v]fps=60,scale=${G}:-2:flags=area,setsar=1,$(et "REFERANS")[u];[1:v]fps=60,scale=${G}:-2:flags=area,setsar=1,$(et "BIZIM")[a];\
[u][a]vstack=2,setpts=${K}*PTS,fps=30" -c:v libx264 -crf 20 -preset fast -pix_fmt yuv420p -movflags +faststart "$O"
    echo "yan yana (üst ref / alt biz, ${K}x): $O ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$O") sn)" ;;
  izleme)
    V=${2:?}; B=${3:?}; S=${4:?}; O=${5:?}
    ffmpeg -hide_banner -v error -y -threads 4 -ss "$B" -t "$S" -i "$V" -vf "scale=1280:-2:flags=area,fps=30" -c:v libx264 -crf 28 -preset fast \
      -c:a aac -b:a 96k -ac 2 -movflags +faststart "$O"
    echo "izleme klibi: $O" ;;
  *) sed -n 2,3p "$0"; exit 1 ;;
esac
