#!/usr/bin/env python3
"""Efekt katmanının profili (forn-edit; 3 Aralık 2026 gelişim turu). GÖSTERGE; hedef değil, kulağın yerine geçmez.

  python3 -I efekt_profil.py --efekt <katman-efekt.wav> --konusma <master.wav> [--kazanc <dB>] [--bas <sn> --son <sn>] [--json <çıktı>]
  (ffmpeg ve numpy ister)

Konuşmasız efekt katmanını konuşmayla yan yana ölçer. --kazanc: efekt katmanı miksin son kazancıyla yazıldıysa konuşmaya da
uygulanacak dB (ör. -0.8). Aynı sayılar iki videoda yan yana konunca anlam taşır; tek başına bir sayı "iyi" ya da "kötü" demez.

Ne ölçer (efekt bölgesi = efektin, konuşmanın etkin medyanının 45 dB altını geçtiği kesintisiz yer; 250 ms'den kısa aralar birleşir):
  dakikada bölge · bölge tepesi − konuşma medyanı (medyan, p10, p90, yayılım) · ağırlık merkezi (Hz) ve baskın bant dağılımı ·
  telefon bandında (500 Hz–8 kHz) tepe − konuşma ·
  efektsiz en uzun aralık ve 15 sn'den uzun aralık sayısı · 1–4 kHz'te konuşma/efekt payı (konuşma etkinken, p10).

Bu ölçüm ritmi veya efekt seçimini tek başına değerlendirmez.
"""
import argparse, json, subprocess, sys
import numpy as np

def oku(yol, bas, sure, sr=24000):
    k = ['ffmpeg', '-v', 'error']
    if bas: k += ['-ss', str(bas)]
    if sure: k += ['-t', str(sure)]
    k += ['-i', yol, '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-']
    return np.frombuffer(subprocess.run(k, capture_output=True, check=True).stdout, np.float32).copy()

def stft(x, sr, n=1024, h=240):
    nfr = (len(x) - n) // h; w = np.hanning(n).astype(np.float32)
    out = np.empty((nfr, n // 2 + 1), dtype=np.float32)
    for s in range(0, nfr, 20000):
        i = np.arange(s, min(nfr, s + 20000))[:, None] * h + np.arange(n)[None, :]
        out[s:s + len(i)] = np.abs(np.fft.rfft(x[i] * w, axis=1)) ** 2
    return out, np.fft.rfftfreq(n, 1 / sr)

def bant(S, f, lo, hi): return 10 * np.log10(S[:, (f >= lo) & (f < hi)].sum(1) + 1e-12)

def main():
    a = argparse.ArgumentParser(); a.add_argument('--efekt', required=True); a.add_argument('--konusma', required=True)
    a.add_argument('--kazanc', type=float, default=0.0); a.add_argument('--bas', type=float, default=0.0)
    a.add_argument('--son', type=float, default=0.0); a.add_argument('--json')
    A = a.parse_args(); sure = (A.son - A.bas) if A.son else 0
    ef = oku(A.efekt, A.bas, sure); kon = oku(A.konusma, A.bas, sure) * 10 ** (A.kazanc / 20)
    n = min(len(ef), len(kon)); sr = 24000
    S, f = stft(ef[:n], sr); K, _ = stft(kon[:n], sr); n = min(len(S), len(K)); S = S[:n]; K = K[:n]
    e = bant(S, f, 20, 12000); k = bant(K, f, 20, 12000); T = n * 0.01
    kmed = np.median(k[k > np.percentile(k, 50)])
    idx = np.where(e > kmed - 45)[0]; ev = []
    if len(idx):
        s = p = idx[0]
        for i in idx[1:]:
            if i - p > 25: ev.append((s, p)); s = i
            p = i
        ev.append((s, p))
    ev = [(x, y) for x, y in ev if y - x >= 3]
    r = dict(sure_sn=round(T, 1), efekt_bolgesi=len(ev))
    if ev:
        pk = np.array([e[x:y + 1].max() for x, y in ev]) - kmed
        cen = np.array([(S[x:y + 1].sum(0) * f).sum() / S[x:y + 1].sum() for x, y in ev]); st = np.array([x * .01 for x, y in ev])
        ep = bant(S, f, 500, 8000); kp = bant(K, f, 500, 8000); kpmed = np.median(kp[k > np.percentile(k, 50)])
        pkp = np.array([ep[x:y + 1].max() - kpmed for x, y in ev])
        B = [(20, 150), (150, 400), (400, 1000), (1000, 2500), (2500, 6000), (6000, 12000)]; bask = []
        for x, y in ev:
            P = S[x:y + 1].sum(0); bask.append(int(np.argmax([P[(f >= lo) & (f < hi)].sum() for lo, hi in B])))
        bask = np.bincount(bask, minlength=6)
        gaps = np.diff(np.r_[0, st, T])
        r.update(dakikada=round(len(ev) / T * 60, 1),
                 tepe_konusmaya_medyan_db=round(float(np.median(pk)), 1), tepe_p10_db=round(float(np.percentile(pk, 10)), 1),
                 tepe_p90_db=round(float(np.percentile(pk, 90)), 1), yayilim_p90_p10_db=round(float(np.percentile(pk, 90) - np.percentile(pk, 10)), 1),
                 agirlik_merkezi_medyan_hz=int(np.median(cen)),
                 baskin_bant_yuzde={'<150': int(round(100 * bask[0] / len(ev))), '150-400': int(round(100 * bask[1] / len(ev))),
                                    '400-1k': int(round(100 * bask[2] / len(ev))), '1k-2k5': int(round(100 * bask[3] / len(ev))),
                                    '2k5-6k': int(round(100 * bask[4] / len(ev))), '>6k': int(round(100 * bask[5] / len(ev)))},
                 telefon_tepe_konusmaya_medyan_db=round(float(np.median(pkp)), 1), telefon_m25_alti=int(np.sum(pkp < -25)),
                 en_uzun_bosluk_sn=round(float(gaps.max()), 1), bosluk_15sn_ustu=int(np.sum(gaps > 15)))
        kb = bant(K, f, 1000, 4000); eb = bant(S, f, 1000, 4000); w = 10; m = len(kb) // w
        kb2 = 10 * np.log10((10 ** (kb[:m * w] / 10)).reshape(m, w).mean(1)); eb2 = 10 * np.log10((10 ** (eb[:m * w] / 10)).reshape(m, w).mean(1))
        ka = kb2 > np.median(kb2) - 10
        r['konusma_bandi_pay_p10_db'] = round(float(np.percentile(kb2[ka] - eb2[ka], 10)), 1)
        r['olaylar'] = [[round(A.bas + x * .01, 2), round((y - x) * .01, 2), round(float(p), 1), int(c)] for (x, y), p, c in zip(ev, pk, cen)]
    if A.json: json.dump(r, open(A.json, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({x: r[x] for x in r if x != 'olaylar'}, ensure_ascii=False, indent=1))

if __name__ == '__main__': main()
