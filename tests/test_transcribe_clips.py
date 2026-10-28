import unittest

from training.transcribe_clips import crossfit_split, halves
from tests.helpers import record_fixture


def records(n):
    rows = []
    for i in range(n):
        row = record_fixture()
        row["id"] = f"r{i}"
        row["context"]["user_profile"]["name"] = f"user{i % 6}"
        rows.append(row)
    return rows


class CrossFitTests(unittest.TestCase):
    def test_halves_are_disjoint_grouped_and_exclude_dev(self):
        rows = records(24)
        split = {"train": [f"r{i}" for i in range(20)], "dev": ["r20", "r21", "r22", "r23"]}
        h = halves(rows, split, seed=1)
        self.assertFalse(set(h["a"]) & set(h["b"]))
        self.assertEqual(set(h["a"]) | set(h["b"]), set(split["train"]))
        user = {r["id"]: r["context"]["user_profile"]["name"] for r in rows}
        self.assertFalse({user[i] for i in h["a"]} & {user[i] for i in h["b"]})

    def test_crossfit_split_excludes_other_half_and_dev(self):
        h = {"a": ["r1", "r2"], "b": ["r3"]}
        s = crossfit_split(h, {"train": ["r1", "r2", "r3"], "dev": ["r9"]}, keep="a")
        self.assertEqual(s, {"train": ["r1", "r2"], "dev": ["r3", "r9"]})


if __name__ == "__main__":
    unittest.main()
