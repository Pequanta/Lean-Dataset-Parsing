import unittest
from expr_engine import ExprFactory
from ast_parser import LeanASTParser

# Note: This test works with generic objects/dicts if Dojo is not yet fully loaded
# but tests the logic of the refactored LeanASTParser
class TestLeanDojoIntegration(unittest.TestCase):
    def setUp(self):
        self.factory = ExprFactory()
        self.parser = LeanASTParser(self.factory)

    def test_mock_expr_parsing(self):
        # Simulated lean_dojo.request.Expr object (using a class)
        class MockExpr:
            def __init__(self, kind, **kwargs):
                self.kind = kind
                for k, v in kwargs.items():
                    setattr(self, k, v)
        
        # Test Const
        e_const = MockExpr("const", name="Nat", levels=[0])
        node = self.parser.parse_expr(e_const)
        self.assertEqual(node.kind.name, "CONST")
        self.assertEqual(node.raw_value, "Nat")

        # Test App
        e_app = MockExpr("app", fn=e_const, arg=e_const)
        node_app = self.parser.parse_expr(e_app)
        self.assertEqual(node_app.kind.name, "APP")
        self.assertIs(node_app.children[0], node)

    def test_interning_consistency(self):
        # Verify that different objects with same data point to same interned node
        e1 = {"kind": "const", "name": "Eq", "levels": []}
        e2 = {"kind": "const", "name": "Eq", "levels": []}
        
        node1 = self.parser.parse_expr(e1)
        node2 = self.parser.parse_expr(e2)
        
        self.assertIs(node1, node2)
        self.assertEqual(self.factory.stats()["total_nodes"], 1)

if __name__ == "__main__":
    unittest.main()
