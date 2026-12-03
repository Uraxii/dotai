import os
import unittest
from unittest import mock

import support
from flow import engine, loader, testing
from flow.engine import Done, ReplayDiverged, Suspended, UsageError
from flow.testing import FakeEffects, FakeExec, SealedEffects

TOOL = "mcp__ox-security__getApplications"
WRONG = {"app_id": "5f3a9c0de1b2a3c4d5e6f701", "name": "billing-web",
         "matched_on": "repo_name", "source_tool": TOOL}
RIGHT = {"app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "name": "billing-api",
         "matched_on": "repo_url", "source_tool": TOOL}
NOT_LINKED = "FAIL  app 5f3a9c0de1b2a3c4d5e6f701: not linked\n      fix: return the right app"
REPO = {"repo": "github.com/acme/billing-api"}


class CriticalVulns(unittest.TestCase):
    """The sample flow, driven through the engine with fake command exits."""

    def start(self, commands):
        file = support.FIXTURE / "flows" / "critical_vulns.py"
        skill = support.Skill.__new__(support.Skill)
        skill.root, skill.file = support.FIXTURE, file
        skill.flow = loader.load_flow(file, support.FIXTURE)
        tmp = support.tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        skill.state = support.Path(tmp.name)
        self.first = skill.start(REPO, commands)
        return skill

    def test_happy_path_ends_done_and_counts_replayed_and_executed(self):
        skill = self.start({"verify-app": [FakeExec(0)],
                            "criticals": [FakeExec(0, {"count": 3})]})
        self.assertEqual(self.first.outcome.pending[0].path, "map-repo/attempt-1/find-app")
        after = skill.answer("find-app", RIGHT).replay
        self.assertEqual(after.outcome, Done({"repo": "github.com/acme/billing-api",
                                              "app_id": "5f3a9c0de1b2a3c4d5e6f7a8",
                                              "critical": 3}))
        self.assertEqual((after.replayed, after.executed), (1, 2))
        self.assertEqual(skill.effects.ran, [
            ["scripts/ox-app.py", "verify", "5f3a9c0de1b2a3c4d5e6f7a8", "--repo",
             "github.com/acme/billing-api"],
            ["scripts/ox-issues.py", "count", "--app", "5f3a9c0de1b2a3c4d5e6f7a8",
             "--severity", "critical", "--json"]])
        self.assertEqual(skill.effects.said, [
            "run map-repo/attempt-1/verify-app ... exit 0 (0.0s)",
            "run criticals ... exit 0 (0.0s)"])

    def repaired(self):
        skill = self.start({"verify-app": [FakeExec(1, stderr=NOT_LINKED), FakeExec(0)],
                            "criticals": [FakeExec(0, {"count": 3})]})
        return skill, skill.answer("map-repo/attempt-1/find-app", WRONG).replay

    def test_exit_1_asks_the_scope_again_with_the_reason(self):
        skill, after = self.repaired()
        pending = after.outcome.pending[0]
        self.assertEqual(pending.path, "map-repo/attempt-2/find-app")
        self.assertEqual(pending.attempt, (2, 2))
        self.assertEqual(str(pending.prior_failure),
                         "map-repo/attempt-1/verify-app: exit 1 (fixable)")
        self.assertEqual(pending.prior_failure.result.stderr_tail, NOT_LINKED)

    def test_next_after_a_lost_card_runs_no_command(self):
        skill, _ = self.repaired()
        ran = len(skill.effects.ran)
        again = skill.replay()
        self.assertEqual(again.outcome.pending[0].path, "map-repo/attempt-2/find-app")
        self.assertEqual((again.replayed, again.executed, len(skill.effects.ran)), (2, 0, ran))

    def test_hole_1_repeated_done_cannot_answer_attempt_2_with_the_old_answer(self):
        skill, _ = self.repaired()
        records = skill.run.journal.records
        with self.assertRaises(UsageError) as caught:
            skill.answer("find-app", WRONG)
        self.assertEqual(str(caught.exception),
                         "`find-app` names 2 steps: map-repo/attempt-2/find-app, "
                         "map-repo/attempt-1/find-app")
        self.assertEqual(caught.exception.fix,
                         "name the step by its full path, as the card shows it")
        repeat = skill.answer("map-repo/attempt-1/find-app", WRONG)
        self.assertEqual((repeat.status, repeat.detail),
                         ("duplicate", "map-repo/attempt-1/find-app"))
        self.assertEqual(repeat.replay.outcome.pending[0].path, "map-repo/attempt-2/find-app")
        self.assertEqual(skill.run.journal.records, records)
        done = skill.answer("map-repo/attempt-2/find-app", RIGHT).replay
        self.assertEqual(done.outcome.output["app_id"], "5f3a9c0de1b2a3c4d5e6f7a8")

    def test_hole_8_first_invalid_answer_is_refused_and_not_recorded(self):
        skill = self.start({})
        refused = skill.answer("find-app", RIGHT | {"app_id": "billing"})
        finding = ('FAIL  app_id: expected str matching ^[0-9a-f]{24}$, got "billing"\n'
                   "      fix: answer again with a value of that shape")
        self.assertEqual((refused.status, refused.detail), ("rejected", finding))
        self.assertEqual(refused.replay.outcome.pending[0].rejected, finding)
        self.assertEqual(skill.paths(), [])

    def test_hole_8_second_invalid_answer_fails_the_run_without_a_retry(self):
        skill = self.start({})
        skill.answer("find-app", RIGHT | {"app_id": "billing"})
        ended = skill.answer("find-app", RIGHT | {"name": 7}).replay
        self.assertEqual(ended.outcome.failure.reason,
                         "map-repo/attempt-1/find-app: the answer was invalid twice "
                         "(name: expected str, got 7)")
        self.assertEqual(skill.paths(), ["map-repo/attempt-1/find-app", "$failed"])

    def test_a_tool_outside_use_is_rejected_and_the_scope_asks_again(self):
        skill = self.start({})
        after = skill.answer("find-app", RIGHT | {"source_tool": "WebFetch"}).replay
        pending = after.outcome.pending[0]
        self.assertEqual(pending.path, "map-repo/attempt-2/find-app")
        self.assertEqual(str(pending.prior_failure),
                         "map-repo/attempt-1/find-app: the answer came from WebFetch; "
                         f"this step allows only {TOOL}")
        self.assertEqual(skill.records()[0]["err"]["type"], "Rejected")

    def test_dry_run_answer_records_nothing(self):
        skill = self.start({})
        tried = skill.answer("find-app", RIGHT, dry_run=True)
        self.assertEqual(tried.status, "dry-run")
        self.assertEqual(skill.run.journal.records, 0)

    def test_done_for_an_unknown_step_is_a_usage_error(self):
        skill = self.start({})
        with self.assertRaises(UsageError) as caught:
            skill.answer("verify-app", RIGHT)
        self.assertEqual(str(caught.exception), "no step `verify-app` waits for an answer "
                         "(waiting: map-repo/attempt-1/find-app)")


