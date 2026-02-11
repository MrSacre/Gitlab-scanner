# GitLab Repository Scanner

A tool for scanning GitLab repositories and detecting secrets using Gitleaks.

## Features

- Scan public and private GitLab repositories
- Detect secrets and credentials using Gitleaks
- State management to skip unchanged repositories
- Support for Personal Access Token and username/password authentication
- Automatic Gitleaks download

## Prerequisites

- Python 3.6+
- Git
- A `customrule.toml` file for Gitleaks configuration (see [default rules](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml))

## Installation

```bash
git clone <this-repo>
cd gitlab-scanner
pip install requests
```

Gitleaks is downloaded automatically on first run.

## Usage

### List Repositories

List public repositories:
```bash
python main.py scan public -U https://gitlab.example.com
```

List internal/private repositories with authentication:
```bash
python main.py scan internal -U https://gitlab.example.com -t YOUR_TOKEN
python main.py scan internal -U https://gitlab.example.com -u username -p password
```

### Scan for Leaks

Scan public repositories:
```bash
python main.py leaks public -U https://gitlab.example.com
```

Scan internal/private repositories:
```bash
python main.py leaks internal -U https://gitlab.example.com -t YOUR_TOKEN
python main.py leaks internal -U https://gitlab.example.com -u username -p password
```

Scan specific repositories from a file:
```bash
python main.py leaks list -l repos.txt -t YOUR_TOKEN
```

### Using URL Files

You can provide a file containing multiple GitLab URLs:
```bash
python main.py leaks public -U urls.txt
```

### Force Rescan

To rescan repositories even if no changes detected:
```bash
python main.py leaks public -U https://gitlab.example.com --rescan true
```

## Authentication

Two authentication methods are supported:

- **Personal Access Token**: Use `-t YOUR_TOKEN`
- **Username/Password**: Use `-u username -p password` (OAuth token is obtained automatically)

If password is omitted, you will be prompted to enter it.

## Output Files

### scanner_state.json

Tracks the state of scanned repositories:

```json
[
  {
    "web_url": "https://gitlab.example.com/project",
    "id": 123,
    "last_commit": "abc123...",
    "visibility": "private",
    "leak": false
  }
]
```

### aggregated_leaks.json

Contains all detected leaks:

```json
[
  {
    "repo": "https://gitlab.example.com/project",
    "leaks": [
      {
        "RuleID": "gitlab-pat",
        "Description": "GitLab Personal Access Token",
        "File": "config.json",
        "Secret": "glpat-xxx...",
        "Commit": "abc123..."
      }
    ]
  }
]
```

## Project Structure

```
├── main.py           # CLI entry point
├── auth.py           # Authentication management
├── scanner.py        # Repository discovery
├── leak_detector.py  # Leak detection with Gitleaks
├── database.py       # State persistence
├── utils.py          # Shared utilities
└── customrule.toml   # Gitleaks rules
```
