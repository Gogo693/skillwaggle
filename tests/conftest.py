import os
import subprocess
import sys

import pytest

# Make the src-layout package importable without an editable install
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))


@pytest.fixture
def repo_root():
    """Return the repository root directory."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def skills_dir(repo_root):
    """Return the skills directory."""
    return os.path.join(repo_root, "hub", "skills")


@pytest.fixture
def tmp_project(tmp_path):
    """Create a temporary project with some source files."""
    # Source files
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "main.py").write_text("print('hello')\n")
    (src_dir / "utils.py").write_text("def helper():\n    pass\n")

    return tmp_path


@pytest.fixture
def mock_skillwaggle_root(tmp_path):
    """Create a mock skillwaggle root with client metadata."""
    skillwaggle = tmp_path / "skillwaggle"
    skillwaggle.mkdir()
    clients_dir = skillwaggle / "hub" / "metadata" / "clients"
    clients_dir.mkdir(parents=True)
    (clients_dir / "test-client.md").write_text(
        "# Identity\n**Client:** Test\n**Tone:** Professional\n"
    )
    (clients_dir / "acme.md").write_text(
        "# Identity\n**Client:** Acme\n**Tone:** Corporate\n"
    )
    (clients_dir / "_TEMPLATE.md").write_text(
        "# Template\n"
    )
    return str(skillwaggle)


@pytest.fixture
def isolated_home(tmp_path, monkeypatch):
    """Point HOME at a sandbox so config.py paths never touch the real files."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    return home


def _git(cwd, *args):
    subprocess.run(
        ["git", "-C", str(cwd), *args],
        check=True, capture_output=True,
        env={**os.environ,
             "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@test",
             "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@test"},
    )


@pytest.fixture
def mock_hub(tmp_path):
    """A committed git repo with the hub layout: one skill + one client file."""
    hub = tmp_path / "hub-repo"
    skill_dir = hub / "hub" / "skills" / "demo-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: demo-skill\n"
        "description: A demo skill for tests\n"
        "version: 0.1.0\n"
        "author: test\n"
        "---\n\n"
        "# Demo Skill\n\n## Overview\nDemo.\n\n## Execution Logic\nNone.\n\n## Usage\nNone.\n"
    )
    clients_dir = hub / "hub" / "metadata" / "clients"
    clients_dir.mkdir(parents=True)
    (clients_dir / "acme.md").write_text("# Identity\n**Client:** Acme\n")
    (clients_dir / "_TEMPLATE.md").write_text("# Template\n")
    _git(hub, "init", "-q", "-b", "main")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-q", "-m", "init")
    return hub


@pytest.fixture
def registered_hub(isolated_home, mock_hub):
    """A mock hub registered as the skillwaggle root in the sandboxed HOME."""
    (isolated_home / ".skillwaggle_root").write_text(str(mock_hub) + "\n")
    return mock_hub
