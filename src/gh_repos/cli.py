import argparse
import logging
from pathlib import Path

from gh_repos.export import export_repos, validate_output_path
from gh_repos.github import GitHubError, fetch_repos

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool) -> None:
    level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)


async def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export public GitHub repositories of a user to a file.")
    parser.add_argument("username", help="GitHub username to fetch repositories from")
    parser.add_argument("--out", default="repos.csv", help="Output file path (.csv or .json)")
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
        repos = await fetch_repos(args.username)
        if not repos:
            logger.warning("User '%s' has no public repositories; output file will contain only the header row.", args.username)
        logger.info("Fetched %d repositories for '%s'.", len(repos), args.username)

        export_repos(repos, out_path)
        print(f"Saved {len(repos)} repos to {out_path}")
        return 0
    except (GitHubError, ValueError) as e:
        logger.error("%s", e)
        return 1
    except OSError as e:
        logger.error("Could not write file '%s': %s", out_path, e.strerror or e)
        return 1