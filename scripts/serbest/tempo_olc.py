#!/usr/bin/env python3
"""Görüntü değişim temposu: videoyu 10 kare/sn, 96x54 gri okur; ardışık kareler arası ortalama mutlak fark (0-255).
Çıktı: <ad>.npy (kare başına fark dizisi) ve özet JSON satırı.
Kullanım: tempo_olc.py <video> <ad> <cikti_klasoru>
Bellek: akışla okur, yalnız fark dizisi tutulur.
"""
import json, subprocess, sys
import numpy as np

W, H, FPS = 96, 54, 10


def oku(video):
    cmd = ["ffmpeg", "-v", "error", "-threads", "2", "-i", video, "-an",
           "-vf", f"fps={FPS},scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H
    onceki = None
    farklar = []
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        f = np.frombuffer(b, dtype=np.uint8).astype(np.int16)
        if onceki is not None:
            farklar.append(float(np.abs(f - onceki).mean()))
        onceki = f
    p.wait()
    return np.array(farklar, dtype=np.float32)


def ozet(d, ad):
    sure = (len(d) + 1) / FPS
    dk = sure / 60
    out = {"ad": ad, "sure_sn": round(sure, 1)}
    for esik in (12, 20, 30):
        # büyük değişim: eşiği aşan kare, ardışık aşanlar tek olay
        ust = d > esik
        olay = int(np.sum(ust[1:] & ~ust[:-1]) + (1 if ust[0] else 0))
        out[f"buyuk_degisim_esik{esik}_dk"] = round(olay / dk, 1)
    # saniye bazında: her saniyenin en büyük farkı
    s = len(d) // FPS
    sn_max = d[: s * FPS].reshape(s, FPS).max(axis=1)
    sn_ort = d[: s * FPS].reshape(s, FPS).mean(axis=1)
    out["durgun_sn_orani(max<1.0)"] = round(float((sn_max < 1.0).mean()), 3)
    out["sakin_sn_orani(ort<2.0)"] = round(float((sn_ort < 2.0).mean()), 3)
    out["hareket_medyan(sn_ort)"] = round(float(np.median(sn_ort)), 2)
    out["hareket_p75(sn_ort)"] = round(float(np.percentile(sn_ort, 75)), 2)
    # büyük değişimler arası süre (eşik 20)
    idx = np.where((d[1:] > 20) & ~(d[:-1] > 20))[0] / FPS
    if len(idx) > 2:
        g = np.diff(idx)
        out["degisim_arasi_medyan_sn(esik20)"] = round(float(np.median(g)), 2)
        out["degisim_arasi_p25_sn(esik20)"] = round(float(np.percentile(g, 25)), 2)
    # iki büyük değişim arasında 6 sn ve üstü geçen sürelerin toplam payı (içinde küçük hareket olabilir)
    if len(idx) > 2:
        sinirlar = np.concatenate([[0], idx, [sure]])
        aralik = np.diff(sinirlar)
        out["uzun_sakin_pay(>=6sn,esik20)"] = round(float(aralik[aralik >= 6].sum() / sure), 3)
    return out


if __name__ == "__main__":
    video, ad, klasor = sys.argv[1], sys.argv[2], sys.argv[3]
    d = oku(video)
    np.save(f"{klasor}/{ad}.npy", d)
    o = ozet(d, ad)
    with open(f"{klasor}/{ad}.json", "w") as fh:
        json.dump(o, fh, ensure_ascii=False, indent=1)
    print(json.dumps(o, ensure_ascii=False))
