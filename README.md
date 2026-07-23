# Skillwaggle: Agent Skill Platform

Distribute AI agent skills across your team or organization from a plain git repo. Skillwaggle installs skills into your coding agents (Claude Code, Antigravity, ...) as symlinks into a shared **hub repository**, so a single `git pull` updates everyone. Git-only distribution, universal skill format, marketplace model.

## Core Philosophy
- **Centralized Intelligence**: Skills and client rules are versioned in a hub repository your team controls.
- **Local Execution**: Developers run skills locally using their preferred agent (Claude Code, Antigravity, etc.).
- **Universal Format**: Every skill uses a standard `SKILL.md` format with YAML frontmatter (see `hub/SKILL_SPEC.md`).
- **Zero-Config Client Detection**: Client guidelines are auto-detected from your working directory path — no manifest file needed.
- **Marketplace Model**: Selectively install only the skills you need via the CLI or web dashboard.

## How it fits together

Two independently updated parts:

| | What it is | How it updates |
|---|---|---|
| **Platform** (this package: CLI + dashboard) | pip package `skillwaggle` | `pip install -U skillwaggle` |
| **Hub** (your skills) | any git repo containing `hub/skills/` | `skillwaggle sync` (= `git pull`) |

This repo's own `hub/` directory doubles as the open-source example hub.

## For skill users

```bash
pip install skillwaggle
skillwaggle init git@github.com:your-org/skills-hub.git   # clones to ~/.skillwaggle/hub
```

`init` accepts a git URL (cloned to `~/.skillwaggle/hub`, override with `--dir`) or the path of an already-cloned repo. It registers the hub in `~/.skillwaggle_root`.

Then:

```bash
skillwaggle list                  # browse the hub
skillwaggle install create-docs   # symlink into ~/.claude/skills + ~/.antigravity/skills
skillwaggle status                # what's installed, where
skillwaggle sync                  # git pull the hub + refresh installed skills
skillwaggle dashboard             # web UI for all of the above
```

Installed skills appear in your agent as slash commands (`/create-docs`, ...). Because they are symlinks into the hub clone, `skillwaggle sync` updates them all at once.

## For platform admins: deploy in your org

A hub is just a git repo with this layout:

```
your-skills-hub/
└── hub/
    ├── skills/
    │   └── my-skill/
    │       ├── SKILL.md          # required — frontmatter + agent prompt
    │       ├── requirements.txt  # optional per-skill Python deps
    │       └── *.py              # optional helper scripts
    └── metadata/
        └── clients/              # optional client guideline files
```

1. Create a private git repo with that layout (fork this repo's `hub/` as a starting point, or start empty).
2. Add your skills via pull requests — that's your quality gate.
3. Point your team at the repo URL; each member runs `skillwaggle init <url>` once.

**Versioning model** — git does the heavy lifting:
- Every skill change is a commit; roll back with `git revert`, and the fix reaches everyone on their next `sync`.
- Bump the `version:` field in a skill's frontmatter when you change it — `skillwaggle list` shows it, so users can see what moved.
- Tag org-wide snapshots (`hub-2026.07`) if you want stable checkpoints; `skillwaggle sync` runs `git pull --ff-only` on the default branch, so rollout is controlled by what you merge.

### Zero-Config Client Detection

When you run `/create-docs` from a project directory, the skill automatically detects your client by matching path segments against known client IDs in `hub/metadata/clients/`.

For example, working in `/projects/acme/my-app` auto-detects `acme` because `acme.md` exists. No configuration file needed. Override with `--client <id>` if needed.

## CLI Reference

```
skillwaggle <command>

Commands:
  init <url-or-path>    Register a hub repo (clone a git URL, or point at a local path)
                        Options: --dir <path> (clone destination), --force
  list                  List all available skills with install status
  install <name> [...]  Install skill(s) — symlink + install dependencies
  uninstall <name>      Remove a skill
  search <query>        Search skills by name or description
  edit <name>           Open a skill's SKILL.md in your editor
  status                Show installed skills and platform info
  sync                  Git pull + refresh installed skills
  dashboard             Launch the web dashboard (--host, --port)
```

## SKILL.md Format

Every skill follows the standard format defined in `hub/SKILL_SPEC.md`:

```markdown
---
name: skill-slug
description: One-line summary
version: 0.1.0
author: team
dependencies:
  python: [pyyaml]
runtimes: [claude-code, antigravity]
---
# Skill Title
## Overview / ## Execution Logic / ## Usage
```

The YAML frontmatter is machine-readable (used by the CLI and dashboard). The body is the agent prompt.

## Creating a New Skill

```bash
python3 hub/skills/create-skill/scaffold.py "My Skill" --description "Does something" --author "your-name"
skillwaggle install my-skill
```

Or use `/create-skill` interactively in your agent.

## For contributors (this repo)

```bash
git clone <repo-url>
cd skillwaggle
pip install -e ".[dev]"
skillwaggle init .        # use the bundled example hub
pytest tests/
```

Contributing a skill to the example hub:
1. Create it with `/create-skill` or `scaffold.py`.
2. Implement the prompt in `SKILL.md` and helper scripts alongside it.
3. Add per-skill dependencies to `requirements.txt` in the skill directory.
4. Run tests: `pytest tests/`
5. Open a pull request.

## License

Apache-2.0
