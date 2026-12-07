import unittest

import re
from pathlib import Path

from lens.i18n import FI, translate
from lens.report import to_markdown
from lens.inputs import InputError, parse_responses, read_csv, split_text
from lens.redact import name_variants, redact_all
from lens.verify import quote_found, verify


class RedactTest(unittest.TestCase):
    def test_removes_contact_details_and_ids(self):
        r = redact_all([
            "Mail me at anna.k@example.edu or call 040 123 4567.",
            "My student number is 2412345, see https://moodle.example.fi/x",
        ])
        self.assertEqual(r.texts[0], "Mail me at [EMAIL] or call [PHONE].")
        self.assertEqual(r.texts[1], "My student number is [NUMBER], see [LINK]")
        self.assertEqual(r.total, 4)

    def test_short_numbers_are_kept(self):
        r = redact_all(["Weeks 3-5 were hard, the 2024 slides were outdated."])
        self.assertEqual(r.total, 0)

    def test_names_with_finnish_inflections(self):
        r = redact_all(
            ["Laura Mäkinen was great. Kysyin Mäkiseltä ja Lauralta. Matin labrat olivat hyviä."],
            names=["Laura Mäkinen", "Matti"],
        )
        self.assertEqual(r.texts[0], "[NAME] [NAME] was great. Kysyin [NAME] ja [NAME]. [NAME] labrat olivat hyviä.")
        self.assertEqual(r.counts["name"], 5)

    def test_name_variants(self):
        self.assertEqual(name_variants("Mäkinen"), {"Mäkinen", "Mäkis"})
        self.assertEqual(name_variants("Matti"), {"Matti", "Mati"})
        self.assertEqual(name_variants("Jussi"), {"Jussi"})


class InputTest(unittest.TestCase):
    def test_one_response_per_line(self):
        self.assertEqual(split_text("a\nb\n\n"), ["a", "b"])

    def test_paragraphs_when_blank_lines(self):
        self.assertEqual(split_text("first line\ncontinues\n\nsecond"), ["first line continues", "second"])

    def test_csv_picks_feedback_column(self):
        content = "id;grade;Open feedback\n1;4;Great labs\n2;3;Too fast\n"
        self.assertEqual(read_csv(content), ["Great labs", "Too fast"])

    def test_csv_id_column_is_not_mistaken_for_feedback(self):
        content = "response_id;overall_grade;open_feedback\n1;4;The labs were great and I learned a lot\n2;2;Too fast in week six\n"
        self.assertEqual(read_csv(content), ["The labs were great and I learned a lot", "Too fast in week six"])

    def test_too_few_responses(self):
        with self.assertRaises(InputError):
            parse_responses(text="only one")


class VerifyTest(unittest.TestCase):
    responses = [
        "The weekly labs were the best part of the course.",
        "Weeks 3-5 went way too fast.",
        "Moodle was a mess and links were broken.",
    ]

    def test_quote_matching_is_exact_but_tolerant_to_case_and_quotes(self):
        corpus = [r.lower() for r in self.responses]
        self.assertTrue(quote_found("Weeks 3-5 went WAY too fast", corpus))
        self.assertTrue(quote_found("Moodle was a mess … links were broken", corpus))
        self.assertFalse(quote_found("Moodle was perfect", corpus))
        # Fragments must come from the same response.
        self.assertFalse(quote_found("weekly labs ... links were broken", corpus))

    def test_verify_counts_and_flags(self):
        analysis = {
            "summary": "",
            "response_sentiments": [
                {"id": 1, "sentiment": "positive"},
                {"id": 2, "sentiment": "negative"},
                {"id": 2, "sentiment": "positive"},  # duplicate, ignored
                {"id": 9, "sentiment": "negative"},  # out of range, ignored
            ],
            "themes": [
                {"title": "Pace", "explanation": "", "sentiment": "negative",
                 "response_ids": [2, 7], "quotes": ["went way too fast", "invented quote"]},
            ],
            "actions": [], "keep_doing": [], "minority_signals": [], "caveats": [],
        }
        result = verify(analysis, self.responses)
        self.assertEqual(result["sentiment"], {"positive": 1, "mixed": 0, "neutral": 0, "negative": 1})
        self.assertEqual(result["themes"][0]["response_ids"], [2])
        self.assertEqual(result["checks"]["invalid_ids"], 1)
        self.assertEqual(result["checks"]["quotes_verified"], 1)
        self.assertEqual([q["verified"] for q in result["themes"][0]["quotes"]], [True, False])


