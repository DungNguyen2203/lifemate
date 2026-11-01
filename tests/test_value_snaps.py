"""R1 value snaps (31/10 audit): deterministic repairs of write arguments from the utterance only.

Sentences are the real fold cases (train IDs in comments); the expected values are what the SDK gold
holds. Guards come from the audit's skeptics: each "never" case below is a gold sample that a looser
rule would have broken.
"""
import unittest
from datetime import datetime

from lifemate.arg_normalizer import snap_values
from lifemate.vi_itn import explicit_days, find_spoken_emails, interval_minutes

WRITE = lambda name, **props: {"name": name, "kind": "write",  # noqa: E731
                               "parameters": {"type": "object", "properties": props}}
READ = lambda name, **props: {"name": name, "kind": "read",  # noqa: E731
                              "parameters": {"type": "object", "properties": props}}
ALL = frozenset({"date", "minutes", "free_text", "email", "clock"})


def snap(tool, args, text, now, sources="[]", texts=(), enabled=ALL):
    return snap_values(tool, args, utterance=text, texts=list(texts), sources=sources, current_time=now,
                       enabled=enabled)


class DateSnapTests(unittest.TestCase):
    EVENT = WRITE("calendar.create_event", title={"type": "string"}, start={"type": "string"}, end={"type": "string"})

    def test_weekday_next_week_fixes_the_date_and_shifts_end(self):  # train_0633
        args, events = snap(self.EVENT, {"title": "Họp", "start": "2026-10-07T15:00:00+07:00",
                                          "end": "2026-10-07T16:00:00+07:00"},
                            "Nhóm Thiết kế em ạ, ba giờ chiều thứ ba tuần sau.", "2026-10-01T09:00:00+07:00")
        self.assertEqual((args["start"], args["end"]), ("2026-10-06T15:00:00+07:00", "2026-10-06T16:00:00+07:00"))
        self.assertIn("date_snapped", events)

    def test_reminder_without_format_and_tomorrow(self):  # train_1568, train_1624
        reminder = WRITE("reminders.create", content={"type": "string"}, time={"type": "string"})
        args, _ = snap(reminder, {"content": "x", "time": "2026-11-24T19:00:00+07:00"},
                       "rồi nhắc chị bảy giờ tối thứ ba tuần sau ghé thư viện lấy sách.", "2026-11-13T07:25:00+07:00")
        self.assertEqual(args["time"], "2026-11-17T19:00:00+07:00")
        lesson = WRITE("learning.schedule_lesson", course_id={"type": "string"}, time={"type": "string"})
        args, _ = snap(lesson, {"course_id": "c", "time": "2026-10-16T19:30:00+07:00"},
                       "Tối mai bảy rưỡi book giùm cô buổi tiếng Anh", "2026-10-14T09:15:00+07:00")
        self.assertEqual(args["time"], "2026-10-15T19:30:00+07:00")

    def test_never_with_two_days_or_a_conflicting_explicit_date(self):
        two = [{"title": "Học nhóm", "start": "2026-11-28T15:30:00+07:00"}]  # train_1064: mai + thứ bảy, both right
        args, events = snap(self.EVENT, two[0], "Mai với thứ bảy, ba rưỡi chiều, em học nhóm ở Cao Nguyên.",
                            "2026-11-26T06:40:00+07:00")
        self.assertEqual((args, events), (two[0], []))
        task = WRITE("tasks.add", title={"type": "string"}, due={"type": "string"})  # train_0701: chủ nhật 11/10
        right = {"title": "t", "due": "2026-10-11T20:00:00+07:00"}
        args, events = snap(task, right, "hẹn tám giờ tối chủ nhật, mười một tháng mười.", "2026-10-01T09:00:00+07:00")
        self.assertEqual((args, events), (right, []))

    def test_never_with_a_relative_day_or_an_ambiguous_two_digit_day(self):  # gold replay: 0828, 0697, 0717
        reminder = WRITE("reminders.create", content={"type": "string"}, time={"type": "string"})
        right = {"content": "x", "time": "2026-10-08T18:00:00+07:00"}
        text = "thứ sáu này hẹn bưu điện lấy gói hàng giúp mình nha. Với cả sáu giờ chiều hôm trước nhắc mình"
        self.assertEqual(snap(reminder, right, text, "2026-10-01T09:00:00+07:00")[0], right)
        day24 = {"title": "ca", "start": "2026-10-24T08:00:00+07:00"}
        self.assertEqual(snap(self.EVENT, day24, "Lấy ca tám giờ sáng hôm hai tư nhé.", "2026-10-01T09:00:00+07:00")[0],
                         day24)

    def test_never_on_reads_or_without_an_explicit_day_or_a_different_clock(self):
        read = READ("calendar.list_events", start={"type": "string"})
        args, _ = snap(read, {"start": "2026-10-07T15:00:00+07:00"}, "ba giờ chiều thứ ba tuần sau",
                       "2026-10-01T09:00:00+07:00")
        self.assertEqual(args["start"], "2026-10-07T15:00:00+07:00")
        no_day = {"title": "x", "start": "2026-10-02T16:00:00+07:00"}
        self.assertEqual(snap(self.EVENT, no_day, "bốn giờ chiều họp nhé", "2026-10-01T09:00:00+07:00")[0], no_day)
        other_clock = {"title": "x", "start": "2026-10-07T09:00:00+07:00"}
        self.assertEqual(snap(self.EVENT, other_clock, "ba giờ chiều thứ ba tuần sau", "2026-10-01T09:00:00+07:00")[0],
                         other_clock)

    def test_explicit_days(self):
        now = datetime.fromisoformat("2026-10-01T09:00:00+07:00")
        self.assertEqual(explicit_days("tám giờ tối chủ nhật, mười một tháng mười", now),
                         {datetime(2026, 10, 4).date(), datetime(2026, 10, 11).date()})
        self.assertEqual(explicit_days("hạn năm giờ chiều thứ tư mùng bảy nha", now), {datetime(2026, 10, 7).date()})
        self.assertEqual(explicit_days("bốn giờ chiều họp nhé", now), set())


