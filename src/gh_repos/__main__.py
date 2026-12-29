import sys
import asyncio
from gh_repos.cli import main

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))