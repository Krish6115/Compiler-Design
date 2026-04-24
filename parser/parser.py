"""
Syntax Analyzer — LL(1) Recursive Descent Parser
=================================================

Consumes a token stream produced by the Lexer and builds an Abstract Syntax
Tree (AST).  The parser implements predictive (LL(1)) parsing with one token
of lookahead — no backtracking is required.

Grammar (simplified BNF)
------------------------
    program       → statement*
    statement     → declaration | if_stmt | while_stmt | print_stmt | assignment
    declaration   → type IDENTIFIER ('=' expression)? ';'
    assignment    → IDENTIFIER '=' expression ';'
    if_stmt       → 'if' '(' expression ')' '{' statement* '}' ('else' '{' statement* '}')?
    while_stmt    → 'while' '(' expression ')' '{' statement* '}'
    print_stmt    → 'print' '(' expression ')' ';'
    type          → 'int' | 'float'
    expression    → comparison
    comparison    → addition (('==' | '!=' | '<' | '>' | '<=' | '>=') addition)?
    addition      → term (('+' | '-') term)*
    term          → factor (('*' | '/') factor)*
    factor        → INT_LITERAL | FLOAT_LITERAL | IDENTIFIER
                   | '(' expression ')' | '-' factor

Error Recovery
--------------
On a syntax error the parser records a descriptive ParseError (with source
position) and raises it.  The caller can catch the error and still display
partial results from earlier phases.

AST Node Hierarchy
------------------
    ASTNode (abstract base)
    ├── Program
    ├── Declaration
    ├── Assignment
    ├── IfStatement
    ├── WhileStatement
    ├── PrintStatement
    ├── BinaryOp
    ├── UnaryOp
    ├── Identifier
    ├── IntLiteral
    └── FloatLiteral
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Any

from lexer.lexer import Token, TokenType


# ======================================================================
#  Parse error
# ======================================================================

class ParseError(Exception):
    """
    Raised when the parser encounters an unexpected token.

    Attributes
    ----------
    message : str
        Human-readable description of the error.
    token : Token | None
        The offending token (None if we hit end-of-input).
    line : int
        Source line where the error occurred.
    column : int
        Source column where the error occurred.
    """

    def __init__(self, message: str, token: Optional[Token] = None):
        self.token = token
        self.line = token.line if token else 0
        self.column = token.column if token else 0
        super().__init__(message)


# ======================================================================
#  AST node classes
# ======================================================================

@dataclass
class ASTNode:
    """Base class for all AST nodes.  Carries optional source position."""
    line: int = 0
    column: int = 0

    def to_dict(self) -> dict:
        """Serialise the node to a nested dict for tree visualisation."""
        raise NotImplementedError


@dataclass
class Program(ASTNode):
    """Root node — a list of top-level statements."""
    statements: List[ASTNode] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "type": "Program",
            "children": [s.to_dict() for s in self.statements],
        }


@dataclass
class Declaration(ASTNode):
    """Variable declaration:  type name (= expr)? ;"""
    var_type: str = ""          # "int" or "float"
    name: str = ""
    initializer: Optional[ASTNode] = None  # None when no '= expr'

    def to_dict(self) -> dict:
        d: dict = {
            "type": "Declaration",
            "var_type": self.var_type,
            "name": self.name,
        }
        if self.initializer:
            d["initializer"] = self.initializer.to_dict()
        return d


@dataclass
class Assignment(ASTNode):
    """Assignment statement:  name = expr ;"""
    name: str = ""
    value: ASTNode = None  # type: ignore[assignment]

    def to_dict(self) -> dict:
        return {
            "type": "Assignment",
            "name": self.name,
            "value": self.value.to_dict(),
        }


@dataclass
class IfStatement(ASTNode):
    """If / else:  if (cond) { … } else { … }"""
    condition: ASTNode = None  # type: ignore[assignment]
    then_body: List[ASTNode] = field(default_factory=list)
    else_body: List[ASTNode] = field(default_factory=list)

    def to_dict(self) -> dict:
        d: dict = {
            "type": "IfStatement",
            "condition": self.condition.to_dict(),
            "then": [s.to_dict() for s in self.then_body],
        }
        if self.else_body:
            d["else"] = [s.to_dict() for s in self.else_body]
        return d


@dataclass
class WhileStatement(ASTNode):
    """While loop:  while (cond) { … }"""
    condition: ASTNode = None  # type: ignore[assignment]
    body: List[ASTNode] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "type": "WhileStatement",
            "condition": self.condition.to_dict(),
            "body": [s.to_dict() for s in self.body],
        }


@dataclass
class PrintStatement(ASTNode):
    """Print call:  print(expr) ;"""
    expression: ASTNode = None  # type: ignore[assignment]

    def to_dict(self) -> dict:
        return {
            "type": "PrintStatement",
            "expression": self.expression.to_dict(),
        }


@dataclass
class BinaryOp(ASTNode):
    """Binary operation:  left op right"""
    op: str = ""
    left: ASTNode = None   # type: ignore[assignment]
    right: ASTNode = None  # type: ignore[assignment]

    def to_dict(self) -> dict:
        return {
            "type": "BinaryOp",
            "op": self.op,
            "left": self.left.to_dict(),
            "right": self.right.to_dict(),
        }


@dataclass
class UnaryOp(ASTNode):
    """Unary operation:  op operand   (e.g. negation)"""
    op: str = ""
    operand: ASTNode = None  # type: ignore[assignment]

    def to_dict(self) -> dict:
        return {
            "type": "UnaryOp",
            "op": self.op,
            "operand": self.operand.to_dict(),
        }


@dataclass
class Identifier(ASTNode):
    """Variable reference."""
    name: str = ""

    def to_dict(self) -> dict:
        return {"type": "Identifier", "name": self.name}


@dataclass
class IntLiteral(ASTNode):
    """Integer constant."""
    value: int = 0

    def to_dict(self) -> dict:
        return {"type": "IntLiteral", "value": self.value}


@dataclass
class FloatLiteral(ASTNode):
    """Floating-point constant."""
    value: float = 0.0

    def to_dict(self) -> dict:
        return {"type": "FloatLiteral", "value": self.value}


# ======================================================================
#  Recursive descent parser
# ======================================================================

class Parser:
    """
    LL(1) recursive descent parser.

    Usage
    -----
    >>> from lexer.lexer import Lexer
    >>> tokens = Lexer().tokenize("int x = 5;")
    >>> ast = Parser(tokens).parse()
    """

    # Type keywords that begin a declaration
    _TYPE_KEYWORDS = {"int", "float"}

    def __init__(self, tokens: List[Token]) -> None:
        # Filter out ERROR tokens — they were already reported by the lexer.
        self._tokens = [t for t in tokens if t.type != TokenType.ERROR]
        self._pos = 0       # index into _tokens
        self._errors: List[ParseError] = []

    # ------------------------------------------------------------------
    #  Token navigation helpers
    # ------------------------------------------------------------------

    def _current(self) -> Optional[Token]:
        """Return the current token or None if at end-of-input."""
        if self._pos < len(self._tokens):
            return self._tokens[self._pos]
        return None

    def _peek(self) -> Optional[Token]:
        """Alias for _current (clearer intent in some contexts)."""
        return self._current()

    def _advance(self) -> Token:
        """Consume and return the current token."""
        tok = self._tokens[self._pos]
        self._pos += 1
        return tok

    def _at_end(self) -> bool:
        """Return True when all tokens have been consumed."""
        return self._pos >= len(self._tokens)

    def _check(self, token_type: TokenType, value: Optional[str] = None) -> bool:
        """
        Test the current token without consuming it.

        Parameters
        ----------
        token_type : TokenType
            Expected type.
        value : str, optional
            If provided, also check the token's lexeme.
        """
        tok = self._current()
        if tok is None:
            return False
        if tok.type != token_type:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def _expect(self, token_type: TokenType, value: Optional[str] = None) -> Token:
        """
        Consume the current token if it matches, otherwise raise ParseError.

        Parameters
        ----------
        token_type : TokenType
            Expected type.
        value : str, optional
            If provided, also check the token's lexeme.

        Returns
        -------
        Token
            The consumed token.

        Raises
        ------
        ParseError
            If the current token doesn't match.
        """
        tok = self._current()
        if tok is None:
            raise ParseError(
                f"Unexpected end of input — expected {token_type.name}"
                + (f" '{value}'" if value else ""),
                token=self._tokens[-1] if self._tokens else None,
            )
        if tok.type != token_type or (value is not None and tok.value != value):
            expected = token_type.name + (f" '{value}'" if value else "")
            raise ParseError(
                f"Expected {expected} but got {tok.type.name} '{tok.value}' "
                f"at line {tok.line}, column {tok.column}",
                token=tok,
            )
        return self._advance()

    # ------------------------------------------------------------------
    #  Public API
    # ------------------------------------------------------------------

    def parse(self) -> Program:
        """
        Parse the token stream and return the AST root (Program node).

        Raises
        ------
        ParseError
            On the first syntax error encountered.
        """
        program = self._parse_program()
        return program

    # ------------------------------------------------------------------
    #  Grammar rules
    # ------------------------------------------------------------------

    def _parse_program(self) -> Program:
        """program → statement*"""
        stmts: List[ASTNode] = []
        while not self._at_end():
            stmts.append(self._parse_statement())
        return Program(statements=stmts)

    def _parse_statement(self) -> ASTNode:
        """
        statement → declaration | if_stmt | while_stmt | print_stmt | assignment

        Disambiguation:
            - If current token is a type keyword ('int', 'float') → declaration
            - If current token is 'if'    → if_stmt
            - If current token is 'while' → while_stmt
            - If current token is 'print' → print_stmt
            - If current token is an IDENTIFIER → assignment
            - Otherwise → error
        """
        tok = self._current()
        if tok is None:
            raise ParseError("Unexpected end of input — expected a statement")

        # Declaration: starts with a type keyword
        if tok.type == TokenType.KEYWORD and tok.value in self._TYPE_KEYWORDS:
            return self._parse_declaration()

        # If statement
        if tok.type == TokenType.KEYWORD and tok.value == "if":
            return self._parse_if()

        # While loop
        if tok.type == TokenType.KEYWORD and tok.value == "while":
            return self._parse_while()

        # Print statement
        if tok.type == TokenType.KEYWORD and tok.value == "print":
            return self._parse_print()

        # Assignment: IDENTIFIER '=' ...
        if tok.type == TokenType.IDENTIFIER:
            return self._parse_assignment()

        raise ParseError(
            f"Unexpected token '{tok.value}' at line {tok.line}, column {tok.column} "
            f"— expected a statement",
            token=tok,
        )

    # ---- declaration ---------------------------------------------------

    def _parse_declaration(self) -> Declaration:
        """declaration → type IDENTIFIER ('=' expression)? ';'"""
        type_tok = self._advance()  # consume 'int' or 'float'
        name_tok = self._expect(TokenType.IDENTIFIER)

        initializer = None
        if self._check(TokenType.OPERATOR, "="):
            self._advance()  # consume '='
            initializer = self._parse_expression()

        self._expect(TokenType.DELIMITER, ";")

        return Declaration(
            var_type=type_tok.value,
            name=name_tok.value,
            initializer=initializer,
            line=type_tok.line,
            column=type_tok.column,
        )

    # ---- assignment ----------------------------------------------------

    def _parse_assignment(self) -> Assignment:
        """assignment → IDENTIFIER '=' expression ';'"""
        name_tok = self._advance()  # consume identifier
        self._expect(TokenType.OPERATOR, "=")
        expr = self._parse_expression()
        self._expect(TokenType.DELIMITER, ";")

        return Assignment(
            name=name_tok.value,
            value=expr,
            line=name_tok.line,
            column=name_tok.column,
        )

    # ---- if / else -----------------------------------------------------

    def _parse_if(self) -> IfStatement:
        """if_stmt → 'if' '(' expression ')' '{' statement* '}' ('else' '{' statement* '}')?"""
        if_tok = self._advance()  # consume 'if'
        self._expect(TokenType.DELIMITER, "(")
        condition = self._parse_expression()
        self._expect(TokenType.DELIMITER, ")")
        self._expect(TokenType.DELIMITER, "{")
        then_body = self._parse_block()
        self._expect(TokenType.DELIMITER, "}")

        else_body: List[ASTNode] = []
        if self._check(TokenType.KEYWORD, "else"):
            self._advance()  # consume 'else'
            self._expect(TokenType.DELIMITER, "{")
            else_body = self._parse_block()
            self._expect(TokenType.DELIMITER, "}")

        return IfStatement(
            condition=condition,
            then_body=then_body,
            else_body=else_body,
            line=if_tok.line,
            column=if_tok.column,
        )

    # ---- while ---------------------------------------------------------

    def _parse_while(self) -> WhileStatement:
        """while_stmt → 'while' '(' expression ')' '{' statement* '}'"""
        while_tok = self._advance()  # consume 'while'
        self._expect(TokenType.DELIMITER, "(")
        condition = self._parse_expression()
        self._expect(TokenType.DELIMITER, ")")
        self._expect(TokenType.DELIMITER, "{")
        body = self._parse_block()
        self._expect(TokenType.DELIMITER, "}")

        return WhileStatement(
            condition=condition,
            body=body,
            line=while_tok.line,
            column=while_tok.column,
        )

    # ---- print ---------------------------------------------------------

    def _parse_print(self) -> PrintStatement:
        """print_stmt → 'print' '(' expression ')' ';'"""
        print_tok = self._advance()  # consume 'print'
        self._expect(TokenType.DELIMITER, "(")
        expr = self._parse_expression()
        self._expect(TokenType.DELIMITER, ")")
        self._expect(TokenType.DELIMITER, ";")

        return PrintStatement(
            expression=expr,
            line=print_tok.line,
            column=print_tok.column,
        )

    # ---- block ---------------------------------------------------------

    def _parse_block(self) -> List[ASTNode]:
        """Parse statements until a closing '}'."""
        stmts: List[ASTNode] = []
        while not self._at_end() and not self._check(TokenType.DELIMITER, "}"):
            stmts.append(self._parse_statement())
        return stmts

    # ---- expressions (precedence climbing) -----------------------------

    def _parse_expression(self) -> ASTNode:
        """expression → comparison"""
        return self._parse_comparison()

    def _parse_comparison(self) -> ASTNode:
        """comparison → addition (('==' | '!=' | '<' | '>' | '<=' | '>=') addition)?"""
        left = self._parse_addition()

        cmp_ops = {"==", "!=", "<", ">", "<=", ">="}
        tok = self._current()
        if tok and tok.type == TokenType.OPERATOR and tok.value in cmp_ops:
            op_tok = self._advance()
            right = self._parse_addition()
            left = BinaryOp(
                op=op_tok.value,
                left=left,
                right=right,
                line=op_tok.line,
                column=op_tok.column,
            )

        return left

    def _parse_addition(self) -> ASTNode:
        """addition → term (('+' | '-') term)*"""
        left = self._parse_term()

        while True:
            tok = self._current()
            if tok and tok.type == TokenType.OPERATOR and tok.value in ("+", "-"):
                op_tok = self._advance()
                right = self._parse_term()
                left = BinaryOp(
                    op=op_tok.value,
                    left=left,
                    right=right,
                    line=op_tok.line,
                    column=op_tok.column,
                )
            else:
                break

        return left

    def _parse_term(self) -> ASTNode:
        """term → factor (('*' | '/') factor)*"""
        left = self._parse_factor()

        while True:
            tok = self._current()
            if tok and tok.type == TokenType.OPERATOR and tok.value in ("*", "/"):
                op_tok = self._advance()
                right = self._parse_factor()
                left = BinaryOp(
                    op=op_tok.value,
                    left=left,
                    right=right,
                    line=op_tok.line,
                    column=op_tok.column,
                )
            else:
                break

        return left

    def _parse_factor(self) -> ASTNode:
        """
        factor → INT_LITERAL | FLOAT_LITERAL | IDENTIFIER
               | '(' expression ')' | '-' factor
        """
        tok = self._current()
        if tok is None:
            raise ParseError("Unexpected end of input — expected an expression")

        # Integer literal
        if tok.type == TokenType.INT_LITERAL:
            self._advance()
            return IntLiteral(value=int(tok.value), line=tok.line, column=tok.column)

        # Float literal
        if tok.type == TokenType.FLOAT_LITERAL:
            self._advance()
            return FloatLiteral(value=float(tok.value), line=tok.line, column=tok.column)

        # Identifier (variable reference)
        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            return Identifier(name=tok.value, line=tok.line, column=tok.column)

        # Parenthesised expression
        if tok.type == TokenType.DELIMITER and tok.value == "(":
            self._advance()  # consume '('
            expr = self._parse_expression()
            self._expect(TokenType.DELIMITER, ")")
            return expr

        # Unary minus
        if tok.type == TokenType.OPERATOR and tok.value == "-":
            op_tok = self._advance()
            operand = self._parse_factor()
            return UnaryOp(
                op="-", operand=operand,
                line=op_tok.line, column=op_tok.column,
            )

        raise ParseError(
            f"Unexpected token '{tok.value}' at line {tok.line}, column {tok.column} "
            f"— expected a value or expression",
            token=tok,
        )


# ======================================================================
#  AST → Graphviz DOT source  (for st.graphviz_chart)
# ======================================================================

def ast_to_dot(node: ASTNode, graph_name: str = "AST") -> str:
    """
    Convert an AST into Graphviz DOT source code.

    Returns a string that can be passed directly to `st.graphviz_chart()`.
    Each node gets a unique numeric ID; edges connect parent → child.
    """
    lines: list[str] = []
    counter = [0]  # mutable counter in closure

    def _uid() -> str:
        counter[0] += 1
        return f"n{counter[0]}"

    def _esc(text: str) -> str:
        """Escape characters problematic in DOT labels."""
        return text.replace('"', '\\"').replace('<', '\\<').replace('>', '\\>')

    def _visit(n: ASTNode, parent_id: Optional[str] = None) -> str:
        nid = _uid()

        # Determine label and colour based on node type
        if isinstance(n, Program):
            label, color = "Program", "#58a6ff"
        elif isinstance(n, Declaration):
            label = f"Declare\\n{n.var_type} {n.name}"
            color = "#3fb950"
        elif isinstance(n, Assignment):
            label = f"Assign\\n{n.name} ="
            color = "#ffa657"
        elif isinstance(n, IfStatement):
            label, color = "If", "#f778ba"
        elif isinstance(n, WhileStatement):
            label, color = "While", "#d2a8ff"
        elif isinstance(n, PrintStatement):
            label, color = "Print", "#79c0ff"
        elif isinstance(n, BinaryOp):
            label = f"BinOp\\n{_esc(n.op)}"
            color = "#ffa657"
        elif isinstance(n, UnaryOp):
            label = f"UnaryOp\\n{_esc(n.op)}"
            color = "#ffa657"
        elif isinstance(n, Identifier):
            label = f"ID\\n{n.name}"
            color = "#79c0ff"
        elif isinstance(n, IntLiteral):
            label = f"Int\\n{n.value}"
            color = "#a5d6ff"
        elif isinstance(n, FloatLiteral):
            label = f"Float\\n{n.value}"
            color = "#a5d6ff"
        else:
            label, color = type(n).__name__, "#8b949e"

        lines.append(
            f'  {nid} [label="{label}", style=filled, fillcolor="{color}", '
            f'fontcolor="white", fontname="Inter", fontsize=11, '
            f'shape=box, penwidth=0];'
        )

        if parent_id:
            lines.append(f'  {parent_id} -> {nid} [color="#484f58"];')

        # Recurse into children
        if isinstance(n, Program):
            for s in n.statements:
                _visit(s, nid)
        elif isinstance(n, Declaration):
            if n.initializer:
                _visit(n.initializer, nid)
        elif isinstance(n, Assignment):
            _visit(n.value, nid)
        elif isinstance(n, IfStatement):
            _visit(n.condition, nid)
            if n.then_body:
                then_id = _uid()
                lines.append(f'  {then_id} [label="Then", style=filled, fillcolor="#f778ba", fontcolor="white", fontname="Inter", fontsize=11, shape=box, penwidth=0];')
                lines.append(f'  {nid} -> {then_id} [color="#484f58"];')
                for s in n.then_body:
                    _visit(s, then_id)
            if n.else_body:
                else_id = _uid()
                lines.append(f'  {else_id} [label="Else", style=filled, fillcolor="#f778ba", fontcolor="white", fontname="Inter", fontsize=11, shape=box, penwidth=0];')
                lines.append(f'  {nid} -> {else_id} [color="#484f58"];')
                for s in n.else_body:
                    _visit(s, else_id)
        elif isinstance(n, WhileStatement):
            _visit(n.condition, nid)
            for s in n.body:
                _visit(s, nid)
        elif isinstance(n, PrintStatement):
            _visit(n.expression, nid)
        elif isinstance(n, BinaryOp):
            _visit(n.left, nid)
            _visit(n.right, nid)
        elif isinstance(n, UnaryOp):
            _visit(n.operand, nid)

        return nid

    _visit(node)

    dot = (
        f"digraph {graph_name} {{\n"
        f"  bgcolor=\"#0d1117\";\n"
        f"  rankdir=TB;\n"
        f"  node [margin=0.15, height=0.4];\n"
        f"  edge [arrowsize=0.7];\n"
        + "\n".join(lines)
        + "\n}"
    )
    return dot
