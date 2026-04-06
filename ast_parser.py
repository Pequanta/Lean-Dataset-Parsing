from typing import Any, Union, List, Dict, Optional
import re
from expr_engine import ExprFactory, ExprNode
# lean_dojo uses its own internal Expr representation which we will map to our interned nodes


# --- Streamlined String Parser (Fallback for test.json strings) ---

class LeanStringParser:
    def __init__(self, factory: ExprFactory):
        self.factory = factory

    def parse_expr(self, s: str) -> ExprNode:
        """
        Splits a Lean-style string into nested App/Const nodes.
        Example: '(a + b) ≫ c' -> App(App(≫, App(App(+, a), b)), c)
        """
        s = s.strip()
        if not s:
            return self.factory.get_const("EMPTY", ())
            
        # Basic recursive descent to handle parentheses and space-delimited atoms
        tokens = self._tokenize(s)
        node, _ = self._parse_tokens(tokens, 0)
        return node

    def _tokenize(self, s: str) -> List[str]:
        # Handle symbols like ⊢, ≫, ≌, ⥤, ≤, ↔, ∧, ∨, →, ⁻¹
        pattern = r"(\(|\)|⊢|≫|≌|⥤|≤|↔|∧|∨|→|⁻¹|[:=,])|\s+"
        tokens = [t for t in re.split(pattern, s) if t and t.strip()]
        return tokens

    def _parse_tokens(self, tokens: List[str], pos: int) -> tuple[ExprNode, int]:
        nodes = []
        while pos < len(tokens):
            t = tokens[pos]
            if t == "(":
                node, new_pos = self._parse_tokens(tokens, pos + 1)
                nodes.append(node)
                pos = new_pos
            elif t == ")":
                return self._fold_apps(nodes), pos + 1
            elif t == "⊢":
                # Skip the turnstile symbol in expr parsing
                pos += 1
            else:
                nodes.append(self.factory.get_const(t, ()))
                pos += 1
        return self._fold_apps(nodes), pos

    def _fold_apps(self, nodes: List[ExprNode]) -> ExprNode:
        if not nodes:
            return self.factory.get_const("UNKNOWN", ())
        res = nodes[0]
        # Lean applications are left-associative: (f a b) = ((f a) b)
        for i in range(1, len(nodes)):
            res = self.factory.get_app(res, nodes[i])
        return res

    def parse_state(self, state_str: str) -> dict:
        """
        Separates 'h : type' hypotheses from the '⊢ target' goal.
        """
        lines = state_str.split('\n')
        hyps = []
        target = "False"
        
        for line in lines:
            line = line.strip()
            if not line: continue
            if '⊢' in line:
                target = line.split('⊢')[-1].strip()
            elif ':' in line:
                # Handle multiple names like 'x y : Nat'
                parts = line.split(':')
                names = [n.strip() for n in parts[0].split()]
                type_str = parts[1].strip()
                t_node = self.parse_expr(type_str)
                for n in names:
                    hyps.append({"name": n, "type": t_node})
        
        return {
            "goals": [{
                "hyps": hyps,
                "target": self.parse_expr(target)
            }]
        }


