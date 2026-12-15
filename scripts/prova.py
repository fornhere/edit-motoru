#!/usr/bin/env python3
"""Video içi referansları, bölüm saatlerini ve rol notlarını bir araya getir. Ağ/model çağrısı yok."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path


def require(condition, error):
    if not condition:
        raise ValueError(error)


def asset(root, name):
    path = (root / name).resolve()
    require(path.is_file() and path.stat().st_size, f"Kaynak eksik: {path}")
    return path


def video_info(path):
    data = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                    "-show_entries", "stream=width,height:format=duration",
                                    "-of", "json", str(path)])
    info = json.loads(data)
    require(info.get("streams"), f"Görüntü akışı yok: {path}")
    return float(info["format"]["duration"])


def prepare(source, destination):
    root = source.resolve().parent
    data = json.loads(source.read_text(encoding="utf-8"))
    fps = data["fps"]
    require(isinstance(fps, int) and fps > 0, "Pozitif tamsayı fps gerekli")
    voice = asset(root, data["konusma"])
    with wave.open(str(voice)) as wav:
        count, rate = wav.getnframes(), wav.getframerate()
        pcm = hashlib.sha256()
        while chunk := wav.readframes(48000):
            pcm.update(chunk)
    blocks, seen, pos = [], set(), 0
    require(data["bolumler"], "Bölüm yok")
    for b in data["bolumler"]:
        name, length = b["ad"], b["kare"]
        require(re.fullmatch(r"[a-zA-Z0-9_-]+", name) and name not in seen, f"Bölüm adı: {name}")
        require(type(length) is int and length > 0, f"Kare sayısı: {name}")
        require(b.get("bas", pos) == pos, f"Sınırda boşluk veya örtüşme: {name}")
        seen.add(name)
        blocks.append(dict(ad=name, bas=pos, bit=pos+length, kare=length,
                           ornek_bas=round(pos*rate/fps), ornek_bit=round((pos+length)*rate/fps),
                           ufuk=b["ufuk"], yonetmen=b.get("yonetmen",name)))
        pos += length
    require(abs(count-round(pos*rate/fps)) <= int(data.get("kuyruk_ornek",0)),
            f"Konuşma {count} örnek, bölüm toplamı {round(pos*rate/fps)}. Kesimi denetle.")
    if data.get("pcm_sha256"):
        require(pcm.hexdigest()==data["pcm_sha256"], "Konuşma içeriği değişmiş")
    refs = data.get("referanslar", [])
    if data.get("aile"):
        require(any(r.get("aile") for r in refs), "Seçilen aileye ait video içi referans eksik")
    require(not destination.exists(), "Çıktı dizini kullanılıyor. Yeni bir etiket seç.")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        path = Path(tmp)
        cards = []
        for i, ref in enumerate(refs,1):
            file = asset(root,ref["kaynak"])
            filename = f"kare-{i:02d}.jpg"
            cmd = ["ffmpeg","-nostdin","-v","error"]
            if "sn" in ref:
                require(0 <= ref["sn"] < video_info(file),f"Kaynak saniyesi dışarıda: {file}")
                cmd += ["-ss", str(ref["sn"])]
            cmd += ["-i",str(file),"-frames:v","1","-vf","scale=960:-2","-q:v","2",str(path/filename)]
            subprocess.run(cmd,check=True)
            asset(path,filename)
            time = f" · {ref['sn']} sn" if "sn" in ref else ""
            cards.append(f"- [{ref['neden']}]({filename}){time} · [kaynak]({file.as_uri()})")
        def note(name, lines):
            (path/name).write_text("\n\n".join(lines)+"\n",encoding="utf-8")
        shared = [data["yon"],data.get("aile",""),"\n".join(cards)]
        note("UFUK.md",["# "+data["ad"],*shared,*[
            f"{b['bas']/fps:.3f}–{b['bit']/fps:.3f} sn · {b['ad']} · {b['ufuk']}" for b in blocks]])
        for i,b in enumerate(blocks):
            neighbors = [z['ad'] for z in blocks[max(0,i-1):i+2] if z is not b]
            note("yon-"+b["ad"]+".md",["# "+b["ad"]+" · "+b["yonetmen"],b["ufuk"],
                f"Başlangıç {b['bas']}, son kare {b['bit']-1} dahil, {fps} fps. Komşular {', '.join(neighbors) or 'yok'}.",
                *shared,"Sahneyi sen kur. Önceki ve sonraki yönetmenle ortak anı ve sesin nerede el değiştirdiğini konuş."])
        note("SES.md",["# Ses yönetmeni",data.get("ses_yonu","Konuşmayı dinle ve görsel hareketin zamanını yönetmenle doğrula."),
            *[f"{b['bas']/fps:.3f} sn · {b['ad']} · {b['ufuk']}" for b in blocks]])
        out={"fps":fps,"kare":pos,"ornek_hizi":rate,"ornek":count,"pcm_sha256":pcm.hexdigest(),
             "bolumler":blocks,"referans":len(cards),"model":"gpt-6.3-astra"}
        (path/"saat.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
        # Ayrı dizine yaz. Aynı isimle mevcut insan notlarını ezme.
        destination.mkdir()
        for f in path.iterdir():
            os.replace(f,destination/f.name)
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("cikti",type=Path)
    args=parser.parse_args()
    try:
        result=prepare(args.plan,args.cikti)
        print(f"{result['kare']} kare, {len(result['bolumler'])} bölüm, {result['referans']} referans")
    except (ValueError,KeyError,TypeError,OSError,wave.Error,EOFError,subprocess.CalledProcessError) as exc:
        parser.error(str(exc))

