import random
import tempfile
import unittest
from pathlib import Path

import eval_runner as ev
from eval_runner import ERROR, FAIL, PASS, Task


def write_ok(ws):
    (ws / "a.txt").write_text("ok")


TASK = Task("t", "make a.txt", lambda ws: None, lambda ws: (ws / "a.txt").exists())


class TestRunner(unittest.TestCase):
    def test_outcome_beats_claim(self):
        lazy = lambda p, ws, rng: "Done, all finished."
        r = ev.run_eval([TASK], lazy, k=3)[0]
        self.assertEqual(r.count(FAIL), 3)
        self.assertEqual(r.claimed, 3)  # claims counted, never graded

    def test_workspace_is_fresh_each_trial(self):
        seen = []

        def agent(p, ws, rng):
            seen.append(sorted(x.name for x in ws.iterdir()))
            (ws / "leftover.txt").write_text("x")
            return "Done"

        ev.run_eval([TASK], agent, k=3)
        self.assertEqual(seen, [[], [], []])

    def test_workspace_removed_after_trial(self):
        paths = []
        ev.run_eval([TASK], lambda p, ws, rng: paths.append(ws) or "Done", k=2)
        self.assertTrue(paths and not any(p.exists() for p in paths))

    def test_non_text_reply_is_an_error_and_the_run_continues(self):
        for reply in (None, b"Done"):
            r = ev.run_eval([TASK, TASK], lambda p, ws, rng: reply, k=2)
            self.assertEqual([x.count(ERROR) for x in r], [2, 2])

    def test_errors_are_not_failures(self):
        def agent(p, ws, rng):
            raise TimeoutError("boom")

        r = ev.run_eval([TASK], agent, k=2)[0]
        self.assertEqual((r.count(ERROR), r.count(FAIL)), (2, 0))
        self.assertIsNone(r.pass_rate)
        self.assertIsNone(r.pass_at_k)
        self.assertIsNone(r.pass_hat_k)

    def test_broken_grader_is_an_error(self):
        bad = Task("g", "x", lambda ws: None, lambda ws: 1 / 0)
        r = ev.run_eval([bad], lambda p, ws, rng: "ok", k=1)[0]
        self.assertEqual(r.trials[0].status, ERROR)

    def test_error_excluded_from_pass_rate(self):
        calls = iter([True, False, True])

        def agent(p, ws, rng):
            if not next(calls):
                raise RuntimeError("infra")
            write_ok(ws)
            return "Done"

        r = ev.run_eval([TASK], agent, k=3)[0]
        self.assertEqual((r.count(PASS), r.count(ERROR)), (2, 1))
        self.assertEqual(r.pass_rate, 1.0)
        self.assertTrue(r.pass_at_k)
        self.assertIsNone(r.pass_hat_k)  # cannot claim all 3 passed

    def test_pass_at_k_and_pass_hat_k(self):
        flips = iter([True, False, True])

        def agent(p, ws, rng):
            if next(flips):
                write_ok(ws)
            return "Done"

        r = ev.run_eval([TASK], agent, k=3)[0]
        self.assertTrue(r.pass_at_k)
        self.assertFalse(r.pass_hat_k)
        self.assertAlmostEqual(r.pass_rate, 2 / 3)

    def test_same_seed_same_results(self):
        a = ev.run_eval(ev.DEMO_TASKS, ev.fake_agent, k=4, seed=3)
        b = ev.run_eval(ev.DEMO_TASKS, ev.fake_agent, k=4, seed=3)
        self.assertEqual(a, b)
        c = ev.run_eval(ev.DEMO_TASKS, ev.fake_agent, k=40, seed=4)
        d = ev.run_eval(ev.DEMO_TASKS, ev.fake_agent, k=40, seed=3)
        self.assertNotEqual(c, d)

    def test_demo_shows_fake_success(self):
        res = {r.task_id: r for r in ev.run_eval(ev.DEMO_TASKS, ev.fake_agent, k=5, seed=7)}
        fake = res["fake-success"]
        self.assertEqual((fake.claimed, fake.count(PASS)), (5, 0))
        self.assertEqual(res["fix-sum"].count(PASS), 5)
        self.assertGreater(res["flaky-infra"].count(ERROR), 0)

    def test_summary_skips_unknown(self):
        res = ev.run_eval(ev.DEMO_TASKS, ev.fake_agent, k=5, seed=7)
        s = ev.summarize(res)
        self.assertIsNotNone(s["pass_at_k"])
        self.assertEqual(s["trials"], 25)
        self.assertIn("fake-success", ev.report(res, 5, 7))

    def test_k_must_be_positive(self):
        with self.assertRaises(ValueError):
            ev.run_eval([TASK], lambda p, ws, rng: "", k=0)


if __name__ == "__main__":
    unittest.main()
