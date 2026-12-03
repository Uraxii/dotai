import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import support

TOOL = "mcp__ox-security__getApplications"
REPO = "github.com/acme/billing-api"
BAD_SHAPE = {"app_id": "billing", "name": "billing-web", "matched_on": "repo_name",
             "source_tool": TOOL}
WRONG_APP = BAD_SHAPE | {"app_id": "5f3a9c0de1b2a3c4d5e6f701"}
RIGHT_APP = {"app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "name": "billing-api",
             "matched_on": "repo_url", "source_tool": TOOL}
SECTION = f"""From: playbooks/ox.md > Find the application for a repo
  List the OX applications. Pick the one whose repository URL is `{REPO}`.
  If no URL matches, pick the one whose name is the repository name, and set
  `matched_on` to `repo_name`. Do not guess between two candidates: return the
  first exact match only.
Use: {TOOL}
Return: {{app_id: str matching ^[0-9a-f]{{24}}$, name: str, matched_on: repo_url|repo_name, \
source_tool: one of Use}}
"""
FIRST_CARD = f"""COLLECT find-app (critical-vulns, step 1 of 3, attempt 1 of 2)
Path: map-repo/attempt-1/find-app
Inputs: repo={REPO}
{SECTION}Answer with: flow done map-repo/attempt-1/find-app --json '<object>'
"""
INVALID_CARD = f"""COLLECT find-app (critical-vulns, step 1 of 3, attempt 1 of 2)
Path: map-repo/attempt-1/find-app
Inputs: repo={REPO}
Your last answer was invalid. This is the last try.
  FAIL  app_id: expected str matching ^[0-9a-f]{{24}}$, got "billing"
        fix: answer again with a value of that shape
{SECTION}Answer with: flow done map-repo/attempt-1/find-app --json '<object>'
"""
REPAIR_CARD = f"""COLLECT find-app (critical-vulns, step 1 of 3, attempt 2 of 2)
Path: map-repo/attempt-2/find-app
Inputs: repo={REPO}
Previous attempt failed: map-repo/attempt-1/verify-app: exit 1 (fixable)
  FAIL  app 5f3a9c0de1b2a3c4d5e6f701: not linked to {REPO}
        fix: return the application whose repository URL is this repo
{SECTION}Answer with: flow done map-repo/attempt-2/find-app --json '<object>'
"""
DONE_CARD = f"""DONE critical-vulns
{{"repo": "{REPO}", "app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "critical": 3}}
"""
FAILED_CARD = """FAILED critical-vulns
Reason: criticals: exit 2 (fatal)
  FAIL  OX API: 401 unauthorized
        fix: set OX_API_KEY
Steps that ran: map-repo/attempt-1/find-app (agent), map-repo/attempt-1/verify-app (ok), \
criticals (fatal)
Record: .flow/runs/<run>
Next: stop. Do not retry. Report the reason to the user.
"""


class CliCase(unittest.TestCase):
    skill = support.FIXTURE

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if k != "OX_API_KEY"}

    def flow(self, *args: str) -> tuple[int, str, str]:
        done = subprocess.run([sys.executable, str(support.RUNNER), "--skill", str(self.skill),
                               *args], cwd=self.cwd, env=self.env, capture_output=True, text=True)
        return done.returncode, re.sub(r"runs/[\w-]+", "runs/<run>", done.stdout), done.stderr

    def start(self):
        return self.flow("start", "critical-vulns", "--set", f"repo={REPO}")

    def journal_lines(self) -> list[dict]:
        files = list(self.cwd.glob(".flow/runs/*/journal.jsonl"))
        return [json.loads(line) for f in files for line in f.read_text().splitlines()]


