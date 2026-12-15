#!/usr/bin/env python3
"""Kurulum dizinini değiştirmeden boş bir iş alanı açar."""
from pathlib import Path
import argparse
def init(root):
    root=root.expanduser().resolve()
    skill=Path(__file__).resolve().parents[1]
    if root==skill or skill in root.parents:
        raise ValueError("Projeyi skill klasörünün dışında açın.")
    for name in ("malzeme/marka","referans","kurgu","denetim","teslim","motor",
                 "zevk/tutanlar","zevk/reddedilenler","zevk/referanslar","zevk/gorusler","zevk/kimlik"):
        dest=(root/name).resolve()
        if root not in dest.parents:
            raise ValueError("Proje dışı hedef")
        dest.mkdir(exist_ok=True, parents=True)
    print(root)
if __name__=="__main__":
    opts=argparse.ArgumentParser(description=__doc__)
    opts.add_argument("proje", type=Path)
    init(opts.parse_args().proje)
