"""
Semantic Analyzer — Scoped Symbol Table & Type Checking
=======================================================

Walks the AST produced by the parser and performs semantic checks:

1. **Symbol Table Management**
   - Scope stack of hash-maps (dict per scope level).
   - New scope pushed on entering a block ({), popped on exit (}).
   - Global scope (level 0) is always at the bottom.

2. **Checks Performed**
   - Undeclared variable usage → SemanticError
   - Duplicate declaration in the same scope → SemanticError
   - Type mismatch on assignment (int ← float) → SemanticWarning
   - Type inference for expressions (int + float → float)

3. **Output**
   - Populated symbol table (list of SymbolEntry)
   - List of SemanticError / SemanticWarning objects with positions
   - Scope-event log for UI visualization

Design
------
The analyzer does a single post-order walk of the AST.  Each expression
node returns its inferred type so the parent can check compatibility.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional, Dict

from parser.parser import (
    ASTNode, Program, Declaration, Assignment,
    IfStatement, WhileStatement, PrintStatement,
    BinaryOp, UnaryOp, Identifier, IntLiteral, FloatLiteral,
)


# ======================================================================
#  Data structures
# ======================================================================

class Severity(Enum):
    ERROR = auto()
    WARNING = auto()


@dataclass
class SemanticIssue:
    """
    A problem found during semantic analysis.

    Attributes
    ----------
    severity : Severity
        ERROR or WARNING.
    message : str
        Human-readable description.
    line : int
        Source line where the issue was detected.
    column : int
        Source column.
    """
    severity: Severity
    message: str
    line: int = 0
    column: int = 0

    @property
    def is_error(self) -> bool:
        return self.severity == Severity.ERROR

    def __repr__(self) -> str:
        tag = "ERROR" if self.is_error else "WARN"
        return f"[{tag}] Line {self.line}: {self.message}"


@dataclass
class SymbolEntry:
    """
    One entry in the symbol table.

    Attributes
    ----------
    name : str
        Variable name.
    var_type : str
        Declared type ('int' or 'float').
    scope_level : int
        Nesting depth (0 = global).
    scope_name : str
        Descriptive name for the scope (e.g. 'global', 'if-body', 'while-body').
    memory_offset : int
        Simulated memory offset (incremented by 4 bytes per variable).
    line_declared : int
        Source line where the variable was declared.
    """
    name: str
    var_type: str
    scope_level: int
    scope_name: str
    memory_offset: int
    line_declared: int


@dataclass
class ScopeEvent:
    """
    Logged whenever a scope is pushed or popped (for UI timeline).

    Attributes
    ----------
    action : str
        'PUSH' or 'POP'.
    level : int
        The scope level after the action.
    name : str
        Descriptive scope name.
    line : int
        Source line associated with the event.
    """
    action: str      # "PUSH" or "POP"
    level: int
    name: str
    line: int = 0


# ======================================================================
#  Semantic Analyzer
# ======================================================================

class SemanticAnalyzer:
    """
    Walk the AST and populate the symbol table while checking for
    semantic errors.

    Usage
    -----
    >>> analyzer = SemanticAnalyzer()
    >>> analyzer.analyze(ast)
    >>> print(analyzer.symbols)   # list[SymbolEntry]
    >>> print(analyzer.issues)    # list[SemanticIssue]
    """

    def __init__(self) -> None:
        # Stack of scopes — each scope is a dict[name → SymbolEntry]
        self._scope_stack: List[Dict[str, SymbolEntry]] = []

        # Flat list of all symbols ever declared (for UI table)
        self.symbols: List[SymbolEntry] = []

        # Errors and warnings
        self.issues: List[SemanticIssue] = []

        # Scope event log (for UI timeline)
        self.scope_events: List[ScopeEvent] = []

        # Memory offset counter (simplified: 4 bytes per variable)
        self._next_offset = 0

        # Current scope naming context
        self._scope_name = "global"

    # ------------------------------------------------------------------
    #  Scope management
    # ------------------------------------------------------------------

    def _push_scope(self, name: str, line: int = 0) -> None:
        """Enter a new scope."""
        self._scope_stack.append({})
        self._scope_name = name
        self.scope_events.append(ScopeEvent(
            action="PUSH",
            level=self._current_level(),
            name=name,
            line=line,
        ))

    def _pop_scope(self, line: int = 0) -> None:
        """Leave the current scope."""
        self.scope_events.append(ScopeEvent(
            action="POP",
            level=self._current_level(),
            name=self._scope_name,
            line=line,
        ))
        self._scope_stack.pop()
        self._scope_name = "global" if not self._scope_stack else self._scope_name

    def _current_level(self) -> int:
        return len(self._scope_stack) - 1

    def _declare(self, name: str, var_type: str, line: int, column: int) -> None:
        """
        Add a variable to the current scope.
        Reports an error if the name is already declared in this scope.
        """
        scope = self._scope_stack[-1]
        if name in scope:
            self.issues.append(SemanticIssue(
                severity=Severity.ERROR,
                message=f"Variable '{name}' already declared in this scope.",
                line=line,
                column=column,
            ))
            return

        entry = SymbolEntry(
            name=name,
            var_type=var_type,
            scope_level=self._current_level(),
            scope_name=self._scope_name,
            memory_offset=self._next_offset,
            line_declared=line,
        )
        self._next_offset += 4
        scope[name] = entry
        self.symbols.append(entry)

    def _lookup(self, name: str) -> Optional[SymbolEntry]:
        """
        Look up *name* from innermost scope outward.
        Returns the SymbolEntry or None if not found.
        """
        for scope in reversed(self._scope_stack):
            if name in scope:
                return scope[name]
        return None

    # ------------------------------------------------------------------
    #  Public API
    # ------------------------------------------------------------------

    def analyze(self, program: Program) -> None:
        """
        Run semantic analysis on the parsed AST.

        After this call, inspect `self.symbols`, `self.issues`, and
        `self.scope_events`.
        """
        self._push_scope("global", line=1)
        for stmt in program.statements:
            self._visit_stmt(stmt)
        self._pop_scope(line=0)

    @property
    def errors(self) -> List[SemanticIssue]:
        return [i for i in self.issues if i.is_error]

    @property
    def warnings(self) -> List[SemanticIssue]:
        return [i for i in self.issues if not i.is_error]

    def has_errors(self) -> bool:
        return any(i.is_error for i in self.issues)

    # ------------------------------------------------------------------
    #  Statement visitors
    # ------------------------------------------------------------------

    def _visit_stmt(self, node: ASTNode) -> None:
        """Dispatch to the appropriate visitor based on node type."""
        if isinstance(node, Declaration):
            self._visit_declaration(node)
        elif isinstance(node, Assignment):
            self._visit_assignment(node)
        elif isinstance(node, IfStatement):
            self._visit_if(node)
        elif isinstance(node, WhileStatement):
            self._visit_while(node)
        elif isinstance(node, PrintStatement):
            self._visit_print(node)
        else:
            # Shouldn't reach here with a well-formed AST
            pass

    def _visit_declaration(self, node: Declaration) -> None:
        """Process a variable declaration."""
        self._declare(node.name, node.var_type, node.line, node.column)

        if node.initializer:
            init_type = self._visit_expr(node.initializer)
            # Type compatibility check
            if init_type and init_type != node.var_type:
                if node.var_type == "int" and init_type == "float":
                    self.issues.append(SemanticIssue(
                        severity=Severity.WARNING,
                        message=(
                            f"Implicit conversion: assigning 'float' to "
                            f"'int' variable '{node.name}' — precision may be lost."
                        ),
                        line=node.line,
                        column=node.column,
                    ))
                # int → float is always safe (widening), no warning needed

    def _visit_assignment(self, node: Assignment) -> None:
        """Process an assignment."""
        entry = self._lookup(node.name)
        if entry is None:
            self.issues.append(SemanticIssue(
                severity=Severity.ERROR,
                message=f"Undeclared variable '{node.name}'.",
                line=node.line,
                column=node.column,
            ))
            return

        expr_type = self._visit_expr(node.value)
        if expr_type and expr_type != entry.var_type:
            if entry.var_type == "int" and expr_type == "float":
                self.issues.append(SemanticIssue(
                    severity=Severity.WARNING,
                    message=(
                        f"Implicit conversion: assigning 'float' to "
                        f"'int' variable '{node.name}' — precision may be lost."
                    ),
                    line=node.line,
                    column=node.column,
                ))

    def _visit_if(self, node: IfStatement) -> None:
        """Process an if/else statement with new scopes for each branch."""
        self._visit_expr(node.condition)

        self._push_scope("if-body", line=node.line)
        for stmt in node.then_body:
            self._visit_stmt(stmt)
        self._pop_scope(line=node.line)

        if node.else_body:
            self._push_scope("else-body", line=node.line)
            for stmt in node.else_body:
                self._visit_stmt(stmt)
            self._pop_scope(line=node.line)

    def _visit_while(self, node: WhileStatement) -> None:
        """Process a while loop with a new scope for the body."""
        self._visit_expr(node.condition)

        self._push_scope("while-body", line=node.line)
        for stmt in node.body:
            self._visit_stmt(stmt)
        self._pop_scope(line=node.line)

    def _visit_print(self, node: PrintStatement) -> None:
        """Process a print statement — just type-check the expression."""
        self._visit_expr(node.expression)

    # ------------------------------------------------------------------
    #  Expression visitors (return inferred type)
    # ------------------------------------------------------------------

    def _visit_expr(self, node: ASTNode) -> Optional[str]:
        """
        Visit an expression node and return its inferred type
        ('int', 'float', or None on error).
        """
        if isinstance(node, IntLiteral):
            return "int"

        if isinstance(node, FloatLiteral):
            return "float"

        if isinstance(node, Identifier):
            entry = self._lookup(node.name)
            if entry is None:
                self.issues.append(SemanticIssue(
                    severity=Severity.ERROR,
                    message=f"Undeclared variable '{node.name}'.",
                    line=node.line,
                    column=node.column,
                ))
                return None
            return entry.var_type

        if isinstance(node, BinaryOp):
            left_type = self._visit_expr(node.left)
            right_type = self._visit_expr(node.right)

            # Comparison operators always produce 'int' (0 or 1)
            if node.op in ("==", "!=", "<", ">", "<=", ">="):
                return "int"

            # Arithmetic: int + int → int; anything with float → float
            if left_type == "float" or right_type == "float":
                return "float"
            return "int"

        if isinstance(node, UnaryOp):
            return self._visit_expr(node.operand)

        return None
