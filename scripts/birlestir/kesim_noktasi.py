#!/usr/bin/env python3
# kesim_noktasi.py — bir kaynağı (gövde kaydı vb.) nereden keseceğini KAREDEN ve SESTEN bulur.
#
#   python3 kesim_noktasi.py <video> <yaklasik_sn> [--ses ses.wav] [--pencere 0.5] [--fps 60]
#
# Kural (13 Kasım 13,68/13,73 dersi): kesim (a) yeni çekimin İLK karesinde ya da sonrasında, (b) sesin sessiz aralığında, sonraki
# kelimenin başlangıcından önce olmalı. 13,68 sn'den kesilen gövde, önceki çekimin 3 karesini (821–823) gösterdi; "Low" çekimi
# 824. karede (13,733) başlıyordu; sesin içinde de önceki kelimenin −43 dB kuyruğu kaldı. Doğrusu 13,73 idi.
# Çıktı: pencere içindeki çekim kesmeleri (kare farkı sıçraması), sessiz aralıklar, ikisini birden sağlayan önerilen kesim (sn ve kare).
import argparse, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("t", type=float); ap.add_argument("--ses")
ap.add_argument("--pencere", type=float, default=0.5); ap.add_argument("--fps", type=float, default=60); ap.add_argument("--sessiz-db", type=float, default=-45)
a = ap.parse_args(); F = a.fps; W, H = 320, 180
bas = max(0.0, a.t - a.pencere); sure = 2 * a.pencere
n0 = int(np.ceil(bas * F - 1e-6))
raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "4", "-ss", f"{(n0 - 0.5) / F:.6f}", "-i", a.video, "-frames:v", str(int(sure * F)),
                      "-fps_mode", "passthrough", "-vf", f"scale={W}:{H}:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
k = np.frombuffer(raw, np.uint8); k = k[: len(k) // (W * H) * W * H].reshape(-1, H, W).astype(np.float32)
fark = np.r_[0, np.abs(np.diff(k, axis=0)).mean(axis=(1, 2))]
med = float(np.median(fark[1:])) + 1e-6
kesmeler = [n0 + i for i in range(1, len(fark)) if fark[i] > max(8 * med, 12)]
print(f"kareler {n0}–{n0 + len(fark) - 1}; kare farkı medyanı {med:.2f}")
for c in kesmeler: print(f"  çekim kesmesi: kare {c} ({c / F:.3f} sn) farkı {fark[c - n0]:.1f}  → yeni çekimin ilk karesi {c}")
# ses
src = a.ses or a.video
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{bas:.6f}", "-t", f"{sure:.6f}", "-i", src, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout, "<f4")
h = 480; m = len(x) // h; e = 10 * np.log10((x[: m * h].reshape(m, h).astype(np.float64) ** 2).mean(1) + 1e-12)
tt = bas + (np.arange(m) + 0.5) * 0.01
sessiz = e < a.sessiz_db; araliklar = []; i = 0
while i < m:
    if sessiz[i]:
        j = i
        while j < m and sessiz[j]: j += 1
        araliklar.append((bas + i * 0.01, bas + j * 0.01)); i = j
    else: i += 1
print(f"sessiz aralıklar (< {a.sessiz_db} dB, 10 ms):", ", ".join(f"{s:.2f}–{b:.2f}" for s, b in araliklar) or "yok")
oneri = None
for c in kesmeler:
    tc = c / F
    for s, b in araliklar:
        if b > tc + 0.005 and s <= tc + 0.25:
            t_k = max(tc, s); oneri = (t_k, int(np.ceil(t_k * F - 1e-6)), s, b); break
    if oneri: break
if oneri:
    print(f"ÖNERİ: kesim {oneri[0]:.3f} sn (ffmpeg -ss {oneri[0]:.3f} → ilk kare {oneri[1]}); sessiz aralık {oneri[2]:.2f}–{oneri[3]:.2f}; ses kesimi de burada (fade ≤ 10 ms)")
else:
    print("ÖNERİ YOK: pencerede hem çekim kesmesi hem sessizlik sağlanmıyor. Pencereyi büyüt ya da kesimi elle karar ver ve birlesim_denetim.py ile kareye bak.")
    sys.exit(1)
