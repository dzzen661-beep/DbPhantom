#!/usr/bin/env python3
"""
Analyse le dossier checklist (images) et fait un rapport.

Pour chaque sous-dossier (série : AR, NR, FR, SG, GIFT_XX, ...) :
  - nombre de cartes principales, miniatures, versos
  - noms de fichiers
  - fichiers sans miniature (ou miniature sans image principale)
  - versos (back*) et leur présence
  - fichiers inattendus (autre extension, nom qui ne suit pas le modèle)
  - dimensions et poids des images
  - doublons de nom (même nom à la casse près)

Rapport affiché à l'écran + deux fichiers créés à côté du dossier :
  rapport_checklist.txt  (résumé lisible)
  rapport_checklist.csv  (une ligne par fichier, ouvrable dans Excel)

Utilisation :
  - Double-clic : le script demande le chemin du dossier checklist, puis attend avant de fermer.
  - Ligne de commande :
        python analyser_checklist.py "C:\\chemin\\vers\\checklist"
        python analyser_checklist.py "C:\\chemin\\vers\\checklist" --manifest checklist-manifest.json

Dépendance : pillow  (pip install pillow)  -- pour les dimensions. Sans Pillow, le rapport
reste complet, sauf les dimensions.
"""
import argparse
import csv
import json
import re
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path

IMG_EXT = {".png", ".webp", ".jpg", ".jpeg"}
# Modèle attendu : CODE + numéro (ex. NR001, AR01, GIFT_01_003) + éventuel _mini ; verso = back...
NAME_OK = re.compile(r"^(?:[A-Za-z]{2,}[_-]?\d{1,4}|H[A-Z]|GIFT_[A-Za-z0-9]+|back[A-Za-z0-9_-]*)(?:_mini|_2)?$", re.I)


def pause():
    try:
        input("\nAppuie sur Entrée pour fermer...")
    except (EOFError, KeyboardInterrupt):
        pass