class LeanASTParser:
    def __init__(self, factory: ExprFactory):
        self.factory = factory
        self.string_parser = LeanStringParser(factory)

    def parse_expr(self, expr: Any) -> ExprNode:
        """
        Recursively parses a lean_dojo expression into interned ExprNodes.
        Supports lean_dojo.request.Expr objects, generic dicts, and strings.
        """
        if expr is None:
            return self.factory.get_const("NONE", ())

        if isinstance(expr, str):
            return self.string_parser.parse_expr(expr)

        # Support both object-like and dict-like structures
        is_dict = isinstance(expr, dict)
        kind = getattr(expr, "kind", None) if not is_dict else expr.get("kind")
        
        # Mapping lean_dojo Expr kinds to our ExprNodes
        if kind == "const" or (not kind and hasattr(expr, "name")):
            name = getattr(expr, "name", "") if not is_dict else expr.get("name", "")
            levels = getattr(expr, "levels", ()) if not is_dict else expr.get("levels", ())
            return self.factory.get_const(name, tuple(levels))

        elif kind == "app":
            fn = getattr(expr, "fn", None) if not is_dict else expr.get("fn")
            arg = getattr(expr, "arg", None) if not is_dict else expr.get("arg")
            return self.factory.get_app(self.parse_expr(fn), self.parse_expr(arg))

        elif kind in ("bvar", "var"):
            index = getattr(expr, "index", 0) if not is_dict else expr.get("index", 0)
            return self.factory.get_bvar(index)

        elif kind == "fvar":
            fvar_id = getattr(expr, "fvar_id", "") if not is_dict else expr.get("fvar_id", "")
            user_name = getattr(expr, "userName", None) if not is_dict else expr.get("userName")
            return self.factory.get_fvar(fvar_id, user_name)

        elif kind == "mvar":
            mvar_id = getattr(expr, "mvar_id", "") if not is_dict else expr.get("mvar_id", "")
            return self.factory.get_mvar(mvar_id)

        elif kind == "sort":
            u = getattr(expr, "u", "") if not is_dict else expr.get("u", "")
            return self.factory.get_sort(str(u))

        elif kind in ("lam", "lambda"):
            name = getattr(expr, "binderName", "x") if not is_dict else expr.get("binderName", "x")
            type_val = getattr(expr, "type", None) if not is_dict else expr.get("type")
            body = getattr(expr, "body", None) if not is_dict else expr.get("body")
            return self.factory.get_lam(name, self.parse_expr(type_val), self.parse_expr(body))

        elif kind in ("forallE", "pi"):
            name = getattr(expr, "binderName", "x") if not is_dict else expr.get("binderName", "x")
            type_val = getattr(expr, "type", None) if not is_dict else expr.get("type")
            body = getattr(expr, "body", None) if not is_dict else expr.get("body")
            return self.factory.get_forall(name, self.parse_expr(type_val), self.parse_expr(body))

        elif kind == "letE":
            name = getattr(expr, "binderName", "x") if not is_dict else expr.get("binderName", "x")
            type_val = getattr(expr, "type", None) if not is_dict else expr.get("type")
            val = getattr(expr, "value", None) if not is_dict else expr.get("value")
            body = getattr(expr, "body", None) if not is_dict else expr.get("body")
            return self.factory.get_let(name, self.parse_expr(type_val), self.parse_expr(val), self.parse_expr(body))

        else:
            # Fallback for unknown structures or meta-information
            raw_val = str(expr)
            return self.factory._get_node(None, raw_val, (), {"raw_kind": kind})

    def parse_state(self, state: Any) -> dict:
        """
        Parses a lean_dojo TacticState or equivalent dict.
        Supports objects, dicts, or raw strings as fallback.
        """
        if isinstance(state, str):
            return self.string_parser.parse_state(state)

        # lean_dojo.TacticState has a 'goals' attribute which is a list of Goal objects
        is_dict = isinstance(state, dict)
        goals = getattr(state, "goals", []) if not is_dict else state.get("goals", [])
        
        parsed_goals = []
        for goal in goals:
            # goal.hyps is a list of Hypothesis objects
            # goal.type is the target Expr
            hyps = getattr(goal, "hyps", []) if not isinstance(goal, dict) else goal.get("hyps", [])
            parsed_hyps = []
            for h in hyps:
                h_name = getattr(h, "name", "h") if not isinstance(h, dict) else h.get("name", "h")
                h_type = getattr(h, "type", None) if not isinstance(h, dict) else h.get("type")
                parsed_hyps.append({
                    "name": h_name,
                    "type": self.parse_expr(h_type)
                })
            
            target_expr = getattr(goal, "type", None) if not isinstance(goal, dict) else goal.get("type")
            parsed_goals.append({
                "hyps": parsed_hyps,
                "target": self.parse_expr(target_expr)
            })
            
        return {"goals": parsed_goals}
