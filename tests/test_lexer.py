"""
Unit tests for the Lexer module.

Covers:
    - Valid input tokenization (keywords, identifiers, literals, operators, delimiters)
    - Positional accuracy (line, column, start/end offsets)
    - Invalid / error token generation
    - Edge cases (empty input, only whitespace, consecutive errors, comments)
    - Multi-line programs
    - Float vs. int disambiguation
"""

import unittest
import sys
import os

# Ensure project root is on the path so we can import lexer
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from lexer.lexer import Lexer, Token, TokenType


class TestTokenType(unittest.TestCase):
    """Smoke-test the TokenType enum itself."""

    def test_all_types_exist(self):
        expected = {
            "KEYWORD", "IDENTIFIER", "INT_LITERAL", "FLOAT_LITERAL",
            "OPERATOR", "DELIMITER", "ERROR",
        }
        actual = {t.name for t in TokenType}
        self.assertEqual(expected, actual)


class TestLexerBasic(unittest.TestCase):
    """Basic tokenization of individual token categories."""

    def setUp(self):
        self.lexer = Lexer()

    # --- Keywords --------------------------------------------------------

    def test_keywords(self):
        """All six reserved words should be classified as KEYWORD."""
        tokens = self.lexer.tokenize("int float if else while print")
        self.assertEqual(len(tokens), 6)
        for tok in tokens:
            self.assertEqual(tok.type, TokenType.KEYWORD, f"{tok.value} should be KEYWORD")

    # --- Identifiers -----------------------------------------------------

    def test_simple_identifier(self):
        tokens = self.lexer.tokenize("myVar")
        self.assertEqual(len(tokens), 1)
        self.assertEqual(tokens[0].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[0].value, "myVar")

    def test_identifier_with_underscore(self):
        tokens = self.lexer.tokenize("_count _a1 __x__")
        self.assertEqual(len(tokens), 3)
        for tok in tokens:
            self.assertEqual(tok.type, TokenType.IDENTIFIER)

    def test_identifier_not_keyword_prefix(self):
        """'integer' starts with 'int' but is an identifier, not a keyword."""
        tokens = self.lexer.tokenize("integer")
        self.assertEqual(tokens[0].type, TokenType.IDENTIFIER)

    # --- Literals --------------------------------------------------------

    def test_int_literal(self):
        tokens = self.lexer.tokenize("42")
        self.assertEqual(tokens[0].type, TokenType.INT_LITERAL)
        self.assertEqual(tokens[0].value, "42")

    def test_float_literal(self):
        tokens = self.lexer.tokenize("3.14")
        self.assertEqual(tokens[0].type, TokenType.FLOAT_LITERAL)
        self.assertEqual(tokens[0].value, "3.14")

    def test_float_without_fractional_digits(self):
        """'5.' should still tokenize as FLOAT_LITERAL (matches \\d+\\.\\d*)."""
        tokens = self.lexer.tokenize("5.")
        self.assertEqual(tokens[0].type, TokenType.FLOAT_LITERAL)

    # --- Operators -------------------------------------------------------

    def test_single_char_operators(self):
        for op in ["+", "-", "*", "/", "=", "<", ">"]:
            tokens = self.lexer.tokenize(op)
            self.assertEqual(tokens[0].type, TokenType.OPERATOR, f"'{op}' should be OPERATOR")

    def test_multi_char_operators(self):
        for op in ["==", "!=", "<=", ">="]:
            tokens = self.lexer.tokenize(op)
            self.assertEqual(len(tokens), 1, f"'{op}' should be a single token")
            self.assertEqual(tokens[0].type, TokenType.OPERATOR)
            self.assertEqual(tokens[0].value, op)

    # --- Delimiters ------------------------------------------------------

    def test_delimiters(self):
        tokens = self.lexer.tokenize("( ) { } ; ,")
        self.assertEqual(len(tokens), 6)
        for tok in tokens:
            self.assertEqual(tok.type, TokenType.DELIMITER)

    # --- Comments --------------------------------------------------------

    def test_single_line_comment(self):
        """Comments should be consumed and not appear in output."""
        tokens = self.lexer.tokenize("int x = 5; // this is a comment")
        values = [t.value for t in tokens]
        self.assertNotIn("//", values)
        self.assertNotIn("this", values)


