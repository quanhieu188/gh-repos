import csv
import pytest
from gh_repos.export import save_csv, validate_output_path
from gh_repos.models import Repo


def test_save_csv_row_count(tmp_path):
    sample_repos = [
        Repo(owner="user-1", name="repo-1", description= "Mô tả 1", language= "Python", stargazers_count= 10),
        Repo(owner="user-2", name= "repo-2", description= "Mô tả 2", language= "Rust", stargazers_count= 20),
    ]
    csv_file = tmp_path / "output.csv"

    save_csv(sample_repos, csv_file)

    assert csv_file.exists()
    with csv_file.open(mode="r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    assert len(rows) == len(sample_repos) + 1

def test_invalid_file_extension(tmp_path):
    invalid_file = tmp_path / "output.txt"

    with pytest.raises(ValueError, match="Only .csv or .json is supported"):
        validate_output_path(invalid_file)
