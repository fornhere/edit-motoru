#!/usr/bin/env python3
"""Aykırı (yabancı) kare dizisi bulucu: komşularıyla tutarsız 1-5 karelik ani bozulmalar (boş kare, başka anın karesi).
Kullanım: python -I aykiri.py video.mp4
Kareler akış hâlinde okunur: bellekte aynı anda en çok 7 kare durur (video uzunluğundan bağımsız)."""
import subprocess, sys
from collections import deque
import numpy as np
G, Y = 240, 135

class Akis:
    """Kareleri sırayla okur; yalnız [taban, taban + len(tampon)) aralığı bellekte kalır."""
    def __init__(self, yol):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', yol, '-vf', f'scale={G}:{Y},format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
        self.tampon, self.taban, self.toplam, self.bitti = deque(), 0, 0, False
    def al(self, i):
        n = G * Y
        while not self.bitti and i >= self.taban + len(self.tampon):
            b = self.p.stdout.read(n)
            if len(b) < n: self.bitti = True; break
            self.tampon.append(np.frombuffer(b, np.uint8).astype(np.int16)); self.toplam += 1
        j = i - self.taban
        return self.tampon[j] if 0 <= j < len(self.tampon) else None
    def birak(self, i):
        while self.taban < i and self.tampon: self.tampon.popleft(); self.taban += 1

F = Akis(sys.argv[1])
d = lambda a, b: float(np.abs(F.al(a) - F.al(b)).mean())
bul = []; t = 1
while F.al(t + 1) is not None:
    F.birak(t - 1)
    giris = d(t - 1, t)
    if giris > 4:
        for k in range(1, 6):
            if F.al(t + k) is None: break
            cikis = d(t + k - 1, t + k)
            if cikis > 4 and d(t - 1, t + k) < 0.35 * min(giris, cikis):
                bul.append((t, k, giris, cikis, d(t - 1, t + k))); t += k; break
    t += 1
print(f"{sys.argv[1]}: {F.toplam} kare, aykırı kare dizisi: {len(bul)}")
for t, k, a, b, c in bul:
    print(f"  kare {t}–{t+k-1} ({t/30:.3f} sn, {k} kare): giriş {a:.1f} çıkış {b:.1f} atlayarak {c:.1f}")
