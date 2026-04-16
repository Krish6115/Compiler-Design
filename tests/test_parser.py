"""
Unit tests for the Parser module.

Covers:
    - Simple declarations (with and without initializer)
    - Assignments
    - Arithmetic expression precedence
    - If / else statements
    - While loops
    - Print statements
    - Unary negation
    - Nested expressions
    - Parse error handling
    - Full program parsing
    - AST-to-DOT conversion
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from lexer.lexer import Lexer
from parser.parser import (
    Parser, ParseError, ast_to_dot,
    Program, Declaration, Assignment, IfStatement, WhileStatement,
    PrintStatement, BinaryOp, UnaryOp, Identifier, IntLiteral, FloatLiteral,
)


def _parse(source: str) -> Program:
    """Helper: tokenize + parse in one step."""
    tokens = Lexer().tokenize(source)
    return Parser(tokens).parse()


class TestDeclarations(unittest.TestCase):
    """Variable declaration parsing."""

    def test_declaration_with_init(self):
        ast = _parse("int x = 5;")
        self.assertEqual(len(ast.statements), 1)
        decl = ast.statements[0]
        self.assertIsInstance(decl, Declaration)
        self.assertEqual(decl.var_type, "int")
        self.assertEqual(decl.name, "x")
        self.assertIsInstance(decl.initializer, IntLiteral)
        self.assertEqual(decl.initializer.value, 5)

    def test_declaration_without_init(self):
        """declaration → type IDENTIFIER ';'  (no initializer)."""
        ast = _parse("float y;")
        decl = ast.statements[0]
        self.assertIsInstance(decl, Declaration)
        self.assertEqual(decl.var_type, "float")
        self.assertEqual(decl.name, "y")
        self.assertIsNone(decl.initializer)

    def test_declaration_float_literal(self):
        ast = _parse("float pi = 3.14;")
        decl = ast.statements[0]
        self.assertIsInstance(decl.initializer, FloatLiteral)
        self.assertAlmostEqual(decl.initializer.value, 3.14)


class TestAssignments(unittest.TestCase):
    """Assignment parsing."""

    def test_simple_assignment(self):
        ast = _parse("x = 10;")
        stmt = ast.statements[0]
        self.assertIsInstance(stmt, Assignment)
        self.assertEqual(stmt.name, "x")
        self.assertIsInstance(stmt.value, IntLiteral)

    def test_assignment_with_expression(self):
        ast = _parse("x = a + b;")
        stmt = ast.statements[0]
        self.assertIsInstance(stmt.value, BinaryOp)
        self.assertEqual(stmt.value.op, "+")


class TestExpressionPrecedence(unittest.TestCase):
    """Operator precedence (*, / before +, -)."""

    def test_add_mul_precedence(self):
        """3 + 4 * 2  →  3 + (4 * 2)"""
        ast = _parse("x = 3 + 4 * 2;")
        expr = ast.statements[0].value  # BinaryOp(+)
        self.assertIsInstance(expr, BinaryOp)
        self.assertEqual(expr.op, "+")
        self.assertIsInstance(expr.left, IntLiteral)
        self.assertEqual(expr.left.value, 3)
        self.assertIsInstance(expr.right, BinaryOp)
        self.assertEqual(expr.right.op, "*")

    def test_parenthesised_expression(self):
        """(3 + 4) * 2  →  (3 + 4) * 2"""
        ast = _parse("x = (3 + 4) * 2;")
        expr = ast.statements[0].value
        self.assertEqual(expr.op, "*")
        self.assertIsInstance(expr.left, BinaryOp)
        self.assertEqual(expr.left.op, "+")

    def test_left_associativity(self):
        """1 - 2 - 3  →  (1 - 2) - 3"""
        ast = _parse("x = 1 - 2 - 3;")
        expr = ast.statements[0].value
        self.assertEqual(expr.op, "-")
        self.assertIsInstance(expr.left, BinaryOp)
        self.assertEqual(expr.left.op, "-")


class TestUnaryOp(unittest.TestCase):
    """Unary negation."""

    def test_unary_minus(self):
        ast = _parse("x = -5;")
        expr = ast.statements[0].value
        self.assertIsInstance(expr, UnaryOp)
        self.assertEqual(expr.op, "-")
        self.assertIsInstance(expr.operand, IntLiteral)

    def test_double_negation(self):
        ast = _parse("x = - -3;")
        expr = ast.statements[0].value
        self.assertIsInstance(expr, UnaryOp)
        self.assertIsInstance(expr.operand, UnaryOp)


class TestControlFlow(unittest.TestCase):
    """If/else and while parsing."""

    def test_if_simple(self):
        ast = _parse("if (x > 0) { print(x); }")
        stmt = ast.statements[0]
        self.assertIsInstance(stmt, IfStatement)
        self.assertIsInstance(stmt.condition, BinaryOp)
        self.assertEqual(stmt.condition.op, ">")
        self.assertEqual(len(stmt.then_body), 1)
        self.assertEqual(len(stmt.else_body), 0)

    def test_if_else(self):
        ast = _parse("if (a == 1) { x = 1; } else { x = 2; }")
        stmt = ast.statements[0]
        self.assertIsInstance(stmt, IfStatement)
        self.assertEqual(len(stmt.then_body), 1)
        self.assertEqual(len(stmt.else_body), 1)

    def test_while(self):
        ast = _parse("while (i > 0) { i = i - 1; }")
        stmt = ast.statements[0]
        self.assertIsInstance(stmt, WhileStatement)
        self.assertIsInstance(stmt.condition, BinaryOp)
        self.assertEqual(len(stmt.body), 1)


class TestPrint(unittest.TestCase):
    """Print statement parsing."""

    def test_print_identifier(self):
        ast = _parse("print(x);")
        stmt = ast.statements[0]
        self.assertIsInstance(stmt, PrintStatement)
        self.assertIsInstance(stmt.expression, Identifier)

    def test_print_expression(self):
        ast = _parse("print(a + b);")
        stmt = ast.statements[0]
        self.assertIsInstance(stmt.expression, BinaryOp)


class TestParseErrors(unittest.TestCase):
    """Error handling."""

    def test_missing_semicolon(self):
        with self.assertRaises(ParseError):
            _parse("int x = 5")

    def test_missing_closing_paren(self):
        with self.assertRaises(ParseError):
            _parse("print(x;")

    def test_missing_closing_brace(self):
        with self.assertRaises(ParseError):
            _parse("if (x > 0) { print(x); ")

    def test_unexpected_token(self):
        with self.assertRaises(ParseError):
            _parse("; ;")

    def test_error_has_position(self):
        try:
            _parse("int = 5;")
            self.fail("Should have raised ParseError")
        except ParseError as e:
            self.assertTrue(e.line > 0)


class TestFullPrograms(unittest.TestCase):
    """Parse complete multi-statement programs."""

    def test_multi_statement(self):
        code = "int a = 5;\nint b = 10;\nint c = a + b;\nprint(c);\n"
        ast = _parse(code)
        self.assertEqual(len(ast.statements), 4)

    def test_comprehensive_program(self):
        code = (
            "int n = 5;\n"
            "int result = 1;\n"
            "int i = 1;\n"
            "while (i <= n) {\n"
            "    result = result * i;\n"
            "    i = i + 1;\n"
            "}\n"
            "print(result);\n"
            "if (result > 100) {\n"
            "    print(1);\n"
            "} else {\n"
            "    print(0);\n"
            "}\n"
        )
        ast = _parse(code)
        # 3 declarations + 1 while + 1 print + 1 if = 6
        self.assertEqual(len(ast.statements), 6)


class TestASTToDict(unittest.TestCase):
    """to_dict() serialisation."""

    def test_to_dict_basic(self):
        ast = _parse("int x = 5;")
        d = ast.to_dict()
        self.assertEqual(d["type"], "Program")
        self.assertEqual(len(d["children"]), 1)
        child = d["children"][0]
        self.assertEqual(child["type"], "Declaration")
        self.assertEqual(child["name"], "x")


class TestASTToDot(unittest.TestCase):
    """Graphviz DOT generation."""

    def test_dot_output_is_string(self):
        ast = _parse("int x = 5;")
        dot = ast_to_dot(ast)
        self.assertIsInstance(dot, str)
        self.assertIn("digraph", dot)
        self.assertIn("Program", dot)
        self.assertIn("Declare", dot)


if __name__ == "__main__":
    unittest.main()
