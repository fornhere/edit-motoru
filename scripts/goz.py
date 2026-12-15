#!/usr/bin/env python3
"""Kısa aralığın karelerini ve ses seviyesini bir panoda gösterir.
Bir videonun kısa bir aralığına durağan tek kareyle değil ZAMAN İÇİNDE bakmak için tek pano üretir:
  üstte  : aralığın sık kareleri (varsayılan 4 kare/sn), her karede videonun kendi saniyesi
  altta  : aynı zaman ekseninde görüntü değişimi eğrisi (20 kare/sn, 192x108 gri; ardışık iki kare arasında
           8 gri düzeyden fazla değişen piksellerin yüzdesi; ortalama fark koyu zeminli işi olduğundan sakin okuyordu),
           büyük değişim işaretleri ve ses düzeyi (dBFS, 50 ms pencereler)
Kare satırlarının alttaki eksende kapladığı yer açık/koyu bantla gösterilir; satır ile eğri böyle eşleşir.

Kullanım:
  goz.py <video> <bas_sn> <sure_sn> <cikti.jpg> [--fps 4] [--kolon 8] [--genislik 240] [--ad ETIKET] [--esik 25]

Bu bir gösterge üretir, karar vermez. Pano üretmek yetmez: Read ile bakılır. Sesi duymaz; yalnız düzeyini çizer.
Aynı --fps/--kolon/--genislik ile üretilen iki pano yan yana okunabilir (referans ve bizim iş aynı ölçekte).
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import shutil, subprocess
def system_font():
    if os.environ.get('EDIT_FONT'):
        return os.environ['EDIT_FONT']
    if shutil.which('fc-match'):
        name=subprocess.check_output(['fc-match','-f','%{file}', 'sans:bold'],text=True).strip()
        if name:
            return name
    return "DejaVuSans.ttf"
FONT = system_font()
OW, OH, OFPS = 192, 108, 20         # ölçüm çözünürlüğü ve hızı
SR, PEN = 8000, 400                # ses: 8 kHz mono, 50 ms pencere

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("bas", type=float); ap.add_argument("sure", type=float); ap.add_argument("cikti")
ap.add_argument("--fps", type=float, default=4); ap.add_argument("--kolon", type=int, default=8)
ap.add_argument("--genislik", type=int, default=240); ap.add_argument("--ad", default=None)
ap.add_argument("--esik", type=float, default=25.0)
a = ap.parse_args()
ad = a.ad or os.path.splitext(os.path.basename(a.video))[0]
os.makedirs(os.path.dirname(os.path.abspath(a.cikti)), exist_ok=True)


def ff(*arg, **kw):
    return subprocess.run(["nice", "-n", "10", "ffmpeg", "-nostdin", "-v", "error", "-threads", "4", *arg], **kw)


# 1) sık kare panosu
adet = int(round(a.sure * a.fps)); satir = -(-adet // a.kolon)
tmp = tempfile.mkdtemp(prefix="goz_")
pano = os.path.join(tmp, "pano.png")
vf = (f"fps={a.fps},scale={a.genislik}:-2:flags=area,"
      f"drawtext=fontfile={FONT}:text='%{{pts\\:hms\\:{a.bas}}}':x=4:y=3:fontsize=13:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=3,"
      f"tile={a.kolon}x{satir}:padding=3:margin=0:color=0x101010")
r = ff("-y", "-ss", f"{a.bas:.3f}", "-t", f"{a.sure:.3f}", "-i", a.video, "-an", "-vf", vf, "-frames:v", "1", pano,
       capture_output=True, text=True)
if r.returncode or not os.path.exists(pano):
    sys.exit(f"pano üretilemedi: {r.stderr.strip()[:300]}")
P = Image.open(pano).convert("RGB")

# 2) görüntü değişimi (akışla; yalnız fark dizisi tutulur)
p = subprocess.Popen(["nice", "-n", "10", "ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-ss", f"{a.bas:.3f}", "-t", f"{a.sure:.3f}",
                      "-i", a.video, "-an", "-vf", f"fps={OFPS},scale={OW}:{OH}:flags=area,format=gray", "-f", "rawvideo", "-"],
                     stdout=subprocess.PIPE)
n = OW * OH; onceki = None; fark = []
while True:
    b = p.stdout.read(n)
    if len(b) < n:
        break
    f = np.frombuffer(b, dtype=np.uint8).astype(np.int16)
    if onceki is not None:
        fark.append(float((np.abs(f - onceki) > 8).mean() * 100.0))
    onceki = f
p.wait()
fark = np.array(fark, dtype=np.float32)
tf = (np.arange(len(fark)) + 1) / OFPS                      # aralığın başına göre saniye

# 3) ses düzeyi
r = ff("-ss", f"{a.bas:.3f}", "-t", f"{a.sure:.3f}", "-i", a.video, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-", capture_output=True)
s = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
if len(s) >= PEN:
    k = len(s) // PEN
    rms = np.sqrt((s[: k * PEN].reshape(k, PEN) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms); ts = (np.arange(k) + 0.5) * PEN / SR
else:
    db = np.array([]); ts = np.array([])

# 4) özet sayılar (gösterge)
ust = fark > a.esik
olay_i = np.where(ust & ~np.concatenate([[False], ust[:-1]]))[0] if len(fark) else np.array([], dtype=int)
olay_t = tf[olay_i] if len(olay_i) else np.array([])
dk = a.sure / 60
sn = int(len(fark) // OFPS)
sn_ort = fark[: sn * OFPS].reshape(sn, OFPS).mean(axis=1) if sn else np.array([])
ozet = {
    "ad": ad, "video": os.path.abspath(a.video), "bas_sn": a.bas, "sure_sn": a.sure,
    f"buyuk_degisim_dk(esik{a.esik:g})": round(len(olay_i) / dk, 1) if dk else None,
    "buyuk_degisim_arasi_medyan_sn": round(float(np.median(np.diff(olay_t))), 2) if len(olay_t) > 2 else None,
    "en_uzun_degisimsiz_sn": round(float(np.max(np.diff(np.concatenate([[0], olay_t, [a.sure]])))), 2),
    "degisen_piksel_medyan_yuzde": round(float(np.median(sn_ort)), 2) if sn else None,
    "sakin_sn_orani(ort<1)": round(float((sn_ort < 1.0).mean()), 2) if sn else None,
    "ses_medyan_dbfs": round(float(np.median(db)), 1) if len(db) else None,
    "sessiz_pay(<-45dB)": round(float((db < -45).mean()), 2) if len(db) else None,
    "ses_dinlendi_mi": "hayır; yalnız düzey çizildi",
}

# 5) eksen şeridi
W = P.width; SOL, SAG = 46, 10; HG, HS, BAS_H = 150, 90, 30
E = Image.new("RGB", (W, BAS_H + HG + HS + 34), (16, 16, 16)); d = ImageDraw.Draw(E)
fk = ImageFont.truetype(FONT, 12); fb = ImageFont.truetype(FONT, 15)
x = lambda t: SOL + (W - SOL - SAG) * t / a.sure
d.text((6, 6), f"{ad}   {a.bas:g}–{a.bas + a.sure:g} sn   büyük değişim {ozet[f'buyuk_degisim_dk(esik{a.esik:g})']}/dk   "
               f"en uzun değişimsiz {ozet['en_uzun_degisimsiz_sn']} sn   sakin saniye {ozet['sakin_sn_orani(ort<1)']}", font=fb, fill=(235, 235, 235))
y0 = BAS_H; y1 = y0 + HG; y2 = y1 + HS
satir_sn = a.kolon / a.fps
for i in range(satir):                                       # kare satırı bantları
    t0, t1 = i * satir_sn, min((i + 1) * satir_sn, a.sure)
    d.rectangle([x(t0), y0, x(t1), y2], fill=(30, 30, 30) if i % 2 == 0 else (22, 22, 22))
    d.text((x(t0) + 3, y0 + 2), f"satır {i + 1}", font=fk, fill=(120, 120, 120))
for t in range(int(a.sure) + 1):                             # saniye çizgileri
    d.line([x(t), y0, x(t), y2], fill=(52, 52, 52))
    if a.sure <= 24 or t % 2 == 0:
        d.text((x(t) - 8, y2 + 3), f"{a.bas + t:g}", font=fk, fill=(170, 170, 170))
TAVAN = 100.0                                                # eksen tavanı (değişen piksel yüzdesi)
yg = lambda v: y1 - 4 - (HG - 22) * min(v, TAVAN) / TAVAN
d.line([SOL, yg(a.esik), W - SAG, yg(a.esik)], fill=(90, 60, 60))
d.text((4, yg(a.esik) - 7), f"{a.esik:g}", font=fk, fill=(150, 100, 100))
d.text((4, y0 + 18), "değ. %", font=fk, fill=(200, 200, 200))
if len(fark) > 1:
    d.line([(x(t), yg(v)) for t, v in zip(tf, fark)], fill=(240, 240, 240), width=1)
for t in olay_t:
    d.line([x(t), y0 + 16, x(t), y1 - 2], fill=(230, 70, 60), width=1)
    d.polygon([(x(t) - 4, y0 + 16), (x(t) + 4, y0 + 16), (x(t), y0 + 23)], fill=(230, 70, 60))
d.line([SOL, y1, W - SAG, y1], fill=(70, 70, 70))
ys = lambda v: y2 - 4 - (HS - 10) * (min(max(v, -60.0), 0.0) + 60.0) / 60.0
d.text((4, y1 + 4), "ses dB", font=fk, fill=(255, 200, 90))
for v in (-45, -20):
    d.line([SOL, ys(v), W - SAG, ys(v)], fill=(48, 44, 34)); d.text((18, ys(v) - 7), f"{v}", font=fk, fill=(130, 110, 60))
if len(db) > 1:
    d.line([(x(t), ys(v)) for t, v in zip(ts, db)], fill=(255, 200, 90), width=1)

S = Image.new("RGB", (W, P.height + E.height), (16, 16, 16)); S.paste(P, (0, 0)); S.paste(E, (0, P.height))
S.save(a.cikti, quality=88)
json.dump(ozet, open(os.path.splitext(a.cikti)[0] + ".json", "w"), ensure_ascii=False, indent=1)
os.remove(pano); os.rmdir(tmp)
print(json.dumps(ozet, ensure_ascii=False))
print(f"{a.cikti}  ({S.width}x{S.height}, {adet} kare, {satir} satır × {satir_sn:g} sn) → şimdi Read ile BAK")
