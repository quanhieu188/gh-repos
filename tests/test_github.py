import httpx
import pytest

from gh_repos.github import GitHubError, _parse_repo, fetch_repos
from gh_repos.models import Repo


def _make_mock_client(handler) -> httpx.Client:
    """Helper tạo httpx.Client sử dụng MockTransport."""
    transport = httpx.MockTransport(handler)
    return httpx.Client(transport=transport)


def test_parse_repo_handles_null_fields():
    """Kiểm tra hàm _parse_repo tách riêng hoạt động đúng khi description/language là null."""
    raw_item = {
        "id": 123456,
        "name": "empty-repo",
        "full_name": "octocat/empty-repo",
        "description": None,
        "language": None,
        "stargazers_count": 42,
        "forks_count": 10,  # Key thừa sẽ bị bỏ qua
    }

    repo = _parse_repo(raw_item)

    assert repo == Repo(
        name="empty-repo",
        description=None,
        language=None,
        stargazers_count=42,
    )


def test_fetch_repos_success_with_null_description():
    """Test 1: Phản hồi 200 giả với một item có description: null -> trả về đúng Repo."""
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/users/octocat/repos"
        assert request.url.params["per_page"] == "100"

        payload = [
            {
                "name": "hello-world",
                "description": None,
                "language": "Python",
                "stargazers_count": 15,
                "html_url": "https://github.com",
            }
        ]
        return httpx.Response(status_code=200, json=payload)

    with _make_mock_client(handler) as client:
        repos = fetch_repos("octocat", client=client)

    assert len(repos) == 1
    assert repos[0] == Repo(
        name="hello-world",
        description=None,
        language="Python",
        stargazers_count=15,
    )


def test_fetch_repos_404_not_found():
    """Test 2: Phản hồi 404 -> ném GitHubError báo user không tồn tại."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=404, json={"message": "Not Found"})

    with _make_mock_client(handler) as client:
        with pytest.raises(GitHubError, match="không tồn tại"):
            fetch_repos("ghost-user-999", client=client)


def test_fetch_repos_403_rate_limit_header():
    """Test 3a: Phản hồi 403 kèm header x-ratelimit-remaining: 0 -> báo lỗi rate limit."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=403,
            headers={"x-ratelimit-remaining": "0"},
            json={"message": "API rate limit exceeded"},
        )

    with _make_mock_client(handler) as client:
        with pytest.raises(GitHubError, match="(?i)rate limit|giới hạn"):
            fetch_repos("octocat", client=client)


def test_fetch_repos_429_rate_limit():
    """Test 3b: Phản hồi 429 -> báo lỗi rate limit."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=429,
            headers={"retry-after": "60"},
            json={"message": "You have exceeded a secondary rate limit"},
        )

    with _make_mock_client(handler) as client:
        with pytest.raises(GitHubError, match="(?i)rate limit|giới hạn"):
            fetch_repos("octocat", client=client)


def test_fetch_repos_403_forbidden_not_rate_limit():
    """Test bổ sung: Phản hồi 403 nhưng KHÔNG phải rate limit -> báo lỗi quyền truy cập."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=403,
            headers={"x-ratelimit-remaining": "4999"},
            json={"message": "Resource not accessible by integration"},
        )

    with _make_mock_client(handler) as client:
        with pytest.raises(GitHubError, match="Không có quyền truy cập"):
            fetch_repos("octocat", client=client)


def test_fetch_repos_pagination():
    """Test bổ sung: Kiểm tra tự động đi theo header Link khi có nhiều trang."""
    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page", "1")
        if page == "1":
            return httpx.Response(
                status_code=200,
                headers={
                    "Link": '<https://github.com>; rel="next"'
                },
                json=[{"name": "repo-1", "description": "First", "language": "Go", "stargazers_count": 1}],
            )
        return httpx.Response(
            status_code=200,
            json=[{"name": "repo-2", "description": None, "language": "Rust", "stargazers_count": 2}],
        )

    with _make_mock_client(handler) as client:
        repos = fetch_repos("octocat", client=client)

    assert [r.name for r in repos] == ["repo-1", "repo-2"]