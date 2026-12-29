"""Check the release against the source archive used to build every wheel."""

import os
import tomllib
from pathlib import Path

from packaging.utils import canonicalize_name, parse_sdist_filename
from packaging.version import Version


def validate(project, archive, package, tag):
    """Reject a mismatched release or a downgrade from the original Procgen wheel."""
    name, version = parse_sdist_filename(archive)
    if name != canonicalize_name(project["name"]) or name != canonicalize_name(package):
        raise ValueError(
            f"Distribution mismatch: {archive}, project.name={project['name']}, "
            f"PYPI_PACKAGE={package}"
        )
    # Use the same normalized version strings as the publication monitor.
    expected = str(Version(project["version"]))
    if str(version) != expected or str(Version(tag)) != expected:
        raise ValueError(
            f"Version mismatch: {archive}, project.version={expected}, tag={tag}"
        )
    if name == "procgen2" and version <= Version("0.10.7"):
        raise ValueError("Use a version above 0.10.7 for procgen2 or a new name")


if __name__ == "__main__":
    with open("pyproject.toml", "rb") as config:
        metadata = tomllib.load(config)["project"]
    (sdist,) = Path("dist").glob("*.tar.gz")
    validate(
        metadata, sdist.name, os.environ["PYPI_PACKAGE"], os.environ["RELEASE_TAG"]
    )
