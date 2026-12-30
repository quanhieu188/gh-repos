# gh-repos

A command-line tool that exports the public GitHub repositories of one or more users to a single CSV or JSON file. Users are fetched concurrently, and a failure for one user does not stop the others.

## Requirements

- Python 3.10 or higher

## Setup

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/quanhieu188/gh-repos
cd gh-repos
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Export the repositories of a single user to the default `repos.csv` file:

```bash
python -m gh_repos octocat
```

Export the repositories of multiple users to a JSON file:

```bash
python -m gh_repos torvalds gvanrossum octocat --out repos.json -c 3
```

Run with verbose logging (`-v`) to see progress details:

```bash
python -m gh_repos octocat torvalds --out repos.json -v
```

Sample output with `-v`:

```text
INFO: Fetching repositories for 'octocat'...
INFO: Fetching repositories for 'torvalds'...
INFO: Fetched 8 repositories for 'octocat'.
INFO: Fetched 10 repositories for 'torvalds'.
Saved 18 repos from 2 user(s) to repos.json
```

### Options

| Option | Default | Description |
| :--- | :--- | :--- |
| `usernames` | *(required)* | One or more GitHub usernames. Duplicates are ignored. |
| `--out` | `repos.csv` | Output file path (`.csv` or `.json`). |
| `-c`, `--concurrency` | `5` | Maximum number of concurrent requests (integer `>= 1`). |
| `-v`, `--verbose` | off | Show progress logs, and tracebacks for unexpected errors. |

## GitHub Token (Optional)

A token is **not required**, because the tool only reads public data. GitHub limits requests per IP address:

- **Without a token:** 60 requests per hour
- **With a token:** 5,000 requests per hour

Each page of 100 repositories is one request, so fetching many users or users with many repositories can hit the unauthenticated limit quickly. To raise it, create a personal access token with **no extra scopes** and set the `GITHUB_TOKEN` environment variable:

- **Windows (PowerShell):**
  ```powershell
  $env:GITHUB_TOKEN="your_token_here"
  ```
- **macOS / Linux (bash/zsh):**
  ```bash
  export GITHUB_TOKEN="your_token_here"
  ```

> **Security note:** Never write your real token into `README.md`, source code, or commits.

## Output Format

All fetched repositories are merged into a single file. Each row has 5 fields:

- `owner`: GitHub username that owns the repository
- `name`: Repository name
- `description`: Repository description
- `language`: Primary programming language
- `stargazers_count`: Number of stars

Formatting details:

- Missing values are left blank in `.csv` and written as `null` in `.json`.
- `.csv` files are written with `utf-8-sig` so that non-ASCII characters (for example Vietnamese) display correctly when opened in Microsoft Excel.

## Exit Codes

| Code | Meaning |
| :---: | :--- |
| `0` | All users were processed successfully (including users with no public repositories). |
| `1` | At least one user failed, the output path is invalid, or the file could not be written. |
| `2` | Invalid command-line arguments (for example a missing username or `--concurrency` below 1). |

## Error Handling

Expected errors (unknown username, rate limit exceeded, network error or timeout, unsupported file extension) print a single message to `stderr` without a traceback.

| Scenario | Behavior | File written? | Exit code |
| :--- | :--- | :---: | :---: |
| All users succeed | Writes all repositories and prints a summary. | Yes | `0` |
| All users succeed, but none has repositories | Logs a warning and writes a file with only the header row (`.csv`) or an empty list (`.json`). | Yes | `0` |
| Some users fail | Logs an error for each failed user and writes the repositories of the others. | Yes | `1` |
| All users fail | Logs the errors and stops, so an existing output file is not overwritten with empty data. | No | `1` |
| Unsupported output extension | Rejected before any request is sent. | No | `1` |
| `--concurrency` below 1 | Rejected by the argument parser. | No | `2` |
| File cannot be written | Logs the system error message. | No | `1` |

If you hit the rate limit, wait and try again, or set `GITHUB_TOKEN` as described above.

## Tests

Install the dependencies, then run:

```bash
python -m pytest
```

The tests use `respx` to mock the GitHub API, so no real network requests are made.