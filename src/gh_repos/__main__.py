import argparse
import logging
import sys
from pathlib import Path

from gh_repos.export import save_csv, save_json

logger = logging.getLogger(__name__)

repos = [
    {"name": "demo", "description": "Tiếng Việt có dấu", "language": "Python", "stargazers_count": 3},
]

def setup_logging():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

def export_repos(repos, out_path):
    path = Path(out_path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        save_csv(repos, path)
    elif suffix == ".json":
        save_json(repos, path)
    else:
        raise ValueError(f"Định dạng file không hỗ trợ:'{suffix}'. Chỉ chấp nhận .csv hoặc .json.")

def main(argv=None):
    setup_logging()

    parser = argparse.ArgumentParser(description="Xuất danh sách GitHub repos ra file.")
    parser.add_argument("username")
    parser.add_argument("--out", default="repos.csv", help="Đường dẫn file đầu ra (.csv hoặc .json)")
    args = parser.parse_args(argv)
    out_path = Path(args.out)

    try:
        export_repos(repos, out_path)
        logger.info("Đã lưu thành công %d repo vào '%s'.", len(repos), out_path)
        return 0
    except ValueError as e:
        logger.error("%s", e)
        return 1
    except OSError as e:
        logger.error("Không thể ghi file '%s': %s", out_path, e.strerror or e)
        return 1

if __name__ == "__main__":
    sys.exit(main())