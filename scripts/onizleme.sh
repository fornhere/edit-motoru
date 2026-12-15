#!/usr/bin/env bash
# onizleme.sh — kullanıcıya gidecek TELEFONDA AÇILAN önizleme: H.264 Main, yuv420p, stereo AAC 44,1 kHz, faststart, ≤ 30 MiB.
#
#   onizleme.sh <girdi> <cikti.mp4> [bas_sn] [sure_sn] [genislik=1280] [fps=30]
#
# Bit hızı süreye göre seçilir (30 MiB'a %92 pay); yetmiyorsa genişlik 960'a iner. Kullanıcıya DURAĞAN KARE değil bu gider
# (hareket kararı hareketli örnekle verilir). Ses yoksa sessiz stereo iz eklenir (bazı telefon oynatıcıları sessiz dosyada takılıyor).
set -euo pipefail
GIR=${1:?girdi}; OUT=${2:?cikti.mp4}; BAS=${3:-0}; SURE=${4:-}; GEN=${5:-1280}; FPS=${6:-30}
TOP=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$GIR")
D=$(python3 -c "b=float('$BAS'); s='$SURE'; t=float('$TOP'); print(round(min(float(s), t-b) if s else t-b, 3))")
VK=$(python3 -c "print(max(150, int((30*1024*1024*8*0.92/$D - 128000)/1000)))")   # kbit/s
[ "$VK" -lt 900 ] && GEN=960
[ "$VK" -gt 6000 ] && VK=6000
SES=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$GIR" | head -1)
if [ -n "$SES" ]; then AIN=(); AMAP=(-map 0:a:0); else AIN=(-f lavfi -t "$D" -i anullsrc=r=44100:cl=stereo); AMAP=(-map 1:a); fi
ffmpeg -hide_banner -v error -y -threads 4 -ss "$BAS" -t "$D" -i "$GIR" "${AIN[@]}" -map 0:v:0 "${AMAP[@]}" \
  -vf "scale=${GEN}:-2:flags=lanczos,fps=${FPS},format=yuv420p" -c:v libx264 -profile:v main -preset medium \
  -b:v ${VK}k -maxrate $((VK*3/2))k -bufsize $((VK*2))k -c:a aac -b:a 128k -ac 2 -ar 44100 -movflags +faststart -shortest "$OUT"
B=$(stat -c %s "$OUT")
echo "önizleme: $OUT  $(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,width,height,pix_fmt,r_frame_rate -of csv=p=0 "$OUT")  $(python3 -c "print(round($B/1048576,1))") MiB, $D sn"
[ "$B" -le $((30*1024*1024)) ] || { echo "UYARI: 30 MiB üstü"; exit 1; }
