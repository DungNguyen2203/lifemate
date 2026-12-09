import unittest

from training.postopd_audit import failure_class, transcript_flags


def c(name, **arguments):
    return {"name": name, "arguments": arguments}


KINDS = {"contacts.search": "read", "sms.send": "write", "sys.ask_missing_info": "meta"}
PROPS = {"sms.send": {"contact_id": {"type": "string", "x-ref": "contacts.contacts"}, "content": {"type": "string"}}}
FUZZY = {"sms.send": {"content"}}


class PostOpdAuditTests(unittest.TestCase):  # #357
    def test_failure_class_follows_the_scorer(self):
        gold = [c("contacts.search", query="Long"), c("sms.send", contact_id="c1", content="tối nay qua")]
        cases = {"state đúng, chỉ lệch call đọc": ([c("contacts.search"), gold[1]], True),
                 "hỏi lại hay làm luôn": ([c("sys.ask_missing_info", question="ai?")], False),
                 "thiếu write": ([gold[0]], False),
                 "write sai đối tượng (id)": ([gold[0], c("sms.send", contact_id="c2", content="tối nay qua")], False),
                 "write thừa": (gold + [c("sms.send", contact_id="c3", content="khác hẳn luôn")], False)}
        for kind, (pred, hash_match) in cases.items():
            self.assertEqual(failure_class(gold, pred, hash_match, KINDS, FUZZY, PROPS), kind)
        self.assertEqual(failure_class([], gold, False, KINDS, FUZZY, PROPS), "làm khi gold không làm gì")

    def test_transcript_flags(self):
        record = {"audio_text": "Nhắn anh Long là tối nay qua", "context": {"current_time": "2026-11-06T10:00:00+07:00"},
                  "label": {"tool_calls": [c("contacts.search", query="Long")]}}
        self.assertEqual(transcript_flags(record, "Nhắn anh Long là tối nay qua", FUZZY), set())
        self.assertEqual(transcript_flags(record, "Gọi anh Lâm là tối nay qua", FUZZY), {"slot", "động từ"})


if __name__ == "__main__":
    unittest.main()
