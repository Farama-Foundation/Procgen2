"""Report GitHub releases still missing distribution files after two hours."""

import json
import os
import subprocess
import tomllib
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError
from urllib.request import urlopen

from packaging.version import InvalidVersion, Version


def github(path, body=None):
    """Read all pages or create one issue. Never retry an ambiguous write."""
    args = ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"]
    if body is not None:
        subprocess.run(
            [*args, "--method", "POST", "--input", "-"],
            input=json.dumps(body),
            text=True,
            check=True,
        )
        return
    pages = subprocess.check_output([*args, "--paginate", "--slurp"], text=True)
    return [item for page in json.loads(pages) for item in page]


def published_versions(package):
    """Treat only a missing project or missing files as evidence of a failed upload."""
    try:
        with urlopen(f"https://pypi.org/pypi/{package}/json", timeout=30) as response:
            releases = json.load(response)["releases"]
    except HTTPError as error:
        error.close()
        if error.code == 404:
            return set()
        raise
    return {str(Version(version)) for version, files in releases.items() if files}


def check(package, now):
    """Reconcile published releases with PyPI, including releases created by bots."""
    due = {}
    for release in github("releases"):
        if release["draft"] or not release["published_at"]:
            continue
        if datetime.fromisoformat(release["published_at"]) > now - timedelta(hours=2):
            continue
        try:
            version = str(Version(release["tag_name"]))
        except InvalidVersion:
            print(f"Skipping non-version tag {release['tag_name']!r}")
            continue
        due[version] = release["html_url"]

    if not due:
        return
    missing = due.keys() - published_versions(package)
    if not missing:
        return

    # The issues endpoint includes pull requests. Check closed reports too.
    reports = [
        issue["body"] or ""
        for issue in github("issues?state=all")
        if "pull_request" not in issue
    ]
    workflow = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/wheels.yml?query=event%3Arelease"
    for version in sorted(missing):
        marker = f"<!-- pypi-publication:{version} -->"
        if any(marker in body for body in reports):
            continue
        github(
            "issues",
            {
                "title": f"Missing PyPI distribution for {package} {version}",
                "body": (
                    f"@reginald-mclean @mwydmuch @Trenza1ore\n\n"
                    f"At least two hours have passed since [release {version}]({due[version]}). "
                    f"[{package} on PyPI](https://pypi.org/project/{package}/) "
                    f"has no distribution files for this version. "
                    f"Check the [release workflow logs]({workflow}).\n\n{marker}"
                ),
            },
        )


if __name__ == "__main__":
    with open("pyproject.toml", "rb") as config:
        project = tomllib.load(config)["project"]["name"]
    check(os.environ.get("PYPI_PACKAGE") or project, datetime.now(UTC))
