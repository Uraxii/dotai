from dataclasses import dataclass
from typing import Literal

from flow import Branded, Collect, Command, Doc, Flow, Retry, step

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

    find_app  = Collect(OX.section("Find the application for a repo"),
                        use=["mcp__ox-security__getApplications"],
                        returns=OxApp)
    verify    = Command(["scripts/ox-app.py", "verify", "{app_id}", "--repo", "{repo}"])
    criticals = Command(["scripts/ox-issues.py", "count", "--app", "{app_id}",
                         "--severity", "critical", "--json"], returns=VulnCount)

    @step(retry=Retry(retries=1))
    def map_repo(self, repo: str) -> OxApp:
        app = self.collect("find-app", self.find_app, repo=repo)
        self.run("verify-app", self.verify, app_id=app.app_id, repo=repo)
        return app

    def main(self, i: RepoInput) -> VulnReport:
        app = self.map_repo(i.repo)
        n = self.run("criticals", self.criticals, app_id=app.app_id)
        return self.done(VulnReport(repo=i.repo, app_id=app.app_id, critical=n.count))
