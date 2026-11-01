import os
import subprocess
import sys
import unittest
from pathlib import Path

import json
import tempfile

from lifemate.dev_split import (DEFAULT_HOLDOUT_APPS, HOLDOUT10_APPS, app_holdout_split, holdout_rest, main,
                                 make_dev_split, profile_group)
from tests.helpers import make_dataset, record_fixture

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    # 10 invented groups of uneven size, 50 IDs total.
    sizes = [12, 9, 7, 5, 4, 4, 3, 3, 2, 1]
    groups = {}
    n = 0
    for g, size in enumerate(sizes):
        for _ in range(size):
            groups[f"s{n:03d}"] = f"g{g}"
            n += 1
    return sorted(groups), groups


class DevSplitTests(unittest.TestCase):
    def test_disjoint_and_covers_all_ids(self):
        ids, groups = fixture()
        split = make_dev_split(ids, groups, seed=1)
        self.assertEqual(set(split), {"train", "dev"})
        self.assertFalse(set(split["train"]) & set(split["dev"]))
        self.assertEqual(sorted(split["train"] + split["dev"]), ids)
        self.assertEqual(split["dev"], sorted(split["dev"]))

    def test_groups_never_cross(self):
        ids, groups = fixture()
        for seed in range(20):
            split = make_dev_split(ids, groups, seed=seed)
            dev = {groups[i] for i in split["dev"]}
            train = {groups[i] for i in split["train"]}
            self.assertFalse(dev & train, seed)

    def test_ratio_bounded_by_target_and_nonempty(self):
        ids, groups = fixture()
        for seed in range(20):
            split = make_dev_split(ids, groups, seed=seed, dev_fraction=0.2)
            self.assertTrue(0 < len(split["dev"]) <= 10, seed)

    def test_same_seed_same_split_regardless_of_input_order(self):
        ids, groups = fixture()
        a = make_dev_split(ids, groups, seed=7)
        b = make_dev_split(list(reversed(ids)), dict(reversed(groups.items())), seed=7)
        self.assertEqual(a, b)
        others = [make_dev_split(ids, groups, seed=s) for s in range(8)]
        self.assertGreater(len({tuple(x["dev"]) for x in others}), 1)

    def test_reproducible_across_hash_seeds(self):
        code = ("import json;from tests.test_dev_split import fixture;"
                "from lifemate.dev_split import make_dev_split;"
                "i,g=fixture();print(json.dumps(make_dev_split(set(i),g,seed=3)))")
        outputs = set()
        for hash_seed in ("1", "2", "999"):
            env = dict(os.environ, PYTHONHASHSEED=hash_seed,
                       PYTHONPATH=os.pathsep.join([str(ROOT / "src"), str(ROOT)]))
            run = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env,
                                 capture_output=True, text=True, check=True)
            outputs.add(run.stdout)
        self.assertEqual(len(outputs), 1)

    def test_invalid_inputs_rejected(self):
        ids, groups = fixture()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            make_dev_split(ids + ids[:1], groups, seed=1)
        with self.assertRaisesRegex(ValueError, "group"):
            make_dev_split(ids + ["extra"], groups, seed=1)
        for fraction in (0, 1, -0.1, 1.5):
            with self.subTest(fraction=fraction), self.assertRaisesRegex(ValueError, "fraction"):
                make_dev_split(ids, groups, seed=1, dev_fraction=fraction)
        with self.assertRaisesRegex(ValueError, "no group fits"):
            make_dev_split(["a", "b"], {"a": "x", "b": "x"}, seed=1, dev_fraction=0.4)

    def test_profile_group_keeps_persona_variants_together(self):
        a = {"user_profile": {"name": "An", "city": "HN", "home_address": "1"}}
        b = {"user_profile": {"name": "An", "city": "HCM", "home_address": "2"}}
        c = {"user_profile": {"name": "Binh", "city": "HN", "home_address": "1"}}
        self.assertEqual(profile_group(a), profile_group(b))
        self.assertNotEqual(profile_group(a), profile_group(c))


