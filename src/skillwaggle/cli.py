#!/usr/bin/env python3
"""
cli.py - Skillwaggle Marketplace CLI.

Browse, install, and manage agent skills from the command line.

Usage:
    skillwaggle list
    skillwaggle install <skill-name> [skill-name...]
    skillwaggle uninstall <skill-name>
    skillwaggle search <query>
    skillwaggle edit <skill-name>
    skillwaggle status
    skillwaggle sync
    skillwaggle dashboard
"""

import argparse
import os
import subprocess
import sys

import yaml
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm
from rich.table import Table

console = Console()

# Paths
INSTALLED_FILE = os.path.join(os.path.expanduser("~"), ".skillwaggle_installed")
SKILLWAGGLE_ROOT_FILE = os.path.join(os.path.expanduser("~"), ".skillwaggle_root")

RUNTIME_DIRS = [
    os.path.join(os.path.expanduser("~"), ".antigravity", "skills"),
    os.path.join(os.path.expanduser("~"), ".claude", "skills"),
]


def get_skillwaggle_root():
    """Resolve the skillwaggle root from ~/.skillwaggle_root."""
    if os.path.exists(SKILLWAGGLE_ROOT_FILE):
        with open(SKILLWAGGLE_ROOT_FILE, "r") as f:
            root = f.read().strip()
            if os.path.isdir(root):
                return root
    return None


def get_skills_dir(skillwaggle_root):
    return os.path.join(skillwaggle_root, "hub", "skills")


def parse_skill_frontmatter(skill_md_path):
    """Parse YAML frontmatter from a SKILL.md file."""
    if not os.path.exists(skill_md_path):
        return {}
    with open(skill_md_path, "r") as f:
        content = f.read()
    if not content.startswith("---"):
        return {}
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        return yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return {}


def get_installed_skills():
    """Read the set of installed skill names from ~/.skillwaggle_installed."""
    if not os.path.exists(INSTALLED_FILE):
        return set()
    with open(INSTALLED_FILE, "r") as f:
        return {line.strip() for line in f if line.strip()}


def save_installed_skills(installed):
    """Write the set of installed skill names to ~/.skillwaggle_installed."""
    with open(INSTALLED_FILE, "w") as f:
        for name in sorted(installed):
            f.write(name + "\n")


def discover_skills(skillwaggle_root):
    """Return a list of skill dicts with metadata."""
    skills_dir = get_skills_dir(skillwaggle_root)
    skills = []
    if not os.path.isdir(skills_dir):
        return skills
    for skill_name in sorted(os.listdir(skills_dir)):
        skill_path = os.path.join(skills_dir, skill_name)
        if not os.path.isdir(skill_path):
            continue
        skill_md = os.path.join(skill_path, "SKILL.md")
        meta = parse_skill_frontmatter(skill_md)
        skills.append({
            "name": meta.get("name", skill_name),
            "description": meta.get("description", ""),
            "version": meta.get("version", ""),
            "author": meta.get("author", ""),
            "dir_name": skill_name,
            "path": skill_path,
        })
    return skills


def install_skill(skillwaggle_root, skill_name, installed):
    """Symlink a skill to runtime directories and install its dependencies."""
    skills_dir = get_skills_dir(skillwaggle_root)
    skill_path = os.path.join(skills_dir, skill_name)

    if not os.path.isdir(skill_path):
        console.print(f"[red]Skill '{skill_name}' not found in hub.[/red]")
        return False

    # Symlink to each runtime directory
    for runtime_dir in RUNTIME_DIRS:
        os.makedirs(runtime_dir, exist_ok=True)
        link_path = os.path.join(runtime_dir, skill_name)
        if os.path.islink(link_path):
            os.remove(link_path)
        elif os.path.exists(link_path):
            console.print(f"[yellow]Warning: {link_path} exists and is not a symlink, skipping.[/yellow]")
            continue
        os.symlink(skill_path, link_path)

    # Install per-skill dependencies
    req_file = os.path.join(skill_path, "requirements.txt")
    if os.path.exists(req_file):
        console.print(f"  Installing dependencies for {skill_name}...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "-r", req_file],
            check=False,
        )

    installed.add(skill_name)
    save_installed_skills(installed)
    console.print(f"  [green]Installed {skill_name}[/green]")
    return True


