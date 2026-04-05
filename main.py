import json
import os
from expr_engine import ExprFactory
from ast_parser import LeanASTParser
from proof_dag import ProofDAG, GraphExporter


def process_dataset(file_path: str, limit: int = 50):
    print(f"--- Processing Dataset: {file_path} (Limit: {limit}) ---")
    
    if not os.path.exists(file_path):
        print(f"Error: Dataset not found at {file_path}")
        return

    with open(file_path, 'r') as f:
        data = json.load(f)

    factory = ExprFactory()
    parser = LeanASTParser(factory)
    
    # We'll create a global DAG or per-theorem DAGs.
    # To show sharing, let's use one factory but multiple DAGs if names differ.
    dags = {}

    total_string_size = 0
    
    for i, item in enumerate(data[:limit]):
        thm_name = item.get("full_name", "Unknown")
        if thm_name not in dags:
            dags[thm_name] = ProofDAG(thm_name)
        
        dag = dags[thm_name]
        
        state_str = item.get("state", "")
        target_state_str = item.get("target_state", "")
        tactic = item.get("tactic", "unknown")
        
        total_string_size += len(state_str) + len(target_state_str)
        
        # Parse states
        s_before = parser.parse_state(state_str)
        s_after = parser.parse_state(target_state_str)
        
        # Add to DAG
        state_id_before = f"S_{i}_pre"
        state_id_after = f"S_{i}_post"
        
        dag.add_state(state_id_before, s_before["goals"])
        dag.add_state(state_id_after, s_after["goals"])
        dag.add_transition(state_id_before, state_id_after, tactic)

    # Calculate Sharing Stats
    stats = factory.stats()
    unique_nodes = stats["total_nodes"]
    
    # Heuristic for "naive" size: total characters in strings / 10 (average chars per node)
    # Or just use the string size as a baseline for "raw" data.
    print(f"\nProcessed {limit} proof steps.")
    print(f"Total interned nodes in Global Expression DAG: {unique_nodes}")
    
    # Export one of the DAGs as example
    if dags:
        first_thm = list(dags.keys())[0]
        print(f"\nExample DAG for theorem: {first_thm}")
        print(GraphExporter.to_mermaid(dags[first_thm]))

    # Save summary
    summary = {
        "steps_processed": limit,
        "unique_expressions": unique_nodes,
        "theorems_covered": list(dags.keys())
    }
    with open("dataset_analysis.json", "w") as f:
        json.dump(summary, f, indent=2)
    print("\nAnalysis saved to dataset_analysis.json")


if __name__ == "__main__":
    dataset_path = "/home/quantap/Documents/icog_office/team_projects/mathematics-ai/Parsing-test/datasets/test.json"
    process_dataset(dataset_path, limit=30)
