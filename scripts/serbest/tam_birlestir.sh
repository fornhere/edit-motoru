#!/bin/bash
# Tam video birleştirme: bölüm videoları + ses + sol alt künye + dört ölçüm.
# Kullanım: tam_birlestir.sh <bolumler.json> <ses.wav> <cikti_dizini> <etiket>
#   bolumler.json: {"fps":30, "ekranda_yok":[…], "bolumler":[{"ad","video","atif","kare"}, …]}  (kare = sözleşmedeki kare sayısı)
#   ses.wav: konuşma ya da hazır miks (video boyunca tek dosya)
# Çıktı: <dizin>/tam-<etiket>-1080p.mp4, olcum-<etiket>.txt, kunye-<etiket>/ ve telefon için ≤30 MiB izleme parçaları.
# Dersler (16 Kasım 2026): concat DEMUXER kullanılmaz (bölümlerin zaman tabanı farklıysa video donar; hata vermez) → concat süzgeci.
# Düşük kaliteli kodlama kendi başına durgun kare üretir → crf 15. Ölçümler hedef değil göstergedir; işaretlere gözle bakılır.
set -eu
B=$(readlink -f "$1"); SES=$(readlink -f "$2"); T=$(readlink -f "$3"); E=${4:-v1}
[[ "$E" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
[[ ! -e "$T/tam-$E-1080p.mp4" ]] || { echo "Yeni bir etiket seçin." >&2; exit 2; }
BURASI=$(dirname "$(readlink -f "$0")"); PY=${PY:-python3}
mkdir -p "$T"; rm -f "$T/tam-$E.bitti"; O="$T/olcum-$E.txt"; : > "$O"
mapfile -t SATIR < <($PY -I -c "
import json,sys
d=json.load(open(sys.argv[1])); L=d['bolumler'] if isinstance(d,dict) else d
for b in L: print(b['video']+'\t'+str(b['kare']))
print('FPS\t'+str(d.get('fps',30) if isinstance(d,dict) else 30))" "$B")
FPS=$(printf '%s\n' "${SATIR[@]}" | awk -F'\t' '$1=="FPS"{print $2}')
VG=(); CC=""; i=0; top=0
for s in "${SATIR[@]}"; do
  v=${s%%$'\t'*}; k=${s##*$'\t'}
  if [ "$v" = FPS ]; then continue; fi
  n=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$v")
  echo "$(basename "$v") $n (beklenen $k)" >> "$O"
  [ "$n" = "$k" ] || { echo "KARE UYUŞMUYOR: $v $n ≠ $k" | tee -a "$O"; exit 3; }
  VG+=(-i "$v"); CC="$CC[$i:v]settb=1/$FPS,setpts=N/$FPS/TB[s$i];"; i=$((i+1)); top=$((top+n))
done
echo "toplam $top kare" >> "$O"
BIR=$(for j in $(seq 0 $((i-1))); do printf "[s$j]"; done)"concat=n=$i:v=1:a=0[taban]"
$PY -I "$BURASI/kunye.py" "$T/kunye-$E" $i "[taban]" "$B" > "$T/kunye-$E.txt"
SON=$($PY -I -c "import json,sys;print(json.load(open(sys.argv[1]))['son_etiket'])" "$T/kunye-$E/kunye.json")
NK=$("$PY" -I -c "import json,sys;print(len(json.load(open(sys.argv[1]))['kunye']))" "$T/kunye-$E/kunye.json")
KG=()
while IFS= read -r -d '' arg; do KG+=("$arg"); done < <("$PY" -I -c '
import json,sys
for k in json.load(open(sys.argv[1]))["kunye"]:
 for v in ("-loop","1","-t","%.2f"%(k["bit"]-k["bas"]),"-i",k["png"]):
  sys.stdout.buffer.write(v.encode()+bytes(1))' "$T/kunye-$E/kunye.json")
if [ "$SON" = "[taban]" ]; then FC="$CC$BIR;[taban]format=yuv420p[vson]"; else FC="$CC$BIR;$(cat "$T/kunye-$E/kunye.ffscript");${SON}format=yuv420p[vson]"; fi
nice -n 10 ffmpeg -v error -y "${VG[@]}" "${KG[@]}" -i "$SES" -filter_complex "$FC" -map "[vson]" -map $((i+NK)):a \
  -r $FPS -c:v libx264 -crf 15 -preset medium -c:a aac -b:a 256k -movflags +faststart "$T/tam-$E-1080p.mp4"
V="$T/tam-$E-1080p.mp4"
echo "tam kare $(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$V")" >> "$O"
# 1) uzun donma  2) bütün karede donuk kare  3) bölgesel yinelenen/sıçrama  4) render'ın düşürdüğü yabancı kareler
ffmpeg -v info -i "$V" -vf "freezedetect=n=0.0005:d=2" -map 0:v -f null - 2>&1 | grep -o "freeze_start: [0-9.]*\|freeze_duration: [0-9.]*" | paste - - > "$T/donma-$E.txt" || true
echo "2 sn'den uzun donma: $(grep -c '' "$T/donma-$E.txt" || true)" >> "$O"
"$PY" "$BURASI/donuk_kare.py" "$V" | head -1 >> "$O"
$PY -I "$BURASI/kare_kaybi.py" "$V" --json "$T/kare-kaybi-$E.json" > "$T/kare-kaybi-$E.txt"; head -1 "$T/kare-kaybi-$E.txt" >> "$O"
$PY -I "$BURASI/aykiri_kare.py" "$V" >> "$O"
# telefon izleme parçaları: her biri ≤ 30 MiB olacak biçimde eşit süreli parçalar (720p, crf 23, tavan 900 kb/sn)
SURE=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V"); P=$($PY -I -c "import math,sys;print(max(1,math.ceil(float(sys.argv[1])/220)))" "$SURE")
for j in $(seq 1 $P); do
  BAS=$($PY -I -c "import sys;s=float(sys.argv[1]);p=int(sys.argv[2]);j=int(sys.argv[3]);print(round(s/p*(j-1),2))" "$SURE" $P $j)
  UZ=$($PY -I -c "import sys;print(round(float(sys.argv[1])/int(sys.argv[2])+0.05,2))" "$SURE" $P)
  nice -n 10 ffmpeg -v error -y -ss $BAS -t $UZ -i "$V" -vf scale=1280:-2 -c:v libx264 -crf 23 -maxrate 900k -bufsize 1800k -preset medium \
    -c:a aac -b:a 112k -movflags +faststart "$T/tam-$E-720p-$j.mp4"
done
ls -la "$T"/tam-$E-720p-*.mp4 | awk '{print $5, $9}' >> "$O"
"$PY" -I - "$V" "$top" "$FPS" <<'CHECK'
import json,sys,subprocess
f,n,fps=sys.argv[1:]
streams=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",f]))["streams"]
v=next(i for i in streams if i["codec_type"]=="video")
a=next(i for i in streams if i["codec_type"]=="audio")
if int(v["nb_read_frames"])!=int(n) or abs(float(a["duration"])-int(n)/int(fps))>1/int(fps):
    sys.exit("Teslimin kare sayısı veya ses süresi planla uyuşmuyor.")
CHECK
echo bitti > "$T/tam-$E.bitti"
