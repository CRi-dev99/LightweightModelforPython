import unittest

from python_tutor.adapters import REVIEW_KEYS, RuleBasedReviewer
from python_tutor.analysis import analyze_code


class RuleBasedReviewerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reviewer = RuleBasedReviewer()

    def review(self, code: str) -> dict[str, str]:
        return self.reviewer.review(code=code, question="Please review this.", analysis=analyze_code(code))

    def test_golden_syntax_error_response(self) -> None:
        review = self.review("for item in [1, 2]\n    print(item)")
        self.assertTrue(all(key in review for key in REVIEW_KEYS))
        self.assertIn("syntax", review["what_went_wrong"])
        self.assertIn("stops before running", review["why_it_happens"])
        self.assertIn("previous line", review["hint"])

    def test_golden_loop_boundary_response(self) -> None:
        code = "items = [1, 2, 3]\nfor i in range(len(items) + 1):\n    print(items[i])"
        review = self.review(code)
        self.assertIn("loop-boundary", review["what_went_wrong"])
        self.assertIn("off-by-one", review["why_it_happens"])
        self.assertIn("Print the index values", review["hint"])

    def test_golden_mutable_default_response(self) -> None:
        code = "def add_item(item, items=[]):\n    items.append(item)\n    return items"
        review = self.review(code)
        self.assertIn("mutable-default", review["what_went_wrong"])
        self.assertIn("Default argument values", review["why_it_happens"])
        self.assertNotIn("def add_item(item, items=[]):", review["improvement"])

    def test_correct_code_does_not_invent_error(self) -> None:
        review = self.review("def total(numbers):\n    return sum(numbers)\n")
        self.assertIn("do not see a definite error", review["what_went_wrong"])
        self.assertIn("edge case", review["hint"])

    def test_response_is_concise_and_encouraging(self) -> None:
        review = self.review("print(missing_name)")
        joined = " ".join(review.values())
        self.assertLess(len(joined.split()), 140)
        self.assertIn("Check", joined)


if __name__ == "__main__":
    unittest.main()
