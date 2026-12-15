#!/usr/bin/env python3
# katman_birlestir.py — parçaları (giriş, gövde, kapanış …) tek ffmpeg geçişinde birleştirir; parçaların üstüne saydam katman,
# PNG etiket ve TAKİPLİ yakınlaştırma klipleri bindirir. (13 Kasım V/final-denetim/katman_birlestir.py'nin genelleştirilmişi;
# sabit merkezli yakınlaştırma besleyicisi BİLEREK çıkarıldı: 40 yakınlaştırmanın sorunu oydu — oyun kamerası dönerken kırpma sabit kaldı.)
#
#   python3 katman_birlestir.py plan.json [--kuru]
#
# plan.json:
# { "fps": 60, "genislik": 2560, "yukseklik": 1440, "cikti": "final.mp4", "kodlayici": "h264_nvenc" | "libx264",
#   "parcalar": [
#     {"ad": "giris",  "video": "giris.mp4", "ses": "giris.wav"},                       # süre = ses süresi (video kısa ise son kare tutulur)
#     {"ad": "govde",  "video": "govde.mp4", "ses": "govde-ses.wav", "bas": 13.733, "sure": 742.07, "fade_in": 0.01, "fade_out": 0.04,
#      "olaylar": ["katman/A/olaylar.json"]},
#     {"ad": "kapanis","video": "kapanis.mp4", "ses": "kapanis.wav"} ] }
# olaylar.json: [{"dosya": "x.mov", "kaynak_bas": 105.0, "sure": 3.0} (alfalı klip) | {"dosya": "e.png", "kaynak_bas": 120.2, "kaynak_bit": 135.1}
#                | {"dosya": "z.mp4", "kaynak_bas": 30.4, "sure": 3.0, "tur": "zoom", "kanit": "kapilar/zoom/z1/KARAR.md"}]
#   Zaman, PARÇANIN KAYNAK zamanıdır (gövde.mp4'teki sn). Katmanın ilk karesi round(kaynak_bas·fps) kaynak karesine düşer.
#   tur=zoom: önceden takiple render edilmiş OPAK tam kare klip; "kanit" (hareket kapısı kararı ya da takip raporu) dosyası
#   yoksa REDDEDİLİR. Kanıtsız yakınlaştırma birleştirmeye giremez.
# Kesim: parçanın "bas"'ını kesim_noktasi.py ile bul (çekim kesmesi + sessiz aralık). Sonra birlesim_denetim.py.
import argparse, json, math, subprocess, sys
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("--kuru", action="store_true"); a = ap.parse_args()
PL = Path(a.plan).resolve(); P = json.loads(PL.read_text()); KOK = PL.parent
FPS = P.get("fps", 60); W, H = P.get("genislik", 2560), P.get("yukseklik", 1440); PNG_FADE = 0.15
yol = lambda s, k=KOK: (k / s).resolve() if not str(s).startswith("/") else Path(s)
def sure_al(p, akim="a"):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", f"{akim}:0", "-show_entries", "stream=duration:format=duration", "-of", "json", str(p)], capture_output=True, text=True)
    j = json.loads(o.stdout or "{}"); s = (j.get("streams") or [{}])[0].get("duration") or j.get("format", {}).get("duration")
    return float(s) if s else None
