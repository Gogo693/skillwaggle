---
name: sync-skills
description: Pull latest changes and synchronize local skills from the Skillwaggle hub
version: 0.2.0
author: team
dependencies: {}
runtimes: [claude-code, antigravity]
---

# Sync Skills Meta-Skill

## Overview
This skill allows the agent to self-update the local skills library by pulling the latest changes from the shared hub repository and refreshing the installed skill symlinks.

## Execution Logic
1. **Discover Hub Root**: Read `~/.skillwaggle_root`.
2. **Sync**: Run `skillwaggle sync` — this pulls the latest changes (`git pull --ff-only`) in the hub repo and refreshes symlinks and dependencies for every installed skill.
3. **Report Status**: Notify the user that the skills have been updated.

## Usage
Simply type `/sync-skills` to ensure your environment is up-to-date with the latest shared skills.
