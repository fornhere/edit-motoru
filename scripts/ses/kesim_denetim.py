#!/usr/bin/env python3
"""Konuşma kesimi kontrolü (forn-edit adım 0a; 23 Kasım 2026 gelişim turu).

Yalnız ses dosyasına bakar; kesim listesinin (EDL) biçimini bilmez, çünkü her video kendi kesim betiğini yazdı.
Bulduğu her şey ADAYDIR: dinlenecek saniyelerin listesi. Kulak (kullanıcı ya da dar soruyla Astra) karar verir.

  python3 -I kesim_denetim.py <master.wav> [--onceki <eski-master.wav>] [--klip <klasör>] [--json <çıktı.json>]

Ne arar:
  sifir   : sesin dijital sıfıra düştüğü ≥15 ms'lik yerler; çevresindeki ses −60 dBFS'ten yüksekse "delik" gibi duyulabilir.
  dusus   : konuşmadan sessizliğe geçen kenarda 10 ms içinde ≥19 dB düşüş (200–4000 Hz ya da 4–10 kHz bandında): kelime sonu /
            hece kesilmiş olabilir. Doğal kelime sonu söner. Kelime ortasındaki yutmayı (sessizliğe varmayan) bulmaz.
  sicrama : konuşma seviyesinin kalıcı değişmesi (sonraki 20 sn ile önceki 20 sn arasında ≥ 2 dB): bölümler arası ses farkı.
  bosluk  : 2 sn'den uzun dijital sıfır; bilerek bırakılmış sözsüz pay olabilir, delik sayılmaz, klibi çıkmaz.
  degisen : --onceki verilirse, eski sürüme göre eklenen ya da değişen aralıklar (yeni dosyanın saniyesiyle; "sessizdi, artık değil",
            susturulan hece, değişen çekim). Genel kazanç ve ≤ 3 dB grup eşitlemesi sayılmaz.
  cikan   : --onceki verilirse, eski sürümden çıkarılan ses (yeni dosyada çıkarıldığı yer). Dinleyici her turda yalnız bunları dinler.
--klip: her aday için çevresinden 3 sn'lik mp3 (ad: <tür>-<mm.ss.mmm>.mp3).
Gerekenler: ffmpeg, numpy.
"""
import argparse, json, os, subprocess, sys
import numpy as np

SR = 48000
F = 240  # 5 ms


def oku(yol):
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", yol, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)


def zarf(x, f=F):
    n = len(x) // f
    p = (x[: n * f].astype(np.float64).reshape(n, f) ** 2).mean(1)
    return 10 * np.log10(p + 1e-14)


def sa(t):
    return f"{int(t // 60):02d}:{t % 60:06.3f}"


def sifirlar(x, env):
    z = np.abs(x) < 1e-7
    d = np.diff(np.r_[0, z.view(np.int8), 0])
    bas, bit = np.where(d == 1)[0], np.where(d == -1)[0]
    out = []
    for b, e in zip(bas, bit):
        sure = (e - b) / SR
        if sure < 0.015:
            continue
        fb, fe = b // F, e // F
        cevre = np.r_[env[max(0, fb - 40):fb], env[fe + 1:fe + 41]]
        cevre = cevre[cevre > -120]
        ton = float(np.median(cevre)) if len(cevre) else -120.0
        if b == 0 or e >= len(x) - 1:
            continue  # dosyanın başı / sonu
        if sure > 2:  # bilerek bırakılmış sözsüz pay (film, ekran sesi) olabilir; delik sayılmaz
            out.append({"tur": "bosluk", "sn": round(b / SR, 3), "sure_ms": round(sure * 1000)})
            continue
        out.append({"tur": "sifir", "sn": round(b / SR, 3), "sure_ms": round(sure * 1000), "cevre_dBFS": round(ton, 1),
                    "duyulabilir": ton > -60})
    return out


