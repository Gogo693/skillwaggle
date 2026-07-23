"""Unit tests for fetch_context.py."""

import os
import sys
import pytest

# Add skill directory to path
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "hub", "skills", "create-docs"
))

from fetch_context import (
    detect_client_from_path,
    collect_files,
    load_client_guidelines,
    emit_markdown,
    read_file_safe,
    should_skip_dir,
    matches_patterns,
    DEFAULT_INCLUDE,
    DEFAULT_EXCLUDE,
)


class TestDetectClientFromPath:
    def test_detects_client_in_path(self, mock_skillwaggle_root):
        result = detect_client_from_path(mock_skillwaggle_root, "/projects/acme/my-app")
        assert result == "acme"

    def test_detects_deepest_match(self, mock_skillwaggle_root):
        # Both "acme" and "test-client" exist; deepest segment wins
        result = detect_client_from_path(mock_skillwaggle_root, "/projects/test-client/subdir/acme/app")
        assert result == "acme"

    def test_returns_none_when_no_match(self, mock_skillwaggle_root):
        result = detect_client_from_path(mock_skillwaggle_root, "/projects/unknown/app")
        assert result is None

    def test_returns_none_for_missing_clients_dir(self, tmp_path):
        result = detect_client_from_path(str(tmp_path), "/some/path")
        assert result is None

    def test_excludes_template(self, mock_skillwaggle_root):
        result = detect_client_from_path(mock_skillwaggle_root, "/projects/_TEMPLATE/app")
        assert result is None

    def test_matches_segment_not_substring(self, mock_skillwaggle_root):
        # "acme" must match a whole path segment, not a substring like "acme-corp"
        result = detect_client_from_path(mock_skillwaggle_root, "/projects/acme-corp/app")
        assert result is None


class TestShouldSkipDir:
    @pytest.mark.parametrize("dirname", [".git", "node_modules", "__pycache__", ".venv", "dist", "build"])
    def test_skips_common_dirs(self, dirname):
        assert should_skip_dir(dirname) is True

    def test_allows_normal_dirs(self):
        assert should_skip_dir("src") is False
        assert should_skip_dir("lib") is False


class TestMatchesPatterns:
    def test_matches_python(self):
        assert matches_patterns("main.py", ["*.py"]) is True

    def test_no_match(self):
        assert matches_patterns("image.png", ["*.py", "*.js"]) is False

    def test_matches_multiple(self):
        assert matches_patterns("app.js", ["*.py", "*.js"]) is True


class TestReadFileSafe:
    def test_reads_normal_file(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello world")
        assert read_file_safe(str(f)) == "hello world"

    def test_returns_none_for_empty(self, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("")
        assert read_file_safe(str(f)) is None

    def test_skips_large_file(self, tmp_path):
        f = tmp_path / "big.txt"
        f.write_text("x" * (51 * 1024))
        result = read_file_safe(str(f))
        assert "Skipped" in result


class TestCollectFiles:
    def test_collects_matching_files(self, tmp_project):
        files = collect_files(str(tmp_project / "src"), DEFAULT_INCLUDE, DEFAULT_EXCLUDE)
        basenames = [os.path.basename(f) for f in files]
        assert "main.py" in basenames
        assert "utils.py" in basenames

    def test_respects_exclude(self, tmp_path):
        (tmp_path / "app.min.js").write_text("minified")
        (tmp_path / "app.js").write_text("normal")
        files = collect_files(str(tmp_path), ["*.js"], ["*.min.js"])
        basenames = [os.path.basename(f) for f in files]
        assert "app.js" in basenames
        assert "app.min.js" not in basenames

    def test_skips_venv_dir(self, tmp_path):
        venv = tmp_path / ".venv"
        venv.mkdir()
        (venv / "lib.py").write_text("venv file")
        (tmp_path / "app.py").write_text("app file")
        files = collect_files(str(tmp_path), ["*.py"], [])
        basenames = [os.path.basename(f) for f in files]
        assert "app.py" in basenames
        assert "lib.py" not in basenames


class TestLoadClientGuidelines:
    def test_loads_guidelines(self, mock_skillwaggle_root):
        result = load_client_guidelines(mock_skillwaggle_root, "test-client")
        assert result is not None
        assert "Test" in result

    def test_returns_none_for_missing_client(self, mock_skillwaggle_root):
        result = load_client_guidelines(mock_skillwaggle_root, "nonexistent")
        assert result is None

    def test_returns_none_without_skillwaggle_root(self):
        assert load_client_guidelines(None, "test") is None
        assert load_client_guidelines("", "test") is None


class TestEmitMarkdown:
    def test_emits_complete_context(self, capsys, tmp_path):
        emit_markdown(
            client_id="acme",
            client_guidelines="# Client\nBe professional.",
            source_files=[("src/main.py", "print('hi')")],
            target=str(tmp_path),
        )
        output = capsys.readouterr().out
        assert "# Context for:" in output
        assert "**Client:** acme" in output
        assert "## Client Guidelines" in output
        assert "Be professional" in output
        assert "## Source Code" in output
        assert "main.py" in output

    def test_emits_warning_when_empty(self, capsys, tmp_path):
        emit_markdown(None, None, [], str(tmp_path))
        output = capsys.readouterr().out
        assert "No context found" in output

    def test_emits_auto_none_when_no_client(self, capsys, tmp_path):
        emit_markdown(None, None, [("app.py", "x = 1")], str(tmp_path))
        output = capsys.readouterr().out
        assert "auto (none detected)" in output
