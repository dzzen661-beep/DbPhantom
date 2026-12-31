#!/usr/bin/env python3
"""
Convertit les PNG d'un dossier (récursif) en WebP pour le site.

- Image principale : <nom>.webp, redimensionnée à MAX_WIDTH px de large max.
- Miniature        : <nom>_mini.webp, redimensionnée à MINI_WIDTH px de large max.
- Les PNG d'origine ne sont pas modifiés ni supprimés.
- Les fichiers déjà convertis plus récents que le PNG sont ignorés (relancer = rapide).

Usage :
    python3 png_to_webp.py /chemin/vers/checklist
    python3 png_to_webp.py /chemin/vers/checklist --max 800 --mini 200 --quality 80

Dépendance : pip install pillow   (ou pip install pillow --break-system-packages)
"""
import argparse
import sys
from pathlib import Path

from PIL import Image


def convert_one(png: Path, max_w: int, mini_w: int, quality: int, mini_quality: int, force: bool) -> str:
    out_full = png.with_suffix(".webp")
    out_mini = png.with_name(png.stem + "_mini.webp")

    if not force and out_full.exists() and out_mini.exists() \
            and out_full.stat().st_mtime >= png.stat().st_mtime \
            and out_mini.stat().st_mtime >= png.stat().st_mtime:
        return "ignoré"

    with Image.open(png) as img:
        # Conserve la transparence (RGBA) ; sinon convertit en RGB
        img = img.convert("RGBA") if ("A" in img.getbands() or img.mode == "P") else img.convert("RGB")

        full = img.copy()
        if full.width > max_w:
            h = round(full.height * max_w / full.width)
            full = full.resize((max_w, h), Image.LANCZOS)
        full.save(out_full, "WEBP", quality=quality, method=6)

        mini = img.copy()
        if mini.width > mini_w:
            h = round(mini.height * mini_w / mini.width)
            mini = mini.resize((mini_w, h), Image.LANCZOS)
        mini.save(out_mini, "WEBP", quality=mini_quality, method=6)

    return "converti"


def main() -> int:
    parser = argparse.ArgumentParser(description="PNG -> WebP (image + _mini)")
    parser.add_argument("dossier", help="Dossier contenant les PNG (parcouru récursivement)")
    parser.add_argument("--max", type=int, default=800, help="Largeur max image principale (défaut 800)")
    parser.add_argument("--mini", type=int, default=200, help="Largeur max miniature (défaut 200)")
    parser.add_argument("--quality", type=int, default=80, help="Qualité WebP image (défaut 80)")
    parser.add_argument("--mini-quality", type=int, default=70, help="Qualité WebP miniature (défaut 70)")
    parser.add_argument("--force", action="store_true", help="Reconvertit même si déjà à jour")
    args = parser.parse_args()

    root = Path(args.dossier)
    if not root.is_dir():
        print(f"Dossier introuvable : {root}", file=sys.stderr)
        return 1

    pngs = sorted(p for p in root.rglob("*.png") if not p.stem.endswith("_mini"))
    if not pngs:
        print("Aucun PNG trouvé.")
        return 0

    counts = {"converti": 0, "ignoré": 0, "erreur": 0}
    for png in pngs:
        try:
            status = convert_one(png, args.max, args.mini, args.quality, args.mini_quality, args.force)
            counts[status] += 1
            print(f"[{status}] {png}")
        except Exception as e:  # on continue même si une image pose problème
            counts["erreur"] += 1
            print(f"[erreur] {png} : {e}", file=sys.stderr)

    print(f"\nTerminé : {counts['converti']} converti(s), {counts['ignoré']} ignoré(s), {counts['erreur']} erreur(s).")
    return 0 if counts["erreur"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
