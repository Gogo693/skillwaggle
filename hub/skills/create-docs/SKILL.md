---
name: create-docs
description: Generate project documentation using client guidelines and source code context
version: 0.2.0
author: team
dependencies:
  python: [pyyaml]
runtimes: [claude-code, antigravity]
---

# Documentation Generator Skill

## Overview
This skill generates high-quality documentation based on project source code and client-specific guidelines. It uses zero-config client detection — no `agent.yaml` manifest required.

## Execution Logic
1. **Discover Platform Root**: Read `~/.skillwaggle_root` to find Skillwaggle repository.
2. **Auto-Detect Client**: Run `python3 {skillwaggle_root}/hub/skills/create-docs/fetch_context.py --target .`
   - The script matches path segments of the current working directory against known client IDs in `hub/metadata/clients/`.
   - For example, working in `/projects/acme/my-app` auto-detects `acme` because `acme.md` exists.
   - Use `--client <id>` to override auto-detection.
3. **Receive Context**: The script outputs structured Markdown with:
   - Detected client guidelines (tone, formatting, constraints)
   - Source code from the target directory
4. **Generate**: Combine client guidelines + source code context to produce documentation.

## Guidelines
- Follow the formatting and tone defined in the detected client's guidelines.
- Ensure all technical terms match the project's domain.
- If no client is detected, default to general technical documentation standards.

## Usage
Type `/create-docs` to generate documentation for the current project.
