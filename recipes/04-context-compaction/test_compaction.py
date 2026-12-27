import unittest

from context_compaction import (SUMMARY_PREFIX, check_pairs, compact, count_tokens,
                                group_units)


def turn(i, size=200):
    cid = f"c{i}"
    return [{"role": "user", "content": f"q{i} " + "x" * size},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": cid, "type": "function", "function": {"name": "t", "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": cid, "content": f"r{i} " + "y" * size},
            {"role": "assistant", "content": f"a{i}"}]


def history(n, size=200):
    return [{"role": "system", "content": "sys"}] + [m for i in range(n) for m in turn(i, size)]


def total(ms):
    return sum(count_tokens(m) for m in ms)


class CompactionTests(unittest.TestCase):
    def test_under_budget_is_untouched(self):
        h = history(2)
        out, changed = compact(h, budget=10_000)
        self.assertEqual((out, changed), (h, False))

    def test_compacts_to_budget_and_keeps_recent_and_system(self):
        h = history(10)
        out, changed = compact(h, budget=1200, summarize=lambda t: "SUMMARY")
        self.assertTrue(changed)
        self.assertLessEqual(total(out), 1200)
        self.assertEqual(out[0], h[0])
        self.assertTrue(out[1]["content"].startswith(SUMMARY_PREFIX))
        self.assertEqual(out[-4:], h[-4:])  # newest turn kept verbatim

    def test_escaped_text_stays_within_budget(self):
        h = history(10)
        for budget in (1000, 2000):
            for noise in ('"\n' * 5000, "\x01" * 5000):
                out, _ = compact(h, budget=budget, summarize=lambda t: noise)
                self.assertLessEqual(total(out), budget)

    def test_tool_pairs_never_split_at_any_budget(self):
        h = history(8)
        for budget in range(100, total(h), 37):
            out, _ = compact(h, budget, summarize=lambda t: "s")
            self.assertTrue(check_pairs(out), f"broken pair at budget {budget}")
            ids_calls = [c["id"] for m in out for c in m.get("tool_calls") or []]
            ids_results = [m["tool_call_id"] for m in out if m["role"] == "tool"]
            self.assertEqual(ids_calls, ids_results)

    def test_parallel_tool_calls_stay_together(self):
        calls = [{"id": f"p{k}", "type": "function", "function": {"name": "t", "arguments": "{}"}} for k in range(3)]
        h = [{"role": "user", "content": "go"}, {"role": "assistant", "content": None, "tool_calls": calls}] + \
            [{"role": "tool", "tool_call_id": f"p{k}", "content": "z" * 100} for k in range(3)]
        self.assertEqual(len(group_units(h)), 2)
        out, changed = compact(h, budget=50)
        self.assertTrue(check_pairs(out))
        self.assertEqual(len(out), 5)  # newest unit kept whole although over budget

    def test_summariser_gets_dropped_text_only(self):
        seen = []
        compact(history(10), 1200, summarize=lambda t: seen.append(t) or "S")
        self.assertIn("q0", seen[0])
        self.assertIn("assistant called t(", seen[0])
        self.assertNotIn("q9", seen[0])

    def test_oversized_summary_is_capped(self):
        out, _ = compact(history(10), 1200, summarize=lambda t: "w" * 100_000)
        self.assertLessEqual(total(out), 1200)

    def test_second_compaction_folds_old_summary_in(self):
        seen = []
        once, _ = compact(history(10), 1200, summarize=lambda t: "FIRST")
        more = once + [m for i in range(10, 16) for m in turn(i)]
        twice, changed = compact(more, 1200, summarize=lambda t: seen.append(t) or "SECOND")
        self.assertTrue(changed)
        self.assertIn("FIRST", seen[0])
        self.assertEqual(sum(m["content"].startswith(SUMMARY_PREFIX) for m in twice
                             if m["role"] == "user"), 1)
        self.assertTrue(check_pairs(twice))

    def test_broken_input_is_rejected(self):
        orphan = [{"role": "user", "content": "x"}, {"role": "tool", "tool_call_id": "z", "content": "r"}]
        with self.assertRaises(ValueError):
            compact(orphan, 10)
        no_result = turn(0)[:2]  # user + assistant tool call, result missing
        with self.assertRaises(ValueError):
            compact(no_result, 10)

    def test_default_summariser_runs_offline(self):
        out, changed = compact(history(10), 1200)
        self.assertTrue(changed and check_pairs(out))


if __name__ == "__main__":
    unittest.main()
