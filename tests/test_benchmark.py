import unittest

from lifemate.benchmark import percentile, summarize


def entry(seconds, asr, steps, status="ok"):
    return {"seconds": seconds, "status": status, "trace": {"asr_seconds": asr, "llm_step_seconds": steps}}


class BenchmarkTests(unittest.TestCase):
    def test_nearest_rank_percentile(self):
        values = [5, 1, 4, 2, 3]
        self.assertEqual(percentile(values, 50), 3)
        self.assertEqual(percentile(values, 95), 5)
        self.assertEqual(percentile(values, 0), 1)
        self.assertEqual(percentile([7], 95), 7)
        with self.assertRaises(ValueError):
            percentile([], 50)

    def test_summary_counts_steps_status_and_budget(self):
        report = summarize([entry(20, 2, [5, 6]), entry(45, 3, [10, 11, 12], "timeout"), entry(31, 1, [])])
        self.assertEqual(report["per_sample_s"]["max"], 45)
        self.assertEqual(report["planner_call_s"]["n"], 5)
        self.assertEqual(report["queued_calls"], 0)
        self.assertEqual(report["llm_steps_per_sample"]["max"], 3)
        self.assertEqual(report["status"], {"ok": 2, "timeout": 1, "error": 0})
        self.assertEqual(report["over_official_30s"], 2)


class QueuedCallTests(unittest.TestCase):
    def test_queued_calls_are_not_generations(self):
        report = summarize([entry(20, 2, [9.0, 0.01, 4.0])])
        self.assertEqual((report["queued_calls"], report["llm_generation_s"]["n"]), (1, 2))
        self.assertEqual(report["llm_generation_s"]["p50"], 4.0)


if __name__ == "__main__":
    unittest.main()
