"""
config.py - Single owner of Skillwaggle paths and hub-repo helpers.

Everything here is a function (not a module constant) so tests can isolate
the environment by monkeypatching HOME.
"""

import datetime
import os
import subprocess

import yaml


def _home():
    return os.path.expanduser("~")


def root_file():
    return os.path.join(_home(), ".skillwaggle_root")


def installed_file():
    return os.path.join(_home(), ".skillwaggle_installed")


def sync_state_file():
    return os.path.join(_home(), ".skillwaggle_sync_state")


def default_hub_dir():
    return os.path.join(_home(), ".skillwaggle", "hub")


def runtime_dirs():
    return [
        os.path.join(_home(), ".antigravity", "skills"),
        os.path.join(_home(), ".claude", "skills"),
    ]


def get_skillwaggle_root():
    """Resolve the hub repo path from ~/.skillwaggle_root; None if unset or gone."""
    if os.path.exists(root_file()):
        with open(root_file(), "r") as f:
            root = f.read().strip()
        if root and os.path.isdir(root):
            return root
    return None


def write_skillwaggle_root(path):
    with open(root_file(), "w") as f:
        f.write(os.path.abspath(path) + "\n")


def get_hub_dir(root):
    return os.path.join(root, "hub")


def get_skills_dir(root):
    return os.path.join(root, "hub", "skills")


def is_valid_hub_root(path):
    """A hub root is any directory containing hub/skills/."""
    return os.path.isdir(os.path.join(path, "hub", "skills"))


def write_sync_state(root):
    """Record the hub's current commit for status/dashboard reporting."""
    result = subprocess.run(
        ["git", "-C", root, "rev-parse", "HEAD"],
        capture_output=True, text=True,
    )
    commit = result.stdout.strip() if result.returncode == 0 else "unknown"
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(sync_state_file(), "w") as f:
        f.write(f"commit={commit}\ntimestamp={timestamp}\nrepo_root={root}\n")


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
    if not os.path.exists(installed_file()):
        return set()
    with open(installed_file(), "r") as f:
        return {line.strip() for line in f if line.strip()}


def save_installed_skills(installed):
    """Write the set of installed skill names to ~/.skillwaggle_installed."""
    with open(installed_file(), "w") as f:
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
