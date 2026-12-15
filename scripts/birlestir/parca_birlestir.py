#!/usr/bin/env python3
# parca_birlestir.py — paralel şeritlerin parçalarını KARE ARALIĞI SÖZLEŞMESİYLE birleştirir (60 fps global kare), sesi TEK kaynaktan koyar.
#
#   python3 parca_birlestir.py <plan.json> [--kuru] [--olcek 640x360] [--kodlayici libx264|h264_nvenc]
# plan.json: {"fps": 60, "ses": "/kesin/yol/giris.wav", "ses_bas": 0.0, "cikti": "giris.mp4",
#   "parcalar": [{"ad": "sahne1", "video": "sahne1.mp4", "ilk_global": 0,    "a": 0,    "b": 417},
#                {"ad": "orta",   "video": "orta.mp4",   "ilk_global": 417,  "a": 417,  "b": 1180},
#                {"ad": "son",    "video": "son.mp4",    "ilk_global": 1180, "a": 1180, "b": 1587}]}
#   ilk_global: videonun 0. karesinin global numarası; [a, b) kullanılacak global aralık. Aralıklar boşluksuz ve çakışmasız olmalı
#   (sahne1 420 kare teslim etmiş, sözleşme 0–416 → fazlası atılır). Ses parçalardan DEĞİL tek dosyadan: şeritlerin farklı giris.wav
#   kullanması (14 Kasım) bağlantıda kayma yaratır. Birleşim kareleri raporlanır → birlesim_denetim.py ile BAK.
# Ağır iş: systemd-run --user --collect -p MemoryMax=4G ile başlat (SKILL.md).
import argparse, json, subprocess, sys
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("--kuru", action="store_true"); ap.add_argument("--olcek")
ap.add_argument("--kodlayici", default="libx264"); a = ap.parse_args()
PL = Path(a.plan).resolve(); P = json.loads(PL.read_text()); K = PL.parent; FPS = P.get("fps", 60)
yol = lambda s: Path(s) if str(s).startswith("/") else (K / s).resolve()
pr = sorted(P["parcalar"], key=lambda x: x["a"]); hata = []
if pr[0]["a"] != 0: hata.append(f"ilk parça {pr[0]['a']}'dan başlıyor (0 olmalı)")
for x, y in zip(pr, pr[1:]):
    if x["b"] != y["a"]: hata.append(f"{x['ad']} b={x['b']} ≠ {y['ad']} a={y['a']} ({'boşluk' if x['b'] < y['a'] else 'çakışma'})")
ins, fc = [], []
for i, x in enumerate(pr):
    v = yol(x["video"]); n = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                                                 "-of", "csv=p=0", str(v)], capture_output=True, text=True).stdout.strip() or 0)
    s0, s1 = x["a"] - x["ilk_global"], x["b"] - x["ilk_global"]
    if s0 < 0 or s1 > n: hata.append(f"{x['ad']}: istenen yerel {s0}–{s1} ama dosyada {n} kare")
    ins += ["-i", str(v)]
    sc = f",scale={a.olcek.replace('x', ':')}:flags=area" if a.olcek else ""
    fc.append(f"[{i}:v]trim=start_frame={s0}:end_frame={s1},setpts=PTS-STARTPTS,fps={FPS}{sc},format=yuv420p[v{i}]")
    print(f"{x['ad']}: dosya {n} kare (global {x['ilk_global']}–{x['ilk_global'] + n - 1}); kullanılan global {x['a']}–{x['b'] - 1} ({x['b'] - x['a']} kare)")
N = pr[-1]["b"] - pr[0]["a"]
print(f"toplam {N} kare = {N / FPS:.4f} sn; birleşim kareleri: " + ", ".join(f"{y['a']} ({y['a'] / FPS:.3f} sn)" for y in pr[1:]))
if hata: print("HATA:\n  " + "\n  ".join(hata)); sys.exit(1)
if a.kuru: sys.exit(0)
fc.append("".join(f"[v{i}]" for i in range(len(pr))) + f"concat=n={len(pr)}:v=1:a=0[v]")
ses = yol(P["ses"]); sb = P.get("ses_bas", 0.0)
ins += ["-ss", f"{sb}", "-t", f"{N / FPS:.6f}", "-i", str(ses)]
fc.append(f"[{len(pr)}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={N / FPS:.6f},atrim=duration={N / FPS:.6f}[a]")
enc = (["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "17", "-b:v", "0", "-profile:v", "high"] if a.kodlayici == "h264_nvenc"
       else ["-c:v", "libx264", "-preset", "fast" if a.olcek else "slow", "-crf", "15", "-profile:v", "high", "-threads", "4"])
cikti = yol(P["cikti"])
r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", *enc,
                    "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(cikti)])
nk = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(cikti)],
                    capture_output=True, text=True).stdout.strip()
print(f"→ {cikti}: {nk} kare (beklenen {N}); ffmpeg çıkış {r.returncode}. Sonra: birlesim_denetim.py {cikti} " + " ".join(f"{y['a'] / FPS:.4f}" for y in pr[1:]))
sys.exit(1 if r.returncode or str(N) != nk else 0)
