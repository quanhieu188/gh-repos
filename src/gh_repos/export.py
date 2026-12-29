import csv
import json
from dataclasses import asdict, fields
from pathlib import Path
from gh_repos.models import Repo


FIELDNAMES = [f.name for f in fields(Repo)]


def validate_output_path(out_path: str | Path) -> None:
    path = Path(out_path)
    suffix = path.suffix.lower()

    if suffix not in (".csv", ".json"):
        raise ValueError(
            f"Unsupported file format: '{suffix}'. Only .csv or .json is supported."
        )


def save_csv(repos: list[Repo], path: str | Path) -> None:
    file_path = Path(path)
    with file_path.open(mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows([asdict(repo) for repo in repos])


def save_json(repos: list[Repo], path: str | Path) -> None:
    file_path = Path(path)
    with file_path.open(mode="w", encoding="utf-8") as f:
        data = [asdict(repo) for repo in repos]
        json.dump(obj=data, fp=f, ensure_ascii=False, indent=2)


def export_repos(repos: list[Repo], out_path: str | Path) -> None:
    validate_output_path(out_path)
    path = Path(out_path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        save_csv(repos, path)
    elif suffix == ".json":
        save_json(repos, path)