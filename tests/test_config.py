"""Unit tests for skillwaggle.config."""

from skillwaggle import config


class TestRootResolution:
    def test_no_pointer_file(self, isolated_home):
        assert config.get_skillwaggle_root() is None

    def test_pointer_to_missing_dir(self, isolated_home):
        (isolated_home / ".skillwaggle_root").write_text("/nonexistent/path\n")
        assert config.get_skillwaggle_root() is None

    def test_valid_pointer(self, registered_hub):
        assert config.get_skillwaggle_root() == str(registered_hub)

    def test_write_round_trip(self, isolated_home, tmp_path):
        target = tmp_path / "somewhere"
        target.mkdir()
        config.write_skillwaggle_root(str(target))
        assert config.get_skillwaggle_root() == str(target)


class TestHubValidation:
    def test_valid_hub_root(self, mock_hub):
        assert config.is_valid_hub_root(str(mock_hub))

    def test_invalid_hub_root(self, tmp_path):
        assert not config.is_valid_hub_root(str(tmp_path))


class TestSyncState:
    def test_write_sync_state(self, registered_hub, isolated_home):
        config.write_sync_state(str(registered_hub))
        content = (isolated_home / ".skillwaggle_sync_state").read_text()
        state = dict(line.split("=", 1) for line in content.strip().splitlines())
        assert len(state["commit"]) == 40  # a real git SHA, not "unknown"
        assert state["repo_root"] == str(registered_hub)
        assert state["timestamp"].endswith("Z")

    def test_write_sync_state_non_git_dir(self, isolated_home, tmp_path):
        config.write_sync_state(str(tmp_path))
        content = (isolated_home / ".skillwaggle_sync_state").read_text()
        assert "commit=unknown" in content


class TestDiscoverSkills:
    def test_discovers_demo_skill(self, mock_hub):
        skills = config.discover_skills(str(mock_hub))
        assert len(skills) == 1
        assert skills[0]["name"] == "demo-skill"
        assert skills[0]["version"] == "0.1.0"

    def test_missing_skills_dir(self, tmp_path):
        assert config.discover_skills(str(tmp_path)) == []
