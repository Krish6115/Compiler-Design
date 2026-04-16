"""
Intermediate Code Generator — Three Address Code (TAC)
======================================================

Walks the AST and emits a linear sequence of Three Address Code
instructions.  Each instruction has at most one operator and up to
two operands, making TAC a clean intermediate representation that
is easy to optimise and translate to machine code.

Instruction Format
------------------
    TACInstruction(op, arg1, arg2, result, label)

Examples:
    ('ADD',    'x',  'y',  't1',  None)   →  t1 = x + y
    ('ASSIGN', '5',  None, 'x',   None)   →  x = 5
    ('LABEL',  None, None, None,  'L1')   →  L1:
    ('GOTO',   None, None, 'L2',  None)   →  goto L2
    ('IF_FALSE','t1', None, 'L3', None)   →  if_false t1 goto L3
    ('PRINT',  't1', None, None,  None)   →  print t1

Temporary Variables
-------------------
    t1, t2, t3, ... — auto-incrementing counter.

Labels
------
    L1, L2, L3, ... — for control flow (if/else, while).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from parser.parser import (
    ASTNode, Program, Declaration, Assignment,
    IfStatement, WhileStatement, PrintStatement,
    BinaryOp, UnaryOp, Identifier, IntLiteral, FloatLiteral,
)


# ======================================================================
#  TAC Instruction class
# ======================================================================

@dataclass
class TACInstruction:
    """
    A single Three Address Code instruction.

    Attributes
    ----------
    op : str
        Operation (ADD, SUB, MUL, DIV, ASSIGN, LABEL, GOTO, IF_FALSE,
        PRINT, NEG, EQ, NEQ, LT, GT, LTE, GTE).
    arg1 : str | None
        First operand.
    arg2 : str | None
        Second operand (None for unary / label / goto).
    result : str | None
        Destination variable or label target.
    label : str | None
        Label name (only for LABEL instructions).
    source_line : int
        Source line this instruction relates to (for UI highlighting).
    """
    op: str
    arg1: Optional[str] = None
    arg2: Optional[str] = None
    result: Optional[str] = None
    label: Optional[str] = None
    source_line: int = 0

    def __str__(self) -> str:
        """Pretty-print the instruction in assembly-like format."""
        if self.op == "LABEL":
            return f"{self.label}:"
        if self.op == "GOTO":
            return f"    goto {self.result}"
        if self.op == "IF_FALSE":
            return f"    if_false {self.arg1} goto {self.result}"
        if self.op == "PRINT":
            return f"    print {self.arg1}"
        if self.op == "ASSIGN":
            return f"    {self.result} = {self.arg1}"
        if self.op == "NEG":
            return f"    {self.result} = -{self.arg1}"
        # Binary operations
        op_sym = {
            "ADD": "+", "SUB": "-", "MUL": "*", "DIV": "/",
            "EQ": "==", "NEQ": "!=", "LT": "<", "GT": ">",
            "LTE": "<=", "GTE": ">=",
        }.get(self.op, self.op)
        return f"    {self.result} = {self.arg1} {op_sym} {self.arg2}"


# ======================================================================
#  Operator mapping
# ======================================================================

_OP_MAP = {
    "+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV",
    "==": "EQ", "!=": "NEQ", "<": "LT", ">": "GT",
    "<=": "LTE", ">=": "GTE",
}


# ======================================================================
#  TAC Generator
# ======================================================================

class TACGenerator:
    """
    Generate Three Address Code from a parsed AST.

    Usage
    -----
    >>> gen = TACGenerator()
    >>> gen.generate(ast)
    >>> for instr in gen.instructions:
    ...     print(instr)
    """

    def __init__(self) -> None:
        self.instructions: List[TACInstruction] = []
        self._temp_counter = 0
        self._label_counter = 0

    # ------------------------------------------------------------------
    #  Helpers
    # ------------------------------------------------------------------

    def _new_temp(self) -> str:
        """Allocate a new temporary variable name."""
        self._temp_counter += 1
        return f"t{self._temp_counter}"

    def _new_label(self) -> str:
        """Allocate a new label name."""
        self._label_counter += 1
        return f"L{self._label_counter}"

    def _emit(self, op: str, arg1=None, arg2=None, result=None,
              label=None, source_line=0) -> None:
        """Append an instruction to the output list."""
        self.instructions.append(TACInstruction(
            op=op,
            arg1=str(arg1) if arg1 is not None else None,
            arg2=str(arg2) if arg2 is not None else None,
            result=str(result) if result is not None else None,
            label=label,
            source_line=source_line,
        ))

    # ------------------------------------------------------------------
    #  Public API
    # ------------------------------------------------------------------

    def generate(self, program: Program) -> List[TACInstruction]:
        """
        Generate TAC for the entire program.

        Returns the instruction list (also stored in self.instructions).
        """
        for stmt in program.statements:
            self._visit_stmt(stmt)
        return self.instructions

    # ------------------------------------------------------------------
    #  Statement visitors
    # ------------------------------------------------------------------

    def _visit_stmt(self, node: ASTNode) -> None:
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

    def _visit_declaration(self, node: Declaration) -> None:
        """int x = expr;  →  t1 = <expr> ; x = t1"""
        if node.initializer:
            val = self._visit_expr(node.initializer)
            self._emit("ASSIGN", arg1=val, result=node.name,
                        source_line=node.line)

    def _visit_assignment(self, node: Assignment) -> None:
        """x = expr;  →  t1 = <expr> ; x = t1"""
        val = self._visit_expr(node.value)
        self._emit("ASSIGN", arg1=val, result=node.name,
                    source_line=node.line)

    def _visit_if(self, node: IfStatement) -> None:
        """
        if (cond) { then } else { else }
        →
            t1 = <cond>
            if_false t1 goto L_else
            <then body>
            goto L_end
        L_else:
            <else body>
        L_end:
        """
        cond = self._visit_expr(node.condition)

        if node.else_body:
            label_else = self._new_label()
            label_end = self._new_label()

            self._emit("IF_FALSE", arg1=cond, result=label_else,
                        source_line=node.line)

            for stmt in node.then_body:
                self._visit_stmt(stmt)

            self._emit("GOTO", result=label_end, source_line=node.line)
            self._emit("LABEL", label=label_else, source_line=node.line)

            for stmt in node.else_body:
                self._visit_stmt(stmt)

            self._emit("LABEL", label=label_end, source_line=node.line)
        else:
            label_end = self._new_label()
            self._emit("IF_FALSE", arg1=cond, result=label_end,
                        source_line=node.line)

            for stmt in node.then_body:
                self._visit_stmt(stmt)

            self._emit("LABEL", label=label_end, source_line=node.line)

    def _visit_while(self, node: WhileStatement) -> None:
        """
        while (cond) { body }
        →
        L_start:
            t1 = <cond>
            if_false t1 goto L_end
            <body>
            goto L_start
        L_end:
        """
        label_start = self._new_label()
        label_end = self._new_label()

        self._emit("LABEL", label=label_start, source_line=node.line)

        cond = self._visit_expr(node.condition)
        self._emit("IF_FALSE", arg1=cond, result=label_end,
                    source_line=node.line)

        for stmt in node.body:
            self._visit_stmt(stmt)

        self._emit("GOTO", result=label_start, source_line=node.line)
        self._emit("LABEL", label=label_end, source_line=node.line)

    def _visit_print(self, node: PrintStatement) -> None:
        """print(expr);  →  t1 = <expr> ; print t1"""
        val = self._visit_expr(node.expression)
        self._emit("PRINT", arg1=val, source_line=node.line)

    # ------------------------------------------------------------------
    #  Expression visitors (return the name holding the result)
    # ------------------------------------------------------------------

    def _visit_expr(self, node: ASTNode) -> str:
        """
        Evaluate an expression and return the temp/variable name
        holding the result.
        """
        if isinstance(node, IntLiteral):
            return str(node.value)

        if isinstance(node, FloatLiteral):
            return str(node.value)

        if isinstance(node, Identifier):
            return node.name

        if isinstance(node, UnaryOp):
            operand = self._visit_expr(node.operand)
            temp = self._new_temp()
            self._emit("NEG", arg1=operand, result=temp,
                        source_line=node.line)
            return temp

        if isinstance(node, BinaryOp):
            left = self._visit_expr(node.left)
            right = self._visit_expr(node.right)
            temp = self._new_temp()
            tac_op = _OP_MAP.get(node.op, node.op)
            self._emit(tac_op, arg1=left, arg2=right, result=temp,
                        source_line=node.line)
            return temp

        # Fallback
        return "?"
