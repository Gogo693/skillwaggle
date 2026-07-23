#!/usr/bin/env python3
"""
scaffold.py - Scaffold a new Skillwaggle skill with the standard format.
"""

import argparse
import os
import sys


def find_repo_root():
    # Prefer the platform root registered in ~/.skillwaggle_root; fall back to the
    # repo this script lives in ({root}/hub/skills/create-skill/scaffold.py),
    # so the scaffold works regardless of the caller's working directory.
    skillwaggle_root_file = os.path.expanduser("~/.skillwaggle_root")
    if os.path.exists(skillwaggle_root_file):
        with open(skillwaggle_root_file) as f:
            root = f.read().strip()
        if root and os.path.isdir(root):
            return root
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(script_dir, "..", "..", ".."))


def create_skill(name, description="Add a description here", author="team"):
    # Normalize name to slug
    slug = name.lower().replace(" ", "-").replace("_", "-")

    repo_root = find_repo_root()
    skill_dir = os.path.join(repo_root, "hub", "skills", slug)

    # Validate: skill must not already exist
    if os.path.exists(skill_dir):
        print(f"Error: Skill '{slug}' already exists at {skill_dir}", file=sys.stderr)
        sys.exit(1)

    os.makedirs(skill_dir)

    # Create SKILL.md with standard frontmatter
    skill_md_path = os.path.join(skill_dir, "SKILL.md")
    with open(skill_md_path, "w") as f:
        f.write(f"""---
name: {slug}
description: {description}
version: 0.1.0
author: {author}
dependencies: {{}}
runtimes: [claude-code, antigravity]
---

# {name} Skill

## Overview
{description}

## Execution Logic
1. Step one
2. Step two

## Usage
Type `/{slug}` to run this skill.
""")
    print(f"Created {skill_md_path}")

    # Create empty requirements.txt
    req_path = os.path.join(skill_dir, "requirements.txt")
    with open(req_path, "w") as f:
        f.write("")
    print(f"Created {req_path}")

    # Create logic.py placeholder
    logic_py_path = os.path.join(skill_dir, "logic.py")
    with open(logic_py_path, "w") as f:
        f.write("def run():\n    print('New skill logic running...')\n\n\nif __name__ == '__main__':\n    run()\n")
    print(f"Created {logic_py_path}")

    print(f"\nSkill '{name}' scaffolded successfully.")
    print("Don't forget to run './src/scripts/sync.sh' to register it.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scaffold a new Skillwaggle skill.")
    parser.add_argument("name", help="Name of the skill to create")
    parser.add_argument("--description", default="Add a description here",
                        help="One-line description for the skill")
    parser.add_argument("--author", default="team",
                        help="Author or team name")
    args = parser.parse_args()
    create_skill(args.name, args.description, args.author)
