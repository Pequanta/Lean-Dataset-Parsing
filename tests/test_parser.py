import unittest
from expr_engine import ExprFactory, ExprKind
from ast_parser import LeanASTParser


class TestLeanParser(unittest.TestCase):
    def setUp(self):
        self.factory = ExprFactory()
        self.parser = LeanASTParser(self.factory)

    def test_sharing_simple(self):
        # Create identical objects for 'Nat.add'
        e1 = self.parser.parse_expr({"kind": "const", "name": "Nat.add"})
        e2 = self.parser.parse_expr({"kind": "const", "name": "Nat.add"})
        
        self.assertIs(e1, e2)  # Pointer equality due to interning
        self.assertEqual(self.factory.stats()["total_nodes"], 1)

    def test_sharing_complex(self):
        expr_json = {
            "kind": "app",
            "fn": {"kind": "const", "name": "Nat.succ"},
            "arg": {"kind": "bvar", "index": 0}
        }
        e1 = self.parser.parse_expr(expr_json)
        e2 = self.parser.parse_expr(expr_json)
        
        self.assertIs(e1, e2)
        # Should have: const(Nat.succ), bvar(0), and app(...) = 3 nodes
        self.assertEqual(self.factory.stats()["total_nodes"], 3)

    def test_alpha_equivalence_concept(self):
        # In this implementation, lambda names are metadata, not part of the hash
        # If the body uses bound variables correctly, lambdas with different names but same structure share nodes
        l1 = self.parser.parse_expr({
            "kind": "lam",
            "binderName": "x",
            "type": {"kind": "const", "name": "Nat"},
            "body": {"kind": "bvar", "index": 0}
        })
        l2 = self.parser.parse_expr({
            "kind": "lam",
            "binderName": "y",
            "type": {"kind": "const", "name": "Nat"},
            "body": {"kind": "bvar", "index": 0}
        })
        # My implementation currently DOES consider binderName as metadata but the core identity is kind, value, children.
        # Let's check if they share.
        self.assertIs(l1, l2)

    def test_proof_state(self):
        state_json = {
            "goals": [{
                "type": {"kind": "const", "name": "True"},
                "hyps": [
                    {"name": "h1", "type": {"kind": "const", "name": "P"}}
                ]
            }]
        }
        parsed = self.parser.parse_state(state_json)
        self.assertEqual(len(parsed["goals"]), 1)
        self.assertEqual(parsed["goals"][0]["target"].value, ("True", ()))


if __name__ == "__main__":
    unittest.main()
