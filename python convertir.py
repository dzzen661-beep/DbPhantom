from pathlib import Path
from PIL import Image

racine = Path("checklist")  # dossier qui contient tes images

for png in racine.rglob("*.png"):
    if "_mini" in png.stem:
        continue
    im = Image.open(png).convert("RGBA")
    im.save(png.with_suffix(".webp"), "WEBP", lossless=True, method=6)

    mini = im.copy()
    mini.thumbnail((400, 560))
    mini.save(png.with_name(png.stem + "_mini.webp"), "WEBP", quality=85)

    print(png.name, png.stat().st_size // 1024, "Ko ->", png.with_suffix(".webp").stat().st_size // 1024, "Ko")