def pix(p):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip()
ALFA = ("yuva", "rgba", "bgra", "argb", "abgr", "gbrap", "ya8", "ya16", "pal8")
ENC = (["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "45M", "-bufsize", "90M", "-profile:v", "high"]
       if P.get("kodlayici", "h264_nvenc") == "h264_nvenc" else ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-threads", "4"])
ENC += ["-g", str(2 * FPS), "-bf", "2", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart"]
ins, fc, rapor, k = [], [], {"parcalar": [], "atlanan": []}, 0
for pi, pr in enumerate(P["parcalar"]):
    v = yol(pr["video"]); s = yol(pr["ses"]) if pr.get("ses") else None; bas = float(pr.get("bas", 0))
    sure = pr.get("sure") or ((sure_al(s) - bas) if s else (sure_al(v, "v") - bas))
    ss = ["-ss", f"{bas}", "-t", f"{sure}"] if bas or pr.get("sure") else []
    ins += [*ss, "-i", str(v)]; vi = k; k += 1
    fc.append(f"[{vi}:v]fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,settb=1/{FPS},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=2,trim=duration={sure:.6f},setpts=PTS-STARTPTS[p{pi}g0]")
    if s:
        ins += [*ss, "-i", str(s)]; ai = k; k += 1
        af = f"[{ai}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asetpts=PTS-STARTPTS"
        if pr.get("fade_in"): af += f",afade=t=in:d={pr['fade_in']}"
        if pr.get("fade_out"): af += f",afade=t=out:st={sure - pr['fade_out']:.6f}:d={pr['fade_out']}"
        fc.append(af + f",apad=whole_dur={sure:.6f},atrim=duration={sure:.6f}[a{pi}]")
    else:
        fc.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={sure:.6f}[a{pi}]")
    F0 = math.ceil(bas * FPS - 1e-6); cur = f"p{pi}g0"; olaylar = []
    for of in pr.get("olaylar", []):
        ofy = yol(of)
        for o in json.loads(ofy.read_text()):
            ad = f"{ofy.parent.name}/{o.get('dosya')}"
            try:
                d = yol(o["dosya"], ofy.parent); X = float(o["kaynak_bas"]); tur = o.get("tur") or ("png" if d.suffix.lower() == ".png" else "klip")
                if not d.exists(): raise ValueError("dosya yok")
                du = (float(o["kaynak_bit"]) - X) if tur == "png" else float(o["sure"])
                if du <= 0: raise ValueError("süre ≤ 0")
                if not (bas - 1e-6 <= X < bas + sure): raise ValueError(f"parça aralığı dışında ({X} ∉ [{bas}, {bas + sure:.2f}))")
                if tur == "klip" and not pix(d).startswith(ALFA): raise ValueError(f"alfa yok ({pix(d)}); opak tam kare ise tur=zoom + kanit")
                if tur == "zoom":
                    if not o.get("kanit") or not yol(o["kanit"], ofy.parent).exists():
                        raise ValueError("yakınlaştırma kanıtsız: takip raporu / hareket kapısı KARAR dosyası yok (kural: yakınlaştırma yalnız kamera durağanken ya da takiple, hareket hâlinde doğrulanmış)")
                du = min(du, bas + sure - X); olaylar.append((tur, d, X, du, ad))
            except Exception as ex:
                rapor["atlanan"].append({"parca": pr.get("ad", pi), "olay": ad, "neden": str(ex)})
    olaylar.sort(key=lambda e: (0 if e[0] == "zoom" else 1, e[2]))     # yakınlaştırma katmanlardan önce
    for oi, (tur, d, X, du, ad) in enumerate(olaylar):
        Si = round(X * FPS) - F0; nfr = max(1, round(du * FPS)); Ta, Tb = (Si - 0.5) / FPS, (Si + nfr - 0.5) / FPS
        if tur == "png":
            # PNG kare uzayında verilir (W×H ya da aynı en-boy); tam kare ölçeklenir
            ins += ["-framerate", str(FPS), "-loop", "1", "-t", f"{du:.6f}", "-i", str(d)]
            fc.append(f"[{k}:v]scale={W}:{H},format=yuva420p,settb=1/{FPS},setpts=N,fade=t=in:st=0:d={PNG_FADE}:alpha=1,"
                      f"fade=t=out:st={max(du - PNG_FADE, PNG_FADE):.4f}:d={PNG_FADE}:alpha=1,setpts=PTS+{Si}[p{pi}o{oi}]")
        else:
            ins += ["-i", str(d)]
            fc.append(f"[{k}:v]fps={FPS},settb=1/{FPS},setpts=PTS-STARTPTS+{Si},scale={W}:{H}:flags=lanczos,format={'yuv420p' if tur == 'zoom' else 'yuva420p'}[p{pi}o{oi}]")
        fc.append(f"[{cur}][p{pi}o{oi}]overlay=x=0:y=0:format=auto:eof_action=pass:enable='between(t,{Ta:.6f},{Tb:.6f})'[p{pi}g{oi + 1}]")
        cur = f"p{pi}g{oi + 1}"; k += 1
    fc.append(f"[{cur}]format=yuv420p[v{pi}]")
    rapor["parcalar"].append({"ad": pr.get("ad", pi), "bas": bas, "sure": round(sure, 6), "ilk_kaynak_karesi": F0,
                              "olaylar": [{"tur": t_, "olay": a_, "kaynak_bas": X, "sure": round(du, 4), "ilk_kare": round(X * FPS)} for t_, _, X, du, a_ in olaylar]})
n = len(P["parcalar"])
fc.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
cikti = yol(P["cikti"])
if cikti in [yol(pr["video"]) for pr in P["parcalar"]]: sys.exit("çıktı bir girdinin üzerine yazılamaz")
cmd = ["ffmpeg", "-hide_banner", "-y", *ins, "-filter_complex", ";\n".join(fc), "-map", "[v]", "-map", "[a]", *ENC, str(cikti)]
rp = cikti.with_suffix(".olaylar.json"); rp.write_text(json.dumps(rapor, ensure_ascii=False, indent=1))
rp.with_suffix(".cmd.txt").write_text(" ".join(c if " " not in c and ";" not in c else repr(c) for c in cmd))
for p_ in rapor["parcalar"]:
    print(f"parça {p_['ad']}: bas {p_['bas']} sure {p_['sure']} ilk kare {p_['ilk_kaynak_karesi']}; {len(p_['olaylar'])} olay")
    for o in p_["olaylar"]: print(f"   + {o['tur']:4s} {o['olay']} @ {o['kaynak_bas']} ({o['sure']} sn, kare {o['ilk_kare']})")
for o in rapor["atlanan"]: print(f"   - ATLANDI {o['olay']}: {o['neden']}")
if a.kuru: sys.exit(0)
r = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
if r.returncode: print(r.stderr[-1500:])
print(f"ffmpeg çıkış {r.returncode} → {cikti}"); sys.exit(r.returncode)