class TestLexerPositions(unittest.TestCase):
    """Verify line, column, and character offset tracking."""

    def setUp(self):
        self.lexer = Lexer()

    def test_first_token_position(self):
        tokens = self.lexer.tokenize("int x = 5;")
        first = tokens[0]
        self.assertEqual(first.line, 1)
        self.assertEqual(first.column, 1)
        self.assertEqual(first.start_pos, 0)
        self.assertEqual(first.end_pos, 3)  # "int" → [0, 3)

    def test_multiline_positions(self):
        code = "int a;\nint b;"
        tokens = self.lexer.tokenize(code)
        # 'int' on line 1
        self.assertEqual(tokens[0].line, 1)
        # 'int' on line 2
        # tokens: int(1) a(1) ;(1) int(2) b(2) ;(2)
        self.assertEqual(tokens[3].line, 2)
        self.assertEqual(tokens[3].column, 1)

    def test_column_after_whitespace(self):
        tokens = self.lexer.tokenize("    x")
        self.assertEqual(tokens[0].column, 5)  # 4 spaces + 1


class TestLexerErrors(unittest.TestCase):
    """Error token generation and recovery."""

    def setUp(self):
        self.lexer = Lexer()

    def test_error_token_for_dollar(self):
        tokens = self.lexer.tokenize("$")
        self.assertEqual(len(tokens), 1)
        self.assertEqual(tokens[0].type, TokenType.ERROR)
        self.assertEqual(tokens[0].value, "$")

    def test_error_recovery(self):
        """Lexer should continue after an error and tokenize the rest."""
        tokens = self.lexer.tokenize("int $ x = 5;")
        types = [t.type for t in tokens]
        self.assertIn(TokenType.ERROR, types)
        self.assertIn(TokenType.KEYWORD, types)
        self.assertIn(TokenType.IDENTIFIER, types)

    def test_has_errors_helper(self):
        tokens = self.lexer.tokenize("int x$ = 5;")
        self.assertTrue(self.lexer.has_errors(tokens))

    def test_no_errors_on_valid_input(self):
        tokens = self.lexer.tokenize("int x = 5;")
        self.assertFalse(self.lexer.has_errors(tokens))

    def test_get_errors_returns_only_errors(self):
        tokens = self.lexer.tokenize("int x$ = 5;")
        errors = self.lexer.get_errors(tokens)
        self.assertTrue(all(t.type == TokenType.ERROR for t in errors))


class TestLexerEdgeCases(unittest.TestCase):
    """Edge cases and boundary conditions."""

    def setUp(self):
        self.lexer = Lexer()

    def test_empty_input(self):
        tokens = self.lexer.tokenize("")
        self.assertEqual(tokens, [])

    def test_whitespace_only(self):
        tokens = self.lexer.tokenize("   \t\t  \n  \n  ")
        self.assertEqual(tokens, [])

    def test_consecutive_operators(self):
        tokens = self.lexer.tokenize("+-*/")
        self.assertEqual(len(tokens), 4)
        for tok in tokens:
            self.assertEqual(tok.type, TokenType.OPERATOR)

    def test_no_space_between_tokens(self):
        """Tokens abutting each other should still be separated correctly."""
        tokens = self.lexer.tokenize("x+y")
        self.assertEqual(len(tokens), 3)
        self.assertEqual(tokens[0].value, "x")
        self.assertEqual(tokens[1].value, "+")
        self.assertEqual(tokens[2].value, "y")

    def test_number_followed_by_identifier(self):
        """'42abc' should tokenize as INT_LITERAL '42' + IDENTIFIER 'abc'."""
        tokens = self.lexer.tokenize("42abc")
        self.assertEqual(tokens[0].type, TokenType.INT_LITERAL)
        self.assertEqual(tokens[0].value, "42")
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[1].value, "abc")


class TestLexerFullPrograms(unittest.TestCase):
    """Tokenize complete sample programs."""

    def setUp(self):
        self.lexer = Lexer()

    def test_simple_assignment_program(self):
        code = "int a = 5;\nint b = 10;\nint c = a + b;\nprint(c);\n"
        tokens = self.lexer.tokenize(code)
        # Should have no errors
        self.assertFalse(self.lexer.has_errors(tokens))
        # Check a few key tokens
        self.assertEqual(tokens[0].value, "int")
        self.assertEqual(tokens[0].type, TokenType.KEYWORD)
        # Last emitted token should be the closing ';' of print(c);
        self.assertEqual(tokens[-1].value, ";")

    def test_if_else_program(self):
        code = (
            "int score = 85;\n"
            "if (score >= 60) {\n"
            "    print(1);\n"
            "} else {\n"
            "    print(0);\n"
            "}\n"
        )
        tokens = self.lexer.tokenize(code)
        self.assertFalse(self.lexer.has_errors(tokens))
        # Verify '>=' is one token
        ge_tokens = [t for t in tokens if t.value == ">="]
        self.assertEqual(len(ge_tokens), 1)
        self.assertEqual(ge_tokens[0].type, TokenType.OPERATOR)


if __name__ == "__main__":
    unittest.main()
