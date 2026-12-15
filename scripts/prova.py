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


KINDS = {"olay": "Olay", "goster": "Gösterim", "nefes": "Nefes", "koru": "Koru"}


def written(obj, key, where):
    value = obj.get(key)
    require(isinstance(value, str) and value.strip(), f"{where} · {key} eksik")
    return value.strip()


def moment(frame, fps):
    minute, remainder = divmod(round(frame * 1000 / fps), 60000)
    sec, millis = divmod(remainder, 1000)
    return f"{minute:02d}:{sec:02d}.{millis:03d}"


def scene_notes(plan, blocks, fps, *, ufuk=False):
    """Ana saatteki seçili fikirleri bölümlere ve ses yönetmenine aktar."""
    sections, sound, repeats, previous = {}, [], [], {}
    for spec, block in zip(plan, blocks):
        name = block["ad"]
        scenes = spec.get("sahneler")
        require(isinstance(scenes, list) and scenes, f"{name} için sahneler eksik")
        lines = sections[name] = []
        last = block["bas"] - 1
        for index, scene in enumerate(scenes, 1):
            where = f"{name} · sahne {index}"
            require(isinstance(scene, dict), f"{where} geçersiz")
            sn, kind = scene.get("sn"), scene.get("tur")
            require(type(sn) in (int, float) and 0 <= sn < block["bit"]/fps,
                    f"{where} ana saniyesi geçersiz")
            frame = round(sn * fps)
            require(block["bas"] <= frame < block["bit"], f"{where} bölüm dışında")
            require(frame > last, f"{where} önceki andan sonra gelmeli")
            last = frame
            require(isinstance(kind, str) and kind in KINDS, f"{where} türü geçersiz")
            fields = ["sahne", "etki"]
            if kind == "olay" or "beklenti" in scene:
                fields.append("beklenti")
            if "ses" in scene:
                fields.append("ses")
            if (ufuk and kind in ("olay", "goster")) or "odak" in scene:
                fields.append("odak")
            for key in fields:
                written(scene, key, where)

            time = moment(frame, fps)
            local = frame - block["bas"]
            parts = [f"### {time} · {KINDS[kind]} · {name} +{local} kare"]
            if "odak" in scene:
                parts.append(f"**Gözün izlediği** · {scene['odak']}")
            if "son_sn" in scene:
                end = scene["son_sn"]
                require(type(end) in (int, float) and sn < end <= blocks[-1]["bit"]/fps
                        and frame < round(end*fps), f"{where} · son_sn geçersiz")
                until = round(end*fps)
                require(until <= block["bit"],
                        f"{where} · sonuç bölümün dışında. Birlikte kalması gereken anları "
                        "tek bölüme al veya sınırı sonucun arkasına taşı.")
                parts.append(f"**Birlikte tut** · {time}–{moment(until, fps)}")
            if "beklenti" in scene:
                parts.append(f"**Beklenti** · {scene['beklenti']}")
            parts.extend([scene["sahne"], f"**Beklenen etki** · {scene['etki']}"])
            if "ses" in scene:
                parts.append(f"**Ses** · {scene['ses']}")
                sound.append(f"- {time} · {name} · {scene['ses']}")
            lines.append("\n\n".join(parts))
            # Birebir tekrarlar bir geri dönüş de olabilir. Yargıyı yönetmen verir.
            key = " ".join(scene["sahne"].casefold().split())
            if key in previous:
                repeats.append(f"- {previous[key]} ve {time} · Aynı sahne tarifi. Bu kez ne değişiyor?")
            previous[key] = time
    return sections, sound, repeats


def reference_cards(refs, root, path, cards):
    """Her görüntüyü bir kez çıkar. Ortak ve yerel kaynak listelerini ayrı tut."""
    require(isinstance(refs, list), "referanslar liste olmalı")
    local = []
    for ref in refs:
        require(isinstance(ref, dict), "Geçersiz referans")
        file = asset(root, ref["kaynak"])
        reason = written(ref, "neden", str(file))
        if "anlar" in ref:
            times = ref["anlar"]
            require("sn" not in ref and isinstance(times, list) and len(times) >= 2,
                    f"{file} · anlar için sıralı en az iki saniye ver, sn kullanma")
        else:
            times = [ref.get("sn")]
        if "sn" in ref or "anlar" in ref:
            duration = video_info(file)
            previous = -1
            for sec in times:
                require(type(sec) in (int, float) and previous < sec < duration,
                        f"{file} · kaynak saniyesi sıra veya süre dışında: {sec}")
                previous = sec
        links = []
        for sec in times:
            key = (file, sec)
            if key not in cards:
                filename = f"kare-{len(cards)+1:02d}.jpg"
                cmd = ["ffmpeg", "-nostdin", "-v", "error"]
                if sec is not None:
                    cmd += ["-ss", str(sec)]
                cmd += ["-i", str(file), "-an", "-frames:v", "1", "-vf",
                        "scale=960:-2", "-q:v", "2", str(path/filename)]
                subprocess.run(cmd, check=True)
                asset(path, filename)
                cards[key] = filename
            if len(times) == 1:
                stamp = f" · {sec} sn" if sec is not None else ""
                links.append(f"[{reason}]({cards[key]}){stamp}")
            else:
                links.append(f"[{sec} sn]({cards[key]})")
        prefix = reason + " · " if len(times) > 1 else ""
        local.append(f"- {prefix}{' → '.join(links)} · [kaynak]({file.as_uri()})")
    return local


