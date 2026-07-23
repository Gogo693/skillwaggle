---
name: edit-skill
description: Modify an existing Skillwaggle skill with Claude-assisted editing
version: 0.1.0
author: skillwaggle
runtimes: [claude-code]
---

# Edit Skill

## Overview

A meta-skill that guides the agent through modifying an existing Skillwaggle skill while preserving compliance with the SKILL_SPEC. Use this when you want to update a skill's prompt, execution logic, metadata, or helper scripts with AI assistance.

## Execution Logic

1. **Ask the user** which skill to edit and what changes they want to make. If not provided, list available skills and prompt for selection.

2. **Locate the platform** by reading `~/.skillwaggle_root` to get the repository root path.

3. **Read the SKILL_SPEC** at `hub/SKILL_SPEC.md` in the repository root. This is the authoritative reference for skill structure, required frontmatter fields, and section conventions.

4. **Read the target skill** — load `hub/skills/<skill-name>/SKILL.md` and any helper files in the skill directory (e.g., scripts, templates, `requirements.txt`).

5. **Apply the requested changes** while preserving spec compliance:
   - Keep all required frontmatter fields (`name`, `description`, `version`, `author`).
   - The `name` field MUST match the directory name.
   - Keep required body sections (Overview, Execution Logic, Usage).
   - Bump the `version` patch number if the change is non-trivial.
   - Preserve existing helper scripts unless the user explicitly asks to modify or remove them.

6. **Save the modified files** and confirm the changes to the user.

## Guidelines

- Always read `hub/SKILL_SPEC.md` before making any changes — never rely on assumptions about the format.
- Never delete required frontmatter fields or required sections.
- If the user asks for a change that would violate the spec, explain the conflict and suggest a compliant alternative.
- When modifying helper scripts, ensure they remain compatible with the skill's execution logic.
- Show a summary of changes before saving when the edit is large.

## Usage

```
/edit-skill
```

The agent will ask which skill to edit and what changes to make, then apply the modifications while keeping the skill spec-compliant.
