#!/usr/bin/env python3
"""fejuz: format and lint YAML files (line based; no YAML library)."""
import argparse
import difflib
import re
import sys
from pathlib import Path

KEY = re.compile(r"""^(\s*)((?:-\s+)*)("(?:[^"\\]|\\.)*"|'[^']*'|[^\s:#'"\[\]{}&*!|>-][^:#]*?|-[^\s:#][^:#]*?)\s*:(\s+|$)(.*)$""")
BLOCK = re.compile(r"(^|:\s+|-\s+)([!&]\S+\s+)?[|>][0-9+-]*\s*(#.*)?$")
BOOLISH = re.compile(r"^(yes|no|on|off|y|n)$", re.I)


def block_lines(lines):
    """Indexes of lines inside | or > scalars, which must never be touched."""
    inside, parent = set(), None
    for i, line in enumerate(lines):
        width = len(line) - len(line.lstrip(" "))
        if parent is not None:
            if not line.strip() or width > parent:
                inside.add(i)
                continue
            parent = None
        if BLOCK.search(line) and not line.lstrip().startswith("#"):
            parent = width + len(re.match(r"(?:-\s+)*", line.lstrip())[0])
    return inside


def lint(text, max_length):
    lines = text.split("\n")
    skip, issues, stack = block_lines(lines), [], []
    for i, line in enumerate(lines):
        n = i + 1
        if i in skip:
            continue
        if re.match(r"^\s*\t", line):
            issues.append((n, "error", "tab used for indentation"))
        if len(line) > max_length:
            issues.append((n, "warning", f"line is {len(line)} characters (max {max_length})"))
        if line != line.rstrip():
            issues.append((n, "warning", "trailing whitespace"))
        if re.match(r"^(---|\.\.\.)(\s|$)", line):
            stack = []
        m = KEY.match(line)
        if not m or line.lstrip().startswith("#"):
            continue
        indent, dashes, key, _, value = m.groups()
        column = len(indent) + len(dashes)
        while stack and (stack[-1][0] > column or (dashes and stack[-1][0] == column)):
            stack.pop()
        if not stack or stack[-1][0] < column:
            stack.append((column, {}))
        name = key.strip("\"'")
        seen = stack[-1][1]
        if name in seen:
            issues.append((n, "error", f"duplicate key '{name}' (first on line {seen[name]})"))
        seen.setdefault(name, n)
        bare = value.split(" #")[0].strip()
        if BOOLISH.match(bare):
            issues.append((n, "warning", f"unquoted '{bare}' is a boolean to YAML 1.1 parsers"))
    if text and not text.endswith("\n"):
        issues.append((len(lines), "warning", "no newline at end of file"))
    return issues


def tidy(text):
    """Whitespace-only fixes that leave block scalar content alone."""
    lines = text.replace("\r\n", "\n").split("\n")
    skip, out = block_lines(lines), []
    for i, line in enumerate(lines):
        if i in skip:
            out.append(line)
            continue
        line = line.rstrip()
        m = KEY.match(line)
        if m and not line.lstrip().startswith("#"):
            indent, dashes, key, _, value = m.groups()
            dashes = re.sub(r"-\s+", "- ", dashes)
            # changing the dash gap would shift the column of the following lines
            if dashes == m[2]:
                line = f"{indent}{dashes}{key}:" + (f" {value}" if value else "")
        line = re.sub(r"^(\s*)#(?=[^\s#!])", r"\1# ", line)
        if not line and (not out or not out[-1]) and i not in skip:
            continue
        out.append(line)
    result = "\n".join(out)
    # keep trailing blank lines if a keep-chomped (|+) scalar may own them
    if re.search(r"[|>]\d?\+", text):
        return result
    return result.rstrip("\n") + "\n" if result.strip() else ""


def main():
    ap = argparse.ArgumentParser(prog="yamltidy.py", description="Lint and format YAML.")
    ap.add_argument("command", choices=["lint", "fmt"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--write", action="store_true", help="fmt: modify files (default shows a diff)")
    ap.add_argument("--max-length", type=int, default=120)
    args = ap.parse_args()
    status = 0
    for name in args.files:
        try:
            with open(name, encoding="utf-8", newline="") as handle:
                text = handle.read()
        except (OSError, UnicodeDecodeError) as exc:
            print(f"yamltidy: {name}: {exc}", file=sys.stderr)
            return 2
        if args.command == "lint":
            for line, level, message in lint(text.replace("\r\n", "\n"), args.max_length):
                print(f"{name}:{line}: {level}: {message}")
                status = 1
            continue
        new = tidy(text)
        if new == text:
            continue
        if args.write:
            Path(name).write_bytes(new.encode("utf-8"))
            print(f"formatted {name}")
        else:
            sys.stdout.writelines(difflib.unified_diff(text.splitlines(True), new.splitlines(True), name, name + " (formatted)"))
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
