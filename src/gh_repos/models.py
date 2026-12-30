from dataclasses import dataclass


@dataclass(frozen=True)
class Repo:
    owner: str
    name: str
    description: str | None
    language: str | None
    stargazers_count: int