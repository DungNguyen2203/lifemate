import json
import unittest
from pathlib import Path

CONFIGS = Path(__file__).resolve().parents[1] / "configs"


def load(name):
    return json.loads((CONFIGS / name).read_text(encoding="utf-8"))


class ResourceManifestTests(unittest.TestCase):
    def test_competition_limits_hold(self):
        manifest, llm = load("resource-manifest.example.json"), load("llm-model.example.json")
        limits = manifest["limits"]
        counts = [c["parameters"] for c in manifest["components"]]
        self.assertEqual(sum(counts), manifest["total_parameters"])
        self.assertLess(manifest["total_parameters"], limits["total_parameters_lt"])
        self.assertLess(llm["parameters"], limits["llm_parameters_lt"])
        self.assertLessEqual(llm["max_context_tokens"], limits["max_context_tokens_le"])
        self.assertLess(llm["max_new_tokens"], llm["max_context_tokens"])

    def test_manifest_matches_component_configs(self):
        root = CONFIGS.parent
        for component in load("resource-manifest.example.json")["components"]:
            config = json.loads((root / component["config"]).read_text(encoding="utf-8"))
            self.assertEqual(config["component"], component["name"])
            self.assertEqual(config["parameters"], component["parameters"])
            self.assertRegex(config["revision"], r"^[0-9a-f]{40}$")

    def test_llm_decoding_is_greedy(self):
        generation = load("llm-model.example.json")["generation"]
        self.assertEqual((generation["do_sample"], generation["num_beams"]), (False, 1))


if __name__ == "__main__":
    unittest.main()
