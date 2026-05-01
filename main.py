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
        <div class="sidebar-brand">
            <div class="brand-icon">🔬</div>
            <div class="brand-title">Compiler Visualizer</div>
            <div class="brand-sub">Interactive Phase Explorer</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<p class="sidebar-label">📂 Sample Programs</p>', unsafe_allow_html=True)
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
            f'<div class="sample-desc">💡 {sample["description"]}</div>',
            unsafe_allow_html=True,
        )
    else:
        default_code = "int x = 10;\nint y = 20;\nint z = x + y;\nprint(z);\n"

    st.markdown('<p class="sidebar-label">✏️ Source Code</p>', unsafe_allow_html=True)
    source_code = st.text_area(
        "Source code editor",
        value=default_code,
        height=300,
        label_visibility="collapsed",
        key="source_editor",
    )

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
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
    with st.spinner("Running compiler phases..."):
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
        '<div class="placeholder-card">'
        '<div class="placeholder-icon">📝</div>'
        '<div class="placeholder-text">'
        'Enter source code in the sidebar and click '
        '<b style="color:#3fb950;">Compile & Analyze</b> to begin.'
        '</div></div>',
        unsafe_allow_html=True,
    )

def _blocked(reason: str):
    st.markdown(
        f'<div class="status-panel error"><b>⚠ Blocked</b><br><br>{reason}</div>',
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
                '<p class="section-title">🎨 Highlighted Source</p>',
                unsafe_allow_html=True)
            highlighted_source(source_code, tokens)
        with col_table:
            st.markdown(
                '<p class="section-title">📊 Token Table</p>',
                unsafe_allow_html=True)
            token_table(tokens)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(
            '<p class="section-title">📈 Token Distribution</p>',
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
            f'<div class="status-panel error"><b>⚠ Syntax Error</b><br><br>'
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
                '<p class="section-title">🏷️ Annotated Abstract Syntax Tree</p>',
                unsafe_allow_html=True)
            st.markdown(
                '<div class="tooltip-text" style="margin-bottom:12px;">'
                '💡 Each node shows its <b>inferred type</b> and <b>scope level</b>. '
                'Orange warnings indicate type casts.</div>',
                unsafe_allow_html=True)
            try:
                st.graphviz_chart(st.session_state.annotated_dot, use_container_width=True)
            except Exception:
                st.code(st.session_state.annotated_dot, language="dot")
        else:
            st.markdown(
                '<p class="section-title">🌳 Abstract Syntax Tree</p>',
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
                f'<div class="status-panel error">'
                f'<b>⚠ Semantic Errors ({len(errs)})</b><br><br>'
                + "<br>".join(err_lines) + '</div>',
                unsafe_allow_html=True)
        if warns:
            warn_lines = [
                f"<b>Line {w.line}:</b> {html_mod.escape(w.message)}"
                for w in warns
            ]
            st.markdown(
                f'<div class="status-panel warning">'
                f'<b>⚠ Warnings ({len(warns)})</b><br><br>'
                + "<br>".join(warn_lines) + '</div>',
                unsafe_allow_html=True)
        if not errs and not warns:
            success_panel("Semantic analysis completed — no errors or warnings.")

        st.markdown("<br>", unsafe_allow_html=True)

        # Symbol Table
        st.markdown(
            '<p class="section-title">📋 Symbol Table</p>',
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
                        f'<p class="scope-event">'
                        f'{icon} {indent}<span class="scope-action">{ev.action}</span> '
                        f'scope <b>{ev.name}</b> '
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
            '<p class="section-title">📄 Three Address Code</p>',
            unsafe_allow_html=True)

        tac_lines = []
        for instr in instrs:
            line_str = str(instr)
            if instr.op == "LABEL":
                tac_lines.append(f'<span class="tac-label">{html_mod.escape(line_str)}</span>')
            elif instr.op in ("GOTO", "IF_FALSE"):
                tac_lines.append(f'<span class="tac-branch">{html_mod.escape(line_str)}</span>')
            elif instr.op == "PRINT":
                tac_lines.append(f'<span class="tac-io">{html_mod.escape(line_str)}</span>')
            elif instr.op == "ASSIGN":
                tac_lines.append(f'<span class="tac-assign">{html_mod.escape(line_str)}</span>')
            else:
                tac_lines.append(f'<span class="tac-other">{html_mod.escape(line_str)}</span>')

        st.markdown(
            f'<div class="source-code-display">'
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
            '<p class="section-title">🎮 Execution Simulator</p>',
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
                    f'<div class="status-panel error"><b>⚠ Execution Error</b><br><br>'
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
                    f'<div class="sim-card">'
                    f'<div class="sim-header">'
                    f'<span class="sim-step">Step {snap.step}/{total_steps}</span>'
                    f'<span class="sim-instr">{html_mod.escape(str(snap.instruction))}</span>'
                    f'</div>'
                    f'<p class="sim-desc">💡 {html_mod.escape(snap.description)}</p>'
                    + (f'<p class="sim-output">📤 Output: <b>{html_mod.escape(snap.output)}</b></p>'
                       if snap.output else '')
                    + '</div>',
                    unsafe_allow_html=True)

                # Variable state table
                if snap.variables:
                    st.markdown(
                        '<p class="sub-section">📦 Variable State</p>',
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
                            return ["color: var(--color-warn); font-weight: 600;"] * len(row)
                        return ["color: var(--color-text);"] * len(row)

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
            '<p class="section-title">🔀 Control Flow Graph (CFG)</p>',
            unsafe_allow_html=True)

        st.markdown(
            '<div class="tooltip-text" style="margin-bottom:12px;">'
            '💡 Basic blocks partition the TAC into maximal straight-line sequences. '
            '<b class="text-success">Green</b> = sequential, '
            '<b class="text-purple">Purple</b> = branch, '
            '<b class="text-blue">Blue</b> = I/O. '
            '<b class="text-error">Red</b> edges indicate back-edges (loops).</div>',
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
            '<p class="section-title">🔄 Before vs After Comparison</p>',
            unsafe_allow_html=True)

        col_before, col_after = st.columns(2)

        with col_before:
            st.markdown(
                '<div class="cmp-label before">Before Optimization</div>',
                unsafe_allow_html=True)
            before_strs = [str(o) for o in opt.optimized]
            before_lines = []
            for instr in opt.original:
                line_str = html_mod.escape(str(instr))
                if str(instr) not in before_strs:
                    before_lines.append(
                        f'<span class="line-deleted">{line_str}</span>')
                else:
                    before_lines.append(f'<span class="line-neutral">{line_str}</span>')
            st.markdown(
                f'<div class="source-code-display cmp-before">'
                + "<br>".join(before_lines) + '</div>',
                unsafe_allow_html=True)

        with col_after:
            st.markdown(
                '<div class="cmp-label after">After Optimization</div>',
                unsafe_allow_html=True)
            orig_strs = [str(o) for o in opt.original]
            after_lines = []
            for instr in opt.optimized:
                line_str = html_mod.escape(str(instr))
                if str(instr) not in orig_strs:
                    after_lines.append(
                        f'<span class="line-added">{line_str}</span>')
                else:
                    after_lines.append(f'<span class="line-neutral">{line_str}</span>')
            st.markdown(
                f'<div class="source-code-display cmp-after">'
                + "<br>".join(after_lines) + '</div>',
                unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        if opt.changes:
            st.markdown(
                '<p class="section-title">📝 Optimization Log</p>',
                unsafe_allow_html=True)
            for change in opt.changes:
                st.markdown(
                    f'<div class="opt-log-entry">'
                    f'⚡ {html_mod.escape(change)}</div>',
                    unsafe_allow_html=True)

        with st.expander("📊 Per-Pass Breakdown", expanded=False):
            for pr in opt.pass_results:
                delta = pr.instructions_before - pr.instructions_after
                st.markdown(
                    f'<div class="pass-card">'
                    f'<span class="pass-name">{pr.name}</span>'
                    f'<span class="pass-stats">'
                    f'{pr.instructions_before} → {pr.instructions_after} instructions '
                    f'({"−" + str(delta) if delta > 0 else "no change"})'
                    f'</span></div>',
                    unsafe_allow_html=True)
                for c in pr.changes:
                    st.markdown(
                        f'<p class="pass-detail">'
                        f'• {html_mod.escape(c)}</p>',
                        unsafe_allow_html=True)
