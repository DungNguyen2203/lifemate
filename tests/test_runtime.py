import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import make_dataset

# This miniature SDK double is authored for the import boundary, not copied from BTC.
SDK_DOUBLE = '''
class Session:
    def __init__(self, split, sample_id, root):
        self.calls = []
        self.sample_id = sample_id
        self.root = root
        self.split = split
    def validate(self, name, arguments):
        return {"ok": True, "error": None}
    def call(self, name, arguments):
        self.calls.append({"name": name, "arguments": arguments})
        return {"ok": True, "split": self.split, "root": str(self.root)}
    def get_tool_calls(self):
        return self.calls.copy()
    def get_state_hash(self):
        return "a" * 64

def ToolEnv(split, question_id, root=None):
    return Session(split, question_id, root)
'''


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.saved_modules = {k: v for k, v in sys.modules.items()
                              if k == "zaic_tools" or k.startswith("zaic_tools.")}
        self.saved_path = sys.path[:]
        self.saved_bytecode = sys.dont_write_bytecode
        self.clear_modules()
        self.addCleanup(self.restore)
        for split in ("train", "public_test"):
            make_dataset(self.root, split=split)
            sdk = self.root / split / "zaic_tools"
            sdk.mkdir()
            (sdk / "__init__.py").write_text(SDK_DOUBLE, encoding="utf-8")

    def clear_modules(self):
        for key in list(sys.modules):
            if key == "zaic_tools" or key.startswith("zaic_tools."):
                del sys.modules[key]

    def restore(self):
        self.clear_modules()
        sys.modules.update(self.saved_modules)
        sys.path[:] = self.saved_path
        sys.dont_write_bytecode = self.saved_bytecode

    def factory(self, split="train"):
        from lifemate.data import Dataset
        from lifemate.runtime import ToolEnvFactory
        return ToolEnvFactory(Dataset(self.root, split))

    def test_imports_selected_split_and_passes_parent_root(self):
        env = self.factory()("invented_1")
        result = env.call("lamp.list", {})
        self.assertEqual(result, {"ok": True, "split": "train", "root": str(self.root.resolve())})
        self.assertEqual(env.get_tool_calls(), [{"name": "lamp.list", "arguments": {}}])
        self.assertEqual(env.get_state_hash(), "a" * 64)
        self.assertFalse(hasattr(env, "get_state"))
        self.assertEqual(sys.path, self.saved_path)
        self.assertEqual(sys.dont_write_bytecode, self.saved_bytecode)
        self.assertFalse((self.root / "train/zaic_tools/__pycache__").exists())

    def test_same_sample_cannot_be_opened_twice_by_factory(self):
        factory = self.factory()
        factory("invented_1")
        with self.assertRaisesRegex(RuntimeError, "already"):
            factory("invented_1")

    def test_cached_different_split_rejected_instead_of_silent_reuse(self):
        self.factory()("invented_1")
        with self.assertRaisesRegex(RuntimeError, "process"):
            self.factory("public_test")("invented_1")

    def test_invalid_id_never_passed_to_sdk(self):
        for value in ("../sample", "..", "", "a/b", "C:sample"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.factory()(value)

    def test_missing_sdk_has_clear_error(self):
        (self.root / "train/zaic_tools/__init__.py").unlink()
        with self.assertRaisesRegex(ValueError, "SDK"):
            self.factory()("invented_1")


if __name__ == "__main__":
    unittest.main()
