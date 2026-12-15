#!/usr/bin/env python3
# birlesim_denetim.py — birleştirilmiş videonun parça birleşim noktalarını KAREDEN ve SESTEN denetler; şerit görüntüsü üretir.
#
#   python3 birlesim_denetim.py <final.mp4> <birlesim_sn> [<birlesim_sn> …] [--cikti dizin] [--fps 60]
#
# Her birleşim için: (1) ±6 kare şerit (birlesim-<sn>.jpg; kare no + önceki kareden fark) — BAK (Read ile aç);
# (2) birleşimden sonraki 1–6 karede İKİNCİ bir kesme varsa HATA: önceki çekimin kareleri sızmış (13 Kasım: 3 yanlış kare);
# (3) birleşim anında ses: ±20 ms içinde −50 dBFS üstüyse UYARI (kesim konuşmanın/kuyruğun içinde); 10 ms dB dizisi basılır.
#     Yalnız ses de o noktada KESİLİYORSA anlamlı; ses tek kaynaktan sürekli konduysa (parca_birlestir.py) UYARI beklenir, yok say.
# Çıkış: hata varsa 1. Sayı "temiz" dese de şeride bakılmadan birleşim kabul edilmez.
import argparse, subprocess, sys
from pathlib import Path
import numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("t", type=float, nargs="+"); ap.add_argument("--cikti", default=".")
ap.add_argument("--fps", type=float, default=60); a = ap.parse_args(); F = a.fps; out = Path(a.cikti); out.mkdir(parents=True, exist_ok=True)
def kareler(n0, n, w, h, gri):
    b = subprocess.run(["ffmpeg", "-v", "error", "-threads", "4", "-ss", f"{max(n0 - 0.5, 0) / F:.6f}", "-i", a.video, "-frames:v", str(n), "-fps_mode", "passthrough",
                        "-vf", f"scale={w}:{h}:flags=area", "-pix_fmt", "gray" if gri else "bgr24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    c = 1 if gri else 3; x = np.frombuffer(b, np.uint8); m = len(x) // (w * h * c)
    return x[: m * w * h * c].reshape((m, h, w) if gri else (m, h, w, c))
hata = 0
for J in a.t:
    nj = int(round(J * F)); n0 = nj - 6
    g = kareler(n0, 14, 320, 180, True).astype(np.float32); d = [0.0] + [float(np.abs(g[i] - g[i - 1]).mean()) for i in range(1, len(g))]
    med = float(np.median(d[1:])) + 1e-6; kes = [n0 + i for i in range(1, len(d)) if d[i] > max(8 * med, 12)]
    print(f"== birleşim {J:.3f} sn (kare ~{nj}); kare farkları: " + " ".join(f"{n0 + i}:{v:.0f}" for i, v in enumerate(d)))
    if not kes: print("   UYARI: birleşimde kesme görülmedi (aynı çekim mi? şeride bak)")
    else:
        print(f"   kesmeler: {kes}")
        if len(kes) > 1 and kes[1] - kes[0] <= 6:
            print(f"   HATA: {kes[0]} ile {kes[1]} arasında {kes[1] - kes[0]} kare başka çekim → kaynak kesimi yanlış (kesim_noktasi.py ile yeni çekimin ilk karesini bul)"); hata += 1
    im = kareler(n0, 13, 320, 180, False); satir = []
    for i, k in enumerate(im):
        k = k.copy(); cv2.putText(k, f"{n0 + i} d={d[i]:.0f}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA); satir.append(k)
    while len(satir) % 7: satir.append(np.zeros_like(satir[0]))
    cv2.imwrite(str(out / f"birlesim-{J:.3f}.jpg"), np.vstack([np.hstack(satir[i:i + 7]) for i in range(0, len(satir), 7)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{J - 0.4:.6f}", "-t", "0.8", "-i", a.video, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                                     capture_output=True, check=True).stdout, "<f4")
    e = 10 * np.log10((x[: len(x) // 480 * 480].reshape(-1, 480).astype(np.float64) ** 2).mean(1) + 1e-12)
    print("   ses 10 ms dB (−0,4…+0,4 sn): " + " ".join(f"{v:.0f}" for v in e))
    orta = e[38:42] if len(e) >= 42 else e
    if len(orta) and orta.max() > -50: print(f"   UYARI: birleşim ±20 ms içinde ses {orta.max():.0f} dB (düzenlenmiş seslendirmede boşluk ~ −70…−80): kesim konuşmanın ya da kuyruğun içinde olabilir (dinle)")
    print(f"   şerit: {out / f'birlesim-{J:.3f}.jpg'}")
sys.exit(1 if hata else 0)
