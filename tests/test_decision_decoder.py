import unittest

from lifemate.contracts import ToolCall
from lifemate.decision_decoder import DecisionDecodeError, decode_decision, decode_decisions


def block(body: str) -> str:
    return f"<tool_call>\n{body}\n</tool_call>"


class DecodeDecisionTests(unittest.TestCase):
    def test_single_call(self):
        text = block('{"name": "alarm.create", "arguments": {"time": "07:00", "label": "dậy"}}')
        self.assertEqual(decode_decision(text),
                         ToolCall("alarm.create", {"time": "07:00", "label": "dậy"}))

    def test_call_with_leading_text_and_empty_arguments(self):
        text = "Mình sẽ kiểm tra.\n" + block('{"name": "weather.get", "arguments": {}}')
        self.assertEqual(decode_decision(text), ToolCall("weather.get", {}))

    def test_plain_text_is_explicit_stop(self):
        self.assertIsNone(decode_decision("Đã đặt báo thức lúc 7 giờ."))

    def test_errors_are_typed_never_stop(self):
        cases = {
            "empty": "   ",
            "syntax": block('{"name": "a.b", "arguments": {'),
            "duplicate": block('{"name": "a.b", "name": "c.d", "arguments": {}}'),
            "nested duplicate": block('{"name": "a.b", "arguments": {"x": 1, "x": 2}}'),
            "nan": block('{"name": "a.b", "arguments": {"x": NaN}}'),
            "infinity": block('{"name": "a.b", "arguments": {"x": -Infinity}}'),
            "name type": block('{"name": 3, "arguments": {}}'),
            "empty name": block('{"name": "", "arguments": {}}'),
            "arguments string": block('{"name": "a.b", "arguments": "{}"}'),
            "missing arguments": block('{"name": "a.b"}'),
            "extra key": block('{"name": "a.b", "arguments": {}, "id": 1}'),
            "not object": block('["a.b", {}]'),
            "second block broken": block('{"name": "a.b", "arguments": {}}') + block('{"name": '),
            "text between blocks": block('{"name": "a.b", "arguments": {}}') + "và" + block('{"name": "c.d", "arguments": {}}'),
            "unclosed broken json": '<tool_call>\n{"name": "a.b", "argu',
            "unclosed after stray close": 'x</tool_call><tool_call>{"name": "a.b", "arguments": {}}',
            "two unclosed": '<tool_call>{"name": "a.b", "arguments": {}}<tool_call>{"name": "a.b", "arguments": {}}',
            "stray close": 'xong</tool_call>',
            "nested open": '<tool_call><tool_call>{"name": "a.b", "arguments": {}}</tool_call>',
        }
        for name, text in cases.items():
            with self.subTest(name), self.assertRaises(DecisionDecodeError):
                decode_decision(text)

    def test_truncated_last_block_is_tolerated(self):
        whole = '{"name": "a.b", "arguments": {"x": 1}}'
        self.assertEqual(decode_decisions("<tool_call>\n" + whole), [ToolCall("a.b", {"x": 1})])
        cut = block(whole) + '\n<tool_call>\n{"name": "c.d", "argum'
        self.assertEqual(decode_decisions(cut), [ToolCall("a.b", {"x": 1})])
        both = block(whole) + "\n<tool_call>\n" + '{"name": "c.d", "arguments": {}}'
        self.assertEqual([c.name for c in decode_decisions(both)], ["a.b", "c.d"])

    def test_several_blocks_in_one_turn_decode_in_order(self):
        text = ("Mình làm hai việc.\n" + block('{"name": "reminders.create", "arguments": {"time": "08:00"}}')
                + "\n" + block('{"name": "fitness.log_workout", "arguments": {"minutes": 35}}'))
        self.assertEqual(decode_decisions(text), [ToolCall("reminders.create", {"time": "08:00"}),
                                                  ToolCall("fitness.log_workout", {"minutes": 35})])
        self.assertEqual(decode_decisions("Xong rồi."), [])
        with self.assertRaisesRegex(DecisionDecodeError, "one"):
            decode_decision(text)

    def test_error_is_value_error(self):
        self.assertTrue(issubclass(DecisionDecodeError, ValueError))


if __name__ == "__main__":
    unittest.main()