def record(sid, installed, called):
    return {"id": sid, "context": {"installed_apps": {a: {"tools": []} for a in installed}},
            "label": {"tool_calls": [{"name": f"{a}.x", "arguments": {}} for a in called]}}


class AppHoldoutTests(unittest.TestCase):
    RECORDS = [record("a", ["lamp", "tv"], ["lamp"]),
               record("b", ["lamp", "novel"], ["lamp"]),       # installs held-out app: not train
               record("c", ["novel"], ["novel"]),              # uses it: dev
               record("d", ["lamp", "novel"], ["novel", "lamp"]),
               record("e", ["tv"], [])]

    def test_train_never_installs_and_dev_always_uses_held_out_apps(self):
        split = app_holdout_split(self.RECORDS, ["a", "b", "c", "d", "e"], ["novel"])
        self.assertEqual(split, {"train": ["a", "e"], "dev": ["c", "d"]})

    def test_base_train_ids_respected_and_invalid_inputs_rejected(self):
        self.assertEqual(app_holdout_split(self.RECORDS, ["a"], ["novel"])["train"], ["a"])
        with self.assertRaises(ValueError):
            app_holdout_split(self.RECORDS, ["a"], [])
        with self.assertRaises(ValueError):
            app_holdout_split(self.RECORDS, ["a"], ["radio"])

    def test_rest_is_every_record_the_fold_left_out(self):  # #208 M-a: fold-744 = dev + rest
        fold = app_holdout_split(self.RECORDS, ["a", "b", "c", "d", "e"], ["novel"])
        rest = holdout_rest(self.RECORDS, fold)
        self.assertEqual(rest, {"train": ["a", "e"], "dev": ["b"]})  # b installs "novel" but never calls it
        with self.assertRaises(ValueError):
            holdout_rest(self.RECORDS, {"train": ["a"], "dev": ["a"]})

    def test_holdout10_extends_the_five_app_fold(self):  # E1 (#64)
        self.assertEqual(len(set(HOLDOUT10_APPS)), 10)
        self.assertLessEqual(set(DEFAULT_HOLDOUT_APPS), set(HOLDOUT10_APPS))
        self.assertLessEqual({"podcast_radio", "home_energy", "package_tracking", "household_chores",
                              "subscriptions"}, set(HOLDOUT10_APPS))

    def test_persona_halves_are_disjoint_by_group(self):
        from lifemate.dev_split import persona_halves
        ids, groups = fixture()
        a, b = persona_halves(ids, groups, seed=1)
        self.assertEqual(sorted(a + b), sorted(ids))
        self.assertFalse({groups[i] for i in a} & {groups[i] for i in b})
        self.assertTrue(0.3 * len(ids) <= len(a) <= 0.5 * len(ids))

    def test_holdout10_keyword_selects_the_ten_app_list(self):
        from unittest import mock
        seen = {}

        def fake(records, train_ids, apps):
            seen["apps"] = list(apps)
            return {"train": [], "dev": ["invented_1"]}

        with tempfile.TemporaryDirectory() as tmp, mock.patch("lifemate.dev_split.app_holdout_split", fake):
            root = Path(tmp)
            make_dataset(root / "data", rows=[record_fixture()])
            main(["--data-root", str(root / "data"), "--out", str(root / "out"), "--holdout-apps", "holdout10"])
        self.assertEqual(seen["apps"], list(HOLDOUT10_APPS))

    def test_name_sets_output_folder_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_dataset(root / "data", rows=[record_fixture()])
            argv = ["--data-root", str(root / "data"), "--out", str(root / "out"),
                    "--holdout-apps", "lamp", "--name", "app_holdout10"]
            self.assertEqual(main(argv), 0)
            split = json.loads((root / "out" / "app_holdout10" / "split.json").read_text(encoding="utf-8"))
            self.assertEqual(split["dev"], ["invented_1"])
            with self.assertRaises(FileExistsError):
                main(argv)


if __name__ == "__main__":
    unittest.main()