LOOP = '''
    @dataclass(frozen=True)
    class In:
        pass

    @dataclass(frozen=True)
    class Out:
        notes: list[str]

    class Loop(Flow):
        id = "loop"
        inputs = In
        output = Out
        review = Do(Doc("playbooks/p.md").section("Work"), returns=str)

        @step
        def batch(self) -> list[str]:
            return [self.do("review", self.review, repo=name) for name in ["a", "b"]]

        def main(self, i: In) -> Out:
            return self.done(Out(notes=self.batch()))
'''


class LoopAddressing(unittest.TestCase):
    def test_hole_2_second_iteration_is_addressable_by_id_and_by_path(self):
        skill = support.Skill(self, LOOP)
        first = skill.start()
        self.assertEqual(first.outcome.pending[0].path, "batch/review")
        second = skill.answer("review", "one").replay
        self.assertEqual(second.outcome.pending[0].path, "batch/review#2")
        self.assertEqual(second.outcome.pending[0].name, "review#2")
        self.assertEqual(skill.answer("review#2", "two").replay.outcome,
                         Done({"notes": ["one", "two"]}))

    def test_hole_2_full_path_with_a_loop_suffix_resolves(self):
        skill = support.Skill(self, LOOP)
        skill.start()
        skill.answer("batch/review", "one")
        self.assertEqual(skill.answer("batch/review#2", "two").replay.outcome,
                         Done({"notes": ["one", "two"]}))

    def test_hole_2_fingerprint_ignores_argument_order_and_sees_values(self):
        spec = support.Skill(self, LOOP).flow.review
        self.assertEqual(engine.fingerprint("do", spec, {"a": 1, "b": {"y": 2, "x": 1}}),
                         engine.fingerprint("do", spec, {"b": {"x": 1, "y": 2}, "a": 1}))
        self.assertNotEqual(engine.fingerprint("do", spec, {"a": 1}),
                            engine.fingerprint("do", spec, {"a": 2}))


