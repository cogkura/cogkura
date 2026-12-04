"""The public package version agrees with the release metadata."""

import tomllib
from pathlib import Path

import cogkura


def test_public_version_matches_project_metadata() -> None:
    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    assert cogkura.__version__ == project["project"]["version"]
