import unittest

from training.fold_errors import classify, wer


def c(name, **arguments):
    return {"name": name, "arguments": arguments}


class FoldErrorTests(unittest.TestCase):  # #200
    def test_first_difference_decides_the_kind(self):
        gold = [c("contacts.search"), c("sms.send", contact_id="c1", content="hi")]
        cases = {"sai tên tham số": [c("contacts.search", query="x")],
                 "sai giá trị tham số": [gold[0], c("sms.send", contact_id="c2", content="hi")],
                 "sai tool (gọi đúng tool nhưng sai thứ tự)": [gold[1], gold[0]],
                 "hỏi thừa": [c("sys.ask_missing_info")], "thiếu call": gold[:1], "thừa call": gold + gold[:1],
                 "không gọi gì": []}
        for kind, pred in cases.items():
            self.assertEqual(classify(gold, pred, "ok"), kind)
        self.assertEqual(classify(gold, gold[:1], "timeout"), "lỗi/timeout")

    def test_wer(self):
        self.assertEqual(wer("bật đèn bếp", "Bật  đèn bếp"), 0)
        self.assertAlmostEqual(wer("bật đèn bếp", "tắt đèn"), 2 / 3)


if __name__ == "__main__":
    unittest.main()
