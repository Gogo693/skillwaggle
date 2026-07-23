"""Tests for the skillwaggle init command and the no-root gate."""

import sys

import pytest

from skillwaggle import cli, config


def run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["skillwaggle", *argv])
    cli.main()


class TestInitByPath:
    def test_valid_path(self, isolated_home, mock_hub, monkeypatch):
        run_cli(monkeypatch, "init", str(mock_hub))
        assert config.get_skillwaggle_root() == str(mock_hub)
        assert (isolated_home / ".skillwaggle_sync_state").exists()

    def test_path_without_hub_skills(self, isolated_home, tmp_path, monkeypatch):
        plain = tmp_path / "plain"
        plain.mkdir()
        with pytest.raises(SystemExit):
            run_cli(monkeypatch, "init", str(plain))
        assert config.get_skillwaggle_root() is None

    def test_nonexistent_path(self, isolated_home, monkeypatch):
        with pytest.raises(SystemExit):
            run_cli(monkeypatch, "init", "/no/such/dir")
        assert config.get_skillwaggle_root() is None


class TestInitByUrl:
    def test_clone_to_default_dir(self, isolated_home, mock_hub, monkeypatch):
        run_cli(monkeypatch, "init", f"file://{mock_hub}")
        expected = isolated_home / ".skillwaggle" / "hub"
        assert config.get_skillwaggle_root() == str(expected)
        assert (expected / "hub" / "skills" / "demo-skill" / "SKILL.md").exists()

    def test_clone_to_custom_dir(self, isolated_home, mock_hub, tmp_path, monkeypatch):
        dest = tmp_path / "custom-clone"
        run_cli(monkeypatch, "init", f"file://{mock_hub}", "--dir", str(dest))
        assert config.get_skillwaggle_root() == str(dest)

    def test_clone_onto_nonempty_dest(self, isolated_home, mock_hub, tmp_path, monkeypatch):
        dest = tmp_path / "occupied"
        dest.mkdir()
        (dest / "junk.txt").write_text("x")
        with pytest.raises(SystemExit):
            run_cli(monkeypatch, "init", f"file://{mock_hub}", "--dir", str(dest))
        assert config.get_skillwaggle_root() is None
        assert (dest / "junk.txt").exists()  # nothing was deleted


class TestReInit:
    def test_declined_replace_aborts(self, registered_hub, tmp_path, monkeypatch):
        other = tmp_path / "other-hub" / "hub" / "skills"
        other.mkdir(parents=True)
        other_root = tmp_path / "other-hub"
        monkeypatch.setattr(cli.Confirm, "ask", staticmethod(lambda *a, **k: False))
        with pytest.raises(SystemExit):
            run_cli(monkeypatch, "init", str(other_root))
        assert config.get_skillwaggle_root() == str(registered_hub)

    def test_force_replaces(self, registered_hub, tmp_path, monkeypatch):
        other = tmp_path / "other-hub" / "hub" / "skills"
        other.mkdir(parents=True)
        other_root = tmp_path / "other-hub"
        run_cli(monkeypatch, "init", str(other_root), "--force")
        assert config.get_skillwaggle_root() == str(other_root)

    def test_same_root_needs_no_confirm(self, registered_hub, monkeypatch):
        # re-registering the identical path must not prompt
        monkeypatch.setattr(
            cli.Confirm, "ask",
            staticmethod(lambda *a, **k: pytest.fail("should not prompt")),
        )
        run_cli(monkeypatch, "init", str(registered_hub))
        assert config.get_skillwaggle_root() == str(registered_hub)


class TestNoRootGate:
    def test_list_without_root_exits_with_init_hint(self, isolated_home, monkeypatch, capsys):
        with pytest.raises(SystemExit):
            run_cli(monkeypatch, "list")
        out = capsys.readouterr().out
        assert "skillwaggle init" in out
