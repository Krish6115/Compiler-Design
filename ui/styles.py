"""
Custom CSS styles for the Compiler Phase Visualizer.

Professional dark-mode theme inspired by VS Code / GitHub Dark:
    - Muted, carefully curated color palette
    - Inter + JetBrains Mono typography
    - Consistent spacing and subtle borders
    - No flashy gradients — clean and minimal
"""


def get_main_css() -> str:
    """Return the main application CSS as a string."""
    return """
    <style>
    /* ================================================================
       GOOGLE FONTS — Inter for UI, JetBrains Mono for code
       ================================================================ */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ================================================================
       GLOBAL RESETS & DARK BASE
       ================================================================ */
    .stApp {
        background: #0d1117 !important;
        color: #c9d1d9 !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* ================================================================
       SIDEBAR
       ================================================================ */
    section[data-testid="stSidebar"] {
        background: #161b22 !important;
        border-right: 1px solid #21262d !important;
    }

    section[data-testid="stSidebar"] .stTextArea textarea {
        background: #0d1117 !important;
        color: #e6edf3 !important;
        border: 1px solid #30363d !important;
        border-radius: 6px !important;
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 13px !important;
        line-height: 1.6 !important;
        padding: 12px !important;
    }

    section[data-testid="stSidebar"] .stTextArea textarea:focus {
        border-color: #388bfd !important;
        box-shadow: 0 0 0 3px rgba(56, 139, 253, 0.15) !important;
    }

    section[data-testid="stSidebar"] .stSelectbox > div > div {
        background: #0d1117 !important;
        border: 1px solid #30363d !important;
        border-radius: 6px !important;
        color: #c9d1d9 !important;
    }

    /* Sidebar section labels */
    .sidebar-label {
        font-size: 11px;
        font-weight: 600;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-bottom: 6px;
        margin-top: 16px;
    }

    /* Sidebar brand */
    .sidebar-brand {
        text-align: center;
        padding: 20px 0 12px 0;
        border-bottom: 1px solid #21262d;
        margin-bottom: 16px;
    }
    .sidebar-brand .brand-icon {
        font-size: 28px;
        margin-bottom: 4px;
    }
    .sidebar-brand .brand-title {
        font-size: 15px;
        font-weight: 600;
        color: #e6edf3;
        letter-spacing: -0.3px;
    }
    .sidebar-brand .brand-sub {
        font-size: 11px;
        color: #8b949e;
        letter-spacing: 0.3px;
    }

    /* Sidebar sample description */
    .sample-desc {
        background: #0d1117;
        border: 1px solid #21262d;
        border-radius: 6px;
        padding: 8px 10px;
        font-size: 12px;
        color: #8b949e;
        line-height: 1.5;
        margin-top: 4px;
    }

    /* ================================================================
       PHASE TAB STYLING
       ================================================================ */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0px;
        background: #161b22;
        border-radius: 8px;
        padding: 3px;
        border: 1px solid #21262d;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 6px;
        color: #8b949e;
        font-weight: 500;
        font-size: 13px;
        padding: 8px 16px;
        transition: all 0.2s ease;
        border: none !important;
    }
    .stTabs [aria-selected="true"] {
        background: #21262d !important;
        color: #e6edf3 !important;
        border-bottom: none !important;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #e6edf3;
        background: rgba(177, 186, 196, 0.08);
    }
    .stTabs [data-baseweb="tab-panel"] {
        padding-top: 20px;
    }
    /* Remove the bottom tab highlight bar */
    .stTabs [data-baseweb="tab-highlight"] {
        display: none !important;
    }

    /* ================================================================
       BUTTONS
       ================================================================ */
    .stButton > button {
        background: #238636 !important;
        color: #ffffff !important;
        border: 1px solid rgba(240, 246, 252, 0.1) !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        padding: 10px 20px !important;
        transition: background 0.2s ease !important;
    }
    .stButton > button:hover {
        background: #2ea043 !important;
    }
    .stButton > button:active {
        background: #238636 !important;
    }

    /* ================================================================
       TOKEN COLOR CODES
       ================================================================ */
    .token-keyword    { color: #ff7b72; font-weight: 500; }
    .token-identifier { color: #79c0ff; }
    .token-int-lit    { color: #a5d6ff; }
    .token-float-lit  { color: #a5d6ff; }
    .token-operator   { color: #ffa657; }
    .token-delimiter  { color: #8b949e; }
    .token-error      { color: #f85149; background: rgba(248, 81, 73, 0.15);
                        border-radius: 3px; padding: 0 3px; text-decoration: wavy underline #f85149; }

    /* ================================================================
       TABLE STYLING (Pandas DataFrames)
       ================================================================ */
    .stDataFrame {
        border-radius: 8px !important;
        overflow: hidden !important;
    }
    .stDataFrame [data-testid="stDataFrameResizable"] {
        border: 1px solid #21262d !important;
        border-radius: 8px !important;
    }

    /* ================================================================
       PHASE HEADER
       ================================================================ */
    .phase-header-bar {
        border-bottom: 1px solid #21262d;
        padding-bottom: 16px;
        margin-bottom: 20px;
    }
    .phase-header-bar .phase-title {
        font-size: 20px;
        font-weight: 600;
        color: #e6edf3;
        margin: 0 0 4px 0;
        letter-spacing: -0.3px;
    }
    .phase-header-bar .phase-subtitle {
        font-size: 13px;
        color: #8b949e;
        margin: 0;
        line-height: 1.5;
    }

    /* ================================================================
       PANELS — error, success, warning, info
       ================================================================ */
    .status-panel {
        border-radius: 6px;
        padding: 10px 14px;
        margin: 8px 0;
        font-size: 13px;
        line-height: 1.5;
        border: 1px solid;
    }
    .status-panel.error {
        background: rgba(248, 81, 73, 0.06);
        border-color: #f8514930;
        border-left: 3px solid #f85149;
        color: #f85149;
    }
    .status-panel.success {
        background: rgba(63, 185, 80, 0.06);
        border-color: #3fb95030;
        border-left: 3px solid #3fb950;
        color: #3fb950;
    }
    .status-panel.warning {
        background: rgba(210, 168, 255, 0.06);
        border-color: #d2a8ff30;
        border-left: 3px solid #d2a8ff;
        color: #d2a8ff;
    }

    /* ================================================================
       CODE DISPLAY
       ================================================================ */
    .source-code-display {
        background: #0d1117;
        border: 1px solid #21262d;
        border-radius: 6px;
        padding: 14px 16px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 13px;
        line-height: 1.7;
        overflow-x: auto;
        white-space: pre;
    }

    /* ================================================================
       METRIC CARDS
       ================================================================ */
    .metric-card {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 14px 16px;
        text-align: center;
    }
    .metric-card .metric-value {
        font-size: 24px;
        font-weight: 600;
        color: #e6edf3;
        font-family: 'JetBrains Mono', monospace;
    }
    .metric-card .metric-label {
        font-size: 11px;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-top: 4px;
    }

    /* ================================================================
       SECTION TITLE
       ================================================================ */
    .section-title {
        font-size: 14px;
        font-weight: 600;
        color: #e6edf3;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    /* ================================================================
       GLASS CARD (info card)
       ================================================================ */
    .glass-card {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 16px 20px;
        margin-bottom: 12px;
    }

    /* ================================================================
       TOOLTIP
       ================================================================ */
    .tooltip-text {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 6px;
        padding: 8px 12px;
        font-size: 12px;
        color: #8b949e;
        line-height: 1.5;
    }

    /* ================================================================
       OPTIMIZATION LOG ENTRY
       ================================================================ */
    .opt-log-entry {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: #8b949e;
        margin: 3px 0;
        padding: 6px 10px;
        background: #0d1117;
        border-radius: 4px;
        border-left: 2px solid #30363d;
    }

    /* ================================================================
       PASS BREAKDOWN CARD
       ================================================================ */
    .pass-card {
        padding: 8px 12px;
        margin: 4px 0;
        background: #0d1117;
        border-radius: 6px;
        border: 1px solid #21262d;
    }
    .pass-card .pass-name {
        color: #58a6ff;
        font-weight: 600;
        font-size: 13px;
    }
    .pass-card .pass-stats {
        color: #8b949e;
        font-size: 12px;
        margin-left: 12px;
    }
    .pass-card .pass-detail {
        font-size: 12px;
        color: #8b949e;
        margin: 2px 0 2px 16px;
    }

    /* ================================================================
       PLACEHOLDER CARD
       ================================================================ */
    .placeholder-card {
        text-align: center;
        padding: 48px 24px;
        background: #161b22;
        border: 1px dashed #30363d;
        border-radius: 8px;
    }
    .placeholder-card .placeholder-icon {
        font-size: 36px;
        margin-bottom: 12px;
    }
    .placeholder-card .placeholder-text {
        font-size: 14px;
        color: #8b949e;
    }

    /* ================================================================
       COMPARISON COLUMN LABEL
       ================================================================ */
    .cmp-label {
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 8px;
        padding: 4px 8px;
        border-radius: 4px;
        display: inline-block;
    }
    .cmp-label.before {
        color: #f85149;
        background: rgba(248, 81, 73, 0.08);
    }
    .cmp-label.after {
        color: #3fb950;
        background: rgba(63, 185, 80, 0.08);
    }

    /* ================================================================
       SCROLLBAR
       ================================================================ */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #484f58; }

    /* ================================================================
       EXPANDER
       ================================================================ */
    .streamlit-expanderHeader {
        font-size: 13px !important;
        font-weight: 500 !important;
        color: #8b949e !important;
    }

    /* ================================================================
       DIVIDER
       ================================================================ */
    .section-divider {
        border: none;
        border-top: 1px solid #21262d;
        margin: 20px 0;
    }

    /* ================================================================
       CSS VARIABLES
       ================================================================ */
    :root {
        --color-text: #c9d1d9;
        --color-warn: #ffa657;
    }

    /* ================================================================
       TAC LINE COLORING
       ================================================================ */
    .tac-label  { color: #f778ba; font-weight: 600; }
    .tac-branch { color: #d2a8ff; }
    .tac-io     { color: #79c0ff; }
    .tac-assign { color: #3fb950; }
    .tac-other  { color: #ffa657; }

    /* ================================================================
       SIMULATOR CARD
       ================================================================ */
    .sim-card {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 14px 18px;
    }
    .sim-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .sim-step {
        font-family: 'JetBrains Mono', monospace;
        font-size: 13px;
        color: #ffa657;
    }
    .sim-instr {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: #58a6ff;
    }
    .sim-desc {
        font-size: 12px;
        color: #8b949e;
        margin-top: 6px;
    }
    .sim-output {
        font-size: 13px;
        color: #79c0ff;
        margin-top: 4px;
    }

    /* ================================================================
       SCOPE EVENTS
       ================================================================ */
    .scope-event {
        font-family: 'JetBrains Mono', monospace;
        font-size: 13px;
        color: #8b949e;
        margin: 2px 0;
    }
    .scope-event .scope-action { color: #58a6ff; }
    .scope-event b { color: #e6edf3; }

    /* ================================================================
       SUB-SECTION TITLE
       ================================================================ */
    .sub-section {
        font-size: 13px;
        font-weight: 600;
        color: #e6edf3;
        margin-top: 12px;
        margin-bottom: 6px;
    }

    /* ================================================================
       COMPARISON LINE STYLES
       ================================================================ */
    .line-deleted { color: #f85149; text-decoration: line-through; opacity: 0.7; }
    .line-added   { color: #3fb950; font-weight: 500; }
    .line-neutral { color: #8b949e; }

    .cmp-before { line-height: 1.8; border-color: rgba(248, 81, 73, 0.2); }
    .cmp-after  { line-height: 1.8; border-color: rgba(63, 185, 80, 0.2); }

    /* ================================================================
       TEXT COLOR UTILITIES
       ================================================================ */
    .text-success { color: #3fb950; }
    .text-purple  { color: #d2a8ff; }
    .text-blue    { color: #58a6ff; }
    .text-error   { color: #f85149; }
    </style>
    """


# -----------------------------------------------------------------------
# Token-type → CSS class mapping (used for colored code display)
# -----------------------------------------------------------------------

TOKEN_CSS_CLASSES = {
    "KEYWORD":       "token-keyword",
    "IDENTIFIER":    "token-identifier",
    "INT_LITERAL":   "token-int-lit",
    "FLOAT_LITERAL": "token-float-lit",
    "OPERATOR":      "token-operator",
    "DELIMITER":     "token-delimiter",
    "ERROR":         "token-error",
}

TOKEN_COLORS = {
    "KEYWORD":       "#ff7b72",
    "IDENTIFIER":    "#79c0ff",
    "INT_LITERAL":   "#a5d6ff",
    "FLOAT_LITERAL": "#a5d6ff",
    "OPERATOR":      "#ffa657",
    "DELIMITER":     "#8b949e",
    "ERROR":         "#f85149",
}
