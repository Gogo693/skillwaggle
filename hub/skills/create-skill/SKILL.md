---
name: create-skill
description: Scaffold the directory structure and templates for a new Skillwaggle skill
version: 0.1.0
author: team
dependencies: {}
runtimes: [claude-code, antigravity]
---

# Create Skill Meta-Skill

## Overview
This skill helps developers contribute to "Skillwaggle" by scaffolding the directory structure and templates for a new skill.

## Execution Logic
1. **Gather Input**: Ask the user for the name and description of the new skill.
2. **Scaffold Structure**:
    - Create `hub/skills/{skill-name}/SKILL.md`.
    - Create `hub/skills/{skill-name}/logic.py` (placeholder).
3. **Execute Scaffold Script**: 
   - Discover platform root: Read `~/.skillwaggle_root`.
   - Use `python3 {skillwaggle_root}/hub/skills/create-skill/scaffold.py` to perform the file operations.
4. **Notify User**: Direct the user to the newly created files and suggest running `/sync-skills` after they finish their implementation.

## Usage
Type `/create-skill` to quickly start building a new capability for the platform.
