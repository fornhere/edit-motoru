#!/usr/bin/env python3
# kelime_duzelt.py — whisper kelime zamanlarını sesin enerji eğrisiyle düzeltir (kelimeye kilitli hareket bunlara bağlanır).
#
#   python3 kelime_duzelt.py <whisper.json> <ses.wav> <cikti.json> [--ust-db 10] [--yuzdelik 10] [--esik-db -41] [--rapor rapor.md]
#
# Döküm, duraklamadan sonraki kelimenin başını geç/erken koyabilir. Kelimeye kilitli olay 100 ms kayınca göz bunu "geç" görür.
# Yöntem: 5 ms adım, 20 ms pencere RMS (dBFS); oda tabanı = enerji dağılımının --yuzdelik'i (dijital sessizlik hariç);
# eşik = taban + --ust-db (ya da --esik-db ile mutlak). Konuşma adaları (eşik üstü, ≤40 ms boşluklar köprülenir, <30 ms
# adacıklar atılır). Her kelime: başı sessizlikteyse sonraki ada başına; başı adanın içindeyse ve adanın başı ≤150 ms
# gerideyse ve önceki kelime oraya taşmıyorsa ada başına çekilir. Sonu için ayna kuralı. Kelime içi sınırlar (bitişik
# kelimeler) enerjiyle bulunamaz: whisper değeri kalır ve 'kaynak' alanı bunu söyler.
# Ses parça parça okunur (uzun gövde kaydı belleğe yüklenmez). Girdi: OpenAI verbose_json (words / segments[].words)
# ya da {"kelimeler": [{kelime, bas, bit}]}.
import argparse, json, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("whisper"); ap.add_argument("ses"); ap.add_argument("cikti")
ap.add_argument("--ust-db", type=float, default=10.0); ap.add_argument("--yuzdelik", type=float, default=10.0)
ap.add_argument("--esik-db", type=float); ap.add_argument("--rapor"); ap.add_argument("--en-cok-kayma", type=float, default=0.30)
a = ap.parse_args()
SR, HOP, WIN = 48000, 240, 4          # 5 ms adım; pencere 4 adım = 20 ms

# --- kelimeler
d = json.load(open(a.whisper, encoding="utf-8"))
if "kelimeler" in d: W = [{"kelime": w["kelime"], "s": float(w["bas"]), "e": float(w["bit"])} for w in d["kelimeler"]]
else:
    ham = d.get("words") or [w for s in d.get("segments", []) for w in s.get("words", [])]
    W = [{"kelime": w["word"].strip(), "s": float(w["start"]), "e": float(w["end"])} for w in ham]
if not W: sys.exit("kelime yok")

# --- enerji (akış hâlinde)
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.ses, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE)
guc, kalan = [], np.zeros(0, np.float32)
while True:
    b = p.stdout.read(SR * 4 * 10)
    if not b: break
    x = np.concatenate([kalan, np.frombuffer(b, "<f4")]); n = len(x) // HOP
    guc.append((x[: n * HOP].reshape(n, HOP).astype(np.float64) ** 2).mean(1)); kalan = x[n * HOP:]
p.wait()
g = np.concatenate(guc)
g = np.convolve(g, np.ones(WIN) / WIN, mode="same")          # 20 ms pencere, merkezli
e = 10 * np.log10(g + 1e-12); t = (np.arange(len(e)) + 0.5) * HOP / SR
gercek = e[e > -90]
taban = float(np.percentile(gercek, a.yuzdelik)) if len(gercek) else -90.0
esik = a.esik_db if a.esik_db is not None else taban + a.ust_db
m = e > esik
# ≤40 ms boşlukları köprüle, <30 ms adacıkları at
def calistir(maske, deger, uzun):
    i = 0; n = len(maske)
    while i < n:
        if maske[i] == deger:
            j = i
            while j < n and maske[j] == deger: j += 1
            if j - i < uzun and i > 0 and j < n: maske[i:j] = not deger
            i = j
        else: i += 1
