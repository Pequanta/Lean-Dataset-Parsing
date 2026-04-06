from enum import Enum, auto
from typing import Optional, Tuple, Any, Dict, List


class ExprKind(Enum):
    BVAR = auto()    # Bound Variable (De Bruijn index)
    FVAR = auto()    # Free Variable
    MVAR = auto()    # Metavariable
    SORT = auto()    # Universe Sort
    CONST = auto()   # Constant
    APP = auto()     # Application
    LAM = auto()     # Lambda Abstraction
    FORALLE = auto() # Dependent Pi / Forall
    LETE = auto()    # Let Expression


class ExprNode:
    """
    A canonical, immutable expression node.
    Structural sharing is enforced by the ExprFactory.
    """
    def __init__(self, kind: ExprKind, value: Any, children: Tuple['ExprNode', ...], metadata: Optional[Dict[str, Any]] = None):
        self.kind = kind
        self.value = value
        self.children = children
        self.metadata = metadata or {}
        self._hash = hash((self.kind, self.value, self.children))

    def __hash__(self):
        return self._hash

    def __eq__(self, other: Any):
        if not isinstance(other, ExprNode):
            return False
        # Structural equality is sufficient because children are also interned
        return (
            self.kind == other.kind and
            self.value == other.value and
            self.children == other.children
        )

    def __repr__(self):
        return f"ExprNode({self.kind.name}, {self.value}, children={len(self.children)})"


class ExprFactory:
    """
    Ensures that all expressions are globally unique (hash-consing).
    """
    def __init__(self):
        self.cache: Dict[int, ExprNode] = {}

    def _get_node(self, kind: ExprKind, value: Any, children: Tuple[ExprNode, ...], metadata: Optional[Dict[str, Any]] = None) -> ExprNode:
        node = ExprNode(kind, value, children, metadata)
        h = hash(node)
        if h not in self.cache:
            self.cache[h] = node
        return self.cache[h]

    def get_bvar(self, index: int) -> ExprNode:
        return self._get_node(ExprKind.BVAR, index, ())

    def get_fvar(self, fvar_id: str, name: Optional[str] = None) -> ExprNode:
        metadata = {"name": name} if name else None
        return self._get_node(ExprKind.FVAR, fvar_id, (), metadata)

    def get_mvar(self, mvar_id: str) -> ExprNode:
        return self._get_node(ExprKind.MVAR, mvar_id, ())

    def get_sort(self, level: str) -> ExprNode:
        return self._get_node(ExprKind.SORT, level, ())

    def get_const(self, name: str, levels: Tuple[str, ...] = ()) -> ExprNode:
        return self._get_node(ExprKind.CONST, (name, levels), ())

    def get_app(self, fn: ExprNode, arg: ExprNode) -> ExprNode:
        return self._get_node(ExprKind.APP, None, (fn, arg))

    def get_lam(self, var_name: str, var_type: ExprNode, body: ExprNode) -> ExprNode:
        # Note: var_name is kept for display/metadata, but structural sharing 
        # should ideally depend on var_type and body (if using De Bruijn).
        metadata = {"var_name": var_name}
        return self._get_node(ExprKind.LAM, None, (var_type, body), metadata)

    def get_forall(self, var_name: str, var_type: ExprNode, body: ExprNode) -> ExprNode:
        metadata = {"var_name": var_name}
        return self._get_node(ExprKind.FORALLE, None, (var_type, body), metadata)

    def get_let(self, var_name: str, var_type: ExprNode, val: ExprNode, body: ExprNode) -> ExprNode:
        metadata = {"var_name": var_name}
        return self._get_node(ExprKind.LETE, None, (var_type, val, body), metadata)

    def stats(self):
        return {
            "total_nodes": len(self.cache)
        }

    def serialize(self) -> List[Dict[str, Any]]:
        """
        Exports the entire interned DAG as a flat list of node dictionaries.
        Children are referenced by their index in the resulting list.
        """
        nodes_list = list(self.cache.values())
        node_to_idx = {node: i for i, node in enumerate(nodes_list)}
        
        serialized = []
        for node in nodes_list:
            serialized.append({
                "kind": node.kind.name,
                "value": node.value,
                "children": [node_to_idx[child] for child in node.children],
                "metadata": node.metadata
            })
        return serialized
