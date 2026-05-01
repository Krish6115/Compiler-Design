"""
Interactive Compiler Phase Visualizer — Streamlit Application
=============================================================

Full implementation with all 5 phases plus advanced features:
- TAC Execution Simulator with step-by-step variable state
- Annotated AST (types + scope info on every node)
- Control Flow Graph (CFG) from TAC

Run with:
    python -m streamlit run main.py
"""

from __future__ import annotations

import html as html_mod

import pandas as pd
import streamlit as st

# ── Internal imports ─────────────────────────────────────────────────────
from lexer.lexer import Lexer
from parser.parser import Parser, ParseError, ast_to_dot
from parser.annotator import ASTAnnotator
from semantic.analyzer import SemanticAnalyzer, Severity
from intermediate.tac_generator import TACGenerator
from intermediate.simulator import TACSimulator
from intermediate.cfg import CFGBuilder
from optimizer.optimizer import Optimizer
from samples.programs import SAMPLES
from ui.styles import get_main_css, TOKEN_COLORS
from ui.components import (
    phase_header,
    metric_row,
    token_table,
    highlighted_source,
    error_panel,
    success_panel,
    token_distribution_chart,
)


# ======================================================================
#  Page configuration
# ======================================================================

st.set_page_config(
    page_title="Compiler Phase Visualizer",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(get_main_css(), unsafe_allow_html=True)


# ======================================================================
#  Sidebar — Source Code Input
# ======================================================================

with st.sidebar:
    st.markdown(
        """
        <div style="text-align:center; padding: 12px 0 8px 0;">
            <span style="font-size:32px;">🔬</span><br>
            <span style="font-size:18px; font-weight:700; color:#e6edf3;">
                Compiler Visualizer
            </span><br>
            <span style="font-size:12px; color:#8b949e;">
                Interactive Phase Explorer
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    st.markdown(
        '<p style="font-size:13px; color:#8b949e; margin-bottom:4px;">'
        '📂 SAMPLE PROGRAMS</p>',
        unsafe_allow_html=True,
    )
    sample_names = ["— Custom Code —"] + [s["name"] for s in SAMPLES]

    if "prev_sample" not in st.session_state:
        st.session_state.prev_sample = "— Custom Code —"

    selected_sample = st.selectbox(
        "Select sample",
        sample_names,
        label_visibility="collapsed",
        key="sample_selector"
    )

    if selected_sample != st.session_state.prev_sample:
        st.session_state.prev_sample = selected_sample
        if selected_sample != "— Custom Code —":
            sample = next(s for s in SAMPLES if s["name"] == selected_sample)
            st.session_state.source_editor = sample["code"]
        else:
            st.session_state.source_editor = "int x = 10;\nint y = 20;\nint z = x + y;\nprint(z);\n"

    if selected_sample != "— Custom Code —":
        sample = next(s for s in SAMPLES if s["name"] == selected_sample)
        default_code = sample["code"]
        st.markdown(
            f'<div class="tooltip-text">💡 {sample["description"]}</div>',
            unsafe_allow_html=True,
        )
    else:
        default_code = "int x = 10;\nint y = 20;\nint z = x + y;\nprint(z);\n"

    st.markdown(
        '<p style="font-size:13px; color:#8b949e; margin-bottom:4px; margin-top:16px;">'
        '✏️ SOURCE CODE</p>',
        unsafe_allow_html=True,
    )
    source_code = st.text_area(
        "Source code editor",
        value=default_code,
        height=300,
        label_visibility="collapsed",
        key="source_editor",
    )

    st.markdown("---")
    compile_clicked = st.button("▶  Compile & Analyze", use_container_width=True)


# ======================================================================
#  Session state
# ======================================================================

if "compiled" not in st.session_state:
    st.session_state.compiled = False
    st.session_state.tokens = []
    st.session_state.lexer_errors = []
    st.session_state.ast = None
    st.session_state.parse_error = None
    st.session_state.dot_source = None
    st.session_state.annotated_dot = None
    st.session_state.semantic_analyzer = None
    st.session_state.semantic_ran = False
    st.session_state.tac_instructions = []
    st.session_state.tac_ran = False
    st.session_state.sim_result = None
    st.session_state.cfg_dot = None
    st.session_state.opt_result = None
    st.session_state.opt_ran = False


# ======================================================================
#  Compilation pipeline
# ======================================================================

if compile_clicked and source_code.strip():
    # Reset
    st.session_state.compiled = True
    st.session_state.ast = None
    st.session_state.parse_error = None
    st.session_state.dot_source = None
    st.session_state.annotated_dot = None
    st.session_state.semantic_analyzer = None
    st.session_state.semantic_ran = False
    st.session_state.tac_instructions = []
    st.session_state.tac_ran = False
    st.session_state.sim_result = None
    st.session_state.cfg_dot = None
    st.session_state.opt_result = None
    st.session_state.opt_ran = False

    # Phase 1: Lex
    lexer = Lexer()
    tokens = lexer.tokenize(source_code)
    st.session_state.tokens = tokens
    st.session_state.lexer_errors = lexer.get_errors(tokens)

    # Phase 2: Parse
    if not lexer.has_errors(tokens):
        try:
            parser = Parser(tokens)
            ast = parser.parse()
            st.session_state.ast = ast
            st.session_state.dot_source = ast_to_dot(ast)

            # Phase 3: Semantic
            analyzer = SemanticAnalyzer()
            analyzer.analyze(ast)
            st.session_state.semantic_analyzer = analyzer
            st.session_state.semantic_ran = True

            # Annotated AST
            annotator = ASTAnnotator(analyzer)
            annotations = annotator.annotate(ast)
            st.session_state.annotated_dot = annotator.to_dot(ast, annotations)

            # Phase 4: TAC
            if not analyzer.has_errors():
                gen = TACGenerator()
                tac = gen.generate(ast)
                st.session_state.tac_instructions = tac
                st.session_state.tac_ran = True

                # TAC Simulator
                sim = TACSimulator(max_steps=5000)
                st.session_state.sim_result = sim.execute(tac)

                # CFG
                cfg_builder = CFGBuilder()
                blocks = cfg_builder.build(tac)
                st.session_state.cfg_dot = cfg_builder.to_dot(blocks)

                # Phase 5: Optimize
                opt = Optimizer()
                st.session_state.opt_result = opt.optimize(tac)
                st.session_state.opt_ran = True

        except ParseError as e:
            st.session_state.parse_error = str(e)


# ======================================================================
#  Helpers
# ======================================================================

def _placeholder():
    st.markdown(
        '<div class="glass-card" style="text-align:center; padding:40px;">'
        '<span style="font-size:48px;">📝</span><br><br>'
        '<span style="font-size:16px; color:#8b949e;">'
        'Enter source code in the sidebar and click '
        '<b style="color:#3fb950;">Compile & Analyze</b> to begin.'
        '</span></div>',
        unsafe_allow_html=True,
    )

def _blocked(reason: str):
    st.markdown(
        f'<div class="error-panel"><b>⚠ Blocked</b><br><br>{reason}</div>',
        unsafe_allow_html=True,
    )


# ======================================================================
#  Tabs
# ======================================================================

tabs = st.tabs([
    "🔤 Lexer", "🌳 Parser", "🔍 Semantic", "📝 TAC", "⚡ Optimizer",
])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  TAB 1: LEXER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

with tabs[0]:
    phase_header(
        "🔤", "Lexical Analysis",
        "The lexer scans source code character by character and groups them "
        "into classified tokens — the building blocks for parsing.",
    )

    if not st.session_state.compiled:
        _placeholder()
    else:
        tokens = st.session_state.tokens
        errors = st.session_state.lexer_errors
        valid = [t for t in tokens if t.type.name != "ERROR"]

        metric_row([
            ("Total Tokens", len(tokens)),
            ("Valid Tokens", len(valid)),
            ("Errors", len(errors)),
            ("Lines", max((t.line for t in tokens), default=0)),
        ])
        st.markdown("<br>", unsafe_allow_html=True)

        if errors:
            error_panel(errors)
        else:
            success_panel("Lexical analysis completed with no errors.")
        st.markdown("<br>", unsafe_allow_html=True)

        col_code, col_table = st.columns([1, 1.2])
        with col_code:
            st.markdown(
                '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
                'margin-bottom:8px;">🎨 Highlighted Source</p>',
                unsafe_allow_html=True)
            highlighted_source(source_code, tokens)
        with col_table:
            st.markdown(
                '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
                'margin-bottom:8px;">📊 Token Table</p>',
                unsafe_allow_html=True)
            token_table(tokens)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(
            '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
            'margin-bottom:8px;">📈 Token Distribution</p>',
            unsafe_allow_html=True)
        token_distribution_chart(tokens)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  TAB 2: PARSER  (with Annotated AST toggle)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

with tabs[1]:
    phase_header(
        "🌳", "Syntax Analysis",
        "The parser reads the token stream and builds an Abstract Syntax Tree (AST) "
        "using an LL(1) recursive descent strategy.",
    )

    if not st.session_state.compiled:
        _placeholder()
    elif st.session_state.lexer_errors:
        _blocked("Lexer errors must be resolved first.")
    elif st.session_state.parse_error:
        st.markdown(
            f'<div class="error-panel"><b>⚠ Syntax Error</b><br><br>'
            f'{st.session_state.parse_error}</div>',
            unsafe_allow_html=True)
    elif st.session_state.ast:
        ast = st.session_state.ast

        metric_row([
            ("Statements", len(ast.statements)),
            ("Parse Status", "✓ Success"),
        ])
        st.markdown("<br>", unsafe_allow_html=True)
        success_panel("Syntax analysis completed — AST built successfully.")
        st.markdown("<br>", unsafe_allow_html=True)

        # Toggle between plain AST and annotated AST
        show_annotated = st.toggle(
            "🏷️ Show Annotated AST (types + scope)",
            value=False,
            help="Toggle to see type inference and scope annotations on every AST node.",
        )

        if show_annotated and st.session_state.annotated_dot:
            st.markdown(
                '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
                'margin-bottom:8px;">🏷️ Annotated Abstract Syntax Tree</p>',
                unsafe_allow_html=True)
            st.markdown(
                '<div class="tooltip-text" style="margin-bottom:12px;">'
                '💡 Each node now shows its <b>inferred type</b> and <b>scope level</b>. '
                'Orange warnings indicate type casts.</div>',
                unsafe_allow_html=True)
            try:
                st.graphviz_chart(st.session_state.annotated_dot, use_container_width=True)
            except Exception:
                st.code(st.session_state.annotated_dot, language="dot")
        else:
            st.markdown(
                '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
                'margin-bottom:8px;">🌳 Abstract Syntax Tree</p>',
                unsafe_allow_html=True)
            try:
                st.graphviz_chart(st.session_state.dot_source, use_container_width=True)
            except Exception:
                st.code(st.session_state.dot_source, language="dot")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  TAB 3: SEMANTIC
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

with tabs[2]:
    phase_header(
        "🔍", "Semantic Analysis",
        "The semantic analyzer checks for undeclared variables, type mismatches, "
        "and builds a scoped symbol table with scope tracking.",
    )

    if not st.session_state.compiled:
        _placeholder()
    elif not st.session_state.semantic_ran:
        _blocked("Parser must complete successfully first.")
    else:
        sa = st.session_state.semantic_analyzer
        errs = sa.errors
        warns = sa.warnings

        metric_row([
            ("Symbols", len(sa.symbols)),
            ("Scopes", len([e for e in sa.scope_events if e.action == "PUSH"])),
            ("Errors", len(errs)),
            ("Warnings", len(warns)),
        ])
        st.markdown("<br>", unsafe_allow_html=True)

        if errs:
            err_lines = [
                f"<b>Line {e.line}:</b> {html_mod.escape(e.message)}"
                for e in errs
            ]
            st.markdown(
                f'<div class="error-panel">'
                f'<b>⚠ Semantic Errors ({len(errs)})</b><br><br>'
                + "<br>".join(err_lines) + '</div>',
                unsafe_allow_html=True)
        if warns:
            warn_lines = [
                f"<b>Line {w.line}:</b> {html_mod.escape(w.message)}"
                for w in warns
            ]
            st.markdown(
                f'<div style="background:rgba(210,168,255,0.08); border:1px solid rgba(210,168,255,0.3); '
                f'border-left:4px solid #d2a8ff; border-radius:8px; padding:12px 16px; '
                f'margin:8px 0; font-size:13px; color:#d2a8ff;">'
                f'<b>⚠ Warnings ({len(warns)})</b><br><br>'
                + "<br>".join(warn_lines) + '</div>',
                unsafe_allow_html=True)
        if not errs and not warns:
            success_panel("Semantic analysis completed — no errors or warnings.")

        st.markdown("<br>", unsafe_allow_html=True)

        # Symbol Table
        st.markdown(
            '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
            'margin-bottom:8px;">📋 Symbol Table</p>',
            unsafe_allow_html=True)

        if sa.symbols:
            rows = [{
                "Name": s.name,
                "Type": s.var_type,
                "Scope Level": s.scope_level,
                "Scope": s.scope_name,
                "Offset": f"0x{s.memory_offset:04X}",
                "Declared Line": s.line_declared,
            } for s in sa.symbols]
            df = pd.DataFrame(rows)
            styled = df.style.set_properties(**{
                "font-family": "'JetBrains Mono', monospace",
                "font-size": "13px",
                "color": "#c9d1d9",
            })
            st.dataframe(styled, use_container_width=True, hide_index=True)
        else:
            st.info("No symbols declared.")

        st.markdown("<br>", unsafe_allow_html=True)

        with st.expander("🔄 Scope Events Timeline", expanded=False):
            if sa.scope_events:
                for ev in sa.scope_events:
                    icon = "📥" if ev.action == "PUSH" else "📤"
                    indent = "    " * ev.level
                    st.markdown(
                        f'<p style="font-family: JetBrains Mono, monospace; '
                        f'font-size:13px; color:#8b949e; margin:2px 0;">'
                        f'{icon} {indent}<span style="color:#58a6ff;">{ev.action}</span> '
                        f'scope <b style="color:#e6edf3;">{ev.name}</b> '
                        f'(level {ev.level})'
                        + (f' — line {ev.line}' if ev.line else '')
                        + '</p>',
                        unsafe_allow_html=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  TAB 4: TAC  (+ Simulator + CFG)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

with tabs[3]:
    phase_header(
        "📝", "Intermediate Code (TAC)",
        "Three Address Code — a linear intermediate representation where each "
        "instruction has at most one operator and up to two operands.",
    )

    if not st.session_state.compiled:
        _placeholder()
    elif not st.session_state.tac_ran:
        _blocked("Semantic analysis must complete without errors first.")
    else:
        instrs = st.session_state.tac_instructions

        metric_row([
            ("Instructions", len(instrs)),
            ("Temporaries", max(
                (int(i.result[1:]) for i in instrs
                 if i.result and i.result.startswith("t") and i.result[1:].isdigit()),
                default=0)),
            ("Labels", sum(1 for i in instrs if i.op == "LABEL")),
        ])
        st.markdown("<br>", unsafe_allow_html=True)
        success_panel(f"TAC generation completed — {len(instrs)} instructions produced.")
        st.markdown("<br>", unsafe_allow_html=True)

        # ── TAC Code Display ─────────────────────────────────────────
        st.markdown(
            '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
            'margin-bottom:8px;">📄 Three Address Code</p>',
            unsafe_allow_html=True)

        tac_lines = []
        for instr in instrs:
            line_str = str(instr)
            if instr.op == "LABEL":
                tac_lines.append(f'<span style="color:#f778ba; font-weight:600;">{html_mod.escape(line_str)}</span>')
            elif instr.op in ("GOTO", "IF_FALSE"):
                tac_lines.append(f'<span style="color:#d2a8ff;">{html_mod.escape(line_str)}</span>')
            elif instr.op == "PRINT":
                tac_lines.append(f'<span style="color:#79c0ff;">{html_mod.escape(line_str)}</span>')
            elif instr.op == "ASSIGN":
                tac_lines.append(f'<span style="color:#3fb950;">{html_mod.escape(line_str)}</span>')
            else:
                tac_lines.append(f'<span style="color:#ffa657;">{html_mod.escape(line_str)}</span>')

        st.markdown(
            f'<div class="source-code-display" style="line-height:1.8;">'
            + "<br>".join(tac_lines) + '</div>',
            unsafe_allow_html=True)

        with st.expander("📊 TAC Instruction Table", expanded=False):
            rows = [{
                "#": i + 1, "Op": instr.op,
                "Arg1": instr.arg1 or "—", "Arg2": instr.arg2 or "—",
                "Result": instr.result or "—", "Label": instr.label or "—",
            } for i, instr in enumerate(instrs)]
            st.dataframe(
                pd.DataFrame(rows).style.set_properties(**{
                    "font-family": "'JetBrains Mono', monospace", "font-size": "13px",
                }),
                use_container_width=True, hide_index=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── TAC Execution Simulator ──────────────────────────────────
        st.markdown(
            '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
            'margin-bottom:8px;">🎮 Execution Simulator</p>',
            unsafe_allow_html=True)

        sim_result = st.session_state.sim_result

        if sim_result:
            # Status bar
            if sim_result.completed:
                success_panel(
                    f"Execution completed in {len(sim_result.snapshots)} steps. "
                    f"Output: {', '.join(sim_result.printed_output) if sim_result.printed_output else '(none)'}"
                )
            else:
                st.markdown(
                    f'<div class="error-panel"><b>⚠ Execution Error</b><br><br>'
                    f'{sim_result.error}</div>',
                    unsafe_allow_html=True)

            # Step-by-step slider
            if sim_result.snapshots:
                total_steps = len(sim_result.snapshots)
                if total_steps > 1:
                    step_idx = st.slider(
                        "Step through execution",
                        min_value=1,
                        max_value=total_steps,
                        value=total_steps,
                        key="sim_step_slider",
                        help="Drag to step through execution and see variable state at each point.",
                    )
                else:
                    step_idx = 1

                snap = sim_result.snapshots[step_idx - 1]

                # Current instruction + description
                st.markdown(
                    f'<div class="glass-card" style="padding:14px 18px;">'
                    f'<div style="display:flex; justify-content:space-between; align-items:center;">'
                    f'<span style="font-family: JetBrains Mono, monospace; font-size:13px; color:#ffa657;">'
                    f'Step {snap.step}/{total_steps} '
                    f'</span>'
                    f'<span style="font-family: JetBrains Mono, monospace; font-size:12px; color:#58a6ff;">'
                    f'{html_mod.escape(str(snap.instruction))}'
                    f'</span>'
                    f'</div>'
                    f'<p style="font-size:12px; color:#8b949e; margin-top:6px;">'
                    f'💡 {html_mod.escape(snap.description)}</p>'
                    + (f'<p style="font-size:13px; color:#79c0ff; margin-top:4px;">'
                       f'📤 Output: <b>{html_mod.escape(snap.output)}</b></p>'
                       if snap.output else '')
                    + '</div>',
                    unsafe_allow_html=True)

                # Variable state table
                if snap.variables:
                    st.markdown(
                        '<p style="font-size:13px; font-weight:600; color:#e6edf3; '
                        'margin-top:12px; margin-bottom:6px;">📦 Variable State</p>',
                        unsafe_allow_html=True)

                    var_rows = []
                    for name, val in sorted(snap.variables.items()):
                        # Highlight if this variable changed in this step
                        changed = False
                        if step_idx >= 2:
                            prev_vars = sim_result.snapshots[step_idx - 2].variables
                            changed = prev_vars.get(name) != val
                        formatted = str(int(val)) if isinstance(val, float) and val == int(val) else str(val)
                        var_rows.append({
                            "Variable": name,
                            "Value": formatted,
                            "Changed": "🔸" if changed else "",
                        })

                    vdf = pd.DataFrame(var_rows)

                    def _highlight_changed(row):
                        if row["Changed"] == "🔸":
                            return ["color: #ffa657; font-weight: 600;"] * len(row)
                        return ["color: #c9d1d9;"] * len(row)

                    st.dataframe(
                        vdf.style.apply(_highlight_changed, axis=1).set_properties(**{
                            "font-family": "'JetBrains Mono', monospace",
                            "font-size": "13px",
                        }),
                        use_container_width=True, hide_index=True,
                        height=min(40 * len(var_rows) + 50, 300))

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Control Flow Graph ───────────────────────────────────────
        st.markdown(
            '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
            'margin-bottom:8px;">🔀 Control Flow Graph (CFG)</p>',
            unsafe_allow_html=True)

        st.markdown(
            '<div class="tooltip-text" style="margin-bottom:12px;">'
            '💡 Basic blocks partition the TAC into maximal straight-line sequences. '
            '<b style="color:#3fb950;">Green</b> = sequential, '
            '<b style="color:#d2a8ff;">Purple</b> = branch, '
            '<b style="color:#79c0ff;">Blue</b> = I/O. '
            '<b style="color:#f85149;">Red</b> edges indicate back-edges (loops).</div>',
            unsafe_allow_html=True)

        if st.session_state.cfg_dot:
            try:
                st.graphviz_chart(st.session_state.cfg_dot, use_container_width=True)
            except Exception:
                st.code(st.session_state.cfg_dot, language="dot")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  TAB 5: OPTIMIZER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

with tabs[4]:
    phase_header(
        "⚡", "Code Optimization",
        "Peephole optimizations on TAC: constant folding, dead code elimination, "
        "and redundant assignment removal.",
    )

    if not st.session_state.compiled:
        _placeholder()
    elif not st.session_state.opt_ran:
        _blocked("TAC generation must complete first.")
    else:
        opt = st.session_state.opt_result

        original_count = len(opt.original)
        optimized_count = len(opt.optimized)
        eliminated = original_count - optimized_count
        pct = (eliminated / original_count * 100) if original_count > 0 else 0

        metric_row([
            ("Original", original_count),
            ("Optimized", optimized_count),
            ("Eliminated", eliminated),
            ("Reduction", f"{pct:.0f}%"),
        ])
        st.markdown("<br>", unsafe_allow_html=True)

        if opt.changes:
            success_panel(f"Optimization complete — {len(opt.changes)} optimization(s) applied.")
        else:
            success_panel("Code is already optimal — no changes needed.")

        st.markdown("<br>", unsafe_allow_html=True)

        # Side-by-side comparison
        st.markdown(
            '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
            'margin-bottom:8px;">🔄 Before vs After Comparison</p>',
            unsafe_allow_html=True)

        col_before, col_after = st.columns(2)

        with col_before:
            st.markdown(
                '<p style="font-size:13px; font-weight:600; color:#f85149; '
                'margin-bottom:6px;">❌ Before Optimization</p>',
                unsafe_allow_html=True)
            before_strs = [str(o) for o in opt.optimized]
            before_lines = []
            for instr in opt.original:
                line_str = html_mod.escape(str(instr))
                if str(instr) not in before_strs:
                    before_lines.append(
                        f'<span style="color:#f85149; text-decoration:line-through;">{line_str}</span>')
                else:
                    before_lines.append(f'<span style="color:#8b949e;">{line_str}</span>')
            st.markdown(
                f'<div class="source-code-display" style="line-height:1.8; '
                f'border-color: rgba(248,81,73,0.3);">'
                + "<br>".join(before_lines) + '</div>',
                unsafe_allow_html=True)

        with col_after:
            st.markdown(
                '<p style="font-size:13px; font-weight:600; color:#3fb950; '
                'margin-bottom:6px;">✅ After Optimization</p>',
                unsafe_allow_html=True)
            orig_strs = [str(o) for o in opt.original]
            after_lines = []
            for instr in opt.optimized:
                line_str = html_mod.escape(str(instr))
                if str(instr) not in orig_strs:
                    after_lines.append(
                        f'<span style="color:#3fb950; font-weight:600;">{line_str}</span>')
                else:
                    after_lines.append(f'<span style="color:#8b949e;">{line_str}</span>')
            st.markdown(
                f'<div class="source-code-display" style="line-height:1.8; '
                f'border-color: rgba(63,185,80,0.3);">'
                + "<br>".join(after_lines) + '</div>',
                unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        if opt.changes:
            st.markdown(
                '<p style="font-size:14px; font-weight:600; color:#e6edf3; '
                'margin-bottom:8px;">📝 Optimization Log</p>',
                unsafe_allow_html=True)
            for change in opt.changes:
                st.markdown(
                    f'<p style="font-family: JetBrains Mono, monospace; '
                    f'font-size:12px; color:#8b949e; margin:4px 0; '
                    f'padding:6px 10px; background:#161b22; border-radius:6px; '
                    f'border-left:3px solid #58a6ff;">'
                    f'⚡ {html_mod.escape(change)}</p>',
                    unsafe_allow_html=True)

        with st.expander("📊 Per-Pass Breakdown", expanded=False):
            for pr in opt.pass_results:
                delta = pr.instructions_before - pr.instructions_after
                st.markdown(
                    f'<div style="padding:8px 12px; margin:4px 0; background:#161b22; '
                    f'border-radius:8px; border:1px solid #30363d;">'
                    f'<span style="color:#58a6ff; font-weight:600;">{pr.name}</span>'
                    f'<span style="color:#8b949e; margin-left:12px;">'
                    f'{pr.instructions_before} → {pr.instructions_after} instructions '
                    f'({"−" + str(delta) if delta > 0 else "no change"})'
                    f'</span></div>',
                    unsafe_allow_html=True)
                for c in pr.changes:
                    st.markdown(
                        f'<p style="font-size:12px; color:#8b949e; margin:2px 0 2px 16px;">'
                        f'• {html_mod.escape(c)}</p>',
                        unsafe_allow_html=True)
