import csv
import json
from pathlib import Path

FIELDNAMES = ["name", "description", "language", "stargazers_count"]

def save_csv(repos, path):
    file_path = Path(path)
    with file_path.open(mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(repos)

def save_json(repos, path):
    file_path = Path(path)
    with file_path.open(mode="w", encoding="utf-8") as f:
        json.dump(obj=repos, fp=f, ensure_ascii=False, indent=2)