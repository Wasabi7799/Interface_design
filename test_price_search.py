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
            if (isinstance(node, ast.FunctionDef) and node.name == "matches")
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
        self.ns = {"all_listings": lambda: self.rows}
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

    def test_filter_widgets_are_submitted_as_one_form(self):
        listing_list = next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "listing_list"
        )
        forms = [
            node for node in ast.walk(listing_list)
            if isinstance(node, ast.With)
            and any(
                isinstance(item.context_expr, ast.Call)
                and isinstance(item.context_expr.func, ast.Attribute)
                and item.context_expr.func.attr == "form"
                for item in node.items
            )
        ]
        self.assertTrue(any(
            {call.func.attr for call in ast.walk(form) if isinstance(call, ast.Call)
             and isinstance(call.func, ast.Attribute)}.issuperset(
                 {"text_input", "slider", "checkbox", "multiselect", "form_submit_button"}
             )
            for form in forms
        ))


if __name__ == "__main__":
    unittest.main()
