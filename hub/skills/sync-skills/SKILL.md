---
name: sync-skills
description: Pull latest changes and synchronize local skills from Skillwaggle repository
version: 0.1.0
author: team
dependencies: {}
runtimes: [claude-code, antigravity]
---

# Sync Skills Meta-Skill

## Overview
This skill allows the agent to self-update the local skills library by pulling the latest changes from the shared repository and running the synchronization script.

## Execution Logic
1. **Discover Platform Root**: Read `~/.skillwaggle_root`.
2. **Pull Latest Changes**: Run `git pull` in the `{skillwaggle_root}` directory.
3. **Execute Sync**: Run the `{skillwaggle_root}/src/scripts/sync.sh` script to refresh symlinks and perform health checks.
4. **Report Status**: Notify the user that the skills have been updated.

## Usage
Simply type `/sync-skills` to ensure your environment is up-to-date with the latest corporate intelligence.
