import json
import unittest

from training.rewards import batch_rewards, next_call_reward
from training.train_grpo import select_prompts

FUZZY = {"sms.send": {"text"}}


def call(name, arguments):
    return f"<tool_call>\n{json.dumps({'name': name, 'arguments': arguments}, ensure_ascii=False)}\n</tool_call>"


GOLD = call("sms.send", {"contact_id": "c1", "text": "tối nay về muộn nhé"})


class RewardTests(unittest.TestCase):
    def test_exact_and_fuzzy_match_get_full_reward(self):
        self.assertEqual(next_call_reward(GOLD, GOLD, FUZZY), 1.0)
        close = call("sms.send", {"contact_id": "c1", "text": "tối nay về muộn"})
        self.assertEqual(next_call_reward(close, GOLD, FUZZY), 1.0)

    def test_stop_targets(self):
        self.assertEqual(next_call_reward("Đã xong.", "Đã xong.", FUZZY), 1.0)
        self.assertEqual(next_call_reward(GOLD, "Đã xong.", FUZZY), 0.0)
        self.assertEqual(next_call_reward("Đã xong.", GOLD, FUZZY), 0.1)

    def test_partial_credit_is_ordered(self):
        invalid = next_call_reward("<tool_call>{oops</tool_call>", GOLD, FUZZY)
        wrong_tool = next_call_reward(call("sms.list", {}), GOLD, FUZZY)
        wrong_value = next_call_reward(call("sms.send", {"contact_id": "c2", "text": "tối nay về muộn nhé"}), GOLD, FUZZY)
        extra_key = next_call_reward(call("sms.send", {"contact_id": "c1", "text": "tối nay về muộn nhé",
                                                       "priority": "high"}), GOLD, FUZZY)
        self.assertEqual(invalid, 0.0)
        self.assertLess(invalid, wrong_tool)
        self.assertLess(wrong_tool, wrong_value)
        self.assertLess(wrong_value, 1.0)
        self.assertLess(extra_key, 1.0)
        self.assertGreater(extra_key, wrong_tool)

    def test_extra_calls_in_a_turn_are_penalised(self):
        self.assertAlmostEqual(next_call_reward(GOLD + call("sms.list", {}), GOLD, FUZZY), 0.9)

    def test_batch_accepts_text_and_chat_completions(self):
        rewards = batch_rewards([GOLD, [{"role": "assistant", "content": "Đã xong."}]], [GOLD, "Đã xong."], FUZZY)
        self.assertEqual(rewards, [1.0, 1.0])

    def test_select_prompts_keeps_calls_and_thins_stops(self):
        examples = [{"target": GOLD}] * 10 + [{"target": "Đã xong."}] * 10
        kept = select_prompts(examples, stop_share=0.0, limit=None, seed=1)
        self.assertEqual(len(kept), 10)
        self.assertEqual(len(select_prompts(examples, stop_share=1.0, limit=5, seed=1)), 5)


if __name__ == "__main__":
    unittest.main()
