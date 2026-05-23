# diffstat

Summarize a git diff by file type with line-level add/remove counts.

## Install

```bash
chmod +x diffstat.py
cp diffstat.py /usr/local/bin/diffstat
```

Or run directly:

```bash
python3 diffstat.py
```

## Usage

```
diffstat [options] [-- paths...]
```

### Options

| Flag | Description |
|------|-------------|
| `--staged` | Summarize staged (cached) changes only |
| `--since BRANCH` | Compare HEAD against BRANCH (e.g. `main`) |
| `--chart` | Add bar chart column proportional to total change size |
| `--sort [total\|added\|removed\|files]` | Sort rows (default: `total`) |
| `--format [table\|json]` | Output format (default: `table`) |
| `--no-color` | Disable color output |
| `-- paths...` | Limit diff to specific files or directories |

## Examples

```bash
# Working tree vs HEAD
diffstat

# Staged changes only
diffstat --staged

# Everything added since main
diffstat --since main

# With bar chart, sorted by additions
diffstat --chart --sort added

# Specific directories
diffstat -- src/ tests/

# Machine-readable
diffstat --format json
```

## Output

```
ext    files    added   removed     net
----------------------------------------------
py         3     +142        -38    +104
md         2      +67        -12     +55
json       1       +8         -3      +5
----------------------------------------------
total      6     +217        -53    +164
```

- `net` = added − removed
- `+` prefix on net indicates net positive change
- Bar chart (with `--chart`) scales to the largest row

## Limitations

- Reads `git diff` output — requires git in PATH and a git repository
- File type identified by extension; files without extensions grouped as `(no ext)`
- Binary file changes are counted (1 file) but show 0 added/removed lines (no text content to parse)
- `--since BRANCH` uses `git diff BRANCH HEAD`; for arbitrary commit ranges use standard git syntax

## Requirements

Python 3.10+, stdlib only. No dependencies.

## License

MIT
