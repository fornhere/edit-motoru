#!/usr/bin/env python3
"""Hareket içinde donan kareleri bulur (kanal sahibinin 'kare kaybı' şikâyeti, 15 Kasım).

Kullanım: python3 donuk_kare.py video.mp4 [--esik 0.02]
Her kareyi bir öncekiyle karşılaştırır (320 px'e küçültülmüş parlaklık farkı ortalaması).
Bir kare öncekiyle neredeyse aynıysa (fark < eşik) VE önceki 4 ile sonraki 4 karede hareket
varsa (fark > 0.15), o kare 'donuk' sayılır: kesmeden sonra videonun/animasyonun 1-3 kare
ilerlememesi ya da hareket ortasında takılma. Çıkış kodu: donuk kare yoksa 0, varsa 1.
"""
import subprocess, sys

def farklar(yol):
    komut = ["ffmpeg", "-nostdin", "-v", "error", "-i", yol, "-vf",
             "scale=320:-1,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
             "-an", "-f", "null", "-"]
    cikti = subprocess.run(komut, capture_output=True, text=True).stdout
    return [float(s.split("=")[1]) for s in cikti.splitlines() if "YAVG" in s]

def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    yol = sys.argv[1]
    esik = float(sys.argv[sys.argv.index("--esik") + 1]) if "--esik" in sys.argv else 0.02
    v = farklar(yol)
    donuk = [i for i in range(4, len(v) - 4)
             if v[i] < esik and max(v[i - 4:i]) > 0.15 and max(v[i + 1:i + 5]) > 0.15]
    gruplar = []
    for i in donuk:
        if gruplar and i - gruplar[-1][-1] <= 6:
            gruplar[-1].append(i)
        else:
            gruplar.append([i])
    print(f"{yol}: {len(v) + 1} kare, hareket içinde donuk kare: {len(donuk)}")
    for g in gruplar:
        a, z = g[0], g[-1]
        # v[i] = kare i+1 ile kare i arasındaki fark; donuk kare numarası i+1
        print(f"  kare {a + 1}–{z + 1} ({(a + 1) / 30:.2f}–{(z + 1) / 30:.2f} sn @30fps), {len(g)} donuk kare; "
              f"çevre farkları: {' '.join(f'{x:.2f}' for x in v[max(0, a - 3):z + 4][:16])}")
    return 1 if donuk else 0

if __name__ == "__main__":
    sys.exit(main())
