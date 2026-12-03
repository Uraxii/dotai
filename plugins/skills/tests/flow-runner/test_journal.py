import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import support
from flow import codec, journal
from flow.journal import Err, Header, Journal, Ok, RunError, StepPath

T0, T1 = "2026-12-03T10:00:00+00:00", "2026-12-03T10:00:01+00:00"


def add(log: Journal, path: str, outcome=Ok({"n": 1}), kind="run"):
    return log.append(StepPath(path), kind, "rule", "fp", T0, T1, outcome)


class JournalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / "journal.jsonl"

    def test_entries_survive_a_reload_in_order(self):
        log = Journal(self.file)
        add(log, "a")
        add(log, "b", Err("Fixable", 1, "exit 1", {"exit_code": 1}))
        again = Journal.load(self.file)
        self.assertEqual(list(again.entries), ["a", "b"])
        self.assertEqual(again.get("a").outcome, Ok({"n": 1}))
        self.assertEqual(again.get("b").outcome, Err("Fixable", 1, "exit 1", {"exit_code": 1}))
        self.assertEqual(again.get("b").seq, 2)

    def test_second_entry_for_a_path_is_refused(self):
        log = Journal(self.file)
        add(log, "a")
        with self.assertRaises(RunError) as caught:
            add(log, "a")
        self.assertEqual(str(caught.exception), "journal already has an entry for a")

    def test_hole_5_torn_last_line_is_cut_before_the_next_append(self):
        log = Journal(self.file)
        add(log, "a")
        with self.file.open("a") as out:
            out.write('{"t":"entry","seq":2,"path":"b","ki')
        again = Journal.load(self.file, repair=True)
        self.assertTrue(again.repaired)
        self.assertEqual(list(again.entries), ["a"])
        add(again, "c")
        lines = self.file.read_text().splitlines()
        self.assertEqual([json.loads(line)["path"] for line in lines], ["a", "c"])

    def test_corrupt_middle_line_fails_closed(self):
        self.file.write_text("not json\n")
        with self.assertRaises(RunError) as caught:
            Journal.load(self.file)
        self.assertIn("line 1 is not a journal record", str(caught.exception))

    def test_rejects_and_intents_are_counted_per_path(self):
        log = Journal(self.file)
        self.assertEqual(log.reject(StepPath("a"), "bad", T0), 1)
        log.intent(StepPath("b"), T0)
        again = Journal.load(self.file)
        self.assertEqual(again.rejects, {"a": ["bad"]})
        self.assertEqual(again.intents, {"b"})
        self.assertEqual(again.records, 2)
        self.assertIsNone(again.terminal)

    def test_secret_values_never_reach_the_file(self):
        log = Journal(self.file, codec.redactor({"OX_API_KEY": "s3cr3t"}))
        entry = add(log, "a", Ok({"out": "token s3cr3t"}))
        self.assertEqual(entry.outcome, Ok({"out": "token [redacted:OX_API_KEY]"}))
        self.assertNotIn("s3cr3t", self.file.read_text())

    def test_a_secret_equal_to_a_record_key_leaves_the_journal_readable(self):
        log = Journal(self.file, codec.redactor({"KEY": "path"}))
        add(log, "a", Ok({"out": "the path"}))
        self.assertEqual(Journal.load(self.file).get("a").outcome,
                         Ok({"out": "the [redacted:KEY]"}))

    def test_step_name(self):
        self.assertEqual(journal.step_name("map-repo/attempt-2/find-app"), "find-app")
        self.assertEqual(journal.step_name("pick/attempt-2"), "pick")
        self.assertEqual(journal.step_name("loop/review#2"), "review#2")


class RunDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.skill = Path(self.tmp.name) / "skill"
        (self.skill / "flows").mkdir(parents=True)
        (self.skill / "flows" / "main.py").write_text("x = 1\n")
        self.root = Path(self.tmp.name) / ".flow"

    def header(self, run_id="demo-1"):
        return Header(run_id, "demo", "flows/main.py", journal.source_sha(self.skill),
                      {"repo": "r"}, T0, str(self.skill))

    def test_open_reads_the_current_run(self):
        journal.create_run(self.header(), self.root)
        with journal.opened(None, self.skill, self.root, write=False) as run:
            self.assertEqual(run.header, self.header())
        self.assertEqual((self.root / ".gitignore").read_text(), "*\n")

    def test_missing_run_names_the_fix(self):
        with self.assertRaises(RunError) as caught:
            with journal.opened(None, self.skill, self.root, write=False):
                pass
        self.assertEqual(caught.exception.fix, "start one with `flow start <flow-id>`")

    def test_changed_flow_source_fails_closed(self):
        journal.create_run(self.header(), self.root)
        (self.skill / "flows" / "main.py").write_text("x = 2\n")
        with self.assertRaises(RunError) as caught:
            with journal.opened(None, self.skill, self.root, write=False):
                pass
        self.assertEqual(str(caught.exception), "flows/ changed after run demo-1 started")

    def test_hole_6_lock_is_refused_while_held_and_free_after_the_holder_dies(self):
        run = journal.create_run(self.header(), self.root)
        holder = subprocess.Popen(
            [sys.executable, "-c",
             "import sys, time; sys.path.insert(0, sys.argv[1])\n"
             "from pathlib import Path\nfrom flow import journal\n"
             "with journal.locked(Path(sys.argv[2])):\n"
             "    print('held', flush=True); time.sleep(60)",
             str(support.SCRIPTS), str(run.dir)],
            stdout=subprocess.PIPE, text=True)
        self.addCleanup(holder.wait)
        self.addCleanup(holder.kill)
        self.assertEqual(holder.stdout.readline(), "held\n")
        with self.assertRaises(RunError) as caught:
            with journal.locked(run.dir):
                pass
        self.assertEqual(str(caught.exception), "another flow command holds the run demo-1")
        holder.kill()
        holder.wait()
        holder.stdout.close()
        with journal.locked(run.dir):
            self.assertTrue(os.path.exists(run.dir / "lock"))


if __name__ == "__main__":
    unittest.main()
