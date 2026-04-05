from typing import List, Dict, Any, Optional, Set
from expr_engine import ExprNode


class ProofStateNode:
    """
    Represents a specific state in the proof.
    A state is defined by its collection of active goals.
    """
    def __init__(self, state_id: str, goals: List[Dict[str, Any]]):
        self.state_id = state_id
        self.goals = goals  # List of {hyps: [ExprNode], target: ExprNode}
    
    def __hash__(self):
        # State identity depends on the goals and their structure
        # Since goal targets are interned, we can hash them efficiently
        goal_targets = tuple(g['target'] for g in self.goals)
        return hash((self.state_id, goal_targets))

    def __eq__(self, other):
        if not isinstance(other, ProofStateNode):
            return False
        return self.state_id == other.state_id


class ProofEdge:
    """
    Represents a transition between two proof states via a tactic.
    """
    def __init__(self, source: ProofStateNode, target: ProofStateNode, tactic: str):
        self.source = source
        self.target = target
        self.tactic = tactic


class ProofDAG:
    """
    The collection of states and transitions that form a proof.
    """
    def __init__(self, theorem_name: str):
        self.theorem_name = theorem_name
        self.nodes: Dict[str, ProofStateNode] = {}
        self.edges: List[ProofEdge] = []

    def add_state(self, state_id: str, goals: List[Dict[str, Any]]) -> ProofStateNode:
        if state_id not in self.nodes:
            self.nodes[state_id] = ProofStateNode(state_id, goals)
        return self.nodes[state_id]

    def add_transition(self, start_state_id: str, end_state_id: str, tactic: str):
        if start_state_id in self.nodes and end_state_id in self.nodes:
            edge = ProofEdge(self.nodes[start_state_id], self.nodes[end_state_id], tactic)
            self.edges.append(edge)

    def get_stats(self):
        return {
            "theorem": self.theorem_name,
            "num_states": len(self.nodes),
            "num_transitions": len(self.edges)
        }


class GraphExporter:
    """
    Utility to export the DAG for visualization.
    """
    @staticmethod
    def to_mermaid(dag: ProofDAG) -> str:
        lines = ["graph TD"]
        for edge in dag.edges:
            # Simple mermaid representation
            src = edge.source.state_id.replace(".", "_")
            dst = edge.target.state_id.replace(".", "_")
            lines.append(f"  {src} -- \"{edge.tactic}\" --> {dst}")
        return "\n".join(lines)

    @staticmethod
    def to_json(dag: ProofDAG) -> Dict[str, Any]:
        return {
            "theorem": dag.theorem_name,
            "nodes": [
                {
                    "id": n.state_id,
                    "goals": [
                        {
                            "target": str(g['target']),
                            "hyps": [str(h['type']) for h in g['hyps']]
                        } for g in n.goals
                    ]
                } for n in dag.nodes.values()
            ],
            "edges": [
                {
                    "from": e.source.state_id,
                    "to": e.target.state_id,
                    "tactic": e.tactic
                } for e in dag.edges
            ]
        }