class Workspace(unittest.TestCase):
    def setUp(self):
        import app
        self.app = app
        self.client = app.app.test_client()

    def test_catalogue_statuses_and_sample_course(self):
        with self.app.app.test_request_context("/"):
            catalogue = self.app.load_catalogue("en")
        self.assertEqual(sum(catalogue["counts"].values()), len(catalogue["courses"]))
        sample = catalogue["courses"][0]
        self.assertTrue(sample["sample"])
        self.assertEqual(sample["responses"], 36)

    def test_filter_and_course_selection(self):
        page = self.client.get("/?lang=en&filter=open").get_data(as_text=True)
        self.assertIn("Introduction to Databases", page)
        self.assertNotIn("Data Structures and Algorithms", page)
        page = self.client.get("/?lang=en&course=FL00AB15-3001").get_data(as_text=True)
        self.assertIn("This is a mock course", page)
        page = self.client.get("/?lang=en&course=FL00AA20-3002").get_data(as_text=True)
        self.assertIn("/samples/oop_feedback.csv", page)
        with self.client.get("/samples/oop_feedback.csv") as download:
            self.assertEqual(download.status_code, 200)
        self.assertEqual(self.client.get("/?lang=fi&course=unknown").status_code, 200)

    def test_saved_analysis_is_served_without_an_api_call(self):
        # The sample is answered from the saved file even when the key is missing.
        import json
        data = {"text": self.app.sample_text(), "course": self.app.SAMPLE_COURSES["en"],
                "names": self.app.SAMPLE_NAMES, "language": "English"}
        stream = self.client.post("/analyze", data=data, headers={"Accept": "application/x-ndjson"})
        events = [json.loads(line) for line in stream.get_data(as_text=True).splitlines()]
        self.assertEqual([e["stage"] for e in events], ["protected", "saved", "verifying", "done"])
        self.assertEqual(events[0]["responses"], 36)
        self.assertIn("In one sentence", events[-1]["html"])

    def test_stream_reports_input_errors(self):
        import json
        stream = self.client.post("/analyze", data={"text": "one\ntwo"}, headers={"Accept": "application/x-ndjson"})
        events = [json.loads(line) for line in stream.get_data(as_text=True).splitlines()]
        self.assertEqual(events[-1]["stage"], "error")

    def test_limits_on_new_api_calls(self):
        self.app._calls.clear()
        for _ in range(self.app.LIMIT_PER_HOUR):
            self.app.check_limits("203.0.113.5")
        with self.assertRaises(self.app.AnalysisError):
            self.app.check_limits("203.0.113.5")
        self.app.check_limits("203.0.113.6")
        self.app._calls.clear()

    def test_about_page_in_both_languages(self):
        self.assertIn("How this was built", self.client.get("/about?lang=en").get_data(as_text=True))
        self.assertIn("Miten tämä rakennettiin", self.client.get("/about?lang=fi").get_data(as_text=True))


class Translations(unittest.TestCase):
    def test_every_template_text_has_a_finnish_translation(self):
        root = Path(__file__).parent.parent
        sources = [p.read_text(encoding="utf-8") for p in (root / "templates").glob("*.html")]
        sources.append((root / "lens" / "report.py").read_text(encoding="utf-8"))
        texts = set()
        for source in sources:
            texts.update(re.findall(r"""\bt\(\s*"([^"]+)\"""", source))
            texts.update(re.findall(r"""\bt\(\s*'([^']+)'""", source))
        self.assertGreater(len(texts), 80)
        self.assertEqual(sorted(text for text in texts if text not in FI), [])

    def test_translate_fills_values_and_falls_back_to_english(self):
        self.assertEqual(translate("fi", "{n} responses", n=3), "3 vastausta")
        self.assertEqual(translate("en", "{n} responses", n=3), "3 responses")
        self.assertEqual(translate("fi", "Not translated"), "Not translated")
        self.assertEqual(translate("fi", "Add at least 3 feedback responses."), "Lisää vähintään 3 palautevastausta.")

    def test_markdown_report_in_finnish(self):
        analysis = {"summary": "S", "themes": [], "actions": [], "keep_doing": [], "minority_signals": [],
                    "caveats": [], "response_sentiments": []}
        result = verify(analysis, ["a", "b", "c"])
        meta = {"course": "", "date": "2026-12-07", "model": "m", "redactions": 0}
        text = to_markdown(result, meta, lambda s, **v: translate("fi", s, **v))
        self.assertIn("# Palautteen yhteenveto: kurssi", text)
        self.assertNotIn("Summary", text)


if __name__ == "__main__":
    unittest.main()