class MinutesSnapTests(unittest.TestCase):
    LOG = WRITE("learning.log_progress", course_id={"type": "string"}, minutes={"type": "integer"})

    def test_interval_minutes(self):  # train_1621, train_1643, train_1675
        self.assertEqual(interval_minutes("khoá liền nối giọng London, từ hai rưỡi đến ba giờ mười lăm chiều, em ghi"), 45)
        self.assertEqual(interval_minutes("học tiếng Nhật từ chín giờ tới mười giờ kém mười lăm, ghi tiến độ"), 45)
        self.assertEqual(interval_minutes("lớp nhiếp ảnh bên Edura từ bảy rưỡi tới tám giờ mười, ghi vô tiến độ"), 40)
        self.assertIsNone(interval_minutes("xem đường từ nhà tới công ty"))
        self.assertIsNone(interval_minutes("từ giờ tới tối nhắc anh"))
        self.assertIsNone(interval_minutes("từ hai giờ đến ba giờ, rồi từ năm giờ đến sáu giờ"))  # two spans

    def test_minutes_param_takes_the_interval(self):
        args, events = snap(self.LOG, {"course_id": "c", "minutes": 70},
                            "Tối ni cô học online lớp nhiếp ảnh bên Edura từ bảy rưỡi tới tám giờ mười, ghi vô tiến độ",
                            "2026-10-13T20:50:00+07:00")
        self.assertEqual((args["minutes"], events), (40, ["minutes_snapped"]))

    def test_never_when_minutes_are_said_outright(self):
        said = {"course_id": "c", "minutes": 30}
        text = "đi bộ ba mươi phút từ sáu giờ đến bảy giờ"
        self.assertEqual(snap(self.LOG, said, text, "2026-10-13T20:50:00+07:00")[0], said)


class FreeTextSnapTests(unittest.TestCase):
    POINTS = READ("loyalty.get_points", program={"type": "string"})

    def test_whitespace_folded_span_is_restored(self):  # train_1208
        args, events = snap(self.POINTS, {"program": "Cine Việt"},
                            "Em xem hộ anh điểm Cao Nguyên, à thôi, điểm CineViệt ấy", "2026-10-23T13:00:00+07:00")
        self.assertEqual((args["program"], events), ("CineViệt", ["text_snapped"]))

    def test_never_on_case_only_differences_or_verbatim_or_sourced_values(self):
        search = READ("contacts.search", query={"type": "string"})
        for value, text, sources in (("Sếp Dũng", "thì gọi sếp Dũng báo anh", "[]"),  # train_1354
                                     ("Jules Verne", "giữ cuốn khác cùng tác giả", '[{"author": "Jules Verne"}]'),
                                     ("CineViệt", "điểm CineViệt ấy", "[]")):
            self.assertEqual(snap(search, {"query": value}, text, "2026-10-23T13:00:00+07:00", sources=sources)[0],
                             {"query": value})


