#!/usr/bin/env python3
# kelime_kilidi.py — olay anlarını (global kare ya da sn) düzeltilmiş kelime zamanlarıyla eşler → kelime-kilidi.md. Çekirdekten bağımsız.
#
#   python3 kelime_kilidi.py <olaylar.json> <kelimeler.json> <cikti.md> [--fps 60] [--html sahne.html --ofset GLOBAL_KARE]
# olaylar.json: [{"olay": "7,5 $ yuvaya DEĞER", "kare": 1249 | "sn": 20.817 | "T": "temasLow", "kelime": "7", "sonra": 20.5, "tur": "bas"}]
#   "T": sahne betiğindeki sözlükten (--html): `ad: yerel(G)` biçiminde G GLOBAL kare (giris-v3 düzeni); düz `ad: K` ise yerel, global = K + --ofset.
#   tur: bas = olay kelimenin bas'ında (−2…+1 kare; nesne kelimede DEĞER) · yazi = ekrandaki yazı kelimeden +17 ms (0…+2 kare) ·
#        bit = oturma/sayaç kelimenin bit'inde (±1 kare) · gecis = kamera/sahne geçişi kelimeden ÖNCE biter (−3…0 kare; bas'a göre)
#   "sonra": kelimeyi bu saniyeden sonra ara (aynı kelime birkaç kez geçiyorsa). Kelimeler kelime_duzelt.py çıktısı olmalı (whisper değil).
import argparse, json, re, sys

ap = argparse.ArgumentParser(); ap.add_argument("olaylar"); ap.add_argument("kelimeler"); ap.add_argument("cikti")
ap.add_argument("--fps", type=float, default=60); ap.add_argument("--html"); ap.add_argument("--ofset", type=int, default=0); a = ap.parse_args()
W = json.load(open(a.kelimeler, encoding="utf-8")); W = W.get("kelimeler", W)
T = {}
if a.html:
    h = open(a.html, encoding="utf-8").read()
    T = {k: int(v) for k, v in re.findall(r"(\w+): yerel\((\d+)\)", h)}   # giris-v3 düzeni: yerel(GLOBAL_KARE) → sayı zaten global
    if T: a.ofset = 0
    else: T = {k: int(v) for k, v in re.findall(r"\b(\w+):\s*(\d+)\b", h)}
temiz = lambda s: s.strip(".,'’!?\"()").lower()
SINIR = {"bas": (-2, 1), "yazi": (0, 2), "bit": (-1, 1), "gecis": (-3, 0)}
L = ["# kelime kilidi", "", f"Kelimeler: `{a.kelimeler}` · {a.fps:g} fps · fark = olay − kelime (kare). Sınırlar: " + ", ".join(f"{k} {v[0]}…{v[1]}" for k, v in SINIR.items()), "",
     "| olay | kelime | kelime bas–bit (sn) | olay kare (global) | olay sn | fark (kare) | |", "|---|---|---|---|---|---|---|"]
kotu = 0
for o in json.load(open(a.olaylar, encoding="utf-8")):
    kare = o.get("kare")
    if kare is None and "T" in o: kare = T[o["T"]] + a.ofset
    t = kare / a.fps if kare is not None else float(o["sn"])
    kare = kare if kare is not None else round(t * a.fps)
    if not o.get("kelime"): L.append(f"| {o['olay']} | – | – | {kare} | {t:.3f} | – | (kelimesiz) |"); continue
    ws = [w for w in W if temiz(w["kelime"]).startswith(temiz(o["kelime"])) and w["bas"] >= o.get("sonra", -1)]
    if not ws: L.append(f"| {o['olay']} | {o['kelime']} | bulunamadı | {kare} | {t:.3f} | – | ✗ |"); kotu += 1; continue
    w = ws[0]; tur = o.get("tur", "bas"); ref = w["bit"] if tur == "bit" else w["bas"] + (0.017 if tur == "yazi" else 0)
    f = (t - ref) * a.fps; lo, hi = SINIR[tur]; ok = lo - 0.05 <= f <= hi + 0.05; kotu += not ok
    L.append(f"| {o['olay']} | {w['kelime']} ({tur}) | {w['bas']:.3f}–{w['bit']:.3f} | {kare} | {t:.3f} | {f:+.1f} | {'✓' if ok else '✗'} |")
open(a.cikti, "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L[4:])); print(f"✗ {kotu}")
sys.exit(1 if kotu else 0)
