import os
import pytest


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
