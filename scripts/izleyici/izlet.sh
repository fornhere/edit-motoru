#!/usr/bin/env bash
# izlet.sh <video> <A|B|kimlik.txt> <çapa anları> <dizin> <etiket> [--yalniz-hazirla]
set -euo pipefail
[[ $# -eq 5 || ( $# -eq 6 && $6 == --yalniz-hazirla ) ]] || { echo "Beklenen: video kimlik çapalar dizin etiket [--yalniz-hazirla]" >&2; exit 2; }
K=$(dirname "$(realpath "$0")")
V=$(realpath -e "$1")
KIM=$2
case "$KIM" in A) KIM="$K/kimlik/A-yeni-dalmis.txt" ;; B) KIM="$K/kimlik/B-kullanan.txt" ;; esac
[[ -s "$KIM" && -s "$V" && -n $5 && $5 != */* ]] || { echo "Kimlik, video veya etiket geçersiz." >&2; exit 2; }
mkdir -p "$4"
P="$(realpath "$4")/$5"
exec 9>"$P.kilit"
flock -n 9 || { echo "Bu etiket çalışıyor." >&2; exit 2; }
[[ ! -e $P.md && ! -e $P.bitti ]] || { echo "Etiket kullanılmış. Yeni etiket seç." >&2; exit 2; }
# Dosya adından önbellek türetme. Ses ve görüntü özgün teslimde kalsın.
if [[ ${6:-} != --yalniz-hazirla ]]; then
  trap 'echo "$?" > "$P.bitti"' EXIT
fi
SN=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
python3 - "$K/${SABLON:-istem-sablon.txt}" "$V" "$SN" "$KIM" "$3" "$P.istem.txt" <<'PY'
from pathlib import Path
import sys
template, video, seconds, identity, anchors, target = sys.argv[1:]
duration = float(seconds)
if duration <= 0:
    sys.exit("Video boş.")
for item in anchors.split(","):
    parts = item.strip().split(":")
    if len(parts) != 2 or not all(s.isdigit() for s in parts):
        sys.exit("Çapaları dd:ss, dd:ss biçiminde ver.")
    minutes, sec = map(int, parts)
    if sec >= 60 or minutes*60 + sec >= duration:
        sys.exit("Çapa klip dışında.")
text = Path(template).read_text().replace("@VIDEO@", video).replace("@SURE@", f"{duration:.3f} sn")
text = text.replace("@KIMLIK@", Path(identity).read_text().strip()).replace("@CAPA@", anchors)
Path(target).write_text(text)
PY
if [[ ${6:-} == --yalniz-hazirla ]]; then
  echo "$P.istem.txt"
  exit 0
fi
python3 "$K/../astra.py" sor "$P.istem.txt" "$P.md" > "$P.kos.log" 2>&1