calistir(m, False, 8); calistir(m, True, 6)
idx = lambda tt: int(min(max(round(tt * SR / HOP - 0.5), 0), len(m) - 1))
def ada_bas(i):
    while i > 0 and m[i - 1]: i -= 1
    return t[i] - HOP / SR / 2
def ada_son(i):
    while i < len(m) - 1 and m[i + 1]: i += 1
    return t[i] + HOP / SR / 2

out = []
for k, w in enumerate(W):
    s, en = w["s"], w["e"]; bas, bit, kb, ks = s, en, "whisper", "whisper"
    i = idx(s)
    if not m[i]:
        j = i
        while j < len(m) and not m[j] and t[j] < min(en, s + a.en_cok_kayma): j += 1
        if j < len(m) and m[j] and t[j] < en: bas, kb = t[j] - HOP / SR / 2, "enerji: sessizlikten sonraki ada başı"
    else:
        ob = ada_bas(i); onceki_e = W[k - 1]["e"] if k else -1
        if s - ob <= 0.15 and onceki_e <= ob + 0.01: bas, kb = ob, "enerji: ada başı"
    i = idx(en)
    if not m[i]:
        j = i
        while j > 0 and not m[j] and t[j] > max(bas, en - a.en_cok_kayma): j -= 1
        if m[j] and t[j] > bas: bit, ks = t[j] + HOP / SR / 2, "enerji: sessizlikten önceki ada sonu"
    else:
        oe = ada_son(i); sonraki_s = W[k + 1]["s"] if k + 1 < len(W) else 1e9
        if oe - en <= 0.15 and sonraki_s >= oe - 0.01: bit, ks = oe, "enerji: ada sonu"
    if bit - bas < 0.02: bas, bit, kb, ks = s, en, "whisper (düzeltme reddedildi: süre < 20 ms)", "whisper"
    out.append({"kelime": w["kelime"], "bas": round(bas, 3), "bit": round(bit, 3), "bas_whisper": s, "bit_whisper": en,
                "sapma_ms": round(max(abs(bas - s), abs(bit - en)) * 1000), "kaynak_bas": kb, "kaynak_bit": ks})

sap = [o for o in out if o["sapma_ms"] > 100]
sonuc = {"not": f"bas/bit enerji eğrisinden düzeltildi (5 ms adım, 20 ms pencere; taban p{a.yuzdelik:g} {taban:.1f} dBFS, eşik {esik:.1f} dBFS); whisper değerleri karşılaştırma için",
         "esik_db": round(esik, 2), "taban_db": round(taban, 2), "sure": round(len(e) * HOP / SR, 3), "kelime_sayisi": len(out),
         "sapma_100ms_ustu": len(sap), "kelimeler": out}
json.dump(sonuc, open(a.cikti, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(out)} kelime; taban {taban:.1f} dBFS, eşik {esik:.1f} dBFS; whisper'dan >100 ms sapan: {len(sap)}")
for o in sorted(sap, key=lambda o: -o["sapma_ms"])[:10]:
    print(f"  {o['kelime']:16s} whisper {o['bas_whisper']:.2f}–{o['bit_whisper']:.2f} → {o['bas']:.3f}–{o['bit']:.3f} ({o['sapma_ms']} ms)")
if a.rapor:
    L = ["# Kelime zamanı düzeltme raporu", "", sonuc["not"], "", f"Whisper'dan >100 ms sapan: {len(sap)}/{len(out)}", "",
         "| Kelime | whisper | düzeltilmiş | sapma ms | kaynak |", "|---|---|---|---|---|"]
    L += [f"| {o['kelime']} | {o['bas_whisper']:.2f}–{o['bit_whisper']:.2f} | {o['bas']:.3f}–{o['bit']:.3f} | {o['sapma_ms']} | {o['kaynak_bas']} / {o['kaynak_bit']} |" for o in out]
    open(a.rapor, "w", encoding="utf-8").write("\n".join(L) + "\n")