def image_info(path):
    """Renvoie (largeur, hauteur) ou (None, None) si Pillow est absent ou si l'image est illisible."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.width, im.height
    except ImportError:
        return None, None
    except Exception:
        return None, None


def analyse(root, manifest_paths=None):
    rows = []                     # une ligne par fichier
    series = defaultdict(list)    # dossier -> fichiers
    if (root / "checklist").is_dir():
        root = root / "checklist"
    all_files = [p for p in root.rglob("*") if p.is_file() and not any(part.startswith(".") for part in p.relative_to(root).parts)]

    for p in sorted(all_files):
        rel = p.relative_to(root)
        folder = rel.parts[0] if len(rel.parts) > 1 else "(racine)"
        series[folder].append(p)

    for folder, files in sorted(series.items()):
        stems = {f.stem.lower(): f for f in files if f.suffix.lower() in IMG_EXT}
        for f in sorted(files):
            ext = f.suffix.lower()
            stem = f.stem
            kind = "autre"
            problem = []
            if ext not in IMG_EXT:
                problem.append("extension non image")
            if stem.lower().startswith("back"):
                kind = "verso"
            elif stem.endswith("_mini"):
                kind = "miniature"
                if stem[:-5].lower() not in stems:
                    problem.append("miniature sans image principale")
            elif ext in IMG_EXT:
                kind = "carte"
                if (stem + "_mini").lower() not in stems and (stem + "_mini").lower() not in {s.lower() for s in stems}:
                    problem.append("pas de miniature _mini")
            if not NAME_OK.match(stem) and kind != "autre":
                problem.append("nom hors modèle")
            if f.name != f.name.strip() or " " in f.name:
                problem.append("espace dans le nom")
            if ext == ".png":
                if (stem + ".webp").lower() in {x.name.lower() for x in files}:
                    problem.append("PNG en double (WebP déjà créé)")
                else:
                    problem.append("PNG (à convertir en WebP)")
            w, h = image_info(f) if ext in IMG_EXT else (None, None)
            rows.append({
                "dossier": folder,
                "fichier": f.name,
                "type": kind,
                "taille_ko": round(f.stat().st_size / 1024, 1),
                "largeur": w or "",
                "hauteur": h or "",
                "problemes": ", ".join(problem),
            })

    # Doublons à la casse près
    names = Counter(r["fichier"].lower() for r in rows)
    for r in rows:
        if names[r["fichier"].lower()] > 1:
            r["problemes"] = (r["problemes"] + ", " if r["problemes"] else "") + "doublon de nom (casse)"

    # Comparaison avec le manifeste (optionnel)
    manifest_report = []
    if manifest_paths:
        try:
            data = json.loads(Path(manifest_paths).read_text(encoding="utf-8"))
            listed = set(x.replace("\\", "/") for x in data)
            present = set()
            for p in all_files:
                present.add(str(p.relative_to(root.parent)).replace("\\", "/") if False else None)
            # Le manifeste est relatif au dossier du site : checklist/XX/fichier.webp
            on_disk = set()
            for p in all_files:
                on_disk.add(("checklist/" + str(p.relative_to(root)).replace("\\", "/")).lower())
            missing = [x for x in listed if x.lower() not in on_disk]
            extra = [x for x in on_disk if x not in {y.lower() for y in listed} and x.endswith((".webp", ".png"))]
            manifest_report = [
                f"Dans le manifeste mais introuvables sur disque : {len(missing)}",
                *[f"  - {m}" for m in sorted(missing)[:50]],
                f"Sur disque mais absents du manifeste : {len(extra)}",
                *[f"  + {e}" for e in sorted(extra)[:50]],
            ]
        except Exception as e:
            manifest_report = [f"Manifeste illisible : {e}"]
    return rows, series, manifest_report


def summary_text(root, rows, series, manifest_report):
    out = []
    out.append(f"RAPPORT CHECKLIST : {root}")
    out.append(f"Fichiers analysés : {len(rows)}   Sous-dossiers : {len([k for k in series if k != '(racine)'])}")
    out.append("")
    out.append(f"{'Dossier':<14}{'Cartes':>8}{'_mini':>8}{'Versos':>8}{'PNG':>6}{'Problèmes':>11}{'Poids Mo':>11}")
    total_problems = 0
    total_size = 0.0
    for folder in sorted(series):
        rs = [r for r in rows if r["dossier"] == folder]
        cartes = sum(1 for r in rs if r["type"] == "carte")
        minis = sum(1 for r in rs if r["type"] == "miniature")
        versos = sum(1 for r in rs if r["type"] == "verso")
        pngs = sum(1 for r in rs if r["fichier"].lower().endswith(".png"))
        probs = sum(1 for r in rs if r["problemes"])
        size = sum(r["taille_ko"] for r in rs) / 1024
        total_problems += probs
        total_size += size
        out.append(f"{folder:<14}{cartes:>8}{minis:>8}{versos:>8}{pngs:>6}{probs:>11}{size:>11.1f}")
    out.append("")
    out.append(f"TOTAL : {total_size:.1f} Mo, {total_problems} fichier(s) avec au moins un problème")
    out.append("")
    out.append("Problèmes détectés (10 premiers par type) :")
    by_problem = defaultdict(list)
    for r in rows:
        for pr in filter(None, (x.strip() for x in r["problemes"].split(","))):
            by_problem[pr].append(f"{r['dossier']}/{r['fichier']}")
    if not by_problem:
        out.append("  aucun")
    for pr, items in sorted(by_problem.items(), key=lambda kv: -len(kv[1])):
        out.append(f"  [{len(items)}] {pr}")
        for it in items[:10]:
            out.append(f"      {it}")
    out.append("")
    out.append("Versos (back*) par dossier :")
    for folder in sorted(series):
        backs = [r["fichier"] for r in rows if r["dossier"] == folder and r["type"] == "verso"]
        out.append(f"  {folder:<14} {', '.join(backs) if backs else 'AUCUN VERSO'}")
    out.append("")
    out.append("Fichiers par dossier :")
    for folder in sorted(series):
        names = [r["fichier"] for r in rows if r["dossier"] == folder]
        out.append(f"  [{folder}] ({len(names)})")
        for n in names:
            out.append(f"      {n}")
    if manifest_report:
        out.append("")
        out.append("Comparaison avec checklist-manifest.json :")
        out.extend("  " + line if not line.startswith("  ") else line for line in manifest_report)
    return "\n".join(out) + "\n"


def run(folder, manifest=None):
    root = Path(str(folder).strip().strip('"').strip("'")).expanduser()
    if not root.is_dir():
        print(f"Dossier introuvable : {root}")
        return 1
    rows, series, manifest_report = analyse(root, manifest)
    if not rows:
        print("Aucun fichier trouvé dans ce dossier.")
        return 0

    text = summary_text(root, rows, series, manifest_report)
    print(text)

    txt_path = root.parent / "rapport_checklist.txt"
    csv_path = root.parent / "rapport_checklist.csv"
    txt_path.write_text(text, encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    print(f"Rapports créés :\n  {txt_path}\n  {csv_path}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Analyse du dossier checklist")
    parser.add_argument("dossier", nargs="?", help="Dossier checklist à analyser")
    parser.add_argument("--manifest", help="checklist-manifest.json à comparer (optionnel)")
    args = parser.parse_args()

    interactive = args.dossier is None
    try:
        if interactive:
            print("Analyse du dossier checklist")
            print("Colle le chemin du dossier checklist (ex. C:\\Users\\toi\\Desktop\\checklist) puis Entrée.")
            dossier = input("Dossier : ")
            manifest = None
        else:
            dossier, manifest = args.dossier, args.manifest
        code = run(dossier, manifest)
    except Exception:
        print("\nUne erreur inattendue s'est produite :")
        traceback.print_exc()
        code = 1
    if interactive:
        pause()
    return code


if __name__ == "__main__":
    sys.exit(main())
