"""Exercise the scheduled publication check without contacting PyPI or GitHub."""

import io
import json
import os
import subprocess
import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from urllib.error import HTTPError

import check_pypi
from validate_pypi import validate

NOW = datetime(2026, 1, 1, tzinfo=UTC)
RELEASE = {
    "tag_name": "v1.2.3",
    "draft": False,
    "published_at": (NOW - timedelta(hours=2)).isoformat(),
    "html_url": "https://github.com/example/project/releases/tag/v1.2.3",
    "author": {"type": "Bot"},
}


class ReleaseTests(unittest.TestCase):
    """Validate release inputs before granting any publishing permissions."""

    def test_existing_distribution(self):
        """The existing distribution must advance past its legacy wheel."""
        for version in ("0.1.0", "0.2.0", "0.10.7", "0.10.7rc1"):
            with self.subTest(v=version), self.assertRaisesRegex(ValueError, "above"):
                validate(
                    {"name": "Procgen2", "version": version},
                    f"procgen2-{version}.tar.gz",
                    "procgen2",
                    f"v{version}",
                )
        for version in ("0.11.0", "1.0.0rc1"):
            with self.subTest(v=version):
                validate(
                    {"name": "procgen2", "version": version},
                    f"procgen2-{version}.tar.gz",
                    "procgen2",
                    f"v{version}",
                )

    def test_new_distribution(self):
        """A new distribution may start at 0.2.0 with an underscore in its filename."""
        project = {"name": "farama-procgen2", "version": "0.2.0"}
        archive = "farama_procgen2-0.2.0.tar.gz"
        validate(project, archive, project["name"], "v0.2.0")
        with self.assertRaisesRegex(ValueError, "Distribution mismatch"):
            validate(project, archive, "procgen2", "v0.2.0")
        with self.assertRaisesRegex(ValueError, "Distribution mismatch"):
            validate(project, "other-0.2.0.tar.gz", project["name"], "v0.2.0")
        with self.assertRaisesRegex(ValueError, "Version mismatch"):
            validate(project, archive, project["name"], "v0.1.0")
        with self.assertRaisesRegex(ValueError, "Version mismatch"):
            validate(project, "farama_procgen2-0.1.0.tar.gz", project["name"], "v0.2.0")


@patch.dict(os.environ, GITHUB_REPOSITORY="example/project")
class PublicationTests(unittest.TestCase):
    """Run the check with simulated API responses and capture all issue writes."""

    def setUp(self):
        """Provide one eligible bot release and an empty issue tracker."""
        self.releases = [RELEASE]
        self.issues = []
        self.read = self.enterContext(patch("subprocess.check_output"))
        self.read.side_effect = self.pages
        self.create = self.enterContext(patch("subprocess.run"))
        self.pypi = self.enterContext(patch("check_pypi.urlopen"))

    def pages(self, args, **kwargs):
        """Place records on the second page of each listing."""
        self.assertIn("--paginate", args)
        self.assertIn("--slurp", args)
        records = {"releases": self.releases, "issues?state=all": self.issues}
        return json.dumps([[], records[args[2].split("/")[-1]]])

    def check(self, files):
        """Simulate an existing PyPI project with another published version."""
        releases = {"1.2.3": files, "1.2.4": [{"filename": "newer.whl"}]}
        self.pypi.return_value = io.BytesIO(json.dumps({"releases": releases}).encode())
        check_pypi.check("example", NOW)

    def test_uploaded(self):
        """An exact match needs no report."""
        self.check([{"filename": "example-1.2.3.tar.gz"}])
        self.create.assert_not_called()

    def test_missing(self):
        """One report per version, even with two equivalent release tags."""
        self.releases.append(dict(RELEASE, tag_name="1.2.3"))
        self.check([])
        self.create.assert_called_once()
        self.assertIn("POST", self.create.call_args.args[0])
        report = json.loads(self.create.call_args.kwargs["input"])
        for link in (
            RELEASE["html_url"],
            "pypi.org/project/example/",
            "actions/workflows/wheels.yml",
        ):
            self.assertIn(link, report["body"])
        for name in ("reginald-mclean", "mwydmuch", "Trenza1ore"):
            self.assertIn("@" + name, report["body"])

        self.issues.append(dict(report, state="closed"))
        self.check([])
        self.create.assert_called_once()

    def test_draft_and_grace_period(self):
        """Defer publication checks until two hours after publication."""
        self.releases = [
            dict(RELEASE, draft=True),
            dict(RELEASE, published_at=(NOW - timedelta(minutes=119)).isoformat()),
        ]
        self.check([])
        self.pypi.assert_not_called()
        self.create.assert_not_called()

    def test_project_missing(self):
        """A new package may have no PyPI project yet."""
        self.pypi.side_effect = HTTPError("url", 404, "Not Found", {}, None)
        self.check([])
        self.create.assert_called_once()

    def test_retry_after_api_error(self):
        """An outage must not cause a false alarm or suppress the next run."""
        self.pypi.side_effect = HTTPError("url", 503, "Unavailable", {}, None)
        with self.assertRaises(HTTPError):
            self.check([])
        self.create.assert_not_called()
        self.pypi.side_effect = None
        self.check([])
        self.create.assert_called_once()

    def test_unavailable_issue_history(self):
        """Abort instead of guessing whether a closed report already exists."""
        self.read.side_effect = [
            json.dumps([self.releases]),
            subprocess.CalledProcessError(1, "gh"),
        ]
        with self.assertRaises(subprocess.CalledProcessError):
            self.check([])
        self.create.assert_not_called()
