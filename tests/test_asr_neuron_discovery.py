import unittest

from training.asr_neuron_discovery import first_word_edit, candidate_order, control_contrast


class DiscoveryTests(unittest.TestCase):
    def test_spelling_case_and_punctuation_do_not_hide_first_word_error(self):
        self.assertEqual(
            first_word_edit("Hãy, đừng mở!", "hãy rồi mở."), (["hãy"], ["đừng"], ["rồi"], ["mở"])
        )
        self.assertIsNone(first_word_edit("MỞ!", "mở"))

    def test_insertion_and_deletion(self):
        self.assertEqual(first_word_edit("đừng gọi", "gọi"), ([], ["đừng"], [], ["gọi"]))
        self.assertEqual(first_word_edit("gọi", "gọi ngay"), (["gọi"], [], ["ngay"], []))

    def test_correct_utterance_using_wrong_word_has_opposite_foil(self):
        edit = (["hãy"], ["đừng"], ["rồi"], ["mở"])
        self.assertEqual(control_contrast("Em nói rồi mở", edit), ("em nói rồi mở", "em nói đừng mở"))

    def test_shortlist_requires_two_personas_and_positive_effect(self):
        import numpy as np

        scores = np.array([[0, 4, 3, -1], [1, 1, 8, 0]], dtype=float)
        votes = np.array([[0, 1, 2, 3], [4, 4, 0, 0]])
        self.assertEqual(candidate_order(scores, votes, 2), [(0, 2), (1, 0)])