def viewing_map(data, blocks, fps):
    """Bölümün sorusunu, izleyicinin fark edeceğini ve komşu bölüme devri bağla."""
    trail = written(data, "iz", "Film")
    promise = written(data, "yon", "Film")
    overview = [f"**Vaat** · {promise}", f"**Film boyunca izlediğimiz** · {trail}"]
    briefs, review = {}, ["# İlk kurgudan sonra · yönetmen kopyası",
        "Bağımsız izleyicilere bu dosyayı verme. Önce videoyu izle. Sonra aşağıdaki "
        "tahminleri kareler ve duyulan sözle karşılaştır. Gerçekte göz nereye gidiyor? "
        "Sonucu ne zaman okudun? Neyin üstünü örttük, nerede geri çekilebilirdik?"]
    incoming = trail
    for i, (spec, block) in enumerate(zip(data["bolumler"], blocks)):
        name = block["ad"]
        question = written(spec, "ufuk", name)
        view = spec.get("bakis")
        require(isinstance(view, dict), f"{name} · bakis eksik")
        discovery, language, outgoing = (written(view, key, name) for key in ("kesif","dil","cikis"))
        times = f"{moment(block['bas'], fps)}–{moment(block['bit'], fps)}"
        overview.extend([f"## [{name}](ufuk-{name}.md) · {times} · {question}",
                         f"**Anlatım** · {language}", f"**Keşif** · {discovery}"])
        brief = briefs[name] = [f"**Devraldığın** · {incoming}", f"**İzleyicinin sorusu** · {question}",
                               f"**Kendi fark edeceği** · {discovery}", f"**Anlatım** · {language}"]
        for key, title in (("malzeme","Malzeme"), ("risk","Zayıf an"), ("karakter","Karakter")):
            if key in view:
                line = f"**{title}** · {written(view, key, name)}"
                brief.append(line)
                if key == "risk":
                    overview.append(line)
        handoff = f"**Çıkış** · {outgoing}"
        brief.append(handoff)
        overview.append(handoff)
        if i+1 < len(blocks):
            nxt = blocks[i+1]
            brief.append(f"**Sonraki soru** · [{nxt['ad']}](ufuk-{nxt['ad']}.md) · {nxt['ufuk']}")
        review.extend([f"## {name} · {times}", f"**Aranacak sonuç** · {discovery}"])
        for scene in spec["sahneler"]:
            at = moment(round(scene["sn"]*fps), fps)
            focus = scene.get("odak", KINDS[scene["tur"]])
            review.append(f"- {at} · {focus} → {scene['etki']}")
        review.append(f"**Sonraki planda ne kaldı?** · {outgoing}")
        incoming = outgoing
    return overview, briefs, review


