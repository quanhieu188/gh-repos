import argparse
import logging
from pathlib import Path

from gh_repos.export import export_repos, validate_output_path
from gh_repos.github import GitHubError, fetch_repos

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)


def main(argv: list[str] | None = None) -> int:
    setup_logging()

    parser = argparse.ArgumentParser(description="Xuất danh sách GitHub repos ra file.")
    parser.add_argument("username")
    parser.add_argument("--out", default="repos.csv", help="Đường dẫn file đầu ra (.csv hoặc .json)")
    args = parser.parse_args(argv)
    out_path = Path(args.out)

    try:
        validate_output_path(out_path)
        repos = fetch_repos(args.username)
        if not repos:
            logger.warning("User '%s' chưa có repo công khai nào, file ra chỉ có dòng header.", args.username)
        logger.info("Đã lấy được %d repo của '%s'.", len(repos), args.username)

        export_repos(repos, out_path)
        logger.info("Đã lưu thành công %d repo vào '%s'.", len(repos), out_path)
        return 0
    except (GitHubError, ValueError) as e:
        logger.error("%s", e)
        return 1
    except OSError as e:
        logger.error("Không thể ghi file '%s': %s", out_path, e.strerror or e)
        return 1