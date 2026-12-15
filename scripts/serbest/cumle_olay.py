#!/usr/bin/env python3
"""Cümle başına görsel olay (gösterge; hedef değil).

Yönetmenlerin kendi `olaylar.json` kayıtlarını konuşmanın cümleleriyle yan yana koyar: kaç cümlede yeni bir olay başlıyor,
cümle başına kaç olay var, olay tanımlarının kaçında "hap" geçiyor. Kayıtların yazım biçimi yönetmenden yönetmene değişir;
videolar arası kıyas güvenilmez, aynı video içinde bölümler arası kıyas daha anlamlıdır.

Kullanım:
  cumle_olay.py <cumleler.json> <bolum>:<bas_sn>:<bit_sn>:<olaylar.json> [...]
cumleler.json: [{"bas":..., "bit":..., "metin":...}, ...] (video saniyesi).
Olay zamanı şu sırayla okunur: video_sn · video_bas · ("b" varsa "sn" video saniyesidir) · bas_sn + sn.
"""
import json, re, sys


def olay_zamani(x, bas):
    if "video_sn" in x:
        return x["video_sn"]
    if "video_bas" in x:
        return x["video_bas"]
    if "b" in x and "sn" in x:
        return x["sn"]
    return bas + x.get("sn", x.get("bas", 0))


def main():
    cumle = json.load(open(sys.argv[1]))
    print("bolum\tsure_sn\tolay\tolay/dk\thap_gecen\tcumle\tolay/cumle\tolay_alan_cumle")
    top = [0, 0, 0, 0, 0.0]
    for arg in sys.argv[2:]:
        ad, bas, bit, yol = arg.split(":", 3)
        bas, bit = float(bas), float(bit)
        o = json.load(open(yol))
        ev = o["olaylar"] if isinstance(o, dict) else o
        zs = [olay_zamani(x, bas) for x in ev]
        hap = sum(1 for x in ev if re.search(r"\bhap", (x.get("ne") or "") + str(x.get("tur") or ""), re.I))
        cs = [k for k in cumle if bas - 0.05 <= k["bas"] < bit]
        alan = sum(1 for k in cs if any(k["bas"] - 0.3 <= z < k["bit"] + 0.1 for z in zs))
        dk = (bit - bas) / 60
        print(f"{ad}\t{bit-bas:.1f}\t{len(ev)}\t{len(ev)/dk:.1f}\t{hap}\t{len(cs)}\t{len(ev)/max(1,len(cs)):.1f}\t{alan/max(1,len(cs)):.2f}")
        top[0] += len(ev); top[1] += hap; top[2] += len(cs); top[3] += alan; top[4] += bit - bas
    if top[2]:
        print(f"TOPLAM\t{top[4]:.1f}\t{top[0]}\t{top[0]/(top[4]/60):.1f}\t{top[1]}\t{top[2]}\t{top[0]/top[2]:.1f}\t{top[3]/top[2]:.2f}")


if __name__ == "__main__":
    main()
