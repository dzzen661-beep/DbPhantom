#!/usr/bin/env python3
"""
Convertit les PNG d'un dossier (et de ses sous-dossiers) en WebP pour le site.

- Image principale : <nom>.webp, redimensionnée à 800 px de large max.
- Miniature        : <nom>_mini.webp, redimensionnée à 200 px de large max.
- Les PNG d'origine ne sont pas modifiés ni supprimés.
- Un WebP déjà à jour (plus récent que le PNG) est ignoré.

Utilisation :
  - Double-clic sur le fichier : une fenêtre demande le dossier, puis attend
    avant de se fermer (pour lire les messages).
  - Ou en ligne de commande :  python png_to_webp.py "C:\\chemin\\vers\\checklist"

Dépendance : pillow  (installer une fois avec :  pip install pillow)
"""
import argparse
import sys
import traceback
from pathlib import Path


def pause():
    """Garde la fenêtre ouverte quand le script est lancé par double-clic."""
    try:
        input("\nAppuie sur Entrée pour fermer...")
    except (EOFError, KeyboardInterrupt):
        pass


def convert_one(png, max_w, mini_w, quality, mini_quality, force):
    from PIL import Image

    out_full = png.with_suffix(".webp")
    out_mini = png.with_name(png.stem + "_mini.webp")

    if not force and out_full.exists() and out_mini.exists() \
            and out_full.stat().st_mtime >= png.stat().st_mtime \
            and out_mini.stat().st_mtime >= png.stat().st_mtime:
        return "ignoré"

    with Image.open(png) as img:
        keep_alpha = "A" in img.getbands() or img.mode in ("P", "LA")
        img = img.convert("RGBA") if keep_alpha else img.convert("RGB")

        full = img.copy()
        if full.width > max_w:
            full = full.resize((max_w, round(full.height * max_w / full.width)), Image.LANCZOS)
        full.save(out_full, "WEBP", quality=quality, method=6)

        mini = img.copy()
        if mini.width > mini_w:
            mini = mini.resize((mini_w, round(mini.height * mini_w / mini.width)), Image.LANCZOS)
        mini.save(out_mini, "WEBP", quality=mini_quality, method=6)

    return "converti"


def run(dossier, max_w, mini_w, quality, mini_quality, force):
    root = Path(dossier.strip().strip('"').strip("'")).expanduser()
    if not root.is_dir():
        print(f"Dossier introuvable : {root}")
        return 1

    try:
        import PIL  # noqa: F401
    except ImportError:
        print("La bibliothèque 'pillow' n'est pas installée.")
        print("Ouvre un terminal et tape :  pip install pillow")
        return 1

    pngs = sorted(p for p in root.rglob("*.png") if not p.stem.endswith("_mini"))
    if not pngs:
        print("Aucun PNG trouvé dans ce dossier ni ses sous-dossiers.")
        return 0

    counts = {"converti": 0, "ignoré": 0, "erreur": 0}
    for png in pngs:
        try:
            status = convert_one(png, max_w, mini_w, quality, mini_quality, force)
            counts[status] += 1
            print(f"[{status}] {png}")
        except Exception as e:  # on continue même si une image pose problème
            counts["erreur"] += 1
            print(f"[erreur] {png} : {e}")

    print(f"\nTerminé : {counts['converti']} converti(s), {counts['ignoré']} ignoré(s), {counts['erreur']} erreur(s).")
    return 0 if counts["erreur"] == 0 else 2


def main():
    parser = argparse.ArgumentParser(description="PNG -> WebP (image + _mini)")
    parser.add_argument("dossier", nargs="?", help="Dossier contenant les PNG")
    parser.add_argument("--max", type=int, default=800, help="Largeur max image (défaut 800)")
    parser.add_argument("--mini", type=int, default=200, help="Largeur max miniature (défaut 200)")
    parser.add_argument("--quality", type=int, default=80, help="Qualité WebP image (défaut 80)")
    parser.add_argument("--mini-quality", type=int, default=70, help="Qualité WebP miniature (défaut 70)")
    parser.add_argument("--force", action="store_true", help="Reconvertit même si déjà à jour")
    args = parser.parse_args()

    interactive = args.dossier is None
    try:
        if interactive:
            print("Conversion PNG -> WebP")
            print("Colle le chemin du dossier (ex. C:\\Users\\toi\\Desktop\\checklist) puis Entrée.")
            dossier = input("Dossier : ")
        else:
            dossier = args.dossier
        code = run(dossier, args.max, args.mini, args.quality, args.mini_quality, args.force)
    except Exception:
        print("\nUne erreur inattendue s'est produite :")
        traceback.print_exc()
        code = 1

    if interactive:
        pause()
    return code


if __name__ == "__main__":
    sys.exit(main())
