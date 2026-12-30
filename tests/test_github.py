import httpx
import pytest
import respx

from gh_repos.github import GitHubError, _parse_repo, fetch_repos
from gh_repos.models import Repo


def test_parse_repo_handles_null_fields():
    """Kiểm tra hàm _parse_repo tách riêng hoạt động đúng khi description/language là null."""
    raw_item = {
        "id": 123456,
        "owner": {"login": "octocat", "id": 583231, "type": "User"},
        "name": "empty-repo",
        "full_name": "octocat/empty-repo",
        "description": None,
        "language": None,
        "stargazers_count": 42,
        "forks_count": 10,  # Key thừa sẽ bị bỏ qua
    }

    repo = _parse_repo(raw_item)

    assert repo == Repo(
        owner= "octocat",
        name="empty-repo",
        description=None,
        language=None,
        stargazers_count=42,
    )


@pytest.mark.asyncio
@respx.mock
async def test_fetch_repos_success_with_null_description():
    """Test 1: Phản hồi 200 giả với một item có description: null -> trả về đúng Repo."""
    route = respx.get(
        url__regex =r".*/users/octocat/repos",
        params={"per_page": "100"},
    ).mock(
        return_value=httpx.Response(
            status_code=200,
            json= [
                {
                    "owner": {"login": "octocat", "id": 583231, "type": "User"},
                    "name": "hello-world",
                    "description": None,
                    "language": "Python",
                    "stargazers_count": 15,
                    "html_url": "https://github.com",
                }
            ],
        )
    )

    repos = await fetch_repos("octocat")

    assert route.called
    assert len(repos) == 1
    assert repos[0] == Repo(
        owner= "octocat",
        name="hello-world",
        description=None,
        language="Python",
        stargazers_count=15,
    )


@pytest.mark.asyncio
@respx.mock
async def test_fetch_repos_404_not_found():
    """Test 2: Phản hồi 404 -> ném GitHubError báo user does not exist."""
    respx.get(url__regex=r".*/users/ghost-user-999/repos").mock(
        return_value=httpx.Response(
            status_code=404,
            json={"message": "Not Found"}
        )
    )

    with pytest.raises(GitHubError, match="does not exist"):
        await fetch_repos("ghost-user-999")


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(
    "status_code, headers, message",
    [
        (403, {"x-ratelimit-remaining": "0"}, "Forbidden"),
        (
            429,
            {"retry-after": "60"},
            "Too Many Requests",
        ),
    ],
)
async def test_fetch_repos_rate_limit(status_code, headers, message):
    """Test 3: Phản hồi 403 (hết quota) và 429 -> báo lỗi rate limit."""
    respx.get(url__regex=r".*/users/octocat/repos").mock(
        return_value=httpx.Response(
            status_code=status_code,
            headers=headers,
            json={"message": message},
        )
    )

    with pytest.raises(GitHubError, match="rate limit exceeded"):
        await fetch_repos("octocat")


@pytest.mark.asyncio
@respx.mock
async def test_fetch_repos_403_forbidden_not_rate_limit():
    """Test bổ sung: Phản hồi 403 nhưng KHÔNG phải rate limit -> báo lỗi quyền truy cập."""
    respx.get(url__regex=r".*/users/octocat/repos").mock(
        return_value=httpx.Response(
            status_code=403,
            headers={"x-ratelimit-remaining": "4999"},
            json={"message": "Resource not accessible by integration"}
        )
    )
    
    with pytest.raises(GitHubError, match="Access denied"):
        await fetch_repos("octocat")


@pytest.mark.asyncio
@respx.mock
async def test_fetch_repos_pagination():
    """Verify pagination follows GitHub Link header across multiple pages."""
    next_page_url = "https://api.github.com/users/octocat/repos?per_page=100&page=2"

    # Declare page 2 route first because respx matches routes in declaration order,
    # and page 1's pattern (params={"per_page": "100"}) is a subset of page 2's params.
    route_page_2 = respx.get(
        url__regex=r".*/users/octocat/repos",
        params={"per_page": "100", "page": "2"},
    ).mock(
        return_value=httpx.Response(
            status_code=200,
            json=[
                {
                    "owner": {"login": "octocat", "id": 583231, "type": "User"},
                    "name": "repo-2",
                    "description": None,
                    "language": "Rust",
                    "stargazers_count": 2,
                }
            ],
        )
    )

    route_page_1 = respx.get(
        url__regex=r".*/users/octocat/repos",
        params={"per_page": "100"},
    ).mock(
        return_value=httpx.Response(
            status_code=200,
            headers={"Link": f'<{next_page_url}>; rel="next"'},
            json=[
                {
                    "owner": {"login": "octocat", "id": 583231, "type": "User"},
                    "name": "repo-1",
                    "description": "First",
                    "language": "Go",
                    "stargazers_count": 1,
                }
            ],
        )
    )

    repos = await fetch_repos("octocat")

    assert [r.name for r in repos] == ["repo-1", "repo-2"]
    assert route_page_1.call_count == 1
    assert route_page_2.call_count == 1