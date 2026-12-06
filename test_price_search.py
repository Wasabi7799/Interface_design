"""Focused tests for listing price bounds without starting Streamlit."""
import ast
from pathlib import Path
import unittest


class PriceSearchTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse(Path(__file__).with_name("app.py").read_text(encoding="utf-8"))
        names = {"PRICE_SLIDER_MIN", "PRICE_SLIDER_MAX", "PRICE_SLIDER_STEP"}
        selected = [
            node for node in tree.body
            if (isinstance(node, ast.FunctionDef) and node.name in {"matches", "cached_remote_listings"})
            or (
                isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id in names for target in node.targets)
            )
        ]
        self.rows = [
            {"category": "housing", "sub": "rooms", "district": "中正區",
             "title": "low", "description": "", "price": 1_000},
            {"category": "housing", "sub": "rooms", "district": "中正區",
             "title": "boundary", "description": "", "price": 5_000},
            {"category": "housing", "sub": "rooms", "district": "中正區",
             "title": "above", "description": "", "price": 5_001},
            {"category": "housing", "sub": "rooms", "district": "中正區",
             "title": "negotiable", "description": "", "price": None},
        ]
        self.fetch_count = 0

        def fetch(**filters):
            self.fetch_count += 1
            return list(self.rows)

        from types import SimpleNamespace
        self.state = {}
        self.ns = {
            "all_listings": lambda: self.rows,
            "remote_listings": fetch,
            "st": SimpleNamespace(session_state=self.state),
        }
        exec(compile(ast.Module(body=selected, type_ignores=[]), "app.py", "exec"), self.ns)
        self.tree = tree

    def test_slider_can_reach_20000_exactly(self):
        minimum = self.ns["PRICE_SLIDER_MIN"]
        maximum = self.ns["PRICE_SLIDER_MAX"]
        step = self.ns["PRICE_SLIDER_STEP"]
        self.assertEqual(maximum, 20_000)
        self.assertEqual((maximum - minimum) % step, 0)

    def test_max_price_includes_boundary_and_excludes_higher_and_unpriced(self):
        rows = self.ns["matches"](low=0, high=5_000)
        self.assertEqual([row["title"] for row in rows], ["low", "boundary"])

    def test_minimum_and_maximum_both_apply(self):
        rows = self.ns["matches"](low=2_000, high=5_000)
        self.assertEqual([row["title"] for row in rows], ["boundary"])

    def test_filter_edits_reuse_results_until_search_is_submitted(self):
        cache = self.ns["cached_remote_listings"]
        first = cache(("housing", None, 0), high=None)
        second = cache(("housing", None, 0), high=None)
        self.assertEqual(first, second)
        self.assertEqual(self.fetch_count, 1)

        # The submit action advances the search version and requests fresh results.
        cache(("housing", None, 1), high=5_000)
        self.assertEqual(self.fetch_count, 2)

    def test_filter_widgets_remain_live_and_search_uses_a_button(self):
        listing_list = next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "listing_list"
        )
        calls = [call for call in ast.walk(listing_list) if isinstance(call, ast.Call)
                 and isinstance(call.func, ast.Attribute)]
        self.assertIn("checkbox", [call.func.attr for call in calls])
        self.assertFalse(any(call.func.attr == "form" for call in calls))
        self.assertTrue(any(
            call.func.attr == "button"
            and any(keyword.arg == "key" and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value == "filter_submit" for keyword in call.keywords)
            for call in calls
        ))


if __name__ == "__main__":
    unittest.main()