class EndToEnd(CliCase):
    def test_start_bad_answer_repair_then_done(self):
        self.env["OX_API_KEY"] = "test-key"
        code, out, err = self.start()
        self.assertEqual((code, out), (0, FIRST_CARD))
        self.assertRegex(err, r"^# run critical-vulns-\d{8}T\d{6}Z-[0-9a-f]{4}\n")

        code, out, err = self.flow("done", "find-app", "--json", json.dumps(BAD_SHAPE))
        self.assertEqual((code, out), (1, INVALID_CARD))
        self.assertEqual(self.journal_lines()[-1]["t"], "reject")

        code, out, err = self.flow("done", "map-repo/attempt-1/find-app", "--json",
                                   json.dumps(WRONG_APP))
        self.assertEqual((code, out), (0, REPAIR_CARD))
        self.assertRegex(err, r"# run map-repo/attempt-1/verify-app \.\.\. exit 1 \(fixable\) "
                              r"\(\d+\.\ds\)\n# replayed 1, executed 1\n")

        code, out, err = self.flow("next")
        self.assertEqual((code, out, err), (0, REPAIR_CARD, "# replayed 2, executed 0\n"))

        code, out, err = self.flow("done", "map-repo/attempt-2/find-app", "--json",
                                   json.dumps(RIGHT_APP))
        self.assertEqual((code, out), (0, DONE_CARD))
        self.assertIn("# replayed 3, executed 2\n", err)

        self.assertEqual(self.flow("next"), (0, DONE_CARD, "# replayed 0, executed 0\n"))
        self.assertEqual([r["path"] for r in self.journal_lines() if r["t"] == "entry"], [
            "map-repo/attempt-1/find-app", "map-repo/attempt-1/verify-app",
            "map-repo/attempt-2/find-app", "map-repo/attempt-2/verify-app", "criticals", "$done"])

    def test_exit_2_prints_the_failed_card_and_the_run_stays_failed(self):
        self.start()
        code, out, err = self.flow("done", "find-app", "--json", json.dumps(RIGHT_APP))
        self.assertEqual((code, out), (2, FAILED_CARD))
        self.assertRegex(err, r"# run criticals \.\.\. exit 2 \(fatal\)")
        self.assertEqual(self.flow("next"), (2, FAILED_CARD, "# replayed 0, executed 0\n"))

    def test_hole_1_repeated_done_reprints_the_current_card_and_records_nothing(self):
        self.start()
        answer = ("done", "map-repo/attempt-1/find-app", "--json", json.dumps(WRONG_APP))
        self.flow(*answer)
        lines = len(self.journal_lines())
        code, out, err = self.flow(*answer)
        self.assertEqual((code, out), (0, REPAIR_CARD))
        self.assertEqual(err, "# map-repo/attempt-1/find-app already has an answer; nothing was "
                              "recorded\n# replayed 2, executed 0\n")
        code, out, err = self.flow("done", "find-app", "--json", json.dumps(WRONG_APP))
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, "FAIL  `find-app` names 2 steps: map-repo/attempt-2/find-app, "
                              "map-repo/attempt-1/find-app\n"
                              "      fix: name the step by its full path, as the card shows it\n")
        self.assertEqual(len(self.journal_lines()), lines)

    def test_vars_and_step_show_the_recorded_values(self):
        self.start()
        self.flow("done", "find-app", "--json", json.dumps(WRONG_APP))
        code, out, _ = self.flow("vars")
        self.assertEqual((code, out), (0, (
            'map-repo/attempt-1/find-app    collect  agent  {"app_id": "5f3a9c0de1b2a3c4d5e6f701", '
            '"name": "billing-web", "matched_on": "repo_name"}\n'
            "map-repo/attempt-1/verify-app  run      rule   Fixable: exit 1 (fixable)\n")))
        code, out, err = self.flow("step", "verify-app")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, (
            "RUN verify-app (critical-vulns)\n"
            "Path: map-repo/attempt-1/verify-app\n"
            f"Inputs: app_id=5f3a9c0de1b2a3c4d5e6f701, repo={REPO}\n"
            'Argv: ["scripts/ox-app.py", "verify", "5f3a9c0de1b2a3c4d5e6f701", "--repo", '
            f'"{REPO}"]\n'
            "Outcome: Fixable: exit 1 (fixable)\n"
            "Log: .flow/runs/<run>/logs/2.log\n"))


