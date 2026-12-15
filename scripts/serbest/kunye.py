#!/usr/bin/env python3
"""Künye: bölümlerin atif.json dosyalarından sol alt, saydam, kısa süreli isim yazıları.

Kullanım: kunye.py <cikti_dizini> <girdi_kaymasi> <taban_etiketi> <bolumler.json>
  bolumler.json: [{"ad": "b01", "video": "…-1080p30.mp4", "atif": "…/atif.json", "kare": 2001}, …] (sırayla; fps 30)
  İsteğe bağlı üst düzey biçim: {"fps": 30, "ekranda_yok": ["İş adı parçası"], "bolumler": [...]}
Çıktı: kunye.json (zaman çizelgesi), k-NN.png (saydam yazı görselleri), kunye.ffscript (ffmpeg filter_complex gövdesi),
       kunye-girdiler.txt (ffmpeg -i satırları).
"""
import json, os, sys, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BURASI = os.path.dirname(os.path.abspath(__file__))
import shutil, subprocess
def system_font():
    if os.environ.get('EDIT_FONT'):
        return os.environ['EDIT_FONT']
    if shutil.which('fc-match'):
        name=subprocess.check_output(['fc-match','-f','%{file}', 'sans:bold'],text=True).strip()
        if name:
            return name
    return "DejaVuSans.ttf"
YAZI = system_font()
BOLUMLER = []          # (ad, atif.json yolu, videodaki başlangıç sn, süre sn) — bolumler.json'dan dolar
GOSTER = 3.2      # sn ekranda
GECIKME = 0.35    # iş göründükten sonra
TEKRAR = 40.0     # aynı kişi bu kadar saniye içinde yeniden yazılmaz
EN_KISA = 1.0     # bundan kısa görünen iş için yazı konmaz
BOY = 27          # punto (1080p)
SOL, ALT = 54, 50


def satirlar(d):
    if isinstance(d, dict):
        for k in ('isler', 'atiflar', 'atif', 'liste', 'kayitlar'):
            if isinstance(d.get(k), list):
                return d[k]
        return [v for v in d.values() if isinstance(v, dict)]
    return d if isinstance(d, list) else []


def araliklar(s):
    for k in ('araliklar', 'araliklar_sn', 'saniyeler', 'aralik', 'ekranda', 'ekran_araliklari', 'gorunme', 'gorundugu'):
        v = s.get(k)
        if v:
            out = []
            for a in v:
                if isinstance(a, dict) and isinstance(a.get('sn'), (list, tuple)):
                    b, e = a['sn'][0], a['sn'][1]          # bölüm zamanı (b3b, b4 biçimi)
                elif isinstance(a, dict):
                    b = a.get('bas', a.get('bas_sn', a.get('start')))
                    e = a.get('bit', a.get('bit_sn', a.get('end')))
                else:
                    b, e = a[0], a[1]
                if b is not None and e is not None:
                    out.append((float(b), float(e)))
            return out
    return []


# Görüntüde yer almayan işler.
EKRANDA_YOK = ()        # bolumler.json'daki "ekranda_yok" listesinden dolar


def bizim_mi(s):
    if s.get('bizim') is True:
        return True
    if any(k in str(s.get('is') or s.get('ad') or '') for k in EKRANDA_YOK):
        return True
    y = str(s.get('yapan') or '').lower()
    return y in ('', 'none', 'null', 'bizim', 'kanal', 'kanalın kendi işi')


def topla():
    olay, eksik = [], []
    for ad, yol, t0, sure in BOLUMLER:
        if not os.path.exists(yol):
            eksik.append(ad)
            continue
        for s in satirlar(json.load(open(yol))):
            if not isinstance(s, dict):
                continue
            ar = araliklar(s)
            if not ar:
                continue
            # saniyeler bölüm zamanında mı, video zamanında mı?
            mutlak = max(e for _, e in ar) > sure + 2.0
            yapan = s.get('yapan')
            isad = s.get('is') or s.get('ad') or s.get('isin_adi') or s.get('baslik') or ''
            for b, e in ar:
                if not mutlak:
                    b, e = b + t0, e + t0
                olay.append(dict(bolum=ad, bas=round(b, 2), bit=round(e, 2), yapan=yapan, isad=str(isad), bizim=bizim_mi(s)))
    return sorted(olay, key=lambda o: o['bas']), eksik


def kisa_ad(y):
    y = re.sub(r'\s+', ' ', str(y)).strip()
    y = re.sub(r'^Reddit u/', '', y)
    y = re.sub(r'\s*\((Reddit|Anthropic çalışanı|depo: [^)]*)\)', '', y)
    return y.strip()


