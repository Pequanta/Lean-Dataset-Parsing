import json
import unittest
import os

class TestSerialization(unittest.TestCase):
    def test_proof_dag_structure(self):
        file_path = "proof_dag.json"
        self.assertTrue(os.path.exists(file_path))
        
        with open(file_path, "r") as f:
            data = json.load(f)
            
        self.assertIn("nodes", data)
        self.assertIn("proof_steps", data)
        self.assertIn("metadata", data)
        
        nodes = data["nodes"]
        proof_steps = data["proof_steps"]
        
        # Test a few nodes for structural consistency (children are indices)
        for node in nodes:
            self.assertIn("kind", node)
            self.assertIn("children", node)
            for child_idx in node["children"]:
                self.assertIsInstance(child_idx, int)
                self.assertLess(child_idx, len(nodes))
        
        # Test sharing (indices point to the same nodes)
        # Check if there are at least some nodes
        self.assertGreater(len(nodes), 0)
        
        # Test proof steps
        for step in proof_steps:
            self.assertIn("theorem", step)
            self.assertIn("tactic", step)
            self.assertIn("pre_state", step)
            self.assertIn("post_state", step)
            
            # Check pre_state references
            for goal in step["pre_state"]:
                self.assertLess(goal["target_idx"], len(nodes))
                for hyp in goal["hyps"]:
                    self.assertLess(hyp["idx"], len(nodes))

if __name__ == "__main__":
    unittest.main()
