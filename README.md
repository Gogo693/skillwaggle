# Skillwaggle: Agent Skill Platform

A centralized "Repo-as-a-Platform" for managing and distributing AI agent skills and client guidelines across your team or organization. Git-only distribution, universal skill format, marketplace model.

## Core Philosophy
- **Centralized Intelligence**: Skills and client rules are versioned in this repository.
- **Local Execution**: Developers run skills locally using their preferred agent (Claude Code, Antigravity, etc.).
- **Universal Format**: Every skill uses a standard `SKILL.md` format with YAML frontmatter (see `hub/SKILL_SPEC.md`).
- **Zero-Config Client Detection**: Client guidelines are auto-detected from your working directory path — no manifest file needed.
- **Marketplace Model**: Selectively install only the skills you need via the CLI or web dashboard.

## Directory Structure
- `hub/` - Git-versioned core of the platform.
  - `SKILL_SPEC.md` - Universal SKILL.md format specification.
  - `metadata/clients/` - Client contexts and guidelines (e.g., `acme.md`).
  - `skills/` - Agent capabilities (e.g., `create-docs`, `create-skill`, `sync-skills`).
- `src/skillwaggle/cli.py` - Marketplace CLI (`skillwaggle` command).
- `src/skillwaggle/api/` - Skillwaggle Dashboard (FastAPI web UI).
- `src/scripts/sync.sh` - First-time platform setup.
- `tests/` - Test suite.

## Get Started

### 1. Clone and setup

```bash
git clone <repo-url>
cd skillwaggle
./src/scripts/sync.sh
```

This will:
- Register the platform root at `~/.skillwaggle_root`
- Install global Python dependencies
- Write sync state to `~/.skillwaggle_sync_state`

### 2. Install skills

Use the marketplace CLI to browse and install skills:

```bash
# List all available skills
skillwaggle list

# Install specific skills
skillwaggle install create-docs create-skill

# Check installation status
skillwaggle status
```

Installed skills are symlinked to `~/.claude/skills/` and `~/.antigravity/skills/`.

### 3. Use skills

In your agent's terminal:
- `/create-docs` - Generate project documentation using client guidelines and source code context.
- `/create-skill` - Scaffold a new skill with the standard format.
- `/sync-skills` - Pull latest changes and refresh local skills.

### Zero-Config Client Detection

When you run `/create-docs` from a project directory, the skill automatically detects your client by matching path segments against known client IDs in `hub/metadata/clients/`.

For example, working in `/projects/acme/my-app` auto-detects `acme` because `acme.md` exists. No configuration file needed.

Override with `--client <id>` if needed.

### 4. Dashboard

Launch the web UI to browse skills, install/uninstall, and check sync status:

```bash
./src/scripts/sync.sh --dashboard
```

## CLI Reference

```
skillwaggle <command>

Commands:
  list                  List all available skills with install status
  install <name> [...]  Install skill(s) — symlink + install dependencies
  uninstall <name>      Remove a skill
  search <query>        Search skills by name or description
  status                Show installed skills and platform info
  sync                  Git pull + refresh installed skills
  dashboard             Launch the web dashboard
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

## Contributing

1. Create a skill with `/create-skill` or `scaffold.py`.
2. Implement the prompt in `SKILL.md` and helper scripts alongside it.
3. Add per-skill dependencies to `requirements.txt` in the skill directory.
4. Run tests: `pytest tests/`
5. Commit and push. Others run `skillwaggle sync` to get your changes.

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/
```
