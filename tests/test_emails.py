import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build  # noqa: E402
from check import SIZE_LIMIT, check, valid_link  # noqa: E402

DATA = json.loads((ROOT / "data" / "sample.json").read_text(encoding="utf-8"))
GOOD = '<div style="mso-hide:all">preheader</div>'


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.files = build.build(out=cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_four_emails_pass_every_check(self):
        self.assertEqual(len(self.files), 4)
        for file in self.files:
            with self.subTest(file.name):
                self.assertEqual(check(file.read_text(encoding="utf-8"), self.out), [])

    def test_plain_text_versions(self):
        for file in self.files:
            text = file.with_suffix(".txt").read_text(encoding="utf-8")
            with self.subTest(file.name):
                self.assertTrue(text.startswith("Subject: "))
                self.assertIn("https://example.com/", text)
                self.assertNotRegex(text, r"<\w|\{\{|&amp;")

    def test_outlook_button_present(self):
        for file in self.files:
            self.assertIn("v:roundrect", file.read_text(encoding="utf-8"), file.name)


class Merge(unittest.TestCase):
    def test_values_are_escaped(self):
        self.assertEqual(build.merge("{{a}}", {"a": '<b>"&'}), "&lt;b&gt;&quot;&amp;")

    def test_fallback_when_missing_or_empty(self):
        for data in ({}, {"first_name": ""}, {"first_name": None}):
            self.assertEqual(build.merge("Hi {{first_name|there}}", data), "Hi there")

    def test_missing_without_fallback_fails(self):
        with self.assertRaises(build.MissingField):
            build.merge("{{order_number}}", {})

    def test_values_are_not_expanded_again(self):
        data = {"rows": [{"n": "{{secret}}"}], "secret": "x"}
        self.assertEqual(build.merge("{{#each rows}}{{n}}{{/each}}", data), "{{secret}}")

    def test_hostile_name_in_a_real_template(self):
        template = ROOT / "src" / "templates" / "welcome.html"
        markup = build.render(template, {**DATA, "first_name": "<script>alert(1)</script>"})
        self.assertNotIn("<script>", markup)
        self.assertIn("&lt;script&gt;", markup)


class Checker(unittest.TestCase):
    """Each rule is shown to fail on bad input."""

    def problems(self, extra):
        return " | ".join(check(GOOD + extra, ROOT))

    def test_clean_input(self):
        self.assertEqual(self.problems('<a href="https://example.com/">x</a>'), "")

    def test_bad_input(self):
        cases = {
            '<img src="https://example.com/a.png">': "missing alt text",
            '<img src="nope.png" alt="x">': "missing image",
            "{{first_name}}": "unfilled merge field",
            "x" * SIZE_LIMIT: "too large",
            '<a href="#">x</a>': "bad link",
            '<a href="http://example.com">x</a>': "bad link",
            '<!--[if mso]><v:roundrect href="">x</v:roundrect><![endif]-->': "bad Outlook button",
            '<script src="https://example.com/a.js"></script>': "script tag",
            '<table role="presentation" width="700"></table>': "width 700",
            '<div style="max-width:640px"></div>': "style width 640px",
            "<table></table>": "without role",
        }
        for markup, expected in cases.items():
            with self.subTest(expected):
                self.assertIn(expected, self.problems(markup))

    def test_link_formats(self):
        self.assertTrue(valid_link("mailto:hello@example.com"))
        self.assertFalse(valid_link("javascript:alert(1)"))


if __name__ == "__main__":
    unittest.main()
