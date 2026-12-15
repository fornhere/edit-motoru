#!/usr/bin/env python3
# ses_degistir.py — birleştirilmiş videonun görüntüsünü KOPYALAYIP (yeniden kodlamadan) ses izini parçalardan yeniden kurar.
# Ses onarımı sonradan değişince (ör. A zinciri → Voice Isolation) bütün videoyu yeniden render etmemek için. (13 Kasım ses-degistir.sh'nin genelleştirilmişi.)
#
#   python3 ses_degistir.py <kaynak_video> <cikti.mp4> <ses[:bas:sure:fade_in:fade_out]> [<ses…> …]
#   ör.: ses_degistir.py final-v3.mp4 final-v3-vi.mp4 giris.wav govde-vi.wav:13.733:742.07:0.01:0.04 kapanis.wav
#
# Parçalar katman_birlestir.py'deki sırayla ve AYNI bas/sure/fade değerleriyle verilmeli (yoksa ses görüntüden kayar).
# Denetim: ses toplam süresi görüntü süresinden 1 kareden fazla farklıysa durur. Kaynak = çıktı ise durur.
import subprocess, sys
from pathlib import Path

if len(sys.argv) < 4: sys.exit(__doc__ if __doc__ else "kullanım: ses_degistir.py <kaynak> <cikti> <ses[:bas:sure:fi:fo]> …")
kaynak, cikti = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if kaynak == cikti: sys.exit("HATA: kaynak ve çıktı aynı dosya")
sure = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)
vsure = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(kaynak)], capture_output=True, text=True).stdout or sure(kaynak))
ins, fc, toplam = ["-i", str(kaynak)], [], 0.0
for i, ps in enumerate(sys.argv[3:]):
    p = ps.split(":"); dosya = p[0]; bas = float(p[1]) if len(p) > 1 and p[1] else 0.0
    su = float(p[2]) if len(p) > 2 and p[2] else sure(dosya) - bas
    fi = float(p[3]) if len(p) > 3 and p[3] else 0; fo = float(p[4]) if len(p) > 4 and p[4] else 0
    ins += ["-ss", f"{bas}", "-t", f"{su}", "-i", dosya]
    f = f"[{i + 1}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asetpts=PTS-STARTPTS"
    if fi: f += f",afade=t=in:d={fi}"
    if fo: f += f",afade=t=out:st={su - fo:.6f}:d={fo}"
    fc.append(f + f",apad=whole_dur={su:.6f},atrim=duration={su:.6f}[a{i}]"); toplam += su
n = len(sys.argv) - 3
if abs(toplam - vsure) > 1 / 60 + 1e-3: sys.exit(f"HATA: ses toplamı {toplam:.3f} sn, görüntü {vsure:.3f} sn (fark > 1 kare); parça değerlerini birleştirme planıyla eşle")
fc.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]")
r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(cikti)])
print(f"ses_degistir: {n} parça, ses {toplam:.3f} sn / görüntü {vsure:.3f} sn → {cikti} (görüntü kopya) çıkış {r.returncode}")
sys.exit(r.returncode)