def prepare(source, destination, *, kurgu=False, ufuk=False):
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
    ufuk = ufuk or "iz" in data or any("bakis" in b for b in data["bolumler"])
    creative = ufuk or kurgu or any("sahneler" in b for b in data["bolumler"])
    if creative:
        sections, audio_notes, repeats = scene_notes(data["bolumler"], blocks, fps, ufuk=ufuk)
    if ufuk:
        overview, briefs, review = viewing_map(data, blocks, fps)
    refs = data.get("referanslar", [])
    if data.get("aile"):
        require(any(r.get("aile") for r in refs), "Seçilen aileye ait video içi referans eksik")
    require(not destination.exists(), "Çıktı dizini kullanılıyor. Yeni bir etiket seç.")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        path = Path(tmp)
        cards = {}
        common = reference_cards(refs, root, path, cards)
        def note(name, lines):
            (path/name).write_text("\n\n".join(lines)+"\n",encoding="utf-8")
        resources = [data.get("aile",""),"\n".join(common)]
        if creative:
            note("FIKIRLER.md", [
                "# " + data["ad"] + " · Sahne fikirleri",
                "Yönetmen için taslak. İzleyicilere verme. Etkiler henüz sınanmadı. "
                f"Zamanlar {voice.name} dosyasının başından, kareler her bölümün başından sayılır.",
                data["yon"],
                *([f"**[Film boyunca izlediğimiz](UFUK.md)** · {data['iz']}"] if ufuk else []),
                "Hareketi tarif etmeden hikâyeyi anlat. Sonucu nerede erken biliyorsun? "
                "Benzer anların ikincisi ne katıyor? Sade gösterimin işe yaradığı yeri koru.",
                *[line for lines in sections.values() for line in lines],
                *(["## Aynı tarifle dönen sahneler", "\n".join(repeats)] if repeats else []),
                "## İlk kurgudan sonra",
                "Kör izleyici notlarını şimdi karşılaştır. Tahmin, gerçek sonuç ve ilginin bittiği "
                "saniyeyi eşleştir. Uzayan yeri kısalt veya yeniden düşün. Yalnız karelerle "
                "incelenen yerde sesli izleme açık kalır.",
            ])
            guidance = ("[Bütün filmin fikirleri](FIKIRLER.md) · Yönetmen kopyası. "
                        "Hareketi kurmadan önce olayı kendi sözlerinle anlat. Sadece simgelerin "
                        "yer değiştirmesi kaldıysa fikre itiraz et. Gösterime ve nefese alan bırak.")
        else:
            guidance = "Teknik prova. Yeni sahne yönü için bölüm ufuklarını hazırlayıp --ufuk kullan."
        shared = [guidance, data["yon"], *resources]
        if ufuk:
            note("BAKIS.md", review)
            note("UFUK.md", ["# "+data["ad"], *overview, "## Ortak malzeme",
                             guidance, *filter(None, resources), "[İlk kurgu kontrolü](BAKIS.md)"])
        else:
            note("UFUK.md",["# "+data["ad"],*shared,*[
                f"{b['bas']/fps:.3f}–{b['bit']/fps:.3f} sn · {b['ad']} · {b['ufuk']}" for b in blocks]])
        for i,(b,spec) in enumerate(zip(blocks,data["bolumler"])):
            name = b["ad"]
            local = reference_cards(spec.get("referanslar", []), root, path, cards)
            context = [b["ufuk"]]
            if ufuk:
                title = f"ufuk-{name}.md"
                context = [f"[Film](UFUK.md) · [Bölüm ufku]({title})", *briefs[name]]
                note(title, [f"# {name} · [Film](UFUK.md) · [Uygulama](yon-{name}.md)",
                             *briefs[name], *local])
            neighbors = [z['ad'] for z in blocks[max(0,i-1):i+2] if z is not b]
            note("yon-"+b["ad"]+".md",["# "+b["ad"]+" · "+b["yonetmen"],*context,*local,
                f"Başlangıç {b['bas']}, son kare {b['bit']-1} dahil, {fps} fps. Komşular {', '.join(neighbors) or 'yok'}.",
                *(sections[b["ad"]] if creative else []),
                *shared,"Hareketi ve kadrajı sen kur. Komşularla ortak anı ve sesin nerede el değiştirdiğini konuş."])
        note("SES.md",["# Ses yönetmeni",data.get("ses_yonu","Konuşmayı dinle ve görsel hareketin zamanını yönetmenle doğrula."),
            *[f"{b['bas']/fps:.3f} sn · {b['ad']} · {b['ufuk']}" for b in blocks],
            *(["## Sahnedeki ses kararları", "\n".join(audio_notes)] if creative and audio_notes else [])])
        out={"fps":fps,"kare":pos,"ornek_hizi":rate,"ornek":count,"pcm_sha256":pcm.hexdigest(),
             "bolumler":blocks,"referans":len(refs)+sum(len(b.get("referanslar", [])) for b in data["bolumler"]),
             "model":"gpt-6.3-astra"}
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
    parser.add_argument("--kurgu", action="store_true", help="Mevcut sahne planını ve zamanını denetle")
    parser.add_argument("--ufuk", action="store_true", help="Yeni kurgu için bölüm ufuklarını ve sahne planını birlikte denetle")
    args=parser.parse_args()
    try:
        result=prepare(args.plan,args.cikti,kurgu=args.kurgu,ufuk=args.ufuk)
        print(f"{result['kare']} kare, {len(result['bolumler'])} bölüm, {result['referans']} referans")
        if (args.cikti/"BAKIS.md").is_file():
            print("UFUK.md ve bölüm yönleri hazır. İlk kurgudan sonra BAKIS.md ile karşılaştır.")
        elif (args.cikti/"FIKIRLER.md").is_file():
            print("Sahne taslağı hazır. Bölüm ufukları yok. Yeni kurgu için --ufuk kullan.")
        else:
            print("Teknik prova. Sahne fikri incelenmedi.")
    except (ValueError,KeyError,TypeError,OSError,wave.Error,EOFError,subprocess.CalledProcessError) as exc:
        parser.error(str(exc))