class UsageAndExitCodes(CliCase):
    def test_hole_8_unparseable_json_is_a_usage_error_and_changes_nothing(self):
        self.start()
        code, out, err = self.flow("done", "find-app", "--json", "{not json")
        self.assertEqual((code, out), (2, ""))
        self.assertRegex(err, r"^FAIL  --json is not valid JSON \(.*\)\n"
                              r"      fix: pass one JSON value in single quotes\n$")
        self.assertEqual(self.journal_lines(), [])
        self.assertEqual(self.flow("next")[:2], (0, FIRST_CARD))

    def test_hole_8_bad_name_value_syntax_is_a_usage_error_and_changes_nothing(self):
        self.start()
        code, out, err = self.flow("done", "find-app", "billing")
        self.assertEqual((code, out, err), (2, "", (
            "FAIL  `billing` is not name=value\n"
            "      fix: write each value as name=value, or pass one --json value\n")))
        self.assertEqual(self.journal_lines(), [])

    def test_help_exits_0_and_names_the_exit_codes(self):
        code, out, err = self.flow("--help")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("usage: flow [-h] [--skill SKILL] command ..."))
        self.assertIn("  2  stop: usage error", out)

    def test_missing_command_prints_usage_to_stderr_and_exits_2(self):
        code, out, err = self.flow()
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("usage: flow"))

    def test_next_without_a_run_exits_2_with_the_fix(self):
        code, out, err = self.flow("next")
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.splitlines()[1], "      fix: start one with `flow start <flow-id>`")

    def test_unknown_flow_lists_the_known_flows(self):
        code, _, err = self.flow("start", "nope")
        self.assertEqual(code, 2)
        self.assertIn("(flows: critical-vulns)", err)

    def test_missing_input_exits_2(self):
        code, out, err = self.flow("start", "critical-vulns")
        self.assertEqual((code, out, err), (2, "", (
            'FAIL  input repo: expected str, got "nothing"\n'
            "      fix: pass each input as --set name=value\n")))

    def test_start_dry_run_creates_no_run(self):
        code, out, _ = self.flow("start", "critical-vulns", "--set", f"repo={REPO}", "--dry-run")
        self.assertEqual((code, out),
                         (0, f'would start critical-vulns with {{"repo": "{REPO}"}}\n'))
        self.assertFalse((self.cwd / ".flow").exists())

    def test_done_dry_run_checks_the_answer_and_records_nothing(self):
        self.start()
        code, out, _ = self.flow("done", "find-app", "--dry-run", "--json", json.dumps(RIGHT_APP))
        self.assertEqual(code, 0)
        self.assertEqual(out, 'would record find-app: {"value": {"app_id": '
                              '"5f3a9c0de1b2a3c4d5e6f7a8", "name": "billing-api", '
                              '"matched_on": "repo_url"}}\n')
        code, out, _ = self.flow("done", "find-app", "--dry-run", "--json", json.dumps(BAD_SHAPE))
        self.assertEqual((code, out.splitlines()[0]), (
            1, 'FAIL  app_id: expected str matching ^[0-9a-f]{24}$, got "billing"'))
        self.assertEqual(self.journal_lines(), [])

    def test_old_python_exits_2_with_both_versions(self):
        code = ("import runpy, sys\nsys.version_info = (3, 10, 4, 'final', 0)\n"
                f"runpy.run_path({str(support.RUNNER)!r}, run_name='__main__')")
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout, done.stderr),
                         (2, "", "flow: needs Python 3.11 or later, found 3.10.4\n"))

    def test_test_command_runs_every_case(self):
        code, out, err = self.flow("test", "critical-vulns")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "ok    exit-1-repair\nok    exit-1-twice\nok    exit-2-fatal\n"
                              "ok    happy\nok    invalid-answer-twice\n")

    def test_test_command_exits_1_on_a_failing_case(self):
        case = json.loads((self.skill / "flows/tests/critical-vulns/happy.json").read_text())
        case["expect"]["status"] = "failed"
        (self.cwd / "wrong.json").write_text(json.dumps(case))
        code, out, _ = self.flow("test", "critical-vulns", "--case", "wrong.json")
        self.assertEqual((code, out), (1, (
            "FAIL  wrong: status: expected failed, got done\n"
            "      fix: change the flow or the case file wrong.json\n")))