def bantlar(x):
    """10 ms pencere, 5 ms adım: 200–4000 Hz ve 4–10 kHz bant seviyesi + tam bant (dB). Parça parça (bellek)."""
    N, n = 2 * F, (len(x) - 2 * F) // F
    f = np.fft.rfftfreq(N, 1 / SR); orta, ince = (f >= 200) & (f < 4000), (f >= 4000) & (f < 10000)
    pen = np.hanning(N); M, H, T = [], [], []
    for b in range(0, n, 20000):
        k = np.arange(b, min(n, b + 20000))
        W = x[np.arange(N)[None, :] + F * k[:, None]].astype(np.float64) * pen
        S = np.abs(np.fft.rfft(W, axis=1)) ** 2
        M.append(10 * np.log10(S[:, orta].mean(1) + 1e-14)); H.append(10 * np.log10(S[:, ince].mean(1) + 1e-14))
        T.append(10 * np.log10((W ** 2).mean(1) + 1e-14))
    return np.concatenate(M), np.concatenate(H), np.concatenate(T)


def dususler(x, esik=19.0):
    """Konuşmadan sessizliğe (≥60 ms) geçen her kenarda, kenardan 10 ms önce ile kenar arasındaki düşüş, iki bantta ayrı.
    Doğal kelime sonu söner; kesilmiş hece birden düşer. Ölçüt 19 Kasım'da kullanıcının kulağıyla bulduğu sekiz yerle ayarlandı:
    eşik 19 dB'de sekizin altısı ilk 25 aday içinde (konusma-v3.wav, 347 kenar)."""
    M, H, T = bantlar(x)
    n = len(T)
    taban = np.repeat([np.percentile(T[max(0, i - 400):i + 400], 5) for i in range(0, n, 50)], 50)[:n]
    sus = T < taban + 10
    out, i = [], 1
    while i < n - 12:
        if sus[i] and not sus[i - 1] and sus[i:i + 12].all():
            dm, dh = M[i - 2] - M[i], H[i - 2] - H[i]
            if max(dm, dh) >= esik:
                out.append({"tur": "dusus", "sn": round(i * F / SR, 3), "orta_bant_dB": round(float(dm), 1),
                            "ince_bant_dB": round(float(dh), 1)})
            i += 12
        i += 1
    return out


