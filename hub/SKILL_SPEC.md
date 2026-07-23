# SKILL.md Specification v1.0

This document defines the universal format for skill definitions in Skillwaggle.

## Format

Every `SKILL.md` file MUST begin with a YAML frontmatter block, followed by the skill prompt in Markdown.

```markdown
---
name: skill-slug
description: One-line summary of what the skill does
version: 0.1.0
author: team
dependencies:
  python: [pyyaml]
runtimes: [claude-code, antigravity]
---

# Skill Title

## Overview
What the skill does and when to use it.

## Execution Logic
Step-by-step instructions for the agent to follow.

## Context Loading
(Optional) How the skill gathers external context before acting.

## Guidelines
(Optional) Rules, constraints, or quality standards.

## Usage
How the user invokes the skill (e.g., `/skill-name`).
```

## Frontmatter Fields

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `name` | Yes | string | URL-safe slug (lowercase, hyphens) matching the directory name |
| `description` | Yes | string | One-line summary (shown in dashboard and listings) |
| `version` | Yes | string | Semantic version (MAJOR.MINOR.PATCH) |
| `author` | Yes | string | Creator or team name |
| `dependencies` | No | object | Runtime dependencies grouped by ecosystem (e.g., `python: [pyyaml]`) |
| `runtimes` | No | list | Supported agent runtimes (e.g., `claude-code`, `antigravity`) |

## Body Sections

- **Overview**: Required. Brief description of purpose and use cases.
- **Execution Logic**: Required. Numbered steps the agent follows.
- **Context Loading**: Optional. Describes how the skill loads external data.
- **Guidelines**: Optional. Quality rules, constraints, tone directives.
- **Usage**: Required. How to invoke the skill.

## Client Detection

Skills that need client-specific context use **path-based client detection**. The working directory path is matched against known client IDs in `hub/metadata/clients/`. No project-level configuration file is needed.

## Compatibility

Runtimes that do not parse YAML frontmatter will see it as plain text before the first heading. The frontmatter delimiter (`---`) is valid Markdown (horizontal rule), so the file remains readable everywhere.

## Conventions

- The skill directory name MUST match the `name` field in frontmatter.
- Helper scripts (e.g., `fetch_context.py`, `scaffold.py`) live alongside `SKILL.md`.
- Per-skill dependencies go in a `requirements.txt` file in the skill directory.
- Global dependencies go in the root `requirements.txt`.
