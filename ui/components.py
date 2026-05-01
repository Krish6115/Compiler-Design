"""
Reusable UI components for the Compiler Phase Visualizer.

Each function renders a self-contained Streamlit widget.  Components are
designed to be composed inside main.py or phase-specific views without
coupling to any single compiler module.
"""

from __future__ import annotations

import html
from typing import List

import pandas as pd
import streamlit as st

from lexer.lexer import Token, TokenType
from ui.styles import TOKEN_CSS_CLASSES, TOKEN_COLORS


# -----------------------------------------------------------------------
#  Phase header (clean bar style)
# -----------------------------------------------------------------------

def phase_header(icon: str, title: str, subtitle: str) -> None:
    """
    Render a clean phase header with title and description.

    Parameters
    ----------
    icon : str
        Emoji icon for the phase.
    title : str
        Phase name (e.g. "Lexical Analysis").
    subtitle : str
        One-line explanation of what the phase does.
    """
    st.markdown(
        f"""
        <div class="phase-header-bar">
            <p class="phase-title">{icon} {title}</p>
            <p class="phase-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------
#  Metric cards row
# -----------------------------------------------------------------------

def metric_row(metrics: list[tuple[str, str | int]]) -> None:
    """
    Render a horizontal row of metric cards.

    Parameters
    ----------
    metrics : list of (label, value) tuples
        Each tuple becomes one metric card.
    """
    cols = st.columns(len(metrics))
    for col, (label, value) in zip(cols, metrics):
        col.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-value">{value}</div>
                <div class="metric-label">{label}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# -----------------------------------------------------------------------
#  Section title helper
# -----------------------------------------------------------------------

def section_title(text: str) -> None:
    """Render a consistent section title."""
    st.markdown(f'<p class="section-title">{text}</p>', unsafe_allow_html=True)


# -----------------------------------------------------------------------
#  Token table (Pandas DataFrame)
# -----------------------------------------------------------------------

def token_table(tokens: List[Token]) -> None:
    """
    Display a styled token table using a Pandas DataFrame.

    Columns: #, Type, Lexeme, Line, Column, Position
    Rows are color-coded by token type via cell styling.
    """
    if not tokens:
        st.info("No tokens to display.")
        return

    rows = []
    for i, tok in enumerate(tokens, start=1):
        rows.append({
            "#": i,
            "Type": tok.type.name,
            "Lexeme": tok.value,
            "Line": tok.line,
            "Column": tok.column,
            "Position": f"{tok.start_pos}–{tok.end_pos}",
        })

    df = pd.DataFrame(rows)

    # Apply row-level coloring based on token type.
    def _color_row(row: pd.Series) -> list[str]:
        """Return CSS styles for each cell in a row."""
        color = TOKEN_COLORS.get(row["Type"], "#c9d1d9")
        base = f"color: {color};"
        if row["Type"] == "ERROR":
            base += " background-color: rgba(248, 81, 73, 0.1);"
        return [base] * len(row)

    styled = df.style.apply(_color_row, axis=1).set_properties(**{
        "font-family": "'JetBrains Mono', monospace",
        "font-size": "13px",
    })

    st.dataframe(
        styled,
        use_container_width=True,
        hide_index=True,
        height=min(40 * len(rows) + 50, 500),
    )


# -----------------------------------------------------------------------
#  Highlighted source code
# -----------------------------------------------------------------------

def highlighted_source(source: str, tokens: List[Token]) -> None:
    """
    Render the source code with tokens color-coded by type.

    Each token in the source text is wrapped in a <span> with the
    appropriate CSS class.  Characters between tokens (shouldn't exist
    after a well-behaved lexer, but just in case) are rendered as-is.
    """
    if not tokens:
        st.code(source, language="c")
        return

    # Build the highlighted HTML by walking the source character-by-character.
    parts: list[str] = []
    last_end = 0

    for tok in tokens:
        # Any gap between the previous token and this one → raw text
        if tok.start_pos > last_end:
            gap = source[last_end:tok.start_pos]
            parts.append(html.escape(gap))

        css_class = TOKEN_CSS_CLASSES.get(tok.type.name, "")
        escaped = html.escape(tok.value)
        parts.append(f'<span class="{css_class}" title="{tok.type.name}">{escaped}</span>')
        last_end = tok.end_pos

    # Trailing text after last token (e.g. final newline)
    if last_end < len(source):
        parts.append(html.escape(source[last_end:]))

    html_content = "".join(parts)

    st.markdown(
        f'<div class="source-code-display">{html_content}</div>',
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------
#  Error panel
# -----------------------------------------------------------------------

def error_panel(errors: List[Token]) -> None:
    """
    Display lexer errors in a styled error box.

    Parameters
    ----------
    errors : List[Token]
        ERROR tokens from the lexer.
    """
    if not errors:
        return

    lines = []
    for err in errors:
        lines.append(
            f"<b>Line {err.line}, Col {err.column}:</b> "
            f"Unexpected character <code>{html.escape(err.value)}</code>"
        )

    body = "<br>".join(lines)
    st.markdown(
        f"""
        <div class="status-panel error">
            <b>⚠ Lexical Errors ({len(errors)})</b><br><br>
            {body}
        </div>
        """,
        unsafe_allow_html=True,
    )


def success_panel(message: str) -> None:
    """Display a styled success message."""
    st.markdown(
        f'<div class="status-panel success">✓ {html.escape(message)}</div>',
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------
#  Token type distribution chart
# -----------------------------------------------------------------------

def token_distribution_chart(tokens: List[Token]) -> None:
    """
    Display a bar chart of token type frequencies.
    """
    if not tokens:
        return

    counts: dict[str, int] = {}
    for tok in tokens:
        name = tok.type.name
        counts[name] = counts.get(name, 0) + 1

    df = pd.DataFrame(
        list(counts.items()),
        columns=["Token Type", "Count"],
    ).sort_values("Count", ascending=False)

    st.bar_chart(df.set_index("Token Type"), color="#58a6ff")
