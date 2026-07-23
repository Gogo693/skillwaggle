#!/usr/bin/env python3
"""
cli.py - Skillwaggle Marketplace CLI.

Browse, install, and manage agent skills from the command line.

Usage:
    skillwaggle init <git-url-or-path>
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

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm
from rich.table import Table

from skillwaggle import config

console = Console()


def install_skill(skillwaggle_root, skill_name, installed):
    """Symlink a skill to runtime directories and install its dependencies."""
    skills_dir = config.get_skills_dir(skillwaggle_root)
    skill_path = os.path.join(skills_dir, skill_name)

    if not os.path.isdir(skill_path):
        console.print(f"[red]Skill '{skill_name}' not found in hub.[/red]")
        return False

    # Symlink to each runtime directory
    for runtime_dir in config.runtime_dirs():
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
    config.save_installed_skills(installed)
    console.print(f"  [green]Installed {skill_name}[/green]")
    return True


def uninstall_skill(skill_name, installed):
    """Remove symlinks for a skill from runtime directories."""
    for runtime_dir in config.runtime_dirs():
        link_path = os.path.join(runtime_dir, skill_name)
        if os.path.islink(link_path):
            os.remove(link_path)

    installed.discard(skill_name)
    config.save_installed_skills(installed)
    console.print(f"  [green]Uninstalled {skill_name}[/green]")


# --- Commands ---

def looks_like_git_url(source):
    return "://" in source or source.startswith("git@") or source.endswith(".git")


def cmd_init(source, dest_dir=None, force=False):
    """Register a hub repo: clone it if given a git URL, or point at a local path."""
    existing = config.get_skillwaggle_root()

    if looks_like_git_url(source):
        dest = os.path.abspath(os.path.expanduser(dest_dir or config.default_hub_dir()))
        if os.path.isdir(dest) and os.listdir(dest):
            console.print(f"[red]{dest} already exists and is not empty.[/red]")
            console.print(f"Either remove it, or register it directly: skillwaggle init {dest}")
            sys.exit(1)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        console.print(f"Cloning {source} -> {dest}")
        result = subprocess.run(["git", "clone", source, dest])
        if result.returncode != 0:
            console.print("[red]git clone failed.[/red]")
            sys.exit(1)
        root = dest
    else:
        root = os.path.abspath(os.path.expanduser(source))
        if not os.path.isdir(root):
            console.print(f"[red]Path not found: {root}[/red]")
            sys.exit(1)

    if not config.is_valid_hub_root(root):
        console.print(f"[red]{root} does not contain hub/skills/ — not a skillwaggle hub.[/red]")
        sys.exit(1)

    if existing and os.path.abspath(existing) != root and not force:
        if not Confirm.ask(f"Root already registered at {existing}. Replace with {root}?"):
            console.print("Aborted.")
            sys.exit(1)

    config.write_skillwaggle_root(root)
    config.write_sync_state(root)
    console.print(f"[green]Registered skillwaggle root: {root}[/green]")
    console.print("Next: skillwaggle list / skillwaggle install <name>")


def cmd_list(skillwaggle_root):
    """Show all available skills with install status."""
    skills = config.discover_skills(skillwaggle_root)
    installed = config.get_installed_skills()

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
    installed = config.get_installed_skills()
    for name in names:
        if name in installed:
            console.print(f"[yellow]{name} is already installed.[/yellow]")
            continue
        install_skill(skillwaggle_root, name, installed)


def cmd_uninstall(names):
    """Uninstall one or more skills."""
    installed = config.get_installed_skills()
    for name in names:
        if name not in installed:
            console.print(f"[yellow]{name} is not installed.[/yellow]")
            continue
        uninstall_skill(name, installed)


def cmd_search(skillwaggle_root, query):
    """Search skills by name or description."""
    skills = config.discover_skills(skillwaggle_root)
    installed = config.get_installed_skills()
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
    installed = config.get_installed_skills()

    info = f"[bold]Skillwaggle Root:[/bold] {skillwaggle_root}\n"
    info += f"[bold]Installed Skills:[/bold] {len(installed)}\n"

    if installed:
        info += "\n".join(f"  [green]✓[/green] {name}" for name in sorted(installed))
    else:
        info += "  [dim]No skills installed. Run 'skillwaggle install <name>' to get started.[/dim]"

    # Runtime directories
    info += "\n\n[bold]Runtime Directories:[/bold]"
    for rd in config.runtime_dirs():
        exists = "[green]✓[/green]" if os.path.isdir(rd) else "[red]✗[/red]"
        info += f"\n  {exists} {rd}"

    console.print(Panel(info, title="Skillwaggle — Status", border_style="blue"))


def cmd_sync(skillwaggle_root):
    """Git pull the hub repo and refresh installed skills."""
    console.print("[bold]Syncing Skillwaggle...[/bold]")

    # Git pull
    result = subprocess.run(
        ["git", "-C", skillwaggle_root, "pull", "--ff-only"],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        console.print(f"  [green]Git pull OK:[/green] {result.stdout.strip()}")
        config.write_sync_state(skillwaggle_root)
    else:
        console.print(f"  [yellow]Git pull:[/yellow] {result.stderr.strip() or result.stdout.strip()}")

    # Re-install all currently installed skills to refresh symlinks
    installed = config.get_installed_skills()
    if installed:
        console.print(f"  Refreshing {len(installed)} installed skill(s)...")
        for name in sorted(installed):
            install_skill(skillwaggle_root, name, installed)

    console.print("[green]Sync complete.[/green]")


def cmd_edit(skillwaggle_root, skill_name):
    """Open a skill's SKILL.md in the user's editor."""
    skills_dir = config.get_skills_dir(skillwaggle_root)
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


def cmd_dashboard(host="127.0.0.1", port=8000):
    """Launch the web dashboard from the installed package."""
    import uvicorn
    console.print(f"[bold]Skillwaggle Dashboard → http://{host}:{port}[/bold]")
    uvicorn.run("skillwaggle.api.main:app", host=host, port=port)


def main():
    parser = argparse.ArgumentParser(
        prog="skillwaggle",
        description="Skillwaggle — Agent Skill Marketplace CLI",
    )
    sub = parser.add_subparsers(dest="command")

    p_init = sub.add_parser("init", help="Register a hub repo (git URL to clone, or local path)")
    p_init.add_argument("source", help="Git URL or local path of the hub repo")
    p_init.add_argument("--dir", dest="dest_dir", help="Clone destination (default: ~/.skillwaggle/hub)")
    p_init.add_argument("--force", action="store_true", help="Replace an already-registered root without asking")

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

    p_dash = sub.add_parser("dashboard", help="Launch the web dashboard")
    p_dash.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p_dash.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # init and dashboard don't require a registered root
    if args.command == "init":
        cmd_init(args.source, dest_dir=args.dest_dir, force=args.force)
        return
    if args.command == "dashboard":
        cmd_dashboard(host=args.host, port=args.port)
        return

    skillwaggle_root = config.get_skillwaggle_root()
    if not skillwaggle_root:
        console.print(
            "[red]No skillwaggle root registered.[/red] "
            "Run: skillwaggle init <git-url-or-path>"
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


if __name__ == "__main__":
    main()