def finally_flow(ending: str) -> str:
    return f'''
    @dataclass(frozen=True)
    class Empty:
        pass

    class Guarded(Flow):
        id = "guarded"
        inputs = Empty
        output = Empty
        work = Do(Doc("playbooks/p.md").section("Work"))
        cleanup = Command(["scripts/cleanup.sh"])

        def main(self, i: Empty) -> Empty:
            try:
                self.do("work", self.work, repo="r")
            {ending}
            return self.done(Empty())
    '''


class SuspendLatch(unittest.TestCase):
    def suspended_with_no_terminal(self, ending: str):
        skill = support.Skill(self, finally_flow(ending))
        first = skill.start(commands={"cleanup": [FakeExec(0)]})
        self.assertIsInstance(first.outcome, Suspended)
        self.assertEqual(first.outcome.pending[0].path, "work")
        self.assertEqual((skill.paths(), skill.effects.ran), ([], []))
        return skill

    def test_hole_3_done_in_finally_cannot_end_a_suspended_run(self):
        self.suspended_with_no_terminal("finally:\n                self.done(Empty())")

    def test_hole_3_failed_in_finally_cannot_end_a_suspended_run(self):
        self.suspended_with_no_terminal(
            'finally:\n                self.failed(Failure("gave up"))')

    def test_cleanup_command_in_finally_waits_for_the_real_exit(self):
        skill = self.suspended_with_no_terminal(
            'finally:\n                self.run("cleanup", self.cleanup)')
        self.assertEqual(skill.answer("work", None).replay.outcome, Done({}))
        self.assertEqual(skill.paths(), ["work", "cleanup", "$done"])

    def test_catch_all_cannot_swallow_the_suspension(self):
        self.suspended_with_no_terminal("except BaseException:\n                pass")


BUILD = '''
    @dataclass(frozen=True)
    class Empty:
        pass

    class Build(Flow):
        id = "build"
        inputs = Empty
        output = Empty
        build = Command(["scripts/build.sh", "--out", "{out}"])

        SCOPE
        def deploy(self) -> None:
            self.run("build", self.build, RETRY out="dist")

        def main(self, i: Empty) -> Empty:
            self.deploy()
            return self.done(Empty())
'''


def build_flow(scope: str = "@step", retry: str = "") -> str:
    return BUILD.replace("SCOPE", scope).replace("RETRY", retry)


class Killed(FakeEffects):
    def exec(self, path, argv, **_):
        raise KeyboardInterrupt


class CrashRecovery(unittest.TestCase):
    def crashed(self, scope: str):
        skill = support.Skill(self, build_flow(scope))
        with self.assertRaises(KeyboardInterrupt):
            skill.start(effects=Killed())
        self.assertEqual(skill.records(), [
            {"t": "intent", "path": "deploy/build", "at": "2026-01-01T00:00:04+00:00"}])
        skill.reopen()
        skill.effects = FakeEffects({"build": [FakeExec(0)]})
        return skill

    def test_hole_4_command_without_a_result_runs_again_with_a_notice(self):
        skill = self.crashed("@step")
        again = skill.replay()
        self.assertEqual(again.outcome, Done({}))
        self.assertEqual(skill.effects.said, [
            "run again deploy/build: an earlier run stopped before its result was recorded",
            "run deploy/build ... exit 0 (0.0s)"])
        self.assertEqual(skill.effects.ran, [["scripts/build.sh", "--out", "dist"]])

    def test_irreversible_step_without_a_result_fails_closed(self):
        skill = self.crashed("@step(irreversible=True)")
        again = skill.replay()
        self.assertEqual(again.outcome.failure.reason,
                         "deploy/build: unknown outcome: an earlier run stopped inside this "
                         "irreversible step before its result was recorded")
        self.assertEqual(skill.effects.ran, [])

    def test_hole_5_torn_journal_line_is_dropped_on_the_next_command(self):
        skill = support.Skill(self, build_flow())
        skill.start(commands={"build": [FakeExec(0)]})
        with skill.run.journal.file.open("a") as out:
            out.write('{"t":"entry","seq":9,"pa')
        skill.reopen()
        self.assertTrue(skill.run.journal.repaired)
        self.assertEqual(skill.replay().outcome, Done({}))
        self.assertEqual(skill.paths(), ["deploy/build", "$done"])


