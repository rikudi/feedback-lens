import unittest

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


if __name__ == "__main__":
    unittest.main()
