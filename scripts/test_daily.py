"""The journal's page. From the forest root: python3 forester-theme/scripts/test_daily.py"""
import os
import re
import tempfile
import unittest
from datetime import date, timedelta
from unittest import mock

import decorate

HEADER = '<section data-taxon="daily" class="block"><header><h1>Daily</h1></header><div\nclass="mainmatter">'


def link(entry, text):
    return '<span\nclass="link local"><a\nhref="/%s">%s</a></span>' % (entry, text)


class Daily(unittest.TestCase):
    def setUp(self):
        decorate.JOURNAL.__init__()
        for entry, kind, title in (("26", "year", "絞る年"), ("261231", "day", ""), ("270103", "day", "")):
            decorate.JOURNAL.notes[entry] = {"kind": kind, "week": None, "title": title}
        decorate.JOURNAL.openings.update({"261231": "大晦日 & <夜>", "KEEP": "書き出し"})

    def mark(self, body):
        return decorate.mark_daily(HEADER + body + "</div></section><footer></footer>")

    def test_order_and_depth_are_the_lists(self):
        out = self.mark("<p>前文</p><ul><li>%s</li><li><p>%s</p>\n<ul><li><p>12月.</p><ul><li><p>W53. 12月28日–31日</p><ul><li>%s</li><li>%s</li></ul></li></ul></li></ul></li></ul><p>後文</p>" % (
            link("KEEP", "納めたもの"), link("26", "絞る年"), link("270103", "270103"), link("261231", "261231")))
        self.assertEqual(decorate.plain(out), "Daily前文納めたもの書き出し2026年. 絞る年 [26]12月. W53. 12月28日–31日1月3日（日）.31日（木）.大晦日 & <夜>後文")
        self.assertEqual(re.findall(r'<(?:ul|section) class="(daily-\w+)"|(</(?:ul|section)>)', out),
                         [("daily-days", ""), ("", "</ul>"), ("daily-year", ""), ("daily-months", ""), ("daily-weeks", ""), ("daily-days", "")]
                         + [("", "</ul>")] * 3 + [("", "</section>")] * 2)
        self.assertIn('<a class="slug" href="/26/">[26]</a>', out)
        self.assertIn("大晦日 &amp; &lt;夜&gt;", out)

    def test_words_twice_and_an_alias(self):
        out = self.mark("<ul><li>旅<ul><li>%s</li></ul></li><li>%s</li><li>%s</li></ul>" % (
            link("261231", "大晦日"), link("KEEP", "別名"), link("KEEP", "別名")))
        self.assertEqual(out.count('<span class="daily-title">別名</span>'), 2)
        self.assertIn('<span class="daily-day">旅</span><ul class="daily-days"><li><a class="daily-link" href="/261231/">', out)
        self.assertIn("12月31日（木）</time>.</span> 大晦日</span>", out)

    def test_other_pages_and_sections_keep_their_lists(self):
        plain = '<section data-taxon="weekly" class="block"><header></header><ul><li>a</li></ul></section>'
        self.assertEqual(decorate.mark_daily(plain), plain)
        out = self.mark('<p>x</p><section class="block"><ul><li>a</li></ul></section>')
        self.assertIn("<ul><li>a</li></ul>", out)
        self.assertNotIn('class="daily"', out)

    def test_a_week_around_january_1_is_two_each_in_its_own_year(self):
        names, day = {}, date(2020, 1, 1)
        while day.year < 2040:
            week = decorate.week_of(day)
            self.assertEqual((week.year, decorate.week_days(week)[day.weekday()]), (day.year, day))
            self.assertEqual(names.setdefault(decorate.week_id(week), week), week)
            iso = day.isocalendar()
            if iso[0] == day.year:
                self.assertEqual(decorate.week_number(week), iso[1])
            day += timedelta(1)
        for day, name in (("2024-12-29", "24W52"), ("2024-12-30", "24W53"), ("2024-12-31", "24W53"), ("2025-01-01", "25W01"), ("2025-01-06", "25W02"),
                          ("2025-12-28", "25W52"), ("2025-12-29", "25W53"), ("2026-01-01", "26W01"), ("2026-01-05", "26W02"),
                          ("2026-12-27", "26W52"), ("2026-12-31", "26W53"), ("2027-01-01", "27W00"), ("2027-01-03", "27W00"), ("2027-01-04", "27W01"),
                          ("2028-12-31", "28W52"), ("2029-01-01", "29W01"), ("2029-12-31", "29W53"), ("2033-12-31", "33W52"), ("2034-01-01", "34W00"), ("2034-01-02", "34W01")):
            self.assertEqual(decorate.week_id(decorate.week_of(date.fromisoformat(day))), name, day)

    def test_the_calendar_splits_the_week_around_january_1(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.multiple(decorate, site_dir=root, output=os.path.join(root, "output")):
            entries = {"261231": "Dates", "270101": "Dates", "27W00": "Weekly", "270104": "Dates", "26W53": "Weekly", "24W53": "Weekly", "26W00": "Weekly", "27W53": "Weekly"}
            os.mkdir(os.path.join(root, "trees"))
            for entry, taxon in entries.items():
                with open(os.path.join(root, "trees", entry + ".tree"), "w") as tree:
                    tree.write("\\taxon{%s}" % taxon)
                os.makedirs(os.path.join(root, "output", entry))
                with open(os.path.join(root, "output", entry, "index.html"), "w") as page:
                    page.write("<title>%s</title>" % entry)
            decorate.gather_journal(set(entries))
            calendar = decorate.daily_calendar("270101")
        self.assertEqual(sorted(set(entries) - set(decorate.JOURNAL.notes)), ["26W00", "27W53"])
        self.assertEqual({y: {m: len(weeks) for m, weeks in months.items()} for y, months in decorate.JOURNAL.tree.items()}, {2024: {12: 1}, 2026: {12: 1}, 2027: {1: 2}})
        rows = [[decorate.plain(cell) for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row)] for row in re.findall(r"<tr><th scope=\"row\">.*?</tr>", calendar)]
        self.assertEqual(rows, [["W00.", "", "", "", "", "1", "·", "·"], ["W01.", "4"] + ["·"] * 6,
                                ["W53.", "·", "·", "·", "31", "", "", ""], ["W53.", "·", "·"] + [""] * 5])
        self.assertEqual(re.findall(r"<details open><summary>.*?</summary>", calendar).__len__(), 2)


if __name__ == "__main__":
    unittest.main()
