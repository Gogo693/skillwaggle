#!/usr/bin/env python3
"""
fetch_context.py - Collects project context for the create-docs skill.

Auto-detects the client by matching path segments against known client
metadata files in hub/metadata/clients/. No agent.yaml manifest required.
"""

import argparse
import fnmatch
import os
import sys

# Safety limits
MAX_FILES = 50
MAX_FILE_SIZE = 50 * 1024  # 50KB

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", ".next", ".nuxt", "coverage", ".tox",
    ".eggs", ".mypy_cache", ".pytest_cache",
}

DEFAULT_INCLUDE = ["*.py", "*.js", "*.ts", "*.jsx", "*.tsx", "*.yaml", "*.yml",
                   "*.json", "*.md", "*.html", "*.css", "*.sh", "*.sql",
                   "*.go", "*.rs", "*.java", "*.tf", "*.toml", "*.cfg", "*.ini"]

DEFAULT_EXCLUDE = ["package-lock.json", "yarn.lock", "poetry.lock",
                   "*.min.js", "*.min.css", "*.map"]


def detect_client_from_path(skillwaggle_root, target_path):
    """Auto-detect client by matching path segments against known client IDs.

    Scans hub/metadata/clients/ for .md files (excluding _TEMPLATE.md),
    then walks target_path segments from deepest to shallowest looking
    for a match.

    Returns the matched client ID string, or None.
    """
    clients_dir = os.path.join(skillwaggle_root, "hub", "metadata", "clients")
    if not os.path.isdir(clients_dir):
        return None

    known_clients = set()
    for fname in os.listdir(clients_dir):
        if fname.endswith(".md") and not fname.startswith("_"):
            known_clients.add(fname[:-3])  # strip .md

    if not known_clients:
        return None

    # Normalise and split the target path into segments
    abs_path = os.path.abspath(target_path)
    segments = abs_path.split(os.sep)

    # Walk from deepest to shallowest
    for segment in reversed(segments):
        if segment in known_clients:
            return segment

    return None


def resolve_skillwaggle_root(cli_value):
    if cli_value:
        return cli_value
    skillwaggle_root_file = os.path.join(os.path.expanduser("~"), ".skillwaggle_root")
    if os.path.exists(skillwaggle_root_file):
        with open(skillwaggle_root_file, "r") as f:
            return f.read().strip()
    return None


def should_skip_dir(dirname):
    for pattern in SKIP_DIRS:
        if fnmatch.fnmatch(dirname, pattern):
            return True
    return False


def matches_patterns(filename, patterns):
    return any(fnmatch.fnmatch(filename, p) for p in patterns)


def read_file_safe(filepath):
    try:
        size = os.path.getsize(filepath)
        if size > MAX_FILE_SIZE:
            return f"<!-- Skipped: file exceeds {MAX_FILE_SIZE // 1024}KB limit ({size // 1024}KB) -->"
        if size == 0:
            return None
        with open(filepath, "r", errors="replace") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def collect_files(target, include, exclude):
    """Walk target directory and return matching file paths up to MAX_FILES."""
    collected = []
    target = os.path.abspath(target)

    for root, dirs, files in os.walk(target):
        # Prune skipped directories in-place
        dirs[:] = [d for d in dirs if not should_skip_dir(d)]
        dirs.sort()

        for filename in sorted(files):
            if matches_patterns(filename, exclude):
                continue
            if not matches_patterns(filename, include):
                continue
            collected.append(os.path.join(root, filename))
            if len(collected) >= MAX_FILES:
                return collected

    return collected


def load_client_guidelines(skillwaggle_root, client_id):
    if not skillwaggle_root or not client_id:
        return None
    client_file = os.path.join(skillwaggle_root, "hub", "metadata", "clients", f"{client_id}.md")
    return read_file_safe(client_file)


def emit_markdown(client_id, client_guidelines, source_files, target):
    """Print structured Markdown context to stdout."""
    project_name = os.path.basename(os.path.abspath(target)) or "Project"

    print(f"# Context for: {project_name}")
    print(f"**Client:** {client_id or 'auto (none detected)'}  ")
    print(f"**Target:** {os.path.abspath(target)}  ")
    print()

    # Client guidelines
    if client_guidelines:
        print("---")
        print("## Client Guidelines")
        print()
        print(client_guidelines)
        print()

    # Source code files
    if source_files:
        print("---")
        print(f"## Source Code ({len(source_files)} files)")
        print()
        for relpath, content in source_files:
            print(f"### `{relpath}`")
            print()
            ext = os.path.splitext(relpath)[1].lstrip(".")
            lang = ext if ext else ""
            print(f"```{lang}")
            print(content)
            print("```")
            print()

    if not client_guidelines and not source_files:
        print("<!-- No context found. Check target directory and skillwaggle root. -->")


def main():
    parser = argparse.ArgumentParser(
        description="Collect project context for documentation generation."
    )
    parser.add_argument("--skillwaggle-root", default=None,
                        help="Path to Skillwaggle repository root (default: read from ~/.skillwaggle_root)")
    parser.add_argument("--target", default=".",
                        help="Target directory to scan for source files (default: .)")
    parser.add_argument("--client", default=None,
                        help="Override auto-detected client ID")
    parser.add_argument("--include", nargs="*", default=None,
                        help="File include patterns (default: common source files)")
    parser.add_argument("--exclude", nargs="*", default=None,
                        help="File exclude patterns (default: lock files, minified)")
    args = parser.parse_args()

    # Resolve skillwaggle root
    skillwaggle_root = resolve_skillwaggle_root(args.skillwaggle_root)
    if not skillwaggle_root:
        print("<!-- Warning: could not resolve skillwaggle root -->", file=sys.stderr)

    # Detect or override client
    target = os.path.abspath(args.target)
    if args.client:
        client_id = args.client
    elif skillwaggle_root:
        client_id = detect_client_from_path(skillwaggle_root, target)
    else:
        client_id = None

    if client_id:
        print(f"<!-- Detected client: {client_id} -->", file=sys.stderr)
    else:
        print("<!-- No client detected from path -->", file=sys.stderr)

    # Load client guidelines
    client_guidelines = load_client_guidelines(skillwaggle_root, client_id)

    # Determine include/exclude patterns
    include_patterns = args.include if args.include is not None else DEFAULT_INCLUDE
    exclude_patterns = args.exclude if args.exclude is not None else DEFAULT_EXCLUDE

    # Collect source files from target
    file_paths = collect_files(target, include_patterns, exclude_patterns)

    source_files = []
    for fpath in file_paths:
        content = read_file_safe(fpath)
        if content:
            relpath = os.path.relpath(fpath, target)
            source_files.append((relpath, content))

    # Emit
    emit_markdown(client_id, client_guidelines, source_files, args.target)


if __name__ == "__main__":
    main()
