"""
Annotated AST — Types & Scope Information on Each Node
======================================================

Walks the AST after semantic analysis and produces an "annotated" version
of each node with type and scope information attached.  This is then
rendered as a richer Graphviz tree where each node shows its inferred
type, scope level, and any semantic issues.

The annotator does NOT modify the original AST — it produces a parallel
annotation dict keyed by node id.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Dict, List

from parser.parser import (
    ASTNode, Program, Declaration, Assignment,
    IfStatement, WhileStatement, PrintStatement,
    BinaryOp, UnaryOp, Identifier, IntLiteral, FloatLiteral,
)
from semantic.analyzer import SemanticAnalyzer, SymbolEntry


# ======================================================================
#  Annotation data
# ======================================================================

@dataclass
class NodeAnnotation:
    """
    Semantic annotation for a single AST node.

    Attributes
    ----------
    inferred_type : str | None
        Inferred type ('int', 'float', or None).
    scope_level : int
        The scope nesting depth when this node was visited.
    scope_name : str
        The scope name ('global', 'if-body', etc.).
    notes : list[str]
        Additional notes (e.g. "widening cast", "undeclared").
    """
    inferred_type: Optional[str] = None
    scope_level: int = 0
    scope_name: str = "global"
    notes: List[str] = field(default_factory=list)


# ======================================================================
#  Annotator
# ======================================================================

class ASTAnnotator:
    """
    Walk the AST with semantic context and produce annotations.

    Usage
    -----
    >>> annotator = ASTAnnotator(semantic_analyzer)
    >>> annotations = annotator.annotate(ast)
    >>> dot = annotator.to_dot(ast, annotations)
    """

    def __init__(self, analyzer: SemanticAnalyzer) -> None:
        self._analyzer = analyzer
        # Build a quick lookup: variable name → SymbolEntry (last declared)
        self._symbols: Dict[str, SymbolEntry] = {}
        for sym in analyzer.symbols:
            self._symbols[sym.name] = sym

    def annotate(self, program: Program) -> Dict[int, NodeAnnotation]:
        """
        Produce annotations for every node in the AST.

        Returns a dict keyed by id(node) → NodeAnnotation.
        """
        annotations: Dict[int, NodeAnnotation] = {}
        self._visit(program, annotations, scope_level=0, scope_name="global")
        return annotations

    # ------------------------------------------------------------------
    #  Internal visitors
    # ------------------------------------------------------------------

    def _visit(self, node: ASTNode, ann: Dict[int, NodeAnnotation],
               scope_level: int, scope_name: str) -> Optional[str]:
        """Visit a node, record its annotation, return inferred type."""

        if isinstance(node, Program):
            ann[id(node)] = NodeAnnotation(
                inferred_type=None,
                scope_level=scope_level,
                scope_name=scope_name,
            )
            for stmt in node.statements:
                self._visit(stmt, ann, scope_level, scope_name)
            return None

        if isinstance(node, Declaration):
            notes = []
            init_type = None
            if node.initializer:
                init_type = self._visit(node.initializer, ann, scope_level, scope_name)
                if init_type and init_type != node.var_type:
                    if node.var_type == "int" and init_type == "float":
                        notes.append("narrowing cast (float→int)")
                    elif node.var_type == "float" and init_type == "int":
                        notes.append("widening cast (int→float)")
            ann[id(node)] = NodeAnnotation(
                inferred_type=node.var_type,
                scope_level=scope_level,
                scope_name=scope_name,
                notes=notes,
            )
            return node.var_type

        if isinstance(node, Assignment):
            val_type = self._visit(node.value, ann, scope_level, scope_name)
            sym = self._symbols.get(node.name)
            notes = []
            decl_type = sym.var_type if sym else None
            if decl_type and val_type and decl_type != val_type:
                notes.append(f"cast {val_type}→{decl_type}")
            ann[id(node)] = NodeAnnotation(
                inferred_type=decl_type,
                scope_level=scope_level,
                scope_name=scope_name,
                notes=notes,
            )
            return decl_type

        if isinstance(node, IfStatement):
            cond_type = self._visit(node.condition, ann, scope_level, scope_name)
            ann[id(node)] = NodeAnnotation(
                inferred_type="bool",
                scope_level=scope_level,
                scope_name=scope_name,
            )
            for s in node.then_body:
                self._visit(s, ann, scope_level + 1, "if-body")
            for s in node.else_body:
                self._visit(s, ann, scope_level + 1, "else-body")
            return None

        if isinstance(node, WhileStatement):
            self._visit(node.condition, ann, scope_level, scope_name)
            ann[id(node)] = NodeAnnotation(
                inferred_type="bool",
                scope_level=scope_level,
                scope_name=scope_name,
            )
            for s in node.body:
                self._visit(s, ann, scope_level + 1, "while-body")
            return None

        if isinstance(node, PrintStatement):
            expr_type = self._visit(node.expression, ann, scope_level, scope_name)
            ann[id(node)] = NodeAnnotation(
                inferred_type=expr_type,
                scope_level=scope_level,
                scope_name=scope_name,
            )
            return None

        if isinstance(node, BinaryOp):
            left_type = self._visit(node.left, ann, scope_level, scope_name)
            right_type = self._visit(node.right, ann, scope_level, scope_name)
            if node.op in ("==", "!=", "<", ">", "<=", ">="):
                result_type = "int"  # comparison → boolean (int)
            elif left_type == "float" or right_type == "float":
                result_type = "float"
            else:
                result_type = "int"
            ann[id(node)] = NodeAnnotation(
                inferred_type=result_type,
                scope_level=scope_level,
                scope_name=scope_name,
            )
            return result_type

        if isinstance(node, UnaryOp):
            operand_type = self._visit(node.operand, ann, scope_level, scope_name)
            ann[id(node)] = NodeAnnotation(
                inferred_type=operand_type,
                scope_level=scope_level,
                scope_name=scope_name,
            )
            return operand_type

        if isinstance(node, Identifier):
            sym = self._symbols.get(node.name)
            var_type = sym.var_type if sym else None
            notes = [] if sym else ["undeclared"]
            ann[id(node)] = NodeAnnotation(
                inferred_type=var_type,
                scope_level=scope_level,
                scope_name=scope_name,
                notes=notes,
            )
            return var_type

        if isinstance(node, IntLiteral):
            ann[id(node)] = NodeAnnotation(
                inferred_type="int",
                scope_level=scope_level,
                scope_name=scope_name,
            )
            return "int"

        if isinstance(node, FloatLiteral):
            ann[id(node)] = NodeAnnotation(
                inferred_type="float",
                scope_level=scope_level,
                scope_name=scope_name,
            )
            return "float"

        return None

    # ------------------------------------------------------------------
    #  Annotated DOT generation
    # ------------------------------------------------------------------

    def to_dot(self, node: ASTNode,
               annotations: Dict[int, NodeAnnotation]) -> str:
        """
        Convert the annotated AST into a Graphviz DOT string.

        Each node label includes:
          - Node type
          - Value/name
          - Inferred type (in blue)
          - Scope level
          - Any notes (in italic)
        """
        lines: list[str] = []
        counter = [0]

        def _uid() -> str:
            counter[0] += 1
            return f"a{counter[0]}"

        def _esc(text: str) -> str:
            return text.replace('"', '\\"').replace('<', '\\<').replace('>', '\\>')

        def _visit_dot(n: ASTNode, parent_id: Optional[str] = None) -> str:
            nid = _uid()
            ann = annotations.get(id(n))
            type_str = ann.inferred_type if ann else "?"
            scope_str = f"S{ann.scope_level}" if ann else "?"
            notes_str = ", ".join(ann.notes) if ann and ann.notes else ""

            # Build label lines
            if isinstance(n, Program):
                label = "Program"
                color = "#58a6ff"
            elif isinstance(n, Declaration):
                label = f"Declare {n.var_type} {n.name}"
                color = "#3fb950"
            elif isinstance(n, Assignment):
                label = f"Assign {n.name}"
                color = "#ffa657"
            elif isinstance(n, IfStatement):
                label = "If"
                color = "#f778ba"
            elif isinstance(n, WhileStatement):
                label = "While"
                color = "#d2a8ff"
            elif isinstance(n, PrintStatement):
                label = "Print"
                color = "#79c0ff"
            elif isinstance(n, BinaryOp):
                label = f"BinOp {_esc(n.op)}"
                color = "#ffa657"
            elif isinstance(n, UnaryOp):
                label = f"Unary {_esc(n.op)}"
                color = "#ffa657"
            elif isinstance(n, Identifier):
                label = f"ID: {n.name}"
                color = "#79c0ff"
            elif isinstance(n, IntLiteral):
                label = f"Int: {n.value}"
                color = "#a5d6ff"
            elif isinstance(n, FloatLiteral):
                label = f"Float: {n.value}"
                color = "#a5d6ff"
            else:
                label = type(n).__name__
                color = "#8b949e"

            # Compose multi-line label with annotations
            full_label = f"{_esc(label)}"
            if type_str:
                full_label += f"\\ntype: {type_str}"
            full_label += f"\\nscope: {scope_str}"
            if notes_str:
                full_label += f"\\n⚠ {_esc(notes_str)}"

            lines.append(
                f'  {nid} [label="{full_label}", style=filled, fillcolor="{color}", '
                f'fontcolor="white", fontname="Inter", fontsize=10, '
                f'shape=box, penwidth=0];'
            )

            if parent_id:
                lines.append(f'  {parent_id} -> {nid} [color="#484f58"];')

            # Recurse
            if isinstance(n, Program):
                for s in n.statements:
                    _visit_dot(s, nid)
            elif isinstance(n, Declaration):
                if n.initializer:
                    _visit_dot(n.initializer, nid)
            elif isinstance(n, Assignment):
                _visit_dot(n.value, nid)
            elif isinstance(n, IfStatement):
                _visit_dot(n.condition, nid)
                if n.then_body:
                    then_id = _uid()
                    lines.append(f'  {then_id} [label="Then", style=filled, fillcolor="#f778ba", fontcolor="white", fontname="Inter", fontsize=10, shape=box, penwidth=0];')
                    lines.append(f'  {nid} -> {then_id} [color="#484f58"];')
                    for s in n.then_body:
                        _visit_dot(s, then_id)
                if n.else_body:
                    else_id = _uid()
                    lines.append(f'  {else_id} [label="Else", style=filled, fillcolor="#f778ba", fontcolor="white", fontname="Inter", fontsize=10, shape=box, penwidth=0];')
                    lines.append(f'  {nid} -> {else_id} [color="#484f58"];')
                    for s in n.else_body:
                        _visit_dot(s, else_id)
            elif isinstance(n, WhileStatement):
                _visit_dot(n.condition, nid)
                for s in n.body:
                    _visit_dot(s, nid)
            elif isinstance(n, PrintStatement):
                _visit_dot(n.expression, nid)
            elif isinstance(n, BinaryOp):
                _visit_dot(n.left, nid)
                _visit_dot(n.right, nid)
            elif isinstance(n, UnaryOp):
                _visit_dot(n.operand, nid)

            return nid

        _visit_dot(node)

        dot = (
            "digraph AnnotatedAST {\n"
            '  bgcolor="#0d1117";\n'
            "  rankdir=TB;\n"
            "  node [margin=0.15, height=0.5];\n"
            "  edge [arrowsize=0.7];\n"
            + "\n".join(lines)
            + "\n}"
        )
        return dot
