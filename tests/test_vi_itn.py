import unittest
from datetime import datetime, timedelta, timezone

from lifemate.vi_itn import elapsed_minutes, find_vi_numbers, find_vi_times, parse_vi_number, resolve_vi_time

TZ = timezone(timedelta(hours=7))
NOW = datetime(2026, 9, 25, 9, 0, tzinfo=TZ)  # a Friday


def at(*args):
    return datetime(*args, tzinfo=TZ)


class NumberTests(unittest.TestCase):  # R5 (#82)
    def test_spoken_numbers(self):
        cases = {"hai trăm năm mươi nghìn": 250000, "một triệu rưỡi": 1500000, "năm trăm k": 500000,
                 "hai mươi lăm": 25, "hai mươi mốt": 21, "ba mươi tư": 34, "một trăm linh năm": 105,
                 "một nghìn lẻ một": 1001, "mười lăm": 15, "mười": 10, "ba trăm hai": 320,
                 "một triệu hai": 1200000, "hai trăm rưỡi": 250, "năm chục": 50, "50 ngàn": 50000,
                 "1.500.000": 1500000, "không": 0, "hai triệu ba trăm nghìn": 2300000,
                 "Tám Mươi Nghìn": 80000, "chín trăm chín mươi chín": 999}
        for text, value in cases.items():
            self.assertEqual(parse_vi_number(text), value, text)

    def test_not_a_number_or_ambiguous(self):
        for text in ("hai chín", "trăm", "bật đèn", "", "mươi", "năm năm năm"):
            self.assertIsNone(parse_vi_number(text), text)

    def test_find_numbers_in_an_utterance(self):
        self.assertEqual(find_vi_numbers("Chuyển bà Sáu hai trăm nghìn, con Thảo ba trăm nghe, phòng 30 phần trăm"),
                         [200000, 300, 30])


class TimeTests(unittest.TestCase):
    def test_clock_with_period_and_day(self):
        cases = {"tám giờ tối nay": at(2026, 9, 25, 20, 0), "sáu giờ sáng mai": at(2026, 9, 26, 6, 0),
                 "ba giờ chiều": at(2026, 9, 25, 15, 0), "mười một giờ đêm": at(2026, 9, 25, 23, 0),
                 "bảy giờ rưỡi tối mai": at(2026, 9, 26, 19, 30), "tám giờ kém mười lăm sáng mốt": at(2026, 9, 27, 7, 45),
                 "mười giờ sáng thứ ba": at(2026, 9, 29, 10, 0), "9 giờ sáng thứ hai tuần sau": at(2026, 9, 28, 9, 0),
                 "chiều chủ nhật này bốn giờ": at(2026, 9, 27, 16, 0), "19:30 mai": at(2026, 9, 26, 19, 30),
                 "mười hai giờ trưa": at(2026, 9, 25, 12, 0), "một giờ trưa": at(2026, 9, 25, 13, 0),
                 "ba giờ chiều hôm hai mươi hai tháng mười": at(2026, 10, 22, 15, 0),
                 "mười giờ sáng thứ ba, hôm hai chín ấy": at(2026, 9, 29, 10, 0),
                 "hai giờ mười lăm phút chiều mai": at(2026, 9, 26, 14, 15)}
        for text, value in cases.items():
            self.assertEqual(resolve_vi_time(text, NOW), value, text)

    def test_relative(self):
        self.assertEqual(resolve_vi_time("mười lăm phút nữa", NOW), at(2026, 9, 25, 9, 15))
        self.assertEqual(resolve_vi_time("hai tiếng nữa", NOW), at(2026, 9, 25, 11, 0))
        self.assertEqual(resolve_vi_time("nửa tiếng nữa", NOW), at(2026, 9, 25, 9, 30))
        self.assertEqual(resolve_vi_time("coi từ mười hai giờ trưa tới giờ", NOW), at(2026, 9, 25, 12, 0))

    def test_ambiguous_or_absent_gives_none(self):
        self.assertIsNone(resolve_vi_time("tám giờ", NOW))  # sáng or tối?
        self.assertIsNone(resolve_vi_time("bật đèn phòng khách", NOW))
        self.assertIsNone(resolve_vi_time("sáu giờ sáng mai và bảy giờ tối mai", NOW))  # two times
        self.assertIsNone(resolve_vi_time("lùi hai tiếng", NOW))  # a duration, not a time
        self.assertIsNone(resolve_vi_time("Cô giáo Mai", NOW))  # a name, not "tomorrow"

    def test_find_times_lists_every_clock(self):
        self.assertEqual(find_vi_times("sáu giờ sáng mai và bảy giờ tối mai", NOW),
                         [at(2026, 9, 26, 6, 0), at(2026, 9, 26, 19, 0)])

    def test_day_only(self):
        self.assertEqual(resolve_vi_time("ngày mai", NOW), at(2026, 9, 26, 0, 0))
        self.assertEqual(resolve_vi_time("thứ bảy tuần này", NOW), at(2026, 9, 26, 0, 0))


class ArgumentValueTests(unittest.TestCase):  # 2910 audit: money phrasing for arg_normalizer
    def test_trailing_currency_and_implicit_one(self):
        cases = {"tám trăm ngàn đồng": 800000, "năm trăm nghìn VND": 500000, "hai triệu vnđ": 2000000,
                 "trăm nghìn": 100000, "triệu rưỡi": 1500000, "nghìn hai": 1200}
        for text, value in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_vi_number(text), value)
        self.assertIsNone(parse_vi_number("đồng"))
        self.assertIsNone(parse_vi_number("trăm"))

    def test_prompt_hint_finder_unchanged(self):
        # adapters trained on v3 hints must see the same hints: the finder still skips "trăm nghìn"
        self.assertEqual(find_vi_numbers("trăm nghìn"), [])


class ElapsedTests(unittest.TestCase):
    NOW = datetime(2026, 10, 31, 17, 5, tzinfo=timezone(timedelta(hours=7)))

    def test_since_until_now(self):
        cases = {"chạy từ bốn rưỡi đến giờ": 35, "từ 3 giờ chiều tới giờ": 125, "từ tám giờ sáng đến nay": 545,
                 "từ 9h đến bây giờ": 485, "từ 8 giờ kém 10 đến giờ": 555}
        for text, minutes in cases.items():
            with self.subTest(text=text):
                self.assertEqual(elapsed_minutes(text, self.NOW), minutes)

    def test_future_or_absent_is_none(self):
        self.assertIsNone(elapsed_minutes("từ sáu giờ tối đến giờ", self.NOW))
        self.assertIsNone(elapsed_minutes("bật đèn", self.NOW))


if __name__ == "__main__":
    unittest.main()