def uninstall_skill(skill_name, installed):
    """Remove symlinks for a skill from runtime directories."""
    for runtime_dir in RUNTIME_DIRS:
        link_path = os.path.join(runtime_dir, skill_name)
        if os.path.islink(link_path):
            os.remove(link_path)

    installed.discard(skill_name)
    save_installed_skills(installed)
    console.print(f"  [green]Uninstalled {skill_name}[/green]")


# --- Commands ---

def cmd_list(skillwaggle_root):
    """Show all available skills with install status."""
    skills = discover_skills(skillwaggle_root)
    installed = get_installed_skills()

    if not skills:
        console.print("[yellow]No skills found in the hub.[/yellow]")
        return

    table = Table(title="Skillwaggle — Skill Marketplace", show_lines=False)
    table.add_column("Status", justify="center", width=6)
    table.add_column("Name", style="cyan")
    table.add_column("Description")
    table.add_column("Version", justify="right")
    table.add_column("Author")

    for skill in skills:
        status = "[green]✓[/green]" if skill["dir_name"] in installed else ""
        table.add_row(
            status,
            skill["name"],
            skill["description"],
            skill["version"],
            skill["author"],
        )

    console.print(table)


def cmd_install(skillwaggle_root, names):
    """Install one or more skills."""
    installed = get_installed_skills()
    for name in names:
        if name in installed:
            console.print(f"[yellow]{name} is already installed.[/yellow]")
            continue
        install_skill(skillwaggle_root, name, installed)


def cmd_uninstall(names):
    """Uninstall one or more skills."""
    installed = get_installed_skills()
    for name in names:
        if name not in installed:
            console.print(f"[yellow]{name} is not installed.[/yellow]")
            continue
        uninstall_skill(name, installed)


def cmd_search(skillwaggle_root, query):
    """Search skills by name or description."""
    skills = discover_skills(skillwaggle_root)
    installed = get_installed_skills()
    query_lower = query.lower()

    matches = [
        s for s in skills
        if query_lower in s["name"].lower() or query_lower in s["description"].lower()
    ]

    if not matches:
        console.print(f"[yellow]No skills matching '{query}'.[/yellow]")
        return

    table = Table(title=f"Search Results: '{query}'")
    table.add_column("Status", justify="center", width=6)
    table.add_column("Name", style="cyan")
    table.add_column("Description")
    table.add_column("Version", justify="right")

    for skill in matches:
        status = "[green]✓[/green]" if skill["dir_name"] in installed else ""
        table.add_row(status, skill["name"], skill["description"], skill["version"])

    console.print(table)


def cmd_status(skillwaggle_root):
    """Show installed skills and platform info."""
    installed = get_installed_skills()

    info = f"[bold]Skillwaggle Root:[/bold] {skillwaggle_root}\n"
    info += f"[bold]Installed Skills:[/bold] {len(installed)}\n"

    if installed:
        info += "\n".join(f"  [green]✓[/green] {name}" for name in sorted(installed))
    else:
        info += "  [dim]No skills installed. Run 'skillwaggle install <name>' to get started.[/dim]"

    # Runtime directories
    info += "\n\n[bold]Runtime Directories:[/bold]"
    for rd in RUNTIME_DIRS:
        exists = "[green]✓[/green]" if os.path.isdir(rd) else "[red]✗[/red]"
        info += f"\n  {exists} {rd}"

    console.print(Panel(info, title="Skillwaggle — Status", border_style="blue"))