class ExitCodes(unittest.TestCase):
    def run_build(self, fakes, retry=""):
        skill = support.Skill(self, build_flow(retry=retry))
        return skill, skill.start(commands={"build": fakes})

    def test_hole_7_unknown_exit_code_is_fatal_and_journaled(self):
        skill, ended = self.run_build([FakeExec(127, stderr="sh: not found")])
        self.assertEqual(ended.outcome.failure.reason,
                         "deploy/build: exit 127 (unknown exit code, treated as fatal)")
        self.assertEqual(ended.outcome.failure.record,
                         {"step": "deploy/build", "kind": "FATAL", "error": "Fatal",
                          "exit_code": 127, "detail": "sh: not found"})
        entry = skill.records()[1]
        self.assertEqual((entry["err"]["type"], entry["err"]["kind"]), ("Fatal", 2))

    def test_hole_7_signal_exit_is_fatal_and_never_retried(self):
        skill, ended = self.run_build([FakeExec(-9), FakeExec(0)], "retry=Retry(retries=2),")
        self.assertEqual(ended.outcome.failure.reason,
                         "deploy/build/attempt-1: exit -9 (unknown exit code, treated as fatal)")
        self.assertEqual(len(skill.effects.ran), 1)

    def test_transient_exit_is_retried_after_a_journaled_delay(self):
        skill, ended = self.run_build([FakeExec(75), FakeExec(0)],
                                      "retry=Retry(retries=2, delay=5),")
        self.assertEqual(ended.outcome, Done({}))
        self.assertEqual(skill.paths(), ["deploy/build/attempt-1", "deploy/build/attempt-2/$delay",
                                         "deploy/build/attempt-2", "$done"])
        self.assertEqual(skill.effects.slept, [5])

    def test_retries_used_up_raises_the_last_failure(self):
        skill, ended = self.run_build([FakeExec(1), FakeExec(1)], "retry=Retry(retries=1),")
        self.assertEqual(ended.outcome.failure.reason, "deploy/build/attempt-2: exit 1 (fixable)")

    def test_timeout_is_transient(self):
        skill, ended = self.run_build([FakeExec(timed_out=True)])
        self.assertEqual(ended.outcome.failure.reason, "deploy/build: timed out after 60s")
        self.assertEqual(ended.outcome.failure.record["error"], "Timeout")

    def test_until_false_tries_again(self):
        retry = "retry=Retry(until=lambda r: r.json['ready'], retries=3),"
        skill, ended = self.run_build([FakeExec(0, {"ready": False}), FakeExec(0, {"ready": True})],
                                      retry)
        self.assertEqual(ended.outcome, Done({}))
        self.assertEqual(skill.paths(),
                         ["deploy/build/attempt-1", "deploy/build/attempt-2", "$done"])


def plain_flow(body: str, extra: str = "") -> str:
    return f'''
    @dataclass(frozen=True)
    class In:
        token: str = ""

    @dataclass(frozen=True)
    class Out:
        text: str = ""

    @dataclass(frozen=True)
    class Token:
        token: str

    class Plain(Flow):
        id = "plain"
        inputs = In
        output = Out
        {extra}
        work = Do(Doc("playbooks/p.md").section("Work"))
        fetch = Command(["scripts/fetch.sh"], returns=Token)
        probe = Command(["scripts/probe.sh"], check=False)

        def main(self, i: In) -> Out:
            {body}
    '''


