#!/usr/bin/env python3
# resize_pngs_sentence.py
# usage:  python resize_pngs_sentence.py  [folder]

import sys, pathlib
from PIL import Image

TARGET_SIZE = (128, 32)           # width, height
OUT_SUFFIX  = "_128x32"           # output name pattern

def resize_all(folder="."):
    folder = pathlib.Path(folder)
    if not folder.is_dir():
        print("❌  Folder not found:", folder); return

    pngs = [p for p in folder.iterdir()
            if p.is_file() and p.suffix.lower() == ".png"]
    if not pngs:
        print("⚠️  No .png files in", folder); return

    for path in pngs:
        sentence = path.stem          # anything before ".png"
        try:
            with Image.open(path) as im:
                im = im.resize(TARGET_SIZE, Image.LANCZOS)
                out_name = f"{sentence}{OUT_SUFFIX}.png"
                im.save(folder / out_name)
                print(sentence)       # print the full sentence part
        except Exception as e:
            print("⚠️  skip", path.name, "->", e)

if __name__ == "__main__":
    resize_all(sys.argv[1] if len(sys.argv) > 1 else ".")
