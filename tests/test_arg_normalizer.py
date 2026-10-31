import unittest

from lifemate.arg_normalizer import context_timezone, normalize_arguments

NOW = "2026-10-01T10:00:00+07:00"
TOOL = {"name": "demo.create", "parameters": {"type": "object", "properties": {
    "start": {"type": "string", "format": "date-time"},
    "when": {"type": "string"},
    "day": {"type": "string", "format": "date"},
    "at": {"type": "string", "format": "time"},
    "phone_number": {"type": "string"},
    "count": {"type": "integer"},
    "amount": {"type": "number"},
    "loud": {"type": "boolean"},
    "mode": {"type": "string", "enum": ["on", "off"]},
    "tags": {"type": "array", "items": {"type": "string"}},
    "note": {"type": "string", "x-match": "fuzzy"}}}}


def norm(**arguments):
    return normalize_arguments(TOOL, arguments, NOW)


class ArgNormalizerTests(unittest.TestCase):
    def test_datetime_gets_seconds_and_context_offset(self):
        self.assertEqual(norm(start="2026-10-02T15:00")["start"], "2026-10-02T15:00:00+07:00")
        self.assertEqual(norm(start="2026-10-02 9:05:00")["start"], "2026-10-02T09:05:00+07:00")
        self.assertEqual(norm(start="2026-10-02T15:00:00.000+0700")["start"], "2026-10-02T15:00:00+07:00")

    def test_gold_form_unchanged_and_other_offsets_converted_to_local(self):
        self.assertEqual(norm(start="2026-10-02T15:00:00+07:00")["start"], "2026-10-02T15:00:00+07:00")
        self.assertEqual(norm(start="2026-10-02T08:00:00Z")["start"], "2026-10-02T15:00:00+07:00")

    def test_unformatted_param_with_datetime_value_is_normalized(self):
        self.assertEqual(norm(when="2026-10-02T15:00")["when"], "2026-10-02T15:00:00+07:00")

    def test_date_and_time_formats(self):
        self.assertEqual(norm(day="2026-10-2")["day"], "2026-10-02")
        self.assertEqual(norm(day="2026-10-02T15:00:00+07:00")["day"], "2026-10-02")
        self.assertEqual(norm(at="9:30")["at"], "09:30")
        self.assertEqual(norm(at="21:30:00")["at"], "21:30")
        self.assertEqual(norm(at="21h30")["at"], "21:30")

    def test_invalid_dates_pass_through(self):
        self.assertEqual(norm(start="2026-02-30T10:00")["start"], "2026-02-30T10:00")
        self.assertEqual(norm(at="25:00")["at"], "25:00")

    def test_phone_separators_removed(self):
        self.assertEqual(norm(phone_number="0987 000 111")["phone_number"], "0987000111")
        self.assertEqual(norm(phone_number="0987.000.111")["phone_number"], "0987000111")
        self.assertEqual(norm(phone_number="mẹ")["phone_number"], "mẹ")

    def test_scalar_types_coerced_from_strings(self):
        self.assertEqual(norm(count="3", amount="1,5", loud="True"), {"count": 3, "amount": 1.5, "loud": True})
        self.assertEqual(norm(amount="200000")["amount"], 200000)
        self.assertEqual(norm(count=2.0)["count"], 2)
        self.assertEqual(norm(count="bật")["count"], "bật")  # left for validate to reject

    def test_spoken_numbers_and_times_parsed_by_l1(self):  # R5 (#82)
        self.assertEqual(norm(count="ba", amount="hai trăm năm mươi nghìn"), {"count": 3, "amount": 250000})
        self.assertEqual(norm(amount="một triệu rưỡi")["amount"], 1500000)
        self.assertEqual(norm(start="tám giờ tối mai")["start"], "2026-10-02T20:00:00+07:00")
        self.assertEqual(norm(day="ngày mai")["day"], "2026-10-02")
        self.assertEqual(norm(at="bảy giờ rưỡi tối")["at"], "19:30")
        self.assertEqual(norm(start="tám giờ")["start"], "tám giờ")  # ambiguous: unchanged

    def test_enum_case_and_array_wrapping(self):
        self.assertEqual(norm(mode="ON")["mode"], "on")
        self.assertEqual(norm(tags="work")["tags"], ["work"])

    def test_unknown_and_empty_keys_dropped(self):
        self.assertEqual(norm(mode="on", repeat=None, extra="x", note=""), {"mode": "on"})

    def test_fuzzy_text_untouched(self):
        self.assertEqual(norm(note=" họp lúc 2026-10-02T15:00 ")["note"], " họp lúc 2026-10-02T15:00 ")

    def test_no_context_offset_keeps_naive_value(self):
        self.assertIsNone(context_timezone("not a time"))
        result = normalize_arguments(TOOL, {"start": "2026-10-02T15:00", "when": "2026-10-02T15:00"}, None)
        self.assertEqual(result, {"start": "2026-10-02T15:00:00", "when": "2026-10-02T15:00"})

    def test_non_dict_and_schema_without_properties(self):
        self.assertEqual(normalize_arguments(TOOL, "x", NOW), "x")
        self.assertEqual(normalize_arguments({"name": "a.list", "parameters": {"type": "object"}}, {"q": 1}, NOW), {})


if __name__ == "__main__":
    unittest.main()


class SnapQueryTests(unittest.TestCase):  # v2.1 #4
    SEARCH = {"name": "contacts.search", "kind": "read",
              "parameters": {"type": "object", "properties": {"query": {"type": "string"}}}}

    def snap(self, query, utterance, tool=None):
        from lifemate.arg_normalizer import snap_query
        return snap_query(tool or self.SEARCH, {"query": query}, utterance)["query"]

    def test_close_query_snaps_to_the_users_words(self):
        self.assertEqual(self.snap("chị lan anh xóm", "nhắn cho chị Lan Anh hàng xóm là mai qua"), "chị Lan Anh hàng xóm")
        self.assertEqual(self.snap("chị lan anh hàng xóm", "nhắn cho chị Lan Anh hàng xóm"), "chị lan anh hàng xóm")  # case only

    def test_verbatim_far_or_non_read_queries_are_untouched(self):
        self.assertEqual(self.snap("Lan Anh", "gọi Lan Anh"), "Lan Anh")
        self.assertEqual(self.snap("quán phở gần nhà", "đặt bàn cho hai người"), "quán phở gần nhà")
        write = {**self.SEARCH, "kind": "write"}
        self.assertEqual(self.snap("chị lan anh hàng xóm", "nhắn chị Lan Anh hàng xóm", write), "chị lan anh hàng xóm")
        fuzzy = {**self.SEARCH, "parameters": {"properties": {"query": {"type": "string", "x-match": "fuzzy"}}}}
        self.assertEqual(self.snap("chị lan anh hàng xóm", "nhắn chị Lan Anh hàng xóm", fuzzy), "chị lan anh hàng xóm")
