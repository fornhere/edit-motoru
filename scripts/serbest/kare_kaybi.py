#!/usr/bin/env python3
"""Kare kaybı / takılma ölçer: ekranın bir bölgesi hareket ederken tek kare duruyor mu (yinelenen kare), ya da tek karede sıçrıyor mu.

Kullanım: python -I kare_kaybi.py video.mp4 [--json cikti.json] [--bas sn] [--sure sn]
Yöntem: video 480×270 gri çözülür, 12×8 hücreye bölünür; her hücrede ardışık kare farkı d[t] (ortalama mutlak fark).
  yinelenen kare (hücrede): d[t] < DUR  ve  d[t-1] > HAR  ve  d[t+1] > HAR   (akan hareketin ortasında tek kare durma)
  sıçrama (hücrede):        d[t] > SIC × max(d[t-1], d[t+1])  ve  d[t-1] > HAR ve d[t+1] > HAR   (atlanan kare)
Bir karede ≥2 komşu hücre aynı anda yineleniyorsa "takılma" sayılır (tek hücre gürültüsü elenir).
donuk_kare.py bütün kareye bakar; pencere içindeki klibin takılmasını (başka şeyler oynarken) görmez. Bu araç onu görür.
"""
import argparse, json, subprocess, sys
import numpy as np

G, Y, SX, SY = 480, 270, 12, 8
DUR, HAR, SIC = 0.06, 0.9, 3.2


def kareler(yol, bas, sure):
    k = ['ffmpeg', '-v', 'error']
    if bas: k += ['-ss', str(bas)]
    k += ['-i', yol]
    if sure: k += ['-t', str(sure)]
    k += ['-vf', f'scale={G}:{Y},format=gray', '-f', 'rawvideo', '-']
    p = subprocess.Popen(k, stdout=subprocess.PIPE)
    n = G * Y
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(Y, G).astype(np.int16)


def main():
    a = argparse.ArgumentParser(); a.add_argument('video'); a.add_argument('--json'); a.add_argument('--bas', type=float, default=0); a.add_argument('--sure', type=float, default=0)
    a.add_argument('--fps', type=float, default=30.0)
    o = a.parse_args()
    hy, hx = Y // SY, G // SX
    D, onceki = [], None
    for f in kareler(o.video, o.bas, o.sure):
        if onceki is not None:
            d = np.abs(f - onceki)[:hy * SY, :hx * SX].reshape(SY, hy, SX, hx).mean(axis=(1, 3))
            D.append(d)
        onceki = f
    D = np.array(D)            # D[t] = kare t ile t+1 arası fark
    T = len(D)
    yin = np.zeros((T, SY, SX), bool); sic = np.zeros((T, SY, SX), bool)
    yin[1:-1] = (D[1:-1] < DUR) & (D[:-2] > HAR) & (D[2:] > HAR)
    komsu = np.maximum(D[:-2], D[2:])
    sic[1:-1] = (D[1:-1] > SIC * komsu) & (D[:-2] > HAR) & (D[2:] > HAR)
    olay = []
    for t in range(T):
        ny, ns = int(yin[t].sum()), int(sic[t].sum())
        if ny >= 2 or ns >= 3:
            ys, xs = np.where(yin[t] if ny >= 2 else sic[t])
            olay.append(dict(sn=round(o.bas + (t + 1) / o.fps, 3), kare=t + 1, tur='yinelenen' if ny >= 2 else 'sicrama', hucre=int(max(ny, ns)),
                             kutu=[int(xs.min() * hx * 4), int(ys.min() * hy * 4), int((xs.max() + 1) * hx * 4), int((ys.max() + 1) * hy * 4)]))
    # saniye başına özet
    ozet = {}
    for e in olay:
        s = int(e['sn']); ozet.setdefault(s, dict(yinelenen=0, sicrama=0))[e['tur']] += 1
    yn = sum(1 for e in olay if e['tur'] == 'yinelenen'); sn = len(olay) - yn
    print(f"{o.video}: {T + 1} kare · yinelenen kare olayı {yn} · sıçrama {sn} · etkilenen saniye {len(ozet)}")
    # ardışık saniyeleri aralık olarak yaz
    ss = sorted(ozet); ar = []
    for s in ss:
        if ar and s - ar[-1][1] <= 1: ar[-1][1] = s; ar[-1][2] += ozet[s]['yinelenen']; ar[-1][3] += ozet[s]['sicrama']
        else: ar.append([s, s, ozet[s]['yinelenen'], ozet[s]['sicrama']])
    for b, e, y, s in ar:
        print(f"  {b:4d}–{e + 1:4d} sn  yinelenen {y:3d}  sıçrama {s:3d}")
    if o.json:
        json.dump(dict(video=o.video, kare=T + 1, olay=olay, araliklar=ar), open(o.json, 'w'), ensure_ascii=False)


if __name__ == '__main__':
    main()
