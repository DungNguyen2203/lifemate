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

    def test_qwen35_xml_function_format(self):
        text = ("<tool_call>\n<function=weather.get_forecast>\n<parameter=date>\n2026-11-29\n</parameter>\n"
                "<parameter=items>\n[{\"id\": \"m1\", \"quantity\": 2}]\n</parameter>\n"
                "<parameter=count>\n3\n</parameter>\n</function>\n</tool_call>")
        (call,) = decode_decisions(text)
        self.assertEqual(call.name, "weather.get_forecast")
        self.assertEqual(call.arguments, {"date": "2026-11-29", "items": [{"id": "m1", "quantity": 2}], "count": "3"})

    def test_qwen35_xml_without_parameters_and_errors(self):
        (call,) = decode_decisions("<tool_call>\n<function=lamp.list>\n</function>\n</tool_call>")
        self.assertEqual((call.name, call.arguments), ("lamp.list", {}))
        for bad in ("<tool_call>\n<function=x.y>\n<parameter=a>\n1\n</parameter>\n</tool_call>",
                    "<tool_call>\n<function=x.y>\n<parameter=a>\n1\n</parameter>\n<parameter=a>\n2\n</parameter>\n</function>\n</tool_call>",
                    "<tool_call>\n<function=x.y>\njunk\n</function>\n</tool_call>"):
            with self.subTest(bad=bad), self.assertRaises(DecisionDecodeError):
                decode_decisions(bad)

    def test_error_is_value_error(self):
        self.assertTrue(issubclass(DecisionDecodeError, ValueError))



class ThinkingTests(unittest.TestCase):  # #148: Qwen3.5 thinks briefly, then calls
    def test_reasoning_before_the_turn_is_ignored(self):
        from lifemate.decision_decoder import decode_decisions
        call = '<tool_call>\n{"name": "lamp.set", "arguments": {"id": "l1"}}\n</tool_call>'
        calls = decode_decisions("Người dùng muốn bật đèn, đã có ID l1 nên gọi lệnh bật.\n</think>\n\n" + call)
        self.assertEqual([(c.name, c.arguments) for c in calls], [("lamp.set", {"id": "l1"})])
        self.assertEqual(decode_decisions("Đã đủ, dừng.\n</think>\n\nĐã xong."), [])
        self.assertEqual(decode_decisions("\n</think>\n\n" + call)[0].name, "lamp.set")


class SplitThinkingTests(unittest.TestCase):  # #177
    def test_split_thinking_returns_the_trimmed_rationale_and_the_rest(self):
        from lifemate.decision_decoder import split_thinking
        self.assertEqual(split_thinking("Cần ID.\n</think>\n\n<x>"), ("Cần ID.", "\n\n<x>"))
        self.assertEqual(split_thinking("\n</think>\n\n<x>"), ("", "\n\n<x>"))
        self.assertEqual(split_thinking("<x>"), (None, "<x>"))


if __name__ == "__main__":
    unittest.main()
