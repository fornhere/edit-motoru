#!/usr/bin/env python3
# serit12.py — her olaydan ARDIŞIK 12 kare (varsayılan) 6×2 pano. Durağan tek kare titremeyi, hayaleti, yarım harfi GÖSTERMEZ;
# ardışık kareler gösterir. Üretmek yetmez: her panoya Read ile BAK ve raporda olay başına "geri adım / sıçrama / hayalet var mı" yaz.
#
#   python3 serit12.py <video> <cikti_dizini> <olaylar> [--ofset GLOBAL_KARE] [--adet 12] [--kolon 6] [--genislik 640]
#   <olaylar>: dosya (her satır "no ad yerel_kare") ya da virgüllü "ad:kare,ad:kare"
# Kare etiketi: yerel kare (k) ve global kare (g = yerel + ofset). Kare seçimi trim=start_frame ile (seek yuvarlaması yok).
import argparse, os, subprocess, sys

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("cikti"); ap.add_argument("olaylar")
ap.add_argument("--ofset", type=int, default=0); ap.add_argument("--adet", type=int, default=12); ap.add_argument("--kolon", type=int, default=6)
ap.add_argument("--genislik", type=int, default=640); a = ap.parse_args()
os.makedirs(a.cikti, exist_ok=True)
if os.path.exists(a.olaylar):
    L = [l.split() for l in open(a.olaylar, encoding="utf-8") if l.strip() and not l.startswith("#")]
    O = [(x[0], x[1], int(x[2])) for x in L]
else:
    O = [(f"{i + 1:02d}", s.split(":")[0], int(s.split(":")[1])) for i, s in enumerate(a.olaylar.split(","))]
satir = -(-a.adet // a.kolon); hata = 0
for no, ad, k in O:
    yol = os.path.join(a.cikti, f"{no}-{ad}-k{k}.jpg")
    vf = (f"trim=start_frame={k}:end_frame={k + a.adet},setpts=PTS-STARTPTS,scale={a.genislik}:-2:flags=area,"
          f"drawtext=text='{ad} k%{{eif\\:n+{k}\\:d}} g%{{eif\\:n+{k + a.ofset}\\:d}}':x=6:y=6:fontsize=17:fontcolor=white:box=1:boxcolor=black@0.6,"
          f"tile={a.kolon}x{satir}:padding=4:color=black")
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "4", "-y", "-i", a.video, "-vf", vf, "-frames:v", "1", "-q:v", "3", yol], capture_output=True, text=True)
    if r.returncode or not os.path.exists(yol): print(f"HATA {no} {ad}: {r.stderr.strip()[:200]}"); hata += 1
    else: print(f"{yol}  (kare {k}–{k + a.adet - 1}; global {k + a.ofset}–{k + a.adet - 1 + a.ofset})")
print(f"{len(O) - hata}/{len(O)} pano → şimdi her birine BAK")
sys.exit(1 if hata else 0)