class Failures(unittest.TestCase):
    def test_hole_9_uncaught_python_error_is_journaled_as_failed(self):
        skill = support.Skill(self, plain_flow(
            'self.note("seen", "before")\n            raise ValueError("boom")'))
        ended = skill.start()
        self.assertEqual(ended.outcome.failure.reason,
                         "uncaught ValueError in the flow code: boom")
        self.assertEqual(ended.outcome.failure.record["detail"].splitlines()[-1],
                         "ValueError: boom")
        self.assertEqual(skill.paths(), ["seen", "$failed"])
        skill.reopen()
        self.assertEqual(skill.replay().outcome, ended.outcome)

    def test_hole_10_max_steps_counts_replayed_calls_and_ends_the_run(self):
        body = ('self.do("work", self.work, repo="r")\n            '
                'self.note("b", "x")\n            self.note("c", "x")\n            '
                "return self.done(Out())")
        skill = support.Skill(self, plain_flow(body, "limits = Limits(max_steps=2)"))
        skill.start()
        ended = skill.answer("work", None).replay
        self.assertEqual(ended.outcome.failure.reason, "limit of 2 steps reached")
        self.assertEqual(ended.outcome.failure.record,
                         {"step": "c", "kind": "FATAL", "error": "LimitReached"})
        self.assertEqual(skill.paths(), ["work", "b", "$failed"])
        self.assertEqual(skill.replay(rerun=True).outcome, ended.outcome)

    def test_hole_10_max_minutes_counts_from_the_start_of_the_run(self):
        body = 'self.do("work", self.work, repo="r")\n            return self.done(Out())'
        skill = support.Skill(self, plain_flow(body, "limits = Limits(max_minutes=30)"))
        self.assertIsInstance(skill.start().outcome, Suspended)
        skill.effects.ticks += 31 * 60
        ended = skill.replay()
        self.assertEqual(ended.outcome.failure.reason, "limit of 30 minutes reached")
        self.assertEqual(skill.paths(), ["$failed"])
        skill.effects = SealedEffects()
        self.assertEqual(skill.replay(rerun=True).outcome, ended.outcome)

    def test_system_exit_in_flow_code_is_journaled_as_failed(self):
        skill = support.Skill(self, plain_flow(
            'self.note("seen", "before")\n            raise SystemExit(3)'))
        ended = skill.start()
        self.assertEqual(ended.outcome.failure.reason, "uncaught SystemExit in the flow code: 3")
        self.assertEqual(skill.paths(), ["seen", "$failed"])

    def test_failed_cannot_be_undone_by_an_except_block(self):
        body = ('try:\n                self.failed(Failure("no app"))\n            '
                "except Exception:\n                pass\n            return self.done(Out())")
        skill = support.Skill(self, plain_flow(body))
        self.assertEqual(skill.start().outcome.failure.reason, "no app")
        self.assertEqual(skill.paths(), ["$failed"])

    def test_done_dry_run_runs_no_command_and_records_nothing(self):
        body = ('self.do("work", self.work, repo="r")\n            '
                'self.run("probe", self.probe)\n            '
                'self.do("second", self.work, repo="r")\n            return self.done(Out())')
        skill = support.Skill(self, plain_flow(body))
        skill.start()
        skill.effects = Killed()
        with self.assertRaises(KeyboardInterrupt):
            skill.answer("work", None)
        skill.reopen()
        skill.effects = FakeEffects({"probe": [FakeExec(0)]})
        records = len(skill.records())
        with self.assertRaises(UsageError) as caught:
            skill.answer("second", None, dry_run=True)
        self.assertEqual(str(caught.exception),
                         "no step `second` waits for an answer (waiting: none)")
        self.assertEqual((skill.effects.ran, len(skill.records())), ([], records))

    def test_main_without_done_fails(self):
        skill = support.Skill(self, plain_flow("return Out()"))
        self.assertEqual(skill.start().outcome.failure.reason, "main() returned without done()")

    def test_failed_carries_the_authors_safe_state(self):
        skill = support.Skill(self, plain_flow(
            'self.failed(Failure("no app", safe_state="nothing was changed"))'))
        self.assertEqual(skill.start().outcome.failure.safe_state, "nothing was changed")

    def test_check_false_returns_the_result(self):
        body = ('code = self.run("probe", self.probe).exit_code\n            '
                "return self.done(Out(text=str(code)))")
        skill = support.Skill(self, plain_flow(body))
        self.assertEqual(skill.start(commands={"probe": [FakeExec(1)]}).outcome,
                         Done({"text": "1"}))

    def test_wrong_stdout_shape_is_fatal(self):
        body = 'self.run("fetch", self.fetch)\n            return self.done(Out())'
        skill = support.Skill(self, plain_flow(body))
        ended = skill.start(commands={"fetch": [FakeExec(0, {"count": 1})]})
        self.assertEqual(ended.outcome.failure.reason,
                         "fetch: stdout is not the declared type: count: expected one of token, "
                         'got "an unknown key"')

    def test_changed_step_arguments_diverge_and_fail_closed(self):
        body = 'self.note("n", "TEXT")\n            return self.done(Out())'
        skill = support.Skill(self, plain_flow(body.replace("TEXT", "one")))
        skill.start()
        skill.file.write_text(skill.file.read_text().replace('"one"', '"two"'))
        with self.assertRaises(ReplayDiverged) as caught:
            skill.replay(rerun=True)
        self.assertEqual(str(caught.exception), "n: the flow asked for a different step than "
                         "the journal holds (journal: note)")

    def test_changed_markdown_only_warns(self):
        body = 'self.do("work", self.work, repo="r")\n            return self.done(Out())'
        skill = support.Skill(self, plain_flow(body))
        skill.start()
        skill.answer("work", None)
        (skill.root / "playbooks" / "p.md").write_text("## Work\n\nNew text.\n")
        skill.effects = SealedEffects()
        self.assertEqual(skill.replay(rerun=True).outcome, Done({"text": ""}))
        self.assertEqual(skill.effects.said,
                         ["warning: the markdown for work changed after its answer"])

    def test_clock_value_is_journaled_and_replayed(self):
        body = 'return self.done(Out(text=self.now("t", "Europe/Paris").isoformat()))'
        skill = support.Skill(self, plain_flow(body))
        ended = skill.start()
        self.assertEqual(ended.outcome, Done({"text": "2026-01-01T01:00:04+01:00"}))
        skill.effects = SealedEffects()
        self.assertEqual(skill.replay(rerun=True).outcome, ended.outcome)

    def test_secret_values_are_redacted_in_the_run_directory_and_the_output(self):
        body = ('token = self.run("fetch", self.fetch).token\n            '
                "return self.done(Out(text=token + i.token))")
        skill = support.Skill(self, plain_flow(body, 'secrets = [Secret("FLOW_TEST_KEY")]'))
        with mock.patch.dict(os.environ, {"FLOW_TEST_KEY": "s3cr3t-value"}):
            ended = skill.start({"token": "s3cr3t-value"}, {"fetch": [
                FakeExec(0, {"token": "s3cr3t-value"}, stderr="using s3cr3t-value")]})
        self.assertEqual(ended.outcome,
                         Done({"text": "[redacted:FLOW_TEST_KEY][redacted:FLOW_TEST_KEY]"}))
        stored = "".join(f.read_text() for f in skill.run.dir.rglob("*") if f.is_file())
        self.assertIn("[redacted:FLOW_TEST_KEY]", stored)
        self.assertNotIn("s3cr3t-value", stored)