def cizelge(olay):
    """Aynı kişinin bitişik aralıklarını birleştir, kısa yazıları yerleştir; üst üste binmesin."""
    son_yazi, cikti, mesgul = {}, [], 0.0
    aday = [o for o in olay if not o['bizim'] and o['bit'] - o['bas'] >= EN_KISA]
    i = 0
    while i < len(aday):
        o = aday[i]
        # aynı anda (1,5 sn içinde) görünen işler tek satırda, adlar " · " ile
        grup = [o]
        j = i + 1
        while j < len(aday) and aday[j]['bas'] - o['bas'] <= 1.5:
            grup.append(aday[j]); j += 1
        i = j
        adlar = []
        for g in grup:
            for ad in [a.strip() for a in kisa_ad(g['yapan']).split(' / ')]:
                if ad and ad not in adlar and not (ad in son_yazi and g['bas'] - son_yazi[ad] < TEKRAR):
                    adlar.append(ad)
        if not adlar:
            continue
        bit_is = max(g['bit'] for g in grup)
        bas = max(o['bas'] + GECIKME, mesgul + 0.15)
        if bas > bit_is - 0.8:      # iş çoktan gitti
            continue
        bit = min(bas + GOSTER + 0.5 * (len(adlar) - 1), max(bit_is, bas + 2.0))
        cikti.append(dict(bas=round(bas, 2), bit=round(bit, 2), yazi=' · '.join(adlar[:5]),
                          isad='; '.join(g['isad'] for g in grup)[:80], bolum=o['bolum']))
        for ad in adlar:
            son_yazi[ad] = bas
        mesgul = bit
    return cikti


def yazi_png(metin, yol):
    font = ImageFont.truetype(YAZI, BOY)
    gen = int(sum(font.getlength(c) for c in metin)) + 40
    yuk = BOY + 36
    golge = Image.new('RGBA', (gen, yuk), (0, 0, 0, 0))
    yazi = Image.new('RGBA', (gen, yuk), (0, 0, 0, 0))
    for im, renk in ((golge, (6, 12, 48, 150)), (yazi, (255, 255, 255, 150))):   # yazı %59 saydamlık
        d, x = ImageDraw.Draw(im), 20
        for c in metin:
            f = font
            d.text((x, 14), c, font=f, fill=renk)
            x += f.getlength(c)
    golge = golge.filter(ImageFilter.GaussianBlur(5))
    Image.alpha_composite(golge, yazi).save(yol)
    return gen, yuk


def main():
    global BOLUMLER, EKRANDA_YOK
    cik = sys.argv[1]
    d = json.load(open(sys.argv[4]))
    liste = d['bolumler'] if isinstance(d, dict) else d
    fps = (d.get('fps', 30) if isinstance(d, dict) else 30)
    EKRANDA_YOK = tuple(d.get('ekranda_yok', ())) if isinstance(d, dict) else ()
    t = 0.0
    for b in liste:
        sure = b['kare'] / fps
        BOLUMLER.append((b['ad'], b.get('atif', ''), t, sure)); t += sure
    os.makedirs(cik, exist_ok=True)
    olay, eksik = topla()
    ciz = cizelge(olay)
    kay = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    taban = sys.argv[3] if len(sys.argv) > 3 else '[0:v]'
    girdi, filt, onceki = [], [], taban
    for i, c in enumerate(ciz):
        p = f'{cik}/k-{i:02d}.png'
        g, y = yazi_png(c['yazi'], p)
        c['png'] = p
        sure = c['bit'] - c['bas']
        girdi.append(f"-loop 1 -t {sure:.2f} -i {p}")
        filt.append(f"[{i+kay}:v]format=rgba,fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st={sure-0.4:.2f}:d=0.4:alpha=1,"
                    f"setpts=PTS+{c['bas']:.2f}/TB[k{i}]")
        son = f'[v{i}]'
        filt.append(f"{onceki}[k{i}]overlay=x={SOL-20}:y=H-{ALT}-{y}+14:eof_action=pass:enable='between(t,{c['bas']:.2f},{c['bit']:.2f})'{son}")
        onceki = son
    json.dump(dict(eksik_bolum=eksik, olay_sayisi=len(olay), kunye=ciz, son_etiket=onceki), open(f'{cik}/kunye.json', 'w'), ensure_ascii=False, indent=1)
    open(f'{cik}/kunye.ffscript', 'w').write(';\n'.join(filt))
    open(f'{cik}/kunye-girdiler.txt', 'w').write('\n'.join(girdi))
    print(f"olay {len(olay)} · künye {len(ciz)} · atıfı eksik bölüm: {eksik or 'yok'} · son etiket {onceki}")
    for c in ciz:
        print(f"  {c['bas']:7.2f}–{c['bit']:7.2f}  {c['yazi']}   [{c['bolum']}: {c['isad'][:40]}]")


if __name__ == '__main__':
    main()
