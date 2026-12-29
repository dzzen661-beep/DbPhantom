import os
ROOT = "checklist"
count = 0
for dirpath, _, files in os.walk(ROOT):
    for name in files:
        if name.lower().endswith("_mini.webp"):
            os.remove(os.path.join(dirpath, name))
            count += 1
print(count, "miniatures supprimées")