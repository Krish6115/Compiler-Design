"""
Unit tests for the TAC Generator module.

Covers:
    - Simple assignments and declarations
    - Arithmetic expressions (temporary generation)
    - If/else control flow (labels, conditional jumps)
    - While loops (labels, backward jumps)
    - Print statements
    - Unary negation
    - Nested expressions
    - TACInstruction string formatting
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from lexer.lexer import Lexer
from parser.parser import Parser
from intermediate.tac_generator import TACGenerator, TACInstruction


def _generate(source: str) -> list[TACInstruction]:
    """Helper: tokenize → parse → generate TAC."""
    tokens = Lexer().tokenize(source)
    ast = Parser(tokens).parse()
    gen = TACGenerator()
    return gen.generate(ast)


class TestSimpleTAC(unittest.TestCase):
    """Basic TAC generation."""

    def test_declaration_with_literal(self):
        instrs = _generate("int x = 5;")
        self.assertEqual(len(instrs), 1)
        self.assertEqual(instrs[0].op, "ASSIGN")
        self.assertEqual(instrs[0].arg1, "5")
        self.assertEqual(instrs[0].result, "x")

    def test_declaration_without_init(self):
        instrs = _generate("int x;")
        self.assertEqual(len(instrs), 0)  # no instruction needed

    def test_assignment(self):
        instrs = _generate("x = 10;")
        self.assertEqual(instrs[0].op, "ASSIGN")
        self.assertEqual(instrs[0].result, "x")


class TestArithmeticTAC(unittest.TestCase):
    """Arithmetic expression TAC generation."""

    def test_binary_add(self):
        instrs = _generate("int x = a + b;")
        # Should produce: t1 = a + b, then x = t1
        self.assertTrue(any(i.op == "ADD" for i in instrs))
        self.assertEqual(instrs[-1].op, "ASSIGN")
        self.assertEqual(instrs[-1].result, "x")

    def test_complex_expression(self):
        """3 + 4 * 2 should produce MUL before ADD."""
        instrs = _generate("int x = 3 + 4 * 2;")
        ops = [i.op for i in instrs]
        self.assertIn("MUL", ops)
        self.assertIn("ADD", ops)
        # MUL should come before ADD (precedence respected in AST)
        self.assertTrue(ops.index("MUL") < ops.index("ADD"))

    def test_temporaries_increment(self):
        instrs = _generate("int x = a + b;\nint y = c + d;")
        temps = [i.result for i in instrs if i.result and i.result.startswith("t")]
        self.assertEqual(temps[0], "t1")
        self.assertEqual(temps[1], "t2")


class TestControlFlowTAC(unittest.TestCase):
    """Control flow TAC generation."""

    def test_if_generates_labels(self):
        instrs = _generate("if (x > 0) { print(x); }")
        ops = [i.op for i in instrs]
        self.assertIn("IF_FALSE", ops)
        self.assertIn("LABEL", ops)

    def test_if_else_generates_goto(self):
        instrs = _generate("if (x > 0) { print(1); } else { print(0); }")
        ops = [i.op for i in instrs]
        self.assertIn("IF_FALSE", ops)
        self.assertIn("GOTO", ops)
        # Should have 2 labels (else + end)
        label_count = sum(1 for i in instrs if i.op == "LABEL")
        self.assertEqual(label_count, 2)

    def test_while_generates_loop(self):
        instrs = _generate("while (i > 0) { i = i - 1; }")
        ops = [i.op for i in instrs]
        self.assertIn("LABEL", ops)
        self.assertIn("IF_FALSE", ops)
        self.assertIn("GOTO", ops)
        # Should have 2 labels (start + end)
        label_count = sum(1 for i in instrs if i.op == "LABEL")
        self.assertEqual(label_count, 2)


class TestPrintTAC(unittest.TestCase):
    """Print statement TAC."""

    def test_print_simple(self):
        instrs = _generate("print(x);")
        self.assertEqual(instrs[-1].op, "PRINT")
        self.assertEqual(instrs[-1].arg1, "x")


class TestUnaryTAC(unittest.TestCase):
    """Unary operation TAC."""

    def test_negation(self):
        instrs = _generate("int x = -5;")
        self.assertTrue(any(i.op == "NEG" for i in instrs))


class TestTACInstructionStr(unittest.TestCase):
    """Pretty-print formatting."""

    def test_assign_format(self):
        i = TACInstruction(op="ASSIGN", arg1="5", result="x")
        self.assertEqual(str(i), "    x = 5")

    def test_add_format(self):
        i = TACInstruction(op="ADD", arg1="a", arg2="b", result="t1")
        self.assertEqual(str(i), "    t1 = a + b")

    def test_label_format(self):
        i = TACInstruction(op="LABEL", label="L1")
        self.assertEqual(str(i), "L1:")

    def test_goto_format(self):
        i = TACInstruction(op="GOTO", result="L2")
        self.assertEqual(str(i), "    goto L2")

    def test_if_false_format(self):
        i = TACInstruction(op="IF_FALSE", arg1="t1", result="L3")
        self.assertEqual(str(i), "    if_false t1 goto L3")


if __name__ == "__main__":
    unittest.main()
