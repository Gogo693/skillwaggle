"""Validate all SKILL.md files conform to the spec (CI gate)."""

import os
import yaml
import pytest

REQUIRED_FIELDS = {"name", "description", "version", "author"}
REQUIRED_SECTIONS = {"## Overview", "## Execution Logic", "## Usage"}


def discover_skill_mds(repo_root):
    skills_dir = os.path.join(repo_root, "hub", "skills")
    result = []
    for skill_name in sorted(os.listdir(skills_dir)):
        skill_path = os.path.join(skills_dir, skill_name)
        if os.path.isdir(skill_path):
            md_path = os.path.join(skill_path, "SKILL.md")
            if os.path.exists(md_path):
                result.append((skill_name, md_path))
    return result


def parse_frontmatter(content):
    if not content.startswith("---"):
        return None, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return None, content
    try:
        meta = yaml.safe_load(parts[1])
        return meta, parts[2]
    except yaml.YAMLError:
        return None, content


@pytest.fixture
def skill_files(repo_root):
    return discover_skill_mds(repo_root)


def test_all_skills_have_skill_md(skill_files):
    assert len(skill_files) > 0, "No SKILL.md files found"


@pytest.mark.parametrize("skill_name,md_path", discover_skill_mds(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
))
def test_skill_has_valid_frontmatter(skill_name, md_path):
    with open(md_path, "r") as f:
        content = f.read()

    meta, body = parse_frontmatter(content)
    assert meta is not None, f"{skill_name}/SKILL.md is missing YAML frontmatter"

    missing = REQUIRED_FIELDS - set(meta.keys())
    assert not missing, f"{skill_name}/SKILL.md frontmatter missing fields: {missing}"

    assert meta["name"] == skill_name, (
        f"Frontmatter name '{meta['name']}' does not match directory '{skill_name}'"
    )


@pytest.mark.parametrize("skill_name,md_path", discover_skill_mds(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
))
def test_skill_has_required_sections(skill_name, md_path):
    with open(md_path, "r") as f:
        content = f.read()

    _, body = parse_frontmatter(content)
    for section in REQUIRED_SECTIONS:
        assert section in body, f"{skill_name}/SKILL.md missing section: {section}"