def cmd_sync(skillwaggle_root):
    """Git pull the skillwaggle repo and refresh installed skills."""
    console.print("[bold]Syncing Skillwaggle...[/bold]")

    # Git pull
    result = subprocess.run(
        ["git", "-C", skillwaggle_root, "pull", "--ff-only"],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        console.print(f"  [green]Git pull OK:[/green] {result.stdout.strip()}")
    else:
        console.print(f"  [yellow]Git pull:[/yellow] {result.stderr.strip() or result.stdout.strip()}")

    # Re-install all currently installed skills to refresh symlinks
    installed = get_installed_skills()
    if installed:
        console.print(f"  Refreshing {len(installed)} installed skill(s)...")
        for name in sorted(installed):
            install_skill(skillwaggle_root, name, installed)

    console.print("[green]Sync complete.[/green]")


def cmd_edit(skillwaggle_root, skill_name):
    """Open a skill's SKILL.md in the user's editor."""
    skills_dir = get_skills_dir(skillwaggle_root)
    skill_path = os.path.join(skills_dir, skill_name)
    skill_md = os.path.join(skill_path, "SKILL.md")

    if not os.path.isdir(skill_path):
        console.print(f"[red]Skill '{skill_name}' not found in hub.[/red]")
        sys.exit(1)

    if not os.path.exists(skill_md):
        console.print(f"[red]SKILL.md not found in '{skill_path}'.[/red]")
        sys.exit(1)

    editor = os.environ.get("EDITOR") or "vim"
    console.print(f"[dim]Skill directory: {skill_path}[/dim]")
    subprocess.run([editor, skill_md])


def cmd_dashboard(skillwaggle_root):
    """Launch the web dashboard."""
    main_py = os.path.join(skillwaggle_root, "src", "skillwaggle", "api", "main.py")
    if not os.path.exists(main_py):
        console.print("[red]Dashboard not found.[/red]")
        return
    console.print("[bold]Launching Skillwaggle Dashboard...[/bold]")
    subprocess.run([sys.executable, main_py])


def main():
    parser = argparse.ArgumentParser(
        prog="skillwaggle",
        description="Skillwaggle — Agent Skill Marketplace CLI",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list", help="List all available skills")

    p_install = sub.add_parser("install", help="Install skill(s)")
    p_install.add_argument("names", nargs="+", help="Skill name(s) to install")

    p_uninstall = sub.add_parser("uninstall", help="Uninstall skill(s)")
    p_uninstall.add_argument("names", nargs="+", help="Skill name(s) to uninstall")

    p_search = sub.add_parser("search", help="Search skills")
    p_search.add_argument("query", help="Search query")

    p_edit = sub.add_parser("edit", help="Open a skill's SKILL.md in your editor")
    p_edit.add_argument("name", help="Skill name to edit")

    sub.add_parser("status", help="Show installed skills and platform info")
    sub.add_parser("sync", help="Git pull and refresh installed skills")
    sub.add_parser("dashboard", help="Launch the web dashboard")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    skillwaggle_root = get_skillwaggle_root()
    if not skillwaggle_root:
        console.print(
            "[red]Skillwaggle root not found.[/red] "
            "Run sync.sh first or set ~/.skillwaggle_root manually."
        )
        sys.exit(1)

    if args.command == "list":
        cmd_list(skillwaggle_root)
    elif args.command == "install":
        cmd_install(skillwaggle_root, args.names)
    elif args.command == "uninstall":
        cmd_uninstall(args.names)
    elif args.command == "search":
        cmd_search(skillwaggle_root, args.query)
    elif args.command == "edit":
        cmd_edit(skillwaggle_root, args.name)
    elif args.command == "status":
        cmd_status(skillwaggle_root)
    elif args.command == "sync":
        cmd_sync(skillwaggle_root)
    elif args.command == "dashboard":
        cmd_dashboard(skillwaggle_root)


if __name__ == "__main__":
    main()
