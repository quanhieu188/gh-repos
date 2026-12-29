# gh-repos

Export public GitHub repositories of a user to a CSV or JSON file.

## Requirements

- Python 3.10 or higher

## Setup

Clone the repository, create a virtual environment, and install the package:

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

Export repositories to the default `repos.csv` file:

```bash
python -m gh_repos octocat
```

Export to a JSON file:

```bash
python -m gh_repos octocat --out repos.json
```

Run with verbose logging (`-v`) to see progress details:

```bash
python -m gh_repos octocat --out repos.json -v
```

Sample output with `-v`:

```text
INFO: Fetched 8 repositories for 'octocat'.
Saved 8 repos to repos.json
```

### Options

| Option | Default | Description |
| :--- | :--- | :--- |
| `username` | *(required)* | GitHub username to fetch repositories from |
| `--out` | `repos.csv` | Output file path (.csv or .json) |
| `-v`, `--verbose` | `False` | Enable verbose output with detailed progress logs |

## GitHub Token (Optional)

A GitHub personal access token is **not required**, as the tool only accesses public repositories. However, GitHub enforces rate limits per IP address:

- **Without a token:** 60 requests per hour
- **With a token:** 5,000 requests per hour

If you need higher limits, generate a personal access token with **no extra scopes/permissions** (public read-only access is sufficient) and set the `GITHUB_TOKEN` environment variable:

- **Windows (PowerShell):**
  ```powershell
  $env:GITHUB_TOKEN="your_token_here"
  ```
- **macOS / Linux (bash/zsh):**
  ```bash
  export GITHUB_TOKEN="your_token_here"
  ```

> **Security note:** Never hardcode or commit your real token into `README.md` or source code.

## Output Format

Each exported repository includes 4 fields:

- `name`: Repository name
- `description`: Repository description
- `language`: Primary programming language
- `stargazers_count`: Number of stars

**Formatting details:**
- Missing/empty fields are left blank in `.csv` and written as `null` in `.json`.
- `.csv` files are encoded with `utf-8-sig` so non-ASCII characters (such as Vietnamese) render properly when opened directly in Microsoft Excel.

## Error Handling

If an error occurs—such as a non-existent GitHub username, API rate limit exceeded, network timeout, or an unsupported output file extension—the tool prints a single error message to `stderr` without a traceback and exits with status code `1`.

## Tests

Run the test suite with:

```bash
python -m pytest
```

All tests use `httpx.MockTransport` to simulate GitHub API responses, so no real network requests are made during testing.