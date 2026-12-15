#!/usr/bin/env bash
# Sessiz, dört saniyelik yerel araç denemesi. Ağ ve model gerekmez.
set -euo pipefail
K=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d "${TMPDIR:-/tmp}/edit-deneme.XXXXXXXX")
echo "Deneme klasörü $T"
cd "$T"
cp "$K"/ornekler/{plan,bolumler}.json .
python3 "$K/scripts/baslat.py" proje
ffmpeg -v error -f lavfi -i anullsrc=r=48000:cl=stereo -t 4 -c:a pcm_s16le konusma.wav
for a in ilk son; do
  printf '[]\n' > "$a.json"
  filter=null
  if [ "$a" = son ]; then filter=hflip; fi
  ffmpeg -v error -f lavfi -i testsrc2=s=1920x1080:r=30 -vf "$filter" -frames:v 60 -c:v libx264 -preset ultrafast -threads 4 -pix_fmt yuv420p "$a.mp4"
done
python3 "$K/scripts/prova.py" --ufuk plan.json hazirlik
for belge in UFUK FIKIRLER BAKIS ufuk-ilk ufuk-son yon-ilk yon-son SES; do
  test -s "hazirlik/$belge.md"
done
test -s hazirlik/kare-03.jpg
grep -Fq 'Kırmızının hangi kenarda olduğunu hatırlıyorum.' hazirlik/yon-son.md
echo "Bölüm ufukları ve kontrol notları $T/hazirlik"
bash "$K/scripts/serbest/tam_birlestir.sh" bolumler.json konusma.wav "son kurgu" test
V="son kurgu/tam-test-1080p.mp4"
python3 "$K/scripts/goz.py" "$V" 0 4 pano.jpg --fps 4
bash "$K/scripts/izleyici/izlet.sh" "$V" A "00:01, 00:03" denetim ornek --yalniz-hazirla
test -s "son kurgu/tam-test.bitti"
test -s pano.jpg
test -s denetim/ornek.istem.txt
echo "Deneme tamam. $T/$V"
