import streamlit as st

def apply_theme():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --bg: #090d18;
        --panel: #111827;
        --panel2: #151f31;
        --border: rgba(148,163,184,.13);
        --blue: #638cff;
        --cyan: #39c6e8;
        --violet: #a78bfa;
        --text: #edf2ff;
        --muted: #94a3b8;
    }

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 10% 0%, rgba(59,130,246,.12), transparent 32%),
            radial-gradient(ellipse at 90% 10%, rgba(139,92,246,.09), transparent 30%),
            var(--bg);
        color: var(--text);
    }

    [data-testid="stHeader"] {
        background: rgba(9,13,24,.8);
    }

    [data-testid="stSidebar"] {
        background: #0c1220;
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.5rem;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3, h4 {
        color: var(--text) !important;
        letter-spacing: -0.035em;
        font-weight: 700 !important;
    }

    p, label, li {
        color: #c5d0e2;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #172338, #111827);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 19px 20px;
        box-shadow: 0 8px 28px rgba(0,0,0,.14);
        transition: transform .2s ease, border-color .2s ease;
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        border-color: rgba(99,140,255,.5);
    }

    [data-testid="stMetricLabel"] {
        color: var(--muted) !important;
        font-size: 13px !important;
    }

    [data-testid="stMetricValue"] {
        color: #f8fafc !important;
        font-weight: 750 !important;
    }

    div[data-testid="stDataFrame"],
    div[data-testid="stTable"] {
        border: 1px solid var(--border);
        border-radius: 14px;
        overflow: hidden;
    }

    div[data-testid="stPlotlyChart"] {
        background: #111827;
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 10px;
    }

    .hero-card {
        background: linear-gradient(115deg, #172b4d 0%, #18213a 55%, #251c46 100%);
        border: 1px solid rgba(120,150,255,.24);
        border-radius: 22px;
        padding: 30px;
        margin: 5px 0 25px 0;
        box-shadow: 0 15px 50px rgba(0,0,0,.22);
    }

    .workflow-map {
        display: grid;
        grid-template-columns: minmax(0, 1fr) 32px minmax(0, 1fr) 32px
            minmax(0, 1fr) 32px minmax(0, 1fr);
        grid-template-rows: minmax(142px, auto) 34px minmax(142px, auto);
        align-items: stretch;
        gap: 5px 4px;
        padding: 18px;
        margin: 12px 0 28px;
        border: 1px solid var(--border);
        border-radius: 20px;
        background: linear-gradient(135deg, rgba(20,34,56,.82), rgba(17,24,39,.92));
        box-shadow: 0 14px 36px rgba(0,0,0,.16);
    }

    .workflow-step {
        height: 100%;
        min-height: 132px;
        padding: 15px;
        border: 1px solid rgba(125,155,190,.22);
        border-radius: 15px;
        background: linear-gradient(145deg, rgba(27,45,68,.9), rgba(19,31,49,.95));
        transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
    }

    .workflow-step:hover {
        transform: translateY(-2px);
        border-color: rgba(99,140,255,.55);
    }

    .workflow-step.current {
        border-color: rgba(99,140,255,.78);
        background: linear-gradient(145deg, rgba(39,66,108,.88), rgba(27,39,69,.96));
        box-shadow: 0 0 0 1px rgba(99,140,255,.14), 0 12px 26px rgba(40,76,148,.18);
    }

    .workflow-step.complete {
        border-color: rgba(57,198,160,.42);
    }

    .workflow-step-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
        margin-bottom: 15px;
    }

    .workflow-number {
        color: #a9c2ff;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: .12em;
    }

    .workflow-status {
        color: #94a3b8;
        font-size: 9px;
        font-weight: 750;
        letter-spacing: .09em;
    }

    .workflow-step.current .workflow-status {
        color: #9ab5ff;
    }

    .workflow-step.complete .workflow-status {
        color: #71ddbd;
    }

    .workflow-title {
        color: #f0f5ff;
        font-size: 14px;
        font-weight: 700;
        line-height: 1.35;
        margin-bottom: 7px;
        word-break: normal;
        overflow-wrap: normal;
    }

    .workflow-description {
        color: #a6b5cc;
        font-size: 11px;
        line-height: 1.5;
    }

    .workflow-arrow {
        display: flex;
        align-items: center;
        justify-content: center;
        color: #6d8dd0;
        font-size: 22px;
        font-weight: 500;
    }

    .workflow-arrow.down {
        font-size: 25px;
        color: #8da7e4;
    }

    .hero-eyebrow {
        color: #91b5ff;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: .13em;
        text-transform: uppercase;
    }

    .hero-title {
        color: white;
        font-size: clamp(26px, 4vw, 38px);
        font-weight: 800;
        letter-spacing: -.045em;
        margin: 10px 0;
    }

    .hero-description {
        color: #c3d1e9;
        font-size: 14px;
        max-width: 650px;
        line-height: 1.7;
    }

    .eda-feature-card {
        height: 100%;
        min-height: 270px;
        padding: 23px;
        border: 1px solid rgba(125,155,190,.22);
        border-radius: 18px;
        background: linear-gradient(145deg, rgba(27,45,68,.9), rgba(19,31,49,.95));
        box-shadow: 0 12px 32px rgba(0,0,0,.15);
    }

    .eda-card-kicker {
        color: #91b5ff;
        font-size: 10px;
        font-weight: 750;
        letter-spacing: .12em;
    }

    .eda-card-title {
        color: #f0f5ff;
        font-size: 21px;
        font-weight: 750;
        letter-spacing: -.03em;
        margin: 11px 0;
    }

    .eda-card-description {
        color: #b6c4da;
        font-size: 13px;
        line-height: 1.65;
    }

    .eda-feature-card ul {
        padding-left: 18px;
        margin: 15px 0 0;
    }

    .eda-feature-card li {
        color: #c5d0e2;
        font-size: 12px;
        line-height: 1.8;
    }

    .analysis-type-pill {
        display: inline-flex;
        align-items: center;
        gap: 10px;
        margin: 8px 0 18px;
        padding: 8px 12px;
        border: 1px solid rgba(99,140,255,.32);
        border-radius: 999px;
        background: rgba(99,140,255,.1);
        color: #a9c2ff;
        font-size: 10px;
        letter-spacing: .08em;
    }

    .analysis-type-pill strong {
        color: #edf2ff;
        font-size: 12px;
        letter-spacing: 0;
    }

    .section-heading {
        font-size: 19px;
        font-weight: 700;
        color: #edf2ff;
        margin: 24px 0 13px 0;
    }

    .status-pill {
        display: inline-block;
        padding: 6px 11px;
        border-radius: 30px;
        color: #7ee7c2;
        background: rgba(16,185,129,.12);
        border: 1px solid rgba(16,185,129,.22);
        font-size: 11px;
        font-weight: 700;
    }

    .stButton > button {
        border-radius: 10px;
        border: 1px solid rgba(99,140,255,.35);
        background: linear-gradient(110deg, #416fe8, #7557d8);
        color: white;
        font-weight: 650;
        padding: .55rem 1.1rem;
        transition: all .2s ease;
    }

    .stButton > button:hover {
        border-color: #9ab5ff;
        box-shadow: 0 5px 22px rgba(79,112,230,.25);
        transform: translateY(-1px);
        color: white;
    }

    [data-testid="stFileUploader"] {
        background: #111827;
        border: 1px dashed rgba(99,140,255,.45);
        border-radius: 16px;
        padding: 12px;
    }

    [data-testid="stRadio"] label {
        color: #c4cee0;
    }

    [data-testid="stExpander"] {
        background: #111827;
        border: 1px solid var(--border);
        border-radius: 12px;
    }

    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div {
        background: #111827;
        border-color: var(--border);
    }

    hr {
        border-color: var(--border);
    }

    footer {visibility: hidden;}

    @media (max-width: 1050px) {
        .block-container {padding: 1rem;}
        .hero-card {padding: 22px;}
        .workflow-map {
            display: flex;
            flex-direction: column;
            gap: 8px;
            padding: 12px;
        }
        .workflow-step {height: auto; min-height: 0; padding: 12px;}
        .workflow-step-top {margin-bottom: 8px;}
        .workflow-arrow {color: transparent; font-size: 0; min-height: 14px;}
        .workflow-arrow.down {color: transparent; font-size: 0;}
        .workflow-arrow::after {content: "↓"; color: #8da7e4; font-size: 18px;}
    }
    </style>
    """, unsafe_allow_html=True)
