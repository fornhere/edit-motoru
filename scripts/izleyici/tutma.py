#!/usr/bin/env python3
"""tutma.py — İzleyicinin izleyici yanıtını (izlet.sh) videonun gerçek tutma eğrisiyle karşılaştırır. Yayından sonra, gelişim turunun
girdisi olarak çalışır; gösterge üretir, hüküm vermez (7 Aralık 2026 ayar denemesinde uyum zayıftı: references/IZLEYICI.md).

Kullanım:
  tutma.py analiz.json> <video_id> <sure_sn> <izleyici_yanit.md> [<izleyici_yanit2.md> ...]

Eğri: YouTube Analytics audienceWatchRatio, 100 nokta (videonun yüzdesi). 30 saniyelik dilimlere indirilir; her dilimin
"kayıp"ı dilimin başındaki ve sonundaki oranın farkıdır (artıysa izleyici gidiyor). İlk dilim (giriş düşüşü her videoda
büyüktür) karşılaştırmadan çıkarılır.

İzleyiciden iki şey okunur:
  - dikkat çizgisi: "MM:SS–MM:SS · puan" satırları (3. madde)
  - çıkış anları: 1. maddedeki zamanlar
Ölçüler (gösterge; küçük örnek, hüküm değil):
  - Spearman: dilim dikkati ile dilim kaybı arasında (beklenen yön: eksi; dikkat düşükken kayıp büyük)
  - isabet: İzleyicinin çıkış anlarından kaçı, en çok kayıp veren dilimlerin (üst üçte bir) içine ya da ±10 sn yanına düşüyor;
    yanında rastgele seçimde beklenen oran
"""
import json, re, sys
import numpy as np

analitik, vid, sure = sys.argv[1], sys.argv[2], float(sys.argv[3])
D = json.load(open(analitik))
rows = D["tutma_" + vid]["rows"]
x = np.array([r[0] for r in rows]) * sure            # saniye
y = np.array([r[1] for r in rows])                    # izleyen oranı
DILIM = 30.0
n = int(np.ceil(sure / DILIM))
kenar = np.minimum(np.arange(n + 1) * DILIM, sure)
yk = np.interp(kenar, x, y)
kayip = yk[:-1] - yk[1:]                              # dilim başına kayıp (artı = izleyici gidiyor)


def sn(s):
    p = [int(t) for t in s.split(":")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def oku(yol):
    t = open(yol, encoding="utf-8").read()
    # bölümleri kaba ayır: "1." ... "2." ... başlıkları
    def bolum(no):
        m = re.search(rf"(?ms)^(?:#{{1,4}}\s*|\*\*){no}\.\s.*?(?=^(?:#{{1,4}}\s*|\*\*){no + 1}\.\s|\Z)", t)
        return m.group(0) if m else ""
    dikkat = {}
    for m in re.finditer(r"(\d{1,2}:\d{2})\s*[–\-—]\s*(\d{1,2}:\d{2})[^\n\d]{0,40}?([1-5])(?:\s*/\s*5)?\b", bolum(3)):
        i = int(sn(m.group(1)) // DILIM)
        if i < n and i not in dikkat:
            dikkat[i] = int(m.group(3))
    # çıkış anı: 1. maddedeki her numaralı satırın İLK zamanı
    cikis = sorted({sn(m.group(1)) for m in re.finditer(r"(?m)^\s*(?:\d+\.|[-*])\s*\**\s*(\d{1,2}:\d{2})", bolum(1)) if sn(m.group(1)) <= sure})
    return dikkat, cikis, len(t)


print(f"video {vid}  süre {sure:.0f} sn  dilim {n} × 30 sn")
print("dilim kaybı (izleyen oranı, puan×100):", " ".join(f"{k * 100:.1f}" for k in kayip))
ic = np.arange(1, n)                                   # ilk dilim dışarıda
esik = np.sort(kayip[ic])[::-1][max(1, len(ic) // 3) - 1]
ust = [i for i in ic if kayip[i] >= esik]
print(f"en çok kayıp veren dilimler (üst üçte bir, ilk dilim hariç): " + ", ".join(f"{int(i * 30 // 60)}:{int(i * 30 % 60):02d} ({kayip[i] * 100:.1f})" for i in ust))
pencere = np.zeros(int(sure) + 1, bool)
for i in ust:
    pencere[max(0, int(i * DILIM) - 10): min(len(pencere), int((i + 1) * DILIM) + 10)] = True
rastgele = float(pencere[int(DILIM):].mean())
sonuc = {"video": vid, "sure_sn": sure, "dilim_kaybi": [round(float(k), 4) for k in kayip], "ust_dilimler": [int(i) for i in ust], "rastgele_isabet": round(rastgele, 2), "kosular": []}
hepsi = []
for yol in sys.argv[4:]:
    dikkat, cikis, boy = oku(yol)
    ort = [i for i in ic if i in dikkat]
    rho = spearman(np.array([dikkat[i] for i in ort]), kayip[ort]) if len(ort) >= 6 else None
    cikis_ic = [c for c in cikis if c >= DILIM]
    isabet = [c for c in cikis_ic if pencere[min(c, len(pencere) - 1)]]
    print(f"\n{yol}  ({boy} bayt)")
    print(f"  dikkat çizgisi: {len(dikkat)}/{n} dilim okundu; puanlar: " + " ".join(str(dikkat.get(i, '-')) for i in range(n)))
    print(f"  Spearman (dikkat ~ kayıp, ilk dilim hariç, n={len(ort)}): {rho if rho is None else round(rho, 2)}   (beklenen yön: eksi)")
    print(f"  çıkış anları (ilk 30 sn hariç): {len(cikis_ic)} zaman, isabet {len(isabet)}  → {len(isabet) / len(cikis_ic) if cikis_ic else 0:.2f}   (rastgele beklenen {rastgele:.2f})")
    print("  zamanlar: " + " ".join(f"{c // 60}:{c % 60:02d}{'*' if c in isabet else ''}" for c in cikis_ic))
    sonuc["kosular"].append({"yanit": yol, "dikkat": dikkat, "spearman": rho, "cikis_sn": cikis_ic, "isabet": len(isabet)})
    hepsi.append(dikkat)
if len(hepsi) == 2:
    ort = [i for i in range(n) if i in hepsi[0] and i in hepsi[1]]
    if len(ort) >= 6:
        r = spearman(np.array([hepsi[0][i] for i in ort]), np.array([hepsi[1][i] for i in ort]))
        print(f"\niki koşunun dikkat çizgileri arasında Spearman (n={len(ort)}): {r:.2f}")
        sonuc["kosular_arasi_spearman"] = round(r, 2)
json.dump(sonuc, open(sys.argv[4].rsplit("/", 1)[0] + "/tutma-karsilastirma.json", "w"), ensure_ascii=False, indent=1)
