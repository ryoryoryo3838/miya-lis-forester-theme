"""The journal's page. From the forest root: python3 forester-theme/scripts/test_daily.py"""
import re
import unittest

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
        out = self.mark("<p>前文</p><ul><li>%s</li><li><p>%s</p>\n<ul><li><p>12月.</p><ul><li><p>W53. 12月28日–1月3日</p><ul><li>%s</li><li>%s</li></ul></li></ul></li></ul></li></ul><p>後文</p>" % (
            link("KEEP", "納めたもの"), link("26", "絞る年"), link("270103", "270103"), link("261231", "261231")))
        self.assertEqual(decorate.plain(out), "Daily前文納めたもの書き出し2026年. 絞る年 [26]12月. W53. 12月28日–1月3日1月3日（日）.31日（木）.大晦日 & <夜>後文")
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


if __name__ == "__main__":
    unittest.main()
