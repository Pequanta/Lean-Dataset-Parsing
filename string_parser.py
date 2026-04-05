import re
from typing import List, Tuple, Optional, Any
from expr_engine import ExprFactory, ExprNode


class TokenKind:
    ID = "ID"
    LPAREN = "("
    RPAREN = ")"
    TURNSTILE = "⊢"
    COLON = ":"
    OP = "OP"
    EOF = "EOF"


class Token:
    def __init__(self, kind: str, value: str):
        self.kind = kind
        self.value = value

    def __repr__(self):
        return f"T({self.kind}, {self.value})"


class LeanLexer:
    """
    Tokenizes a Lean goal state or expression string.
    """
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.tokens: List[Token] = []
        self._tokenize()

    def _tokenize(self):
        # Specific identifiers (allow unicode and some special symbols)
        # We also treat common operators as identifiers for simplicity in the tree structure
        pattern = re.compile(
            r"(?P<TURNSTILE>⊢)|"
            r"(?P<LPAREN>\()|"
            r"(?P<RPAREN>\))|"
            r"(?P<COLON>:)|"
            r"(?P<OP>≫|≌|⥤|≤|↔|∧|∨|→|=|\+|/|\*|⁻¹)|"
            r"(?P<ID>[a-zA-Z0-9_.\'✝]+)|"
            r"(?P<WS>\s+)"
        )
        
        for match in pattern.finditer(self.text):
            kind = match.lastgroup
            value = match.group(kind)
            if kind == "WS":
                continue
            self.tokens.append(Token(getattr(TokenKind, kind), value))
        self.tokens.append(Token(TokenKind.EOF, ""))


class LeanStringParser:
    """
    Parses tokenized Lean strings into interned ExprNodes.
    """
    def __init__(self, factory: ExprFactory):
        self.factory = factory
        self.tokens = []
        self.pos = 0

    def parse_state(self, text: str) -> dict:
        """
        Parses a full state string e.g. "x y : R\n |- x <= y"
        Returns {'goals': [{'hyps': [...], 'target': ExprNode}]}
        """
        # Split by turnstile to identify goals vs hyps
        # This is a bit naive if there are multiple goals, but 
        # usually there is one turnstile per goal display.
        parts = text.split("⊢")
        if len(parts) < 2:
            # Maybe just a goal or just hyps, fallback
            return {"goals": [{"hyps": [], "target": self.parse_expr(text)}]}

        hyps_text = parts[0]
        goal_text = parts[1]

        # Parse Hypotheses
        hyps = []
        for line in hyps_text.splitlines():
            line = line.strip()
            if not line: continue
            if ":" in line:
                name_part, type_part = line.split(":", 1)
                names = name_part.split()
                try:
                  type_node = self.parse_expr(type_part)
                  for name in names:
                      hyps.append({"name": name, "type": type_node})
                except Exception:
                  continue # Skip failed parses for now

        # Parse Goal
        try:
          target = self.parse_expr(goal_text)
        except Exception:
          target = self.factory.get_const("PARSING_FAILED", ())

        return {"goals": [{"hyps": hyps, "target": target}]}

    def parse_expr(self, text: str) -> ExprNode:
        lexer = LeanLexer(text)
        self.tokens = lexer.tokens
        self.pos = 0
        return self._parse_application()

    def _peek(self) -> Token:
        return self.tokens[self.pos]

    def _consume(self, kind: Optional[str] = None) -> Token:
        token = self.tokens[self.pos]
        if kind and token.kind != kind:
            raise SyntaxError(f"Expected {kind}, got {token.kind}")
        self.pos += 1
        return token

    def _parse_application(self) -> ExprNode:
        """
        expr = term { term }
        Left-associative application: (((f a1) a2) a3)
        """
        nodes = []
        while self._peek().kind not in (TokenKind.RPAREN, TokenKind.EOF, TokenKind.TURNSTILE):
            nodes.append(self._parse_term())

        if not nodes:
            # Fallback for empty/unexpected content
            return self.factory.get_const("EMPTY", ())
        
        # Build left-associative application tree
        res = nodes[0]
        for arg in nodes[1:]:
            res = self.factory.get_app(res, arg)
        return res

    def _parse_term(self) -> ExprNode:
        token = self._peek()
        if token.kind == TokenKind.LPAREN:
            self._consume(TokenKind.LPAREN)
            node = self._parse_application()
            self._consume(TokenKind.RPAREN)
            return node
        elif token.kind in (TokenKind.ID, TokenKind.OP):
            tok = self._consume()
            return self.factory.get_const(tok.value)
        else:
            # Skip unknown tokens if any
            self.pos += 1
            return self.factory.get_const("UNKNOWN", ())
