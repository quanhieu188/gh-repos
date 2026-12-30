import contextlib
import os
from typing import NoReturn

import httpx

from gh_repos.models import Repo


class GitHubError(Exception):
    """Exception containing user-friendly error messages when calling the GitHub API."""


def _parse_repo(item: dict) -> Repo:
    return Repo(
        owner=item["owner"]["login"],
        name=item["name"],
        description=item.get("description"),
        language=item.get("language"),
        stargazers_count=item.get("stargazers_count", 0),
    )


def _handle_http_error(response: httpx.Response, username: str) -> NoReturn:
    status = response.status_code

    if status == 404:
        raise GitHubError(f"User '{username}' does not exist on GitHub.")

    if status in (403, 429):
        remaining = response.headers.get("x-ratelimit-remaining")
        retry_after = response.headers.get("retry-after")

        try:
            message = response.json().get("message", "").lower()
        except ValueError:
            message = ""

        is_rate_limit = (
            remaining == "0"
            or retry_after is not None
            or "rate limit" in message
        )

        if is_rate_limit:
            raise GitHubError(
                "GitHub API rate limit exceeded. "
                "Please try again later or set the GITHUB_TOKEN environment variable."
            )

        raise GitHubError(
            "Access denied to this resource (HTTP 403). "
            "Please check the validity of your GITHUB_TOKEN."
        )

    raise GitHubError(f"GitHub server error (HTTP status: {status}).")


async def fetch_repos(username: str, client: httpx.AsyncClient | None = None) -> list[Repo]:
    """Fetch all public repositories of a GitHub user."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    repos: list[Repo] = []
    next_url: str | None = f"https://api.github.com/users/{username}/repos?per_page=100"

    # Create a new client if none is provided (auto-closed after the with block).
    # If a client is injected (e.g., in tests), borrow it without closing (nullcontext).
    client_cm = (
        httpx.AsyncClient(timeout=10.0)
        if client is None
        else contextlib.nullcontext(client)
    )

    async with client_cm as active_client:
        while next_url:
            try:
                # Pass headers on every request so it works even with a mock client
                response = await active_client.get(next_url, headers=headers)
                response.raise_for_status()
            except httpx.TimeoutException as exc:
                raise GitHubError(
                    "Connection to GitHub timed out. Please check your network."
                ) from exc
            except httpx.HTTPStatusError as exc:
                _handle_http_error(exc.response, username)
            except httpx.RequestError as exc:
                raise GitHubError(
                    "Could not connect to GitHub (network or DNS error)."
                ) from exc

            items = response.json()
            repos.extend(_parse_repo(item) for item in items)

            next_link = response.links.get("next")
            next_url = next_link["url"] if next_link else None

    return repos