def sicramalar(x, L=20, esik=2.0):
    """Konuşma seviyesinin kalıcı değişmesi: her saniyede, sonraki 20 sn'nin konuşma seviyesi ortancası eksi önceki 20 sn'ninki;
    yerel en büyük ≥ 2 dB. 19 Kasım'daki "04:14 ses bir anda yükseliyor" yerini 04:17'de +4,5 dB olarak buldu."""
    G = 2400
    n = len(x) // G
    e = 10 * np.log10((x[: n * G].astype(np.float64).reshape(n, G) ** 2).mean(1) + 1e-14)
    s = []
    for k in range(n // 20):
        a = e[k * 20:(k + 1) * 20]; a = a[a > -40]
        s.append(float(np.median(a)) if len(a) >= 5 else np.nan)
    s = np.array(s); d = np.full(len(s), np.nan)
    for t in range(L, len(s) - L):
        if np.isfinite(s[t:t + L]).any() and np.isfinite(s[t - L:t]).any():
            d[t] = np.nanmedian(s[t:t + L]) - np.nanmedian(s[t - L:t])
    out, son = [], -10 ** 9
    for t in range(L, len(s) - L):
        if np.isfinite(d[t]) and abs(d[t]) >= esik and abs(d[t]) == np.nanmax(np.abs(d[max(L, t - L):t + L])) and t - son > L:
            out.append({"tur": "sicrama", "sn": float(t), "fark_dB": round(float(d[t]), 1)})
            son = t
    return out


def iz(x):
    """50 ms zarf (dB), dosyanın konuşma ortancasına göre: genel kazanç farkı karşılaştırmayı bozmasın."""
    G = 2400
    n = len(x) // G
    e = np.maximum(10 * np.log10((x[: n * G].astype(np.float64).reshape(n, G) ** 2).mean(1) + 1e-14), -80)
    return e - np.median(e[e > -45])


def degisenler(x, eski, P=20, ADIM=10):
    """Eski sürümün her 1 sn'lik parçası yeni sürümde aranır (sırayı izleyerek, en küçük ortalama fark). Bulunan parçanın altında
    kalan yeni kareler "aynı" sayılır; yine de tek karede 12 dB'den büyük fark varsa (susturulan hece, dolgu, uğultu) o kare
    "değişti" olur. Hiçbir parçanın altında kalmayan yeni kareler eklenmiş ya da değişmiş sestir; eşleşemeyen eski parçalar
    çıkarılmış sestir (yeni dosyada çıkarıldığı yer). Kazanç ve grup seviyesi eşitlemesi (≤ 3 dB) değişiklik sayılmaz."""
    A, B = iz(eski), iz(x)
    W = np.lib.stride_tricks.sliding_window_view(B, P)
    kapsandi = np.zeros(len(B), bool); farkli = np.zeros(len(B), bool); cikan = []
    beklenen = 0
    sira = list(range(0, len(A) - P + 1, ADIM))
    if sira and sira[-1] != len(A) - P:
        sira.append(len(A) - P)  # dosyanın kuyruğu da aransın
    for i in sira:
        c = A[i:i + P]
        en_iyi = None
        for yaricap in (200, 1200):
            lo, hi = max(0, beklenen - yaricap), min(len(W), beklenen + yaricap)
            if hi <= lo:
                continue
            mad = np.abs(W[lo:hi] - c).mean(1)
            j = int(np.argmin(mad + 1e-4 * np.abs(np.arange(lo, hi) - beklenen)))  # eşitlikte (sessiz pay) beklenen yere en yakın
            if mad[j] < 3.0:
                en_iyi = lo + j
                break
        if en_iyi is None:
            cikan.append(min(beklenen, len(B) - 1))
            beklenen += ADIM
            continue
        kapsandi[en_iyi:en_iyi + P] = True
        farkli[en_iyi:en_iyi + P] |= np.abs(B[en_iyi:en_iyi + P] - c) > 12
        beklenen = en_iyi + ADIM
    deg = (~kapsandi) | farkli
    out = []
    d = np.diff(np.r_[0, deg.astype(np.int8), 0])
    ar = [[s * 0.05, e * 0.05] for s, e in zip(np.where(d == 1)[0], np.where(d == -1)[0])]
    birlesik = []
    for s, e in ar:
        if birlesik and s - birlesik[-1][1] < 0.5:
            birlesik[-1][1] = e
        else:
            birlesik.append([s, e])
    for s, e in birlesik:
        out.append({"tur": "degisen", "sn": round(s, 2), "sure_ms": round((e - s) * 1000)})
    son = -10.0
    for k in cikan:
        t = round(k * 0.05, 2)
        if t - son > 1.5:
            out.append({"tur": "cikan", "sn": t})
        son = t
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("master")
    p.add_argument("--onceki")
    p.add_argument("--klip")
    p.add_argument("--json")
    a = p.parse_args()
    x = oku(a.master)
    env = zarf(x)
    bul = sifirlar(x, env) + dususler(x) + sicramalar(x)
    if a.onceki:
        bul += degisenler(x, oku(a.onceki))
    bul.sort(key=lambda r: r["sn"])
    say = {t: sum(r["tur"] == t for r in bul) for t in ("sifir", "dusus", "sicrama", "degisen", "cikan", "bosluk")}
    print(f"{a.master}: {len(x) / SR:.3f} sn · " + " · ".join(f"{t} {n}" for t, n in say.items()))
    sd = [r for r in bul if r["tur"] == "sifir"]
    if sd:
        print(f"  dijital sıfır: {sum(r['duyulabilir'] for r in sd)} tanesi duyulabilir (çevre > −60 dBFS), toplam "
              f"{sum(r['sure_ms'] for r in sd) / 1000:.1f} sn")
    for r in bul:
        ek = {k: v for k, v in r.items() if k not in ("tur", "sn")}
        print(f"  {sa(r['sn'])}  {r['tur']:<8} " + " ".join(f"{k}={v}" for k, v in ek.items()))
    if a.klip:
        os.makedirs(a.klip, exist_ok=True)
        for r in bul:
            if r["tur"] == "bosluk" or (r["tur"] == "sifir" and not r["duyulabilir"]):
                continue
            bas = max(0.0, r["sn"] - 1.5)
            sure = 3.0 + (r.get("sure_ms", 0) / 1000 if r["tur"] == "degisen" else 0)
            ad = os.path.join(a.klip, f"{r['tur']}-{sa(r['sn']).replace(':', '.')}.mp3")
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", f"{bas:.3f}", "-t", f"{sure:.3f}", "-i", a.master,
                            "-c:a", "libmp3lame", "-q:a", "4", ad], check=True)
        print(f"  klipler: {a.klip}")
    if a.json:
        json.dump({"master": a.master, "sure_sn": round(len(x) / SR, 3), "sayilar": say, "adaylar": bul},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
