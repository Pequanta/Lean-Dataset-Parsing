import unittest
from expr_engine import ExprFactory
from string_parser import LeanStringParser
from ast_parser import LeanASTParser


class TestStringParser(unittest.TestCase):
    def setUp(self):
        self.factory = ExprFactory()
        self.parser = LeanStringParser(self.factory)

    def test_simple_expression(self):
        e1 = self.parser.parse_expr("x + y")
        e2 = self.parser.parse_expr("x + y")
        self.assertIs(e1, e2)
        # Standard left-assoc for 'x + y' (3 terms): ((+ x) y)
        # Constants: +, x, y (3)
        # Apps: (+ x), ((+ x) y) (2)
        # Total: 5
        self.assertEqual(self.factory.stats()["total_nodes"], 5)

    def test_parentheses(self):
        e1 = self.parser.parse_expr("(a + b) * c")
        e2 = self.parser.parse_expr("(a + b) * c")
        self.assertIs(e1, e2)

    def test_state_parsing(self):
        state = "x y : Nat\nh : x = y\n⊢ x + 0 = y"
        parsed = self.parser.parse_state(state)
        self.assertEqual(len(parsed["goals"]), 1)
        goal = parsed["goals"][0]
        self.assertEqual(len(goal["hyps"]), 3) # x : Nat, y : Nat, h : x = y
        self.assertIn("x", [h["name"] for h in goal["hyps"]])
        self.assertEqual(goal["target"].kind.name, "APP")

    def test_complex_symbols(self):
        state = "C : Type\n⊢ e.invFunIdAssoc F = G"
        parsed = self.parser.parse_state(state)
        self.assertIsNotNone(parsed["goals"][0]["target"])


class TestIntegratedParser(unittest.TestCase):
    def setUp(self):
        self.factory = ExprFactory()
        self.parser = LeanASTParser(self.factory)

    def test_string_dispatch(self):
        # Passing a string to the unified parser
        e1 = self.parser.parse_expr("a ≫ b")
        self.assertEqual(e1.kind.name, "APP")


if __name__ == "__main__":
    unittest.main()
