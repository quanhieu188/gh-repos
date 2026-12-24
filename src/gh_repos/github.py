import contextlib
import os
import httpx
from gh_repos.models import Repo
from typing import NoReturn


class GitHubError(Exception):
    """Ngoại lệ chứa thông báo lỗi thân thiện với người dùng khi gọi GitHub API."""


def _parse_repo(item: dict) -> Repo:
    return Repo(
        name=item["name"],
        description=item.get("description"),
        language=item.get("language"),
        stargazers_count=item.get("stargazers_count", 0),
    )


def _handle_http_error(response: httpx.Response, username: str) -> NoReturn:
    status = response.status_code

    if status == 404:
        raise GitHubError(f"Người dùng '{username}' không tồn tại trên GitHub.")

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
                "Đã vượt quá giới hạn số lần gọi API của GitHub (Rate Limit). "
                "Vui lòng thử lại sau hoặc thiết lập biến môi trường GITHUB_TOKEN."
            )

        raise GitHubError(
            "Không có quyền truy cập tài nguyên này (HTTP 403). "
            "Hãy kiểm tra lại tính hợp lệ của GITHUB_TOKEN."
        )

    raise GitHubError(f"Lỗi từ máy chủ GitHub (Mã HTTP: {status}).")


def fetch_repos(username: str, client: httpx.Client | None = None) -> list[Repo]:
    """Lấy toàn bộ danh sách repository công khai của một user trên GitHub."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    repos: list[Repo] = []
    next_url: str | None = f"https://api.github.com/users/{username}/repos?per_page=100"

    # Nếu không có client truyền vào thì tạo client mới (và tự đóng sau khối with).
    # Nếu có client truyền vào (từ test) thì mượn dùng mà không đóng của người gọi (nullcontext).
    client_cm = (
        httpx.Client(timeout=10.0)
        if client is None
        else contextlib.nullcontext(client)
    )

    with client_cm as active_client:
        while next_url:
            try:
                # Truyền headers vào từng request để hoạt động kể cả khi dùng client giả
                response = active_client.get(next_url, headers=headers)
                response.raise_for_status()
            except httpx.TimeoutException as exc:
                raise GitHubError(
                    "Kết nối tới GitHub bị quá thời gian (Timeout). Vui lòng kiểm tra lại mạng."
                ) from exc
            except httpx.HTTPStatusError as exc:
                _handle_http_error(exc.response, username)
            except httpx.RequestError as exc:
                raise GitHubError(
                    "Không thể kết nối tới GitHub (lỗi mạng hoặc DNS)."
                ) from exc

            items = response.json()
            repos.extend(_parse_repo(item) for item in items)

            next_link = response.links.get("next")
            next_url = next_link["url"] if next_link else None

    return repos