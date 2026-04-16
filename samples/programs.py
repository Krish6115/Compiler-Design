"""
Sample programs for testing the compiler visualizer.

Each sample is a dict with:
    - name:        short human-readable title
    - description: one-line explanation of what the program demonstrates
    - code:        the source code string

The samples are ordered from simplest to most complex so the UI can
present them as a progressive learning sequence.
"""

SAMPLES = [
    # ------------------------------------------------------------------
    # 1.  Simple variable declaration and assignment
    # ------------------------------------------------------------------
    {
        "name": "Simple Assignment",
        "description": "Declares two integers and assigns their sum to a third variable.",
        "code": (
            "int a = 5;\n"
            "int b = 10;\n"
            "int c = a + b;\n"
            "print(c);\n"
        ),
    },

    # ------------------------------------------------------------------
    # 2.  Arithmetic expressions with mixed types
    # ------------------------------------------------------------------
    {
        "name": "Arithmetic Expressions",
        "description": "Demonstrates operator precedence and float arithmetic.",
        "code": (
            "int x = 3 + 4 * 2;\n"
            "float y = 10.0 / 3.0;\n"
            "float z = x + y;\n"
            "print(z);\n"
        ),
    },

    # ------------------------------------------------------------------
    # 3.  Invalid token (error case)
    # ------------------------------------------------------------------
    {
        "name": "Invalid Token Error",
        "description": "Contains an illegal character ($) to demonstrate error token handling.",
        "code": (
            "int val = 100;\n"
            "int bad$ = 5;\n"
            "print(val);\n"
        ),
    },

    # ------------------------------------------------------------------
    # 4.  If / Else control flow
    # ------------------------------------------------------------------
    {
        "name": "If-Else Branching",
        "description": "Shows conditional branching with comparison operators.",
        "code": (
            "int score = 85;\n"
            "int passed = 0;\n"
            "if (score >= 60) {\n"
            "    passed = 1;\n"
            "    print(passed);\n"
            "} else {\n"
            "    passed = 0;\n"
            "    print(passed);\n"
            "}\n"
        ),
    },

    # ------------------------------------------------------------------
    # 5.  While loop
    # ------------------------------------------------------------------
    {
        "name": "While Loop",
        "description": "Counts down from 5 using a while loop.",
        "code": (
            "int i = 5;\n"
            "while (i > 0) {\n"
            "    print(i);\n"
            "    i = i - 1;\n"
            "}\n"
        ),
    },

    # ------------------------------------------------------------------
    # 6.  Comprehensive program (all features)
    # ------------------------------------------------------------------
    {
        "name": "Comprehensive Example",
        "description": "Combines declarations, arithmetic, if/else, and while loop.",
        "code": (
            "// Compute factorial of 5\n"
            "int n = 5;\n"
            "int result = 1;\n"
            "int i = 1;\n"
            "\n"
            "while (i <= n) {\n"
            "    result = result * i;\n"
            "    i = i + 1;\n"
            "}\n"
            "\n"
            "print(result);\n"
            "\n"
            "// Check if result is large\n"
            "if (result > 100) {\n"
            "    print(1);\n"
            "} else {\n"
            "    print(0);\n"
            "}\n"
        ),
    },
]
