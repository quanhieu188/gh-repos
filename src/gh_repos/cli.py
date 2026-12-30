import argparse
import logging
import asyncio
from pathlib import Path

from gh_repos.export import export_repos, validate_output_path
from gh_repos.models import Repo
from gh_repos.github import GitHubError, fetch_repos

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool) -> None:
    level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)


def positive_int(value: str) -> int:
    """Kiểm tra giá trị nhập vào từ CLI phải là số nguyên >= 1."""
    try:
        ivalue = int(value)
    except ValueError as e:
        raise argparse.ArgumentTypeError(
            f"'{value}' is not a valid integer"
        ) from e
    if ivalue < 1:
        raise argparse.ArgumentTypeError(
            f"concurrency must be >= 1 (got {ivalue})"
        )
    return ivalue


async def fetch_user_repos(
        username: str, sem: asyncio.Semaphore
) -> tuple[str, list[Repo]]:
    async with sem:
        logger.info("Fetching repositories for '%s'...", username)
        repos = await fetch_repos(username)
        if not repos:
            logger.warning("User '%s' has no public repositories.", username)
        else:
            logger.info(
                "Fetched %d repositories for '%s'.", len(repos), username
            )
        return username, repos


async def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export public GitHub repositories of a user to a file.")
    parser.add_argument("usernames", nargs="+", help="One or more GitHub usernames to fetch repositories from")
    parser.add_argument("--out", default="repos.csv", help="Output file path (.csv or .json)")
    parser.add_argument(
        "-c",
        "--concurrency",
        type=positive_int,
        default=5,
        help="Max concurrent requests (default: 5)"
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose output with detailed progress logs",
    )
    args = parser.parse_args(argv)
    setup_logging(args.verbose)
    out_path = Path(args.out)

    try:
        validate_output_path(out_path)
    except ValueError as e:
        logger.error("%s", e)
        return 1

    unique_usernames = list(dict.fromkeys(args.usernames))
    sem = asyncio.Semaphore(args.concurrency)

    tasks = [asyncio.create_task(fetch_user_repos(user, sem), name=f"fetch-{user}") for user in unique_usernames]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_repos = []
    succeeded_count = 0
    failed_count = 0

    for user, result in zip(unique_usernames, results):
        if isinstance(result, GitHubError):
            logger.error("Failed for '%s': %s", user, result)
            failed_count += 1
        elif isinstance(result, Exception):
            logger.error(
                "Unexpected error for '%s': %s",
                user,
                result,
                exc_info=result if args.verbose else None,
            )
            failed_count += 1
        else:
            _, repos = result
            succeeded_count += 1
            all_repos.extend(repos)


    if succeeded_count == 0 and not all_repos:
        logger.error("No repositories fetched due to errors; skipping file write.")
        return 1         
    try:
        if not all_repos:
            logger.warning(
                "No public repositories found across all users; output file will"
                " contain only the header row."
            )
        export_repos(all_repos, out_path)

        summary = f"Saved {len(all_repos)} repos from {succeeded_count} user(s) to {out_path}"
        if failed_count > 0:
            summary += f" ({failed_count} failed)"
        print(summary)

        return 1 if failed_count > 0 else 0
    except OSError as e:
        logger.error("Could not write file '%s': %s", out_path, e.strerror or e)
        return 1