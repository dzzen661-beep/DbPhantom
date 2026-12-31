# Lance-le depuis le dossier qui contient "checklist/"
import os, csv

ROOT = "checklist"
OUT = "liste_fichiers_checklist.csv"

rows = []
for dirpath, _, files in os.walk(ROOT):
    for name in sorted(files):
        full = os.path.join(dirpath, name)
        dossier = os.path.relpath(dirpath, ROOT).replace("\\", "/")
        base, ext = os.path.splitext(name)
        rows.append({
            "dossier": "" if dossier == "." else dossier,
            "fichier": name,
            "nom_sans_extension": base,
            "extension": ext.lower(),
            "taille_ko": round(os.path.getsize(full) / 1024, 1),
        })

rows.sort(key=lambda r: (r["dossier"], r["fichier"]))

with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=";")
    writer.writeheader()
    writer.writerows(rows)

print(len(rows), "fichiers listés dans", OUT)