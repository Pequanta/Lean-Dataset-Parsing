import json
import os
import sys
from expr_engine import ExprFactory
from ast_parser import LeanASTParser
from proof_dag import ProofDAG, GraphExporter

# Using lean_dojo for robust AST extraction where possible
try:
    import lean_dojo
    from lean_dojo import Theorem, Dojo, LeanGitRepo
    HAS_LEANDOJO = True
except ImportError:
    print("Warning: lean_dojo not installed. Using pure string fallback.")
    HAS_LEANDOJO = False


def process_and_export_dag(file_path: str, limit: int = 100, output_file: str = "proof_dag.json"):
    """
    Processes the dataset and exports a complete interned DAG + step transitions.
    """
    print(f"--- Preprocessing Dataset: {file_path} (Limit: {limit}) ---")
    
    if not os.path.exists(file_path):
        print(f"Error: Dataset not found at {file_path}")
        return

    with open(file_path, 'r') as f:
        data = json.load(f)

    factory = ExprFactory()
    parser = LeanASTParser(factory)
    
    proof_steps = []
    
    # Track nodes for serialization mapping
    def get_state_indices(state):
        # A state can have multiple goals, each with hyps and a target
        indices = []
        for goal in state["goals"]:
            goal_indices = {
                "hyps": [{"name": h["name"], "idx": -1} for h in goal["hyps"]],
                "target_idx": -1
            }
            # We'll fill these after the factory serializes by matching objects? 
            # No, let's just get the objects now.
            goal_indices["hyps_nodes"] = [h["type"] for h in goal["hyps"]]
            goal_indices["target_node"] = goal["target"]
            indices.append(goal_indices)
        return indices

    for i, item in enumerate(data[:limit]):
        thm_name = item.get("full_name", f"Thm_{i}")
        state_str = item.get("state", "")
        target_str = item.get("target_state", "")
        tactic = item.get("tactic", "unknown")
        
        # Parse states into interned objects
        s_pre = parser.parse_state(state_str)
        s_post = parser.parse_state(target_str)
        
        step_entry = {
            "theorem": thm_name,
            "tactic": tactic,
            "pre_state": get_state_indices(s_pre),
            "post_state": get_state_indices(s_post)
        }
        proof_steps.append(step_entry)

    # Now we serialize the global factory cache
    serialized_nodes = factory.serialize()
    
    # Create a mapping from node object to its index for step resolution
    nodes_list = list(factory.cache.values())
    node_to_idx = {node: idx for idx, node in enumerate(nodes_list)}
    
    # Finalize the proof steps by replacing node objects with indices
    for step in proof_steps:
        for state_key in ["pre_state", "post_state"]:
            for goal in step[state_key]:
                # Map hyps
                for i, hyp_node in enumerate(goal["hyps_nodes"]):
                    goal["hyps"][i]["idx"] = node_to_idx[hyp_node]
                # Map target
                goal["target_idx"] = node_to_idx[goal["target_node"]]
                # Cleanup temp object references
                del goal["hyps_nodes"]
                del goal["target_node"]

    # Final Bundle
    preprocessed_data = {
        "metadata": {
            "steps_processed": len(proof_steps),
            "total_nodes": len(serialized_nodes)
        },
        "nodes": serialized_nodes,
        "proof_steps": proof_steps
    }

    # Save to disk
    with open(output_file, "w") as f:
        json.dump(preprocessed_data, f, indent=2)
    
    print(f"\nPreprocessing Complete!")
    print(f"Exported {len(proof_steps)} steps and {len(serialized_nodes)} unique nodes to {output_file}")


if __name__ == "__main__":
    dataset_path = "/home/quantap/Documents/icog_office/team_projects/mathematics-ai/Parsing-test/datasets/test.json"
    process_and_export_dag(dataset_path, limit=100)
