#!/usr/bin/env python3
"""diffstat — summarize a git diff by file type with line-level add/remove counts."""

import argparse
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


def get_diff_output(staged: bool, since: str | None, paths: list[str]) -> str:
    cmd = ["git", "diff"]
    if staged:
        cmd.append("--cached")
    if since:
        cmd = ["git", "diff", since, "HEAD"]
    cmd.extend(["--", *paths] if paths else [])
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"error: git diff failed: {e.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print("error: git not found in PATH", file=sys.stderr)
        sys.exit(1)


def parse_diff(diff_text: str) -> dict[str, dict[str, int]]:
    """Return {ext: {added: N, removed: N, files: N}}."""
    stats: dict[str, dict[str, int]] = defaultdict(lambda: {"added": 0, "removed": 0, "files": 0})
    current_ext: str | None = None
    file_header = re.compile(r"^diff --git a/(.+) b/(.+)$")

    for line in diff_text.splitlines():
        m = file_header.match(line)
        if m:
            path = m.group(2)
            suffix = Path(path).suffix.lstrip(".")
            current_ext = suffix if suffix else "(no ext)"
            stats[current_ext]["files"] += 1
            continue
        if current_ext is None:
            continue
        if line.startswith("+") and not line.startswith("+++"):
            stats[current_ext]["added"] += 1
        elif line.startswith("-") and not line.startswith("---"):
            stats[current_ext]["removed"] += 1

    return dict(stats)


def bar(value: int, max_value: int, width: int = 30) -> str:
    if max_value == 0:
        return ""
    filled = round(value / max_value * width)
    return "█" * filled + "░" * (width - filled)


def format_table(
    stats: dict[str, dict[str, int]],
    chart: bool,
    no_color: bool,
    sort_by: str,
) -> str:
    if not stats:
        return "no changes found"

    GREEN = "" if no_color else "\033[32m"
    RED = "" if no_color else "\033[31m"
    BOLD = "" if no_color else "\033[1m"
    RESET = "" if no_color else "\033[0m"

    rows = []
    for ext, counts in stats.items():
        total = counts["added"] + counts["removed"]
        rows.append((ext, counts["added"], counts["removed"], counts["files"], total))

    if sort_by == "added":
        rows.sort(key=lambda r: r[1], reverse=True)
    elif sort_by == "removed":
        rows.sort(key=lambda r: r[2], reverse=True)
    elif sort_by == "files":
        rows.sort(key=lambda r: r[3], reverse=True)
    else:  # total (default)
        rows.sort(key=lambda r: r[4], reverse=True)

    max_ext = max(len(r[0]) for r in rows)
    max_total = max(r[4] for r in rows) if rows else 1

    header_ext = "ext".ljust(max_ext)
    lines = [
        f"{BOLD}{header_ext}  {'files':>5}  {'added':>7}  {'removed':>8}  {'net':>6}{RESET}"
    ]
    lines.append("-" * (max_ext + 40 + (33 if chart else 0)))

    for ext, added, removed, files, total in rows:
        net = added - removed
        net_str = f"+{net}" if net > 0 else str(net)
        ext_col = ext.ljust(max_ext)
        add_col = f"{GREEN}+{added}{RESET}"
        rem_col = f"{RED}-{removed}{RESET}"
        bar_col = f"  {bar(total, max_total)}" if chart else ""
        lines.append(
            f"{ext_col}  {files:>5}  {add_col:>{7 + len(GREEN) + len(RESET)}}  "
            f"{rem_col:>{8 + len(RED) + len(RESET)}}  {net_str:>6}{bar_col}"
        )

    # totals row
    total_files = sum(r[3] for r in rows)
    total_added = sum(r[1] for r in rows)
    total_removed = sum(r[2] for r in rows)
    total_net = total_added - total_removed
    net_str = f"+{total_net}" if total_net > 0 else str(total_net)
    lines.append("-" * (max_ext + 40 + (33 if chart else 0)))
    lines.append(
        f"{BOLD}{'total'.ljust(max_ext)}  {total_files:>5}  "
        f"{GREEN}+{total_added}{RESET}{' ' * (7 - len(str(total_added)))}  "
        f"{RED}-{total_removed}{RESET}{' ' * (8 - len(str(total_removed)))}  "
        f"{net_str:>6}{RESET}"
    )

    return "\n".join(lines)


def format_json(stats: dict[str, dict[str, int]]) -> str:
    import json

    output = []
    for ext, counts in sorted(stats.items()):
        output.append(
            {
                "ext": ext,
                "files": counts["files"],
                "added": counts["added"],
                "removed": counts["removed"],
                "net": counts["added"] - counts["removed"],
            }
        )
    return json.dumps(output, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize a git diff by file type with line-level add/remove counts.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  diffstat                        # working tree vs HEAD
  diffstat --staged               # staged changes only
  diffstat --since main           # everything since main branch
  diffstat --chart                # add bar chart column
  diffstat --sort added           # sort by additions
  diffstat --format json          # machine-readable output
  diffstat -- src/ tests/         # limit to specific paths
""",
    )
    parser.add_argument("--staged", action="store_true", help="summarize staged changes only")
    parser.add_argument("--since", metavar="BRANCH", help="compare HEAD against BRANCH")
    parser.add_argument("--chart", action="store_true", help="show bar chart column")
    parser.add_argument(
        "--sort",
        choices=["total", "added", "removed", "files"],
        default="total",
        help="sort rows by this column (default: total)",
    )
    parser.add_argument(
        "--format",
        choices=["table", "json"],
        default="table",
        help="output format (default: table)",
    )
    parser.add_argument("--no-color", action="store_true", help="disable color output")
    parser.add_argument("paths", nargs="*", help="limit diff to these paths")

    args = parser.parse_args()

    diff_text = get_diff_output(staged=args.staged, since=args.since, paths=args.paths)

    if not diff_text.strip():
        print("no changes" + (" staged" if args.staged else ""))
        sys.exit(0)

    stats = parse_diff(diff_text)

    if args.format == "json":
        print(format_json(stats))
    else:
        print(format_table(stats, chart=args.chart, no_color=args.no_color, sort_by=args.sort))


if __name__ == "__main__":
    main()
