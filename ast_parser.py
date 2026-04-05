from typing import Any, Union
from expr_engine import ExprFactory, ExprNode
from string_parser import LeanStringParser


class LeanASTParser:
    def __init__(self, factory: ExprFactory):
        self.factory = factory
        self.string_parser = LeanStringParser(factory)

    def parse_expr(self, expr: Any) -> ExprNode:
        """
        Recursively parses a LeanDojo expression into interned ExprNodes.
        Supports:
          - object-like (LeanDojo Expr)
          - dict-like (JSON)
          - string-like (Lean display string)
        """
        if expr is None:
            raise ValueError("Expression cannot be None")

        if isinstance(expr, str):
            return self.string_parser.parse_expr(expr)

        # Normalize input to a dictionary-like structure for easier processing
        is_dict = isinstance(expr, dict)
        kind = getattr(expr, "kind", None) if not is_dict else expr.get("kind")
        
        # In some LeanDojo versions, kind might be the constructor name directly
        # We handle the common ones here.

        if kind == "const" or (not kind and hasattr(expr, "name")):
            name = getattr(expr, "name", None) if not is_dict else expr.get("name")
            levels = getattr(expr, "levels", ()) if not is_dict else expr.get("levels", ())
            return self.factory.get_const(name, tuple(levels))

        elif kind == "app":
            fn_expr = getattr(expr, "fn", None) if not is_dict else expr.get("fn")
            arg_expr = getattr(expr, "arg", None) if not is_dict else expr.get("arg")
            return self.factory.get_app(self.parse_expr(fn_expr), self.parse_expr(arg_expr))

        elif kind == "bvar" or kind == "var":
            index = getattr(expr, "index", 0) if not is_dict else expr.get("index", 0)
            return self.factory.get_bvar(index)

        elif kind == "fvar":
            fvar_id = getattr(expr, "fvar_id", None) if not is_dict else expr.get("fvar_id")
            name = getattr(expr, "userName", None) if not is_dict else expr.get("userName")
            return self.factory.get_fvar(fvar_id, name)

        elif kind == "mvar":
            mvar_id = getattr(expr, "mvar_id", None) if not is_dict else expr.get("mvar_id")
            return self.factory.get_mvar(mvar_id)

        elif kind == "sort":
            level = getattr(expr, "u", "") if not is_dict else expr.get("u", "")
            return self.factory.get_sort(str(level))

        elif kind == "lam":
            var_name = getattr(expr, "binderName", "x") if not is_dict else expr.get("binderName", "x")
            var_type = getattr(expr, "type", None) if not is_dict else expr.get("type")
            body = getattr(expr, "body", None) if not is_dict else expr.get("body")
            return self.factory.get_lam(var_name, self.parse_expr(var_type), self.parse_expr(body))

        elif kind == "forallE" or kind == "pi":
            var_name = getattr(expr, "binderName", "x") if not is_dict else expr.get("binderName", "x")
            var_type = getattr(expr, "type", None) if not is_dict else expr.get("type")
            body = getattr(expr, "body", None) if not is_dict else expr.get("body")
            return self.factory.get_forall(var_name, self.parse_expr(var_type), self.parse_expr(body))

        elif kind == "letE":
            var_name = getattr(expr, "binderName", "x") if not is_dict else expr.get("binderName", "x")
            var_type = getattr(expr, "type", None) if not is_dict else expr.get("type")
            val = getattr(expr, "value", None) if not is_dict else expr.get("value")
            body = getattr(expr, "body", None) if not is_dict else expr.get("body")
            return self.factory.get_let(var_name, self.parse_expr(var_type), self.parse_expr(val), self.parse_expr(body))

        else:
            # Fallback for unknown or complex structures
            return self.factory._get_node(None, str(expr), (), {"raw_kind": kind})

    def parse_state(self, state: Any) -> dict:
        """
        Parses a full TacticState including all goals and their local contexts.
        Supports objects, dicts, or strings.
        """
        if isinstance(state, str):
            return self.string_parser.parse_state(state)

        is_dict = isinstance(state, dict)
        goals = getattr(state, "goals", []) if not is_dict else state.get("goals", [])
        
        parsed_goals = []
        for goal in goals:
            g_dict = {}
            # Handle Hypotheses
            hyps = getattr(goal, "hyps", []) if not is_dict else goal.get("hyps", [])
            parsed_hyps = []
            for h in hyps:
                h_name = getattr(h, "name", "h") if not isinstance(h, dict) else h.get("name", "h")
                h_type = getattr(h, "type", None) if not isinstance(h, dict) else h.get("type")
                parsed_hyps.append({
                    "name": h_name,
                    "type": self.parse_expr(h_type)
                })
            
            # Handle Goal Type (the actual thing to prove)
            g_type = getattr(goal, "type", None) if not is_dict else goal.get("type")
            
            parsed_goals.append({
                "hyps": parsed_hyps,
                "target": self.parse_expr(g_type)
            })
            
        return {"goals": parsed_goals}
