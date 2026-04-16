"""
Custom CSS styles for the Compiler Phase Visualizer.

Injects a premium dark-mode theme with:
    - Dark background (#0d1117) matching modern IDE aesthetics
    - Glassmorphism-inspired cards with subtle backdrop blur
    - Inter font from Google Fonts for clean typography
    - Color-coded token highlights for the lexer phase
    - Custom scrollbar styling
    - Smooth transitions on interactive elements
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
        font-family: 'Inter', sans-serif !important;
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
        border-right: 1px solid #30363d !important;
    }

    section[data-testid="stSidebar"] .stTextArea textarea {
        background: #0d1117 !important;
        color: #e6edf3 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px !important;
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 13px !important;
        line-height: 1.6 !important;
        padding: 12px !important;
    }

    section[data-testid="stSidebar"] .stSelectbox > div > div {
        background: #0d1117 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px !important;
        color: #c9d1d9 !important;
    }

    /* ================================================================
       CARD PANELS (glassmorphism-lite)
       ================================================================ */
    .glass-card {
        background: rgba(22, 27, 34, 0.85);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(48, 54, 61, 0.6);
        border-radius: 12px;
        padding: 20px 24px;
        margin-bottom: 16px;
        transition: box-shadow 0.3s ease, border-color 0.3s ease;
    }
    .glass-card:hover {
        border-color: rgba(56, 139, 253, 0.4);
        box-shadow: 0 0 20px rgba(56, 139, 253, 0.08);
    }

    /* ================================================================
       PHASE TAB STYLING
       ================================================================ */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #161b22;
        border-radius: 10px;
        padding: 4px;
        border: 1px solid #30363d;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        color: #8b949e;
        font-weight: 500;
        font-size: 14px;
        padding: 8px 20px;
        transition: all 0.25s ease;
    }
    .stTabs [aria-selected="true"] {
        background: #388bfd22 !important;
        color: #58a6ff !important;
        border-bottom: none !important;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #c9d1d9;
        background: rgba(56, 139, 253, 0.08);
    }
    .stTabs [data-baseweb="tab-panel"] {
        padding-top: 16px;
    }

    /* ================================================================
       BUTTONS
       ================================================================ */
    .stButton > button {
        background: linear-gradient(135deg, #238636, #2ea043) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 8px 20px !important;
        transition: all 0.25s ease !important;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #2ea043, #3fb950) !important;
        box-shadow: 0 4px 14px rgba(46, 160, 67, 0.3) !important;
        transform: translateY(-1px) !important;
    }

    /* ================================================================
       TOKEN COLOR CODES
       ================================================================ */
    .token-keyword    { color: #ff7b72; font-weight: 600; }
    .token-identifier { color: #79c0ff; }
    .token-int-lit    { color: #a5d6ff; }
    .token-float-lit  { color: #a5d6ff; }
    .token-operator   { color: #ffa657; font-weight: 500; }
    .token-delimiter  { color: #8b949e; }
    .token-error      { color: #f85149; background: rgba(248, 81, 73, 0.15);
                        border-radius: 3px; padding: 0 3px; text-decoration: wavy underline #f85149; }

    /* ================================================================
       TABLE STYLING (Pandas DataFrames)
       ================================================================ */
    .stDataFrame {
        border-radius: 10px !important;
        overflow: hidden !important;
    }
    .stDataFrame [data-testid="stDataFrameResizable"] {
        border: 1px solid #30363d !important;
        border-radius: 10px !important;
    }

    /* ================================================================
       PHASE HEADER / TITLE
       ================================================================ */
    .phase-header {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 8px;
    }
    .phase-header .phase-icon {
        font-size: 28px;
    }
    .phase-header .phase-title {
        font-size: 22px;
        font-weight: 700;
        color: #e6edf3;
        margin: 0;
    }
    .phase-header .phase-subtitle {
        font-size: 13px;
        color: #8b949e;
        margin: 0;
    }

    /* ================================================================
       ERROR PANEL
       ================================================================ */
    .error-panel {
        background: rgba(248, 81, 73, 0.08);
        border: 1px solid rgba(248, 81, 73, 0.3);
        border-left: 4px solid #f85149;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
        font-family: 'JetBrains Mono', monospace;
        font-size: 13px;
        color: #f85149;
    }

    /* ================================================================
       SUCCESS PANEL
       ================================================================ */
    .success-panel {
        background: rgba(56, 134, 54, 0.08);
        border: 1px solid rgba(56, 134, 54, 0.3);
        border-left: 4px solid #238636;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
        font-size: 14px;
        color: #3fb950;
    }

    /* ================================================================
       CODE DISPLAY (highlighted source)
       ================================================================ */
    .source-code-display {
        background: #0d1117;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 16px;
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
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 16px;
        text-align: center;
    }
    .metric-card .metric-value {
        font-size: 28px;
        font-weight: 700;
        color: #58a6ff;
    }
    .metric-card .metric-label {
        font-size: 12px;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-top: 4px;
    }

    /* ================================================================
       SCROLLBAR
       ================================================================ */
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: #0d1117; }
    ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #484f58; }

    /* ================================================================
       TOOLTIP STYLING
       ================================================================ */
    .tooltip-text {
        background: #1f2937;
        border: 1px solid #374151;
        border-radius: 6px;
        padding: 8px 12px;
        font-size: 12px;
        color: #9ca3af;
        line-height: 1.5;
    }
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
