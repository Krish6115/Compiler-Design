"""
Unit tests for the Semantic Analyzer module.

Covers:
    - Valid programs (no errors)
    - Undeclared variable usage
    - Duplicate declarations
    - Type mismatch warnings
    - Scope isolation (block scoping)
    - Nested scopes (if/else, while)
    - Expression type inference
    - Symbol table population
    - Scope events
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from lexer.lexer import Lexer
from parser.parser import Parser
from semantic.analyzer import SemanticAnalyzer, Severity


def _analyze(source: str) -> SemanticAnalyzer:
    """Helper: tokenize → parse → analyze in one step."""
    tokens = Lexer().tokenize(source)
    ast = Parser(tokens).parse()
    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)
    return analyzer


class TestValidPrograms(unittest.TestCase):
    """Programs that should have zero errors."""

    def test_simple_declarations(self):
        a = _analyze("int x = 5;\nint y = 10;\n")
        self.assertFalse(a.has_errors())
        self.assertEqual(len(a.symbols), 2)

    def test_declaration_and_assignment(self):
        a = _analyze("int x = 1;\nx = 2;\n")
        self.assertFalse(a.has_errors())

    def test_arithmetic(self):
        a = _analyze("int a = 3;\nint b = 4;\nint c = a + b;\n")
        self.assertFalse(a.has_errors())
        self.assertEqual(len(a.symbols), 3)

    def test_print(self):
        a = _analyze("int x = 42;\nprint(x);\n")
        self.assertFalse(a.has_errors())

    def test_if_else(self):
        code = (
            "int x = 10;\n"
            "if (x > 5) {\n"
            "    print(x);\n"
            "} else {\n"
            "    print(0);\n"
            "}\n"
        )
        a = _analyze(code)
        self.assertFalse(a.has_errors())

    def test_while_loop(self):
        code = (
            "int i = 5;\n"
            "while (i > 0) {\n"
            "    print(i);\n"
            "    i = i - 1;\n"
            "}\n"
        )
        a = _analyze(code)
        self.assertFalse(a.has_errors())

    def test_declaration_without_init(self):
        a = _analyze("int x;\n")
        self.assertFalse(a.has_errors())
        self.assertEqual(len(a.symbols), 1)
        self.assertEqual(a.symbols[0].name, "x")


class TestUndeclaredVariable(unittest.TestCase):
    """Undeclared variable detection."""

    def test_use_before_declare(self):
        a = _analyze("x = 5;\n")
        self.assertTrue(a.has_errors())
        self.assertIn("Undeclared", a.errors[0].message)

    def test_undeclared_in_expression(self):
        a = _analyze("int a = 1;\nint b = a + c;\n")
        self.assertTrue(a.has_errors())
        self.assertIn("'c'", a.errors[0].message)

    def test_undeclared_in_print(self):
        a = _analyze("print(z);\n")
        self.assertTrue(a.has_errors())


class TestDuplicateDeclaration(unittest.TestCase):
    """Duplicate declaration in the same scope."""

    def test_same_scope_duplicate(self):
        a = _analyze("int x = 1;\nint x = 2;\n")
        self.assertTrue(a.has_errors())
        self.assertIn("already declared", a.errors[0].message)

    def test_different_scope_ok(self):
        """Same name in different scopes should be fine."""
        code = (
            "int x = 1;\n"
            "if (x > 0) {\n"
            "    int x = 2;\n"
            "    print(x);\n"
            "}\n"
        )
        a = _analyze(code)
        self.assertFalse(a.has_errors())


class TestTypeMismatch(unittest.TestCase):
    """Type mismatch warnings."""

    def test_float_to_int_warning(self):
        a = _analyze("int x = 3.14;\n")
        warnings = a.warnings
        self.assertTrue(len(warnings) > 0)
        self.assertIn("precision", warnings[0].message)

    def test_int_to_float_no_warning(self):
        """int → float is a safe widening cast, no warning."""
        a = _analyze("float x = 5;\n")
        self.assertEqual(len(a.warnings), 0)


class TestTypeInference(unittest.TestCase):
    """Expression type inference."""

    def test_int_plus_int(self):
        a = _analyze("int a = 1;\nint b = 2;\nint c = a + b;\n")
        self.assertFalse(a.has_errors())
        self.assertEqual(len(a.warnings), 0)

    def test_int_plus_float(self):
        """int + float → float; assigning to int should warn."""
        a = _analyze("int a = 1;\nfloat b = 2.0;\nint c = a + b;\n")
        self.assertTrue(len(a.warnings) > 0)


class TestSymbolTable(unittest.TestCase):
    """Symbol table population checks."""

    def test_symbol_fields(self):
        a = _analyze("int count = 0;\n")
        sym = a.symbols[0]
        self.assertEqual(sym.name, "count")
        self.assertEqual(sym.var_type, "int")
        self.assertEqual(sym.scope_level, 0)
        self.assertEqual(sym.scope_name, "global")
        self.assertGreaterEqual(sym.memory_offset, 0)
        self.assertGreater(sym.line_declared, 0)

    def test_multiple_scopes(self):
        code = (
            "int a = 1;\n"
            "if (a > 0) {\n"
            "    int b = 2;\n"
            "}\n"
        )
        a = _analyze(code)
        self.assertEqual(len(a.symbols), 2)
        self.assertEqual(a.symbols[0].scope_level, 0)
        self.assertEqual(a.symbols[1].scope_level, 1)


class TestScopeEvents(unittest.TestCase):
    """Scope push/pop event logging."""

    def test_global_scope_events(self):
        a = _analyze("int x = 1;\n")
        pushes = [e for e in a.scope_events if e.action == "PUSH"]
        pops = [e for e in a.scope_events if e.action == "POP"]
        self.assertEqual(len(pushes), 1)  # global
        self.assertEqual(len(pops), 1)

    def test_if_creates_scope(self):
        code = "int x = 1;\nif (x > 0) {\n    print(x);\n}\n"
        a = _analyze(code)
        pushes = [e for e in a.scope_events if e.action == "PUSH"]
        self.assertEqual(len(pushes), 2)  # global + if-body


if __name__ == "__main__":
    unittest.main()