class EmailSnapTests(unittest.TestCase):
    DRAFT = WRITE("email.create_draft", to={"type": "array", "items": {"type": "string"}},
                  subject={"type": "string", "x-match": "fuzzy"}, body={"type": "string", "x-match": "fuzzy"})

    def test_spoken_emails(self):  # train_0448, train_0675, train_0744
        self.assertEqual(find_spoken_emails("soạn sẵn một thư nháp gửi family a còng example chấm test, báo là"),
                         ["family@example.test"])
        self.assertEqual(find_spoken_emails("email nháp gửi team chấm data a còng example chấm test, báo là"),
                         ["team.data@example.test"])
        self.assertEqual(find_spoken_emails("thư gửi nhom22 a còng example chấm test, tiêu đề"), ["nhom22@example.test"])
        self.assertEqual(find_spoken_emails("gửi mai chấm anh mười bốn a còng example chấm test nhé"),
                         ["mai.anh14@example.test"])
        self.assertEqual(find_spoken_emails("gửi chị Lan giúp em"), [])

    def test_unsourced_recipient_is_replaced(self):
        args, events = snap(self.DRAFT, {"to": ["c_02@example.test"], "subject": "s", "body": "b"},
                            "rồi soạn sẵn một thư nháp gửi family a còng example chấm test, báo là",
                            "2026-09-24T09:00:00+07:00")
        self.assertEqual((args["to"], events), (["family@example.test"], ["email_snapped"]))

    def test_never_replaces_an_address_from_a_tool_result(self):
        sourced = {"to": ["lan@example.test"], "subject": "s", "body": "b"}
        args, _ = snap(self.DRAFT, sourced, "gửi family a còng example chấm test", "2026-09-24T09:00:00+07:00",
                       sources='[{"email": "lan@example.test"}]')
        self.assertEqual(args, sourced)

    def test_disabled_snaps_change_nothing(self):
        args = {"to": ["c_02@example.test"], "subject": "s", "body": "b"}
        self.assertEqual(snap(self.DRAFT, args, "gửi family a còng example chấm test", "2026-09-24T09:00:00+07:00",
                              enabled=frozenset())[0], args)


class ClockSnapTests(unittest.TestCase):  # #204: fold 8131 train_0724, train_0781 (22:00/22:30 written as 20:00/20:30)
    RULE = WRITE("home_automation.create_rule", title={"type": "string"}, time={"type": "string"})
    EVENT = WRITE("calendar.create_event", title={"type": "string"}, start={"type": "string"}, end={"type": "string"})

    def test_the_one_said_clock_fixes_a_wrong_hour(self):
        args, events = snap(self.RULE, {"title": "Tắt bình nóng lạnh lúc 20:30", "time": "20:30"},
                            "Nếu quá mười tám số thì cài cho anh tự tắt bình nóng lạnh lúc mười giờ rưỡi tối mỗi ngày nha.",
                            "2026-10-05T09:00:00+07:00")
        self.assertEqual((args["time"], events), ("22:30", ["clock_snapped"]))
        args, _ = snap(self.EVENT, {"title": "x", "start": "2026-10-02T20:00:00+07:00"},
                       "Lấy số của hôm qua đi em, quá mười bốn số thì cài luôn như anh dặn.", "2026-10-01T09:00:00+07:00",
                       texts=["cài cho nó tự tắt lúc mười giờ tối nhé."])  # the clock was said in an earlier turn
        self.assertEqual(args["start"], "2026-10-02T22:00:00+07:00")

    def test_never_when_the_clock_may_be_computed_or_is_ambiguous(self):
        cases = [  # (args, utterance): each is a train gold value that a looser rule changed
            ({"title": "x", "start": "2026-10-31T08:00:00+07:00"},
             "Sáng nay lịch chị trống thì xếp đi chợ lúc tám giờ, không thì ba giờ chiều."),  # train_0975
            ({"title": "x", "start": "2026-11-19T10:00:00+07:00"},
             "Cái lịch đá bóng chín giờ mai cho lùi lại thêm một tiếng nhé."),  # offset word: computed
            ({"title": "x", "start": "2026-10-02T14:00:00+07:00", "end": "2026-10-02T15:00:00+07:00"},
             "ca mới bắt đầu lúc hai giờ chiều mai"),  # end = start + duration, never snapped
            ({"title": "x", "start": "2026-10-02T14:30:00+07:00"}, "lúc hai giờ chiều mai"),  # other minute
        ]
        for args, text in cases:
            with self.subTest(text=text):
                self.assertEqual(snap(self.EVENT, args, text, "2026-10-01T09:00:00+07:00")[0], args)
        reader = READ("calendar.list_events", start={"type": "string"})
        args = {"start": "2026-10-02T20:00:00+07:00"}
        self.assertEqual(snap(reader, args, "lúc mười giờ tối mai", "2026-10-01T09:00:00+07:00")[0], args)


if __name__ == "__main__":
    unittest.main()
