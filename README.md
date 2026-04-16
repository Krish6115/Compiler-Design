# 🔬 Interactive Compiler Phase Visualizer

A production-quality, research-grade web application that visualizes all major phases of a compiler in a step-by-step, interactive, and educational way.

Built with **Streamlit + Python** — no external compiler frameworks used.

---

## ✨ Features

### 5 Compiler Phases
| Phase | Module | Description |
|-------|--------|-------------|
| 🔤 **Lexical Analysis** | `lexer/` | Regex-based DFA tokenizer with color-coded token highlighting |
| 🌳 **Syntax Analysis** | `parser/` | LL(1) recursive descent parser with interactive AST visualization |
| 🔍 **Semantic Analysis** | `semantic/` | Scoped symbol table with type checking and error detection |
| 📝 **TAC Generation** | `intermediate/` | Three Address Code with temporary variables and control flow |
| ⚡ **Optimization** | `optimizer/` | Peephole optimization with before/after diff comparison |

### UI Highlights
- 🌙 Premium dark-mode theme with glassmorphism cards
- 🎨 Color-coded token highlighting in source code
- 🌳 Interactive parse tree visualization (Graphviz)
- 📊 Symbol table with scope levels and memory offsets
- 📝 Assembly-style TAC display with color-coded instructions
- 🔄 Side-by-side optimization comparison with strikethrough diffs
- 📂 6 built-in sample programs for testing

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- (Optional) Graphviz system binary for tree visualization

### Install Dependencies
```bash
pip install -r requirements.txt
```

### (Optional) Install Graphviz System Binary
```bash
# Windows
winget install Graphviz.Graphviz

# macOS
brew install graphviz

# Ubuntu/Debian
sudo apt-get install graphviz
```

### Run the Application
```bash
python -m streamlit run main.py
```

The app will open at `http://localhost:8501`.

---

## 📁 Project Structure

```
Compiler_Design/
├── main.py                      # Streamlit entry point
├── requirements.txt             # Dependencies
├── README.md                    # This file
│
├── lexer/
│   ├── __init__.py
│   └── lexer.py                 # Regex-based DFA tokenizer
│
├── parser/
│   ├── __init__.py
│   └── parser.py                # LL(1) recursive descent parser + AST
│
├── semantic/
│   ├── __init__.py
│   └── analyzer.py              # Scoped symbol table + type checking
│
├── intermediate/
│   ├── __init__.py
│   └── tac_generator.py         # Three Address Code generator
│
├── optimizer/
│   ├── __init__.py
│   └── optimizer.py             # Peephole optimization passes
│
├── ui/
│   ├── __init__.py
│   ├── styles.py                # Custom CSS (dark theme)
│   └── components.py            # Reusable UI components
│
├── samples/
│   ├── __init__.py
│   └── programs.py              # 6 sample programs
│
└── tests/
    ├── __init__.py
    ├── test_lexer.py            # 27 tests
    ├── test_parser.py           # 24 tests
    ├── test_semantic.py         # 20 tests
    ├── test_tac.py              # 17 tests
    └── test_optimizer.py        # 14 tests
```

---

## 🧪 Running Tests

```bash
# Run all 102 tests
python -m unittest discover tests -v

# Run individual module tests
python -m unittest tests.test_lexer -v
python -m unittest tests.test_parser -v
python -m unittest tests.test_semantic -v
python -m unittest tests.test_tac -v
python -m unittest tests.test_optimizer -v
```

---

## 🗣️ Supported Language

The mini-language supports:

```c
// Variable declarations (with optional initialization)
int x = 5;
float y;

// Assignments
x = 10;

// Arithmetic expressions (precedence: * / before + -)
int z = (3 + 4) * 2;

// If/else branching
if (x > 0) {
    print(x);
} else {
    print(0);
}

// While loops
while (i > 0) {
    i = i - 1;
}

// Print statements
print(result);

// Single-line comments
// This is a comment
```

---

## 📐 Grammar (BNF)

```
program     → statement*
statement   → declaration | assignment | if_stmt | while_stmt | print_stmt
declaration → type IDENTIFIER ('=' expression)? ';'
assignment  → IDENTIFIER '=' expression ';'
if_stmt     → 'if' '(' expression ')' '{' statement* '}' ('else' '{' statement* '}')?
while_stmt  → 'while' '(' expression ')' '{' statement* '}'
print_stmt  → 'print' '(' expression ')' ';'
type        → 'int' | 'float'
expression  → comparison
comparison  → addition (('==' | '!=' | '<' | '>' | '<=' | '>=') addition)?
addition    → term (('+' | '-') term)*
term        → factor (('*' | '/') factor)*
factor      → INT_LITERAL | FLOAT_LITERAL | IDENTIFIER | '(' expression ')' | '-' factor
```

---

## 🛠️ Architecture

Each module is independently testable and follows clean separation of concerns:

1. **Lexer** → produces `List[Token]`
2. **Parser** → consumes tokens, produces `AST` (tree of `ASTNode` subclasses)
3. **Semantic Analyzer** → walks AST, populates `SymbolTable`, reports errors/warnings
4. **TAC Generator** → walks AST, emits `List[TACInstruction]`
5. **Optimizer** → transforms TAC instructions, produces `OptimizationResult` with diffs

Errors at any phase block downstream processing with clear diagnostic messages.
