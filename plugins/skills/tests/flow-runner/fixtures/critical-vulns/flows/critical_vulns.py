from dataclasses import dataclass
from typing import Literal

from flow import Branded, Command, Do, Doc, Flow

OX = Doc("playbooks/ox.md")
AppId = Branded(str, pattern=r"^[0-9a-f]{24}$")


@dataclass(frozen=True)
class RepoInput:
    repo: str

@dataclass(frozen=True)
class OxApp:
    app_id: AppId
    name: str
    matched_on: Literal["repo_url", "repo_name"]

@dataclass(frozen=True)
class VulnCount:
    count: int

@dataclass(frozen=True)
class VulnReport:
    repo: str
    app_id: AppId
    critical: int


class CriticalVulns(Flow):
    id = "critical-vulns"
    inputs = RepoInput
    output = VulnReport

    find_app  = Do(OX.section("Find the application for a repo"), returns=OxApp)
    verify    = Command(["scripts/ox-app.py", "verify", "{app_id}", "--repo", "{repo}"])
    criticals = Command(["scripts/ox-issues.py", "count", "--app", "{app_id}",
                         "--severity", "critical", "--json"], returns=VulnCount)

    def main(self, i: RepoInput) -> VulnReport:
        app = self.do("find-app", self.find_app, repo=i.repo)
        self.run("verify-app", self.verify, app_id=app.app_id, repo=i.repo)
        n = self.run("criticals", self.criticals, app_id=app.app_id)
        return self.done(VulnReport(repo=i.repo, app_id=app.app_id, critical=n.count))
