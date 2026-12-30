import csv

import httpx
import pytest
import respx

from gh_repos.cli import main


def _repo(name: str, owner: str) -> dict:
    return {
        "name": name,
        "owner": {"login": owner},
        "description": None,
        "language": "Python",
        "stargazers_count": 1,
    }


@pytest.mark.asyncio
@respx.mock
async def test_main_one_user_fails_others_still_saved(tmp_path):
    out = tmp_path / "repos.csv"
    respx.get(url__regex=r".*/users/octocat/repos").mock(
        return_value=httpx.Response(200, json=[_repo("hello", "octocat")])
    )
    respx.get(url__regex=r".*/users/ghost/repos").mock(
        return_value=httpx.Response(404, json={"message": "Not Found"})
    )

    code = await main(["octocat", "ghost", "--out", str(out)])

    assert code == 1
    with out.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert [r["owner"] for r in rows] == ["octocat"]