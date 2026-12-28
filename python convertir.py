# pip install pillow
import os
from PIL import Image

ROOT = "checklist"
MAX_W, MAX_H = 240, 336   # taille de la vignette dans la grille
QUALITY = 80

count = 0
for dirpath, _, files in os.walk(ROOT):
    for name in files:
        if not name.lower().endswith(".png") or name.lower().endswith("_mini.png"):
            continue
        src = os.path.join(dirpath, name)
        dst = os.path.join(dirpath, os.path.splitext(name)[0] + "_mini.webp")
        with Image.open(src) as im:
            im = im.convert("RGBA")
            im.thumbnail((MAX_W, MAX_H), Image.LANCZOS)
            im.save(dst, "WEBP", quality=QUALITY, method=6)
        count += 1
        print("ok", dst)
print(count, "miniatures créées")