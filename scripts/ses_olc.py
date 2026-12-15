#!/usr/bin/env python3
# ses_olc.py — kayıt gelir gelmez ÖLÇ: kırpılma, düz tepeler, gürültü tabanı, şebeke uğultusu, ton dengesi, LUFS/LRA/gerçek tepe.
#
#   python3 ses_olc.py <ses ya da video> [--bas SN --bit SN] [--iz N] [--json cikti.json]
#
# Neden: 13 Kasım gövde kaydı mikrofon kazancı yüzünden kırpılmıştı (209 saniyede ~20 bin örnek 0 dBFS; düz tepeler 1,9 ms'ye
# kadar). Kulakta "garip cızırtı" oldu; adeclip geri kuramadı. Bunu yayından sonra değil kayıt gelince görmek gerekir.
# UYARI satırları: KIRPILMIŞ (≥3 örneklik düz tepe dizisi ya da ≥ -0,1 dBFS örnek), uğultu (50/100 Hz çizgisi komşudan ≥10 dB),
# gürültülü (kaba SNR < 25 dB). Ses parça parça okunur (uzun kayıt belleğe yüklenmez). Bant değerleri 500–2000 Hz'e göredir.
import argparse, json, re, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("dosya"); ap.add_argument("--bas", type=float); ap.add_argument("--bit", type=float)
ap.add_argument("--iz", type=int, default=0, help="ses izi (OBS kayıtlarında mikrofon/sistem ayrı iz olabilir)"); ap.add_argument("--json")
a = ap.parse_args(); SR = 48000
zam = (["-ss", str(a.bas)] if a.bas is not None else []) + (["-t", str(a.bit - (a.bas or 0))] if a.bit is not None else [])
cmd = ["ffmpeg", "-v", "error", *zam, "-i", a.dosya, "-map", f"0:a:{a.iz}", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
N = 8192; h = np.hanning(N); P = np.zeros(N // 2 + 1); nsp = 0
tepe = 0.0; kirpik = 0; duz_dizi = 0; en_uzun_duz = 0; kirpik_sn = {}
r50 = []; toplam = 0; kalan = np.zeros(0, np.float32); onceki_son = None; akan = 0
while True:
    b = p.stdout.read(SR * 4 * 5)
    if not b: break
    x = np.frombuffer(b, "<f4"); t0 = toplam / SR + (a.bas or 0); toplam += len(x)   # mutlak saniye
    ax = np.abs(x); tepe = max(tepe, float(ax.max()) if len(x) else 0)
    k = ax >= 0.9886; kirpik += int(k.sum())
    sn, adet = np.unique((np.nonzero(k)[0] / SR + t0).astype(int), return_counts=True)
    for s_, c_ in zip(sn, adet): kirpik_sn[int(s_)] = kirpik_sn.get(int(s_), 0) + int(c_)
    # düz tepe: tepeye yakın (|x| > 0,95·tepe_parça) ve ardışık eşit örnek dizileri
    yuk = ax > 0.89
    es = np.r_[False, (np.diff(x) == 0)] & yuk
    if len(es):
        # dizileri say (parça sınırında kopma kabul; ölçüm kaba)
        d = np.diff(np.r_[0, es.astype(np.int8), 0]); bas_i = np.nonzero(d == 1)[0]; bit_i = np.nonzero(d == -1)[0]
        uz = bit_i - bas_i + 1
        duz_dizi += int(np.sum(uz >= 3)); en_uzun_duz = max(en_uzun_duz, int(uz.max()) if len(uz) else 0)
    w = int(0.05 * SR); n = len(x) // w
    if n: r50.append(10 * np.log10((x[: n * w].reshape(n, w).astype(np.float64) ** 2).mean(1) + 1e-20))
    y = np.concatenate([kalan, x])
    i = 0
    while i + N <= len(y): P += np.abs(np.fft.rfft(y[i:i + N] * h)) ** 2; nsp += 1; i += N // 2
    kalan = y[i:]
p.wait()
if toplam == 0: sys.exit("ses okunamadı (izi kontrol et: --iz)")
r = np.concatenate(r50) if r50 else np.array([-120.0]); act = r[r > -75]
f = np.fft.rfftfreq(N, 1 / SR); db = lambda v: 10 * np.log10(v + 1e-20)
band = lambda lo, hi: db(np.sum(P[(f >= lo) & (f < hi)]))
ref = band(500, 2000)
def cizgi(f0):
    i = int(np.argmin(abs(f - f0))); nb = np.r_[P[i - 12:i - 4], P[i + 5:i + 13]]
    return float(db(P[i - 1:i + 2].max()) - db(np.median(nb)))
# EBU R128
e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *zam, "-i", a.dosya, "-map", f"0:a:{a.iz}", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
oz = e[e.rfind("Summary:"):]
g = lambda k: (lambda m: float(m.group(1)) if m else None)(re.search(k + r":\s+(-?[\d.]+|-inf)", oz))
O = {"dosya": a.dosya, "sure_sn": round(toplam / SR, 2), "tepe_dBFS": round(20 * np.log10(tepe + 1e-12), 2),
     "kirpik_ornek_ge_-0.1dBFS": kirpik, "duz_tepe_dizisi_ge3": duz_dizi, "en_uzun_duz_tepe_ornek": en_uzun_duz,
     "en_cok_kirpik_saniyeler": sorted(kirpik_sn.items(), key=lambda kv: -kv[1])[:8],
     "gurultu_tabani_dBFS_p10_50ms": round(float(np.percentile(act, 10)), 1) if len(act) else None,
     "konusma_dBFS_p90_50ms": round(float(np.percentile(r, 90)), 1)}
O["snr_kaba_dB"] = round(O["konusma_dBFS_p90_50ms"] - O["gurultu_tabani_dBFS_p10_50ms"], 1) if O["gurultu_tabani_dBFS_p10_50ms"] is not None else None
for lo, hi, ad in [(20, 60, "20-60Hz_gumbur"), (60, 150, "60-150Hz"), (150, 350, "150-350Hz_bogukluk"), (2000, 5000, "2-5kHz_sertlik"), (5000, 9000, "5-9kHz_islik"), (9000, 16000, "9-16kHz_hava")]:
    O[ad + "_rel_dB"] = round(float(band(lo, hi) - ref), 1)
O["50Hz_cizgi_dB"] = round(cizgi(50), 1); O["100Hz_cizgi_dB"] = round(cizgi(100), 1)
O["LUFS_I"] = g("I"); O["LRA_LU"] = g("LRA"); O["gercek_tepe_dBTP"] = g("Peak")
U = []
if duz_dizi or kirpik: U.append(f"KAYIT KIRPILMIŞ: {kirpik} örnek ≥ -0,1 dBFS, {duz_dizi} düz tepe dizisi (en uzun {en_uzun_duz} örnek = {en_uzun_duz / 48:.1f} ms). Onarılamaz; mikrofon kazancını düşürüp yeniden kaydı kullanıcıya SOR, olmuyorsa en kötü saniyeleri dinlet.")
if max(O["50Hz_cizgi_dB"], O["100Hz_cizgi_dB"]) >= 10: U.append(f"Şebeke uğultusu: 50 Hz {O['50Hz_cizgi_dB']} dB / 100 Hz {O['100Hz_cizgi_dB']} dB komşu bantların üstünde (uğultuyu işaretli bantlarda ayrıca kontrol et).")
if O["snr_kaba_dB"] is not None and O["snr_kaba_dB"] < 25: U.append(f"Gürültülü: kaba SNR {O['snr_kaba_dB']} dB.")
O["uyarilar"] = U
for k, v in O.items():
    if k != "uyarilar": print(f"{k}: {v}")
print("\n".join("UYARI: " + u for u in U) if U else "uyarı yok")
if a.json: json.dump(O, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
