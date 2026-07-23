"""Unit tests for scaffold.py."""

import os
import sys
import pytest
import yaml

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "hub", "skills", "create-skill"
))

import scaffold
from scaffold import create_skill


class TestCreateSkill:
    @pytest.fixture(autouse=True)
    def _isolate_repo_root(self, tmp_path, monkeypatch):
        # create_skill resolves the repo via ~/.skillwaggle_root or the script's own
        # location — never the cwd — so without this it would write into the real repo.
        monkeypatch.setattr(scaffold, "find_repo_root", lambda: str(tmp_path))

    def test_creates_skill_directory(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        skills_dir = tmp_path / "hub" / "skills"
        skills_dir.mkdir(parents=True)

        create_skill("My Test Skill")

        skill_dir = skills_dir / "my-test-skill"
        assert skill_dir.exists()
        assert (skill_dir / "SKILL.md").exists()
        assert (skill_dir / "requirements.txt").exists()
        assert (skill_dir / "logic.py").exists()

    def test_skill_md_has_frontmatter(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / "hub" / "skills").mkdir(parents=True)

        create_skill("Doc Maker", description="Makes docs", author="alice")

        content = (tmp_path / "hub" / "skills" / "doc-maker" / "SKILL.md").read_text()
        assert content.startswith("---")

        parts = content.split("---", 2)
        meta = yaml.safe_load(parts[1])
        assert meta["name"] == "doc-maker"
        assert meta["description"] == "Makes docs"
        assert meta["author"] == "alice"
        assert meta["version"] == "0.1.0"

    def test_rejects_duplicate_skill(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        skill_dir = tmp_path / "hub" / "skills" / "existing"
        skill_dir.mkdir(parents=True)

        with pytest.raises(SystemExit):
            create_skill("Existing")

    def test_normalizes_name(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / "hub" / "skills").mkdir(parents=True)

        create_skill("My Cool_Skill")

        assert (tmp_path / "hub" / "skills" / "my-cool-skill").exists()

    def test_custom_description_and_author(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / "hub" / "skills").mkdir(parents=True)

        create_skill("test", description="Test desc", author="bob")

        content = (tmp_path / "hub" / "skills" / "test" / "SKILL.md").read_text()
        parts = content.split("---", 2)
        meta = yaml.safe_load(parts[1])
        assert meta["description"] == "Test desc"
        assert meta["author"] == "bob"
