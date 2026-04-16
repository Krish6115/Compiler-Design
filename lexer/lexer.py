"""
Lexical Analyzer (Lexer) for the Compiler Phase Visualizer.

Implements a regex-based DFA tokenizer that scans source code and produces
a stream of classified tokens. Each token carries positional metadata
(line, column, character offsets) so downstream phases can map errors and
highlights back to the original source text.

Design Principles
-----------------
* The token specification is defined as an ordered list of (TokenType, pattern)
  pairs.  Order matters — the first match wins, which lets keywords shadow
  the more general IDENTIFIER pattern.
* Whitespace and newlines are consumed for position tracking but never
  emitted as tokens.
* Unrecognized characters produce ERROR tokens instead of raising exceptions,
  enabling graceful error recovery and UI error highlighting.
* The tokenizer is fully deterministic and runs in O(n) time over the input.

Token Categories
----------------
KEYWORD       — reserved words: int, float, if, else, while, print
IDENTIFIER    — user-defined names: [a-zA-Z_][a-zA-Z0-9_]*
FLOAT_LITERAL — decimal numbers with a dot: 3.14, 0.5
INT_LITERAL   — whole numbers: 0, 42, 100
OPERATOR      — arithmetic, relational, assignment: +  -  *  /  ==  !=  <=  >=  <  >  =
DELIMITER     — structural punctuation: (  )  {  }  ;
ERROR         — any character not matched by the above rules
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Token type enumeration
# ---------------------------------------------------------------------------

class TokenType(Enum):
    """Enumeration of all token categories recognised by the lexer."""

    # --- Reserved words ---
    KEYWORD = auto()

    # --- Identifiers and literals ---
    IDENTIFIER = auto()
    INT_LITERAL = auto()
    FLOAT_LITERAL = auto()

    # --- Operators ---
    OPERATOR = auto()

    # --- Delimiters ---
    DELIMITER = auto()

    # --- Special ---
    ERROR = auto()          # Unrecognised character


# ---------------------------------------------------------------------------
# Token data class
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Token:
    """
    Immutable representation of a single lexical token.

    Attributes
    ----------
    type : TokenType
        The category of this token (KEYWORD, IDENTIFIER, etc.).
    value : str
        The exact lexeme string as it appeared in the source.
    line : int
        1-based line number where the token begins.
    column : int
        1-based column number where the token begins.
    start_pos : int
        0-based character offset of the first character (inclusive).
    end_pos : int
        0-based character offset past the last character (exclusive).
    """

    type: TokenType
    value: str
    line: int
    column: int
    start_pos: int
    end_pos: int

    def __repr__(self) -> str:
        return (
            f"Token({self.type.name}, {self.value!r}, "
            f"line={self.line}, col={self.column})"
        )


# ---------------------------------------------------------------------------
# Lexer implementation
# ---------------------------------------------------------------------------

class Lexer:
    """
    Regex-based DFA lexical analyser.

    Usage
    -----
    >>> lexer = Lexer()
    >>> tokens = lexer.tokenize("int x = 42;")
    >>> for tok in tokens:
    ...     print(tok)

    The tokenizer processes the *entire* input in one pass.  Errors are
    collected as ERROR tokens — the lexer never raises on bad input.
    """

    # The set of reserved keywords in our mini-language.
    KEYWORDS = frozenset({
        "int", "float", "if", "else", "while", "print",
    })

    # Ordered token specification.  Each entry is (group_name, regex_pattern).
    # The group name encodes the TokenType that a match should be mapped to;
    # two special groups (SKIP and NEWLINE) are consumed but not emitted.
    #
    # ⚠ ORDER MATTERS — the combined regex tries each alternative left-to-right.
    #   • FLOAT_LITERAL must precede INT_LITERAL so "3.14" isn't split into
    #     INT "3", ERROR ".", INT "14".
    #   • Multi-character operators (==, !=, <=, >=) must precede their
    #     single-character prefixes (=, !, <, >).
    _TOKEN_SPEC: List[Tuple[str, str]] = [
        # Whitespace (skip, but advance column counter)
        ("SKIP",          r"[ \t]+"),

        # Newlines (skip, but advance line counter)
        ("NEWLINE",       r"\n"),

        # Comments: single-line // … (skip)
        ("COMMENT",       r"//[^\n]*"),

        # Floating-point literals — must precede INT_LITERAL
        ("FLOAT_LITERAL", r"\d+\.\d*"),

        # Integer literals
        ("INT_LITERAL",   r"\d+"),

        # Multi-char operators (must precede single-char)
        ("OPERATOR",      r"==|!=|<=|>="),

        # Single-char operators
        ("OPERATOR",      r"[+\-*/=<>]"),

        # Delimiters
        ("DELIMITER",     r"[(){};,]"),

        # Identifiers (and keywords — disambiguated after matching)
        ("IDENTIFIER",    r"[a-zA-Z_][a-zA-Z0-9_]*"),

        # Catch-all: any single character not matched above → ERROR token
        ("ERROR",         r"."),
    ]

    def __init__(self) -> None:
        """Compile the master regex from the token specification."""
        # Build a single pattern with named groups.
        # Because regex group names must be unique, we append an index
        # to disambiguate duplicate logical names (e.g. two OPERATOR entries).
        parts: List[str] = []
        self._group_to_type: dict[str, str] = {}

        for idx, (name, pattern) in enumerate(self._TOKEN_SPEC):
            group = f"{name}_{idx}"          # unique group label
            parts.append(f"(?P<{group}>{pattern})")
            self._group_to_type[group] = name

        self._master_re = re.compile("|".join(parts), re.DOTALL)

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    def tokenize(self, source: str) -> List[Token]:
        """
        Scan *source* and return a list of Token objects.

        Parameters
        ----------
        source : str
            The complete source code string to tokenize.

        Returns
        -------
        List[Token]
            Flat list of tokens in order of appearance.
            Whitespace and comments are consumed but not emitted.
            Unrecognised characters appear as ERROR tokens.
        """
        tokens: List[Token] = []
        line = 1       # current 1-based line number
        line_start = 0  # character offset where the current line begins

        for match in self._master_re.finditer(source):
            group_name = match.lastgroup         # e.g. "OPERATOR_5"
            logical_name = self._group_to_type[group_name]  # e.g. "OPERATOR"
            value = match.group()
            start = match.start()
            end = match.end()

            if logical_name == "NEWLINE":
                # Track line breaks for accurate position reporting.
                line += 1
                line_start = end
                continue

            if logical_name == "SKIP" or logical_name == "COMMENT":
                # Whitespace and comments are consumed silently.
                continue

            # Compute 1-based column from offset of current line start.
            column = start - line_start + 1

            # Disambiguate identifiers vs. keywords.
            if logical_name == "IDENTIFIER" and value in self.KEYWORDS:
                token_type = TokenType.KEYWORD
            else:
                token_type = TokenType[logical_name]

            tokens.append(Token(
                type=token_type,
                value=value,
                line=line,
                column=column,
                start_pos=start,
                end_pos=end,
            ))

        return tokens

    # -----------------------------------------------------------------------
    # Convenience helpers
    # -----------------------------------------------------------------------

    def get_errors(self, tokens: List[Token]) -> List[Token]:
        """Return only the ERROR tokens from a token list."""
        return [t for t in tokens if t.type == TokenType.ERROR]

    def has_errors(self, tokens: List[Token]) -> bool:
        """Return True if the token list contains any ERROR tokens."""
        return any(t.type == TokenType.ERROR for t in tokens)