class FlowTestCommand(unittest.TestCase):
    CASES = support.FIXTURE / "flows" / "tests" / "critical-vulns"

    def test_every_sample_case_passes(self):
        lines = testing.run_cases(support.FIXTURE / "flows" / "critical_vulns.py",
                                  sorted(self.CASES.glob("*.json")), support.FIXTURE)
        self.assertEqual(lines, ["ok    exit-1-repair", "ok    exit-1-twice", "ok    exit-2-fatal",
                                 "ok    happy", "ok    invalid-answer-twice"])

    def case(self, name: str, **changes) -> list[str]:
        raw = support.json.loads((self.CASES / f"{name}.json").read_text())
        raw["expect"].update(changes.pop("expect", {}))
        raw.update(changes)
        case = testing.codec.parse(testing.Case, raw)
        return testing.run_case(case, support.FIXTURE / "flows" / "critical_vulns.py",
                                support.FIXTURE)

    def test_wrong_expected_output_fails_the_case(self):
        self.assertEqual(self.case("happy", expect={"output": {"critical": 4}}), [
            'output: expected {"critical": 4}, got {"repo": "github.com/acme/billing-api", '
            '"app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "critical": 3}'])

    def test_missing_fake_answer_fails_the_case(self):
        self.assertEqual(self.case("happy", answers={}),
                         ["no fake answer is left for map-repo/attempt-1/find-app"])

    def test_unused_fake_fails_the_case(self):
        problems = self.case("exit-2-fatal", commands={
            "verify-app": [{"exit": 0}], "criticals": [{"exit": 2}, {"exit": 0}]})
        self.assertEqual(problems, ["the flow did not use: command result for criticals"])

    def test_wrong_step_order_fails_the_case(self):
        problems = self.case("exit-2-fatal", expect={"steps": ["criticals", "$failed"]})
        self.assertEqual(problems, [
            "steps: expected ['criticals', '$failed'], got ['map-repo/attempt-1/find-app', "
            "'map-repo/attempt-1/verify-app', 'criticals', '$failed']"])


if __name__ == "__main__":
    unittest.main()