TRIAGE = '''
    @dataclass(frozen=True)
    class In:
        ticket: str

    @dataclass(frozen=True)
    class Out:
        route: str
        approved: str

    class Triage(Flow):
        id = "triage"
        inputs = In
        output = Out
        pick = Decide("Which team owns {ticket}?", {"api": "the API team", "web": "the web team"},
                      facts=["labels"], cite=True)
        confirm = Ask("Send {ticket} to {team}?", {"yes": "send it", "no": "stop"})
        apply = Do(Doc("playbooks/p.md").section("Work"))

        def main(self, i: In) -> Out:
            team = self.decide("pick", self.pick, ticket=i.ticket, labels=["backend", "p1"])
            approved = self.ask("confirm", self.confirm, ticket=i.ticket, team=team)
            self.do("apply", self.apply, repo=team)
            return self.done(Out(route=team, approved=approved))
'''


class OtherStepKinds(CliCase):
    def setUp(self):
        super().setUp()
        self.skill = support.Skill(self, TRIAGE).root

    def test_decide_ask_and_do_cards_and_answers(self):
        code, out, _ = self.flow("start", "triage", "--set", "ticket=T-1")
        self.assertEqual((code, out), (0, (
            "DECIDE pick (triage, step 1 of 3)\n"
            'Inputs: ticket=T-1, labels=["backend","p1"]\n'
            "Question: Which team owns T-1?\n"
            "Facts:\n"
            '  labels: ["backend","p1"]\n'
            "Options:\n"
            "  api: the API team\n"
            "  web: the web team\n"
            "Cite: list the fact IDs that you used\n"
            "Answer with: flow done pick --json "
            """'{"option": "<label>", "cite": ["<fact id>"]}'\n""")))

        code, out, _ = self.flow("done", "pick", "--json", '{"option": "api", "cite": ["mood"]}')
        self.assertEqual(code, 1)
        self.assertIn(
            '  FAIL  cite: expected a list with one or more of labels, got ["mood"]\n', out)

        code, out, _ = self.flow("done", "pick", "--json", '{"option": "api", "cite": ["labels"]}')
        self.assertEqual((code, out), (0, (
            "ASK confirm (triage, step 2 of 3)\n"
            "Inputs: ticket=T-1, team=api\n"
            "Ask the user this question. Do not answer it yourself.\n"
            "Question: Send T-1 to api?\n"
            "Options:\n"
            "  yes: send it\n"
            "  no: stop\n"
            "Answer with: flow done confirm answer=<label>\n")))

        code, out, _ = self.flow("done", "confirm", "answer=yes")
        self.assertEqual((code, out), (0, (
            "DO apply (triage, step 3 of 3)\n"
            "Inputs: repo=api\n"
            "From: playbooks/p.md > Work\n"
            "  Do the work for api.\n"
            "Return: nothing\n"
            "Answer with: flow done apply\n")))

        self.assertEqual(self.flow("done", "apply")[:2],
                         (0, 'DONE triage\n{"route": "api", "approved": "yes"}\n'))
        entries = [r for r in self.journal_lines() if r["t"] == "entry"]
        self.assertEqual([(e["basis"], e.get("meta", {}).get("cite")) for e in entries],
                         [("agent", ["labels"]), ("human", None), ("agent", None), ("rule", None)])


if __name__ == "__main__":
    unittest.main()
