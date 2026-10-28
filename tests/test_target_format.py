import unittest

from lifemate.decision_decoder import decode_decisions
from training.prepare_planner_data import _target


class TargetFormatTests(unittest.TestCase):
    def test_xml_target_round_trips_through_decoder(self):
        call = {"name": "food.order", "arguments": {"restaurant_id": "r1", "quantity": 2,
                                                    "items": [{"id": "m1", "quantity": 1}], "note": "ít cay"}}
        text = _target(call, "xml")
        self.assertTrue(text.startswith("<tool_call>\n<function=food.order>\n<parameter=restaurant_id>\nr1\n</parameter>"))
        (decoded,) = decode_decisions(text)
        self.assertEqual(decoded.name, "food.order")
        self.assertEqual(decoded.arguments["items"], [{"id": "m1", "quantity": 1}])
        self.assertEqual(decoded.arguments["quantity"], "2")  # scalars typed later by arg_normalizer

    def test_json_target_unchanged(self):
        self.assertEqual(_target({"name": "a.b", "arguments": {}}),
                         '<tool_call>\n{"name": "a.b", "arguments": {}}\n</tool_call>')

    def test_xml_target_without_arguments(self):
        self.assertEqual(_target({"name": "a.b", "arguments": {}}, "xml"),
                         "<tool_call>\n<function=a.b>\n</function>\n</tool_call>")


if __name__ == "__main__":
    unittest.main()
