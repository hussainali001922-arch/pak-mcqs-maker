import streamlit as st
import base64
import os
import re
from datetime import datetime

def get_base64_bg(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None

def is_urdu_text(text):
    return bool(re.search(r'[\u0600-\u06FF]', str(text)))

def apply_custom_styles():
    bg_base64 = get_base64_bg("bg.jpg") or get_base64_bg("bg.png")
    if bg_base64:
        bg_url = f"data:image/jpeg;base64,{bg_base64}"
    else:
        bg_url = "https://wikimedia.org" + "/wikipedia/commons/thumb/2/21/Biblioth%C3%A8que_de_l%27Assembl%C3%A9e_Nationale_%28Paris%29.jpg/1280px-Biblioth%C3%A8que_de_l%27Assembl%C3%A9e_Nationale_%28Paris%29.jpg"

    css_code = """
    <style>
        @import url('https://googleapis.com');
        
        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', 'Noto Nastaliq Urdu', sans-serif;
        }
        
        .stApp {
            background-image: linear-gradient(rgba(241, 245, 249, 0.80), rgba(224, 231, 255, 0.85)), url("BG_IMAGE_PLACEHOLDER");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }

        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header[data-testid="stHeader"] {background: transparent;}

        .block-container {
            padding-top: 0.75rem !important;
            padding-bottom: 2rem !important;
            max-width: 920px !important;
        }

        .app-header {
            background: linear-gradient(135deg, #064e3b 0%, #0f172a 55%, #1e3a8a 100%);
            padding: 13px 18px;
            border-radius: 16px;
            color: white;
            text-align: center;
            margin-bottom: 10px;
            box-shadow: 0 10px 24px -8px rgba(15, 23, 42, 0.45);
            border-bottom: 3px solid #10b981;
        }
        .app-pill {
            display: inline-block;
            background: rgba(255, 255, 255, 0.15);
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 0.4px;
            text-transform: uppercase;
            margin-bottom: 4px;
            border: 1px solid rgba(255, 255, 255, 0.22);
        }
        .app-header h1 {
            margin: 0;
            font-size: 22px;
            font-weight: 800;
            letter-spacing: -0.4px;
            color: #ffffff;
            line-height: 1.2;
        }
        .app-header p {
            margin: 3px 0 0 0;
            font-size: 12px;
            color: #d1fae5;
        }
        /* 2-Row Equal Grid Navigation Bar (5 Top + 5 Bottom) */
        div[role="radiogroup"] {
            display: grid !important;
            grid-template-columns: repeat(5, 1fr) !important;
            gap: 6px !important;
            background: rgba(255, 255, 255, 0.96);
            backdrop-filter: blur(10px);
            padding: 8px;
            border-radius: 14px;
            border: 1px solid #cbd5e1;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.05);
            margin-bottom: 12px;
            width: 100%;
        }
        div[role="radiogroup"] label {
            display: flex !important;
            justify-content: center !important;
            align-items: center !important;
            text-align: center !important;
            background: #f8fafc;
            padding: 7px 6px !important;
            border-radius: 9px;
            cursor: pointer;
            transition: all 0.2s ease;
            border: 1px solid #e2e8f0;
            margin: 0 !important;
            width: 100% !important;
        }
        div[role="radiogroup"] label p {
            font-size: 12px !important;
            font-weight: 600 !important;
            margin: 0 !important;
            white-space: nowrap !important;
        }
        div[role="radiogroup"] label:hover {
            background: #ecfdf5;
            border-color: #6ee7b7;
            color: #065f46;
        }
        div[role="radiogroup"] label > div:first-child,
        div[role="radiogroup"] input[type="radio"] {
            display: none !important;
        }
        div[role="radiogroup"] label[data-checked="true"],
        div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(135deg, #059669 0%, #047857 100%) !important;
            border-color: #047857 !important;
            color: #ffffff !important;
            box-shadow: 0 3px 8px rgba(4, 120, 87, 0.28);
        }
        div[role="radiogroup"] label:has(input:checked) p {
            color: #ffffff !important;
        }

        .steps-strip {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            align-items: center;
            gap: 8px;
            background: rgba(255, 255, 255, 0.95);
            border: 1px solid #cbd5e1;
            border-radius: 10px;
            padding: 7px 12px;
            margin-bottom: 12px;
            font-size: 12px;
            font-weight: 600;
            color: #064e3b;
        }
        .step-arrow { color: #94a3b8; font-weight: 700; }

        [data-testid="stFileUploaderDropzone"] {
            background-color: rgba(255, 255, 255, 0.96) !important;
            border: 2px dashed #10b981 !important;
            border-radius: 14px !important;
            padding: 20px 14px !important;
            transition: all 0.2s ease;
        }
        [data-testid="stFileUploaderDropzone"]:hover {
            background-color: #ecfdf5 !important;
            border-color: #047857 !important;
        }

        .boards-strip {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 6px;
            margin: 12px 0 14px 0;
        }
        .board-chip {
            background: rgba(255, 255, 255, 0.95);
            border: 1px solid #cbd5e1;
            color: #0f172a;
            font-size: 11px;
            font-weight: 700;
            padding: 3px 10px;
            border-radius: 999px;
        }
        .features-grid, .stats-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
            margin: 10px 0 14px 0;
        }
        .feature-card, .stat-card {
            background: rgba(255, 255, 255, 0.96);
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            padding: 12px;
            text-align: center;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
        }
        .feature-icon { font-size: 18px; margin-bottom: 3px; }
        .feature-title { font-size: 12.5px; font-weight: 700; color: #0f172a; }
        .feature-desc { font-size: 11px; color: #475569; margin-top: 2px; line-height: 1.4; }
        .stat-label { font-size: 10.5px; font-weight: 600; color: #64748b; text-transform: uppercase; }
        .stat-value { font-size: 14px; font-weight: 700; color: #064e3b; margin-top: 3px; }

        .mcq-card {
            background: rgba(255, 255, 255, 0.98);
            border: 1px solid #cbd5e1;
            border-radius: 16px;
            padding: 16px 18px;
            margin-top: 8px;
            margin-bottom: 6px;
            box-shadow: 0 4px 14px -4px rgba(15, 23, 42, 0.07);
        }
        .mcq-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }
        .q-num { font-size: 11.5px; font-weight: 700; color: #64748b; }
        .badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 700;
            background: #ecfdf5;
            color: #047857;
            border: 1px solid #a7f3d0;
        }
        .q-title {
            font-weight: 700;
            color: #0f172a;
            font-size: 16px;
            line-height: 1.8;
            margin-bottom: 12px;
        }
        .opt-pill {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 9px 13px;
            margin-bottom: 6px;
            font-size: 14px;
            color: #1e293b;
            font-weight: 500;
            line-height: 1.7;
        }
        .rtl-text {
            direction: rtl;
            text-align: right;
            font-family: 'Noto Nastaliq Urdu', serif;
            font-size: 17px;
            line-height: 2.1;
        }

        .stButton>button {
            width: 100%;
            background: linear-gradient(135deg, #059669 0%, #047857 100%);
            color: white;
            border: none;
            padding: 11px 18px;
            border-radius: 12px;
            font-weight: 700;
            font-size: 14.5px;
            transition: all 0.2s ease;
        }
        .stButton>button:hover {
            transform: translateY(-1px);
            box-shadow: 0 8px 18px -4px rgba(5, 150, 105, 0.45);
        }
        .stDownloadButton>button {
            width: 100%;
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
            color: white;
            border: none;
            padding: 11px 16px;
            border-radius: 12px;
            font-weight: 700;
            font-size: 13.5px;
        }

        @media (max-width: 640px) {
            div[role="radiogroup"] { grid-template-columns: repeat(2, 1fr) !important; }
            .features-grid, .stats-grid { grid-template-columns: 1fr; }
            .app-header h1 { font-size: 20px; }
        }
    </style>
    """.replace("BG_IMAGE_PLACEHOLDER", bg_url)

    st.markdown(css_code, unsafe_allow_html=True)

def render_header():
    curr_year = datetime.now().year
    st.markdown(f"""
    <div class="app-header">
        <div class="app-pill">✨ Official AI Exam Preparation Portal &bull; 2000&ndash;{curr_year}</div>
        <h1>🎓 ExamCraft AI</h1>
        <p>BISE, FBISE, PPSC, FPSC, MDCAT &amp; ECAT Past Papers, Practice &amp; Live Mock Tests</p>
    </div>
    """, unsafe_allow_html=True)

def render_quick_guide():
    st.markdown("""
    <div class="steps-strip">
        <span>1. Upload Photo / PDF or Snap Camera</span>
        <span class="step-arrow">&rarr;</span>
        <span>2. Verify &amp; Customize MCQs</span>
        <span class="step-arrow">&rarr;</span>
        <span>3. Practice, Test or Export DOCX/PDF</span>
    </div>
    """, unsafe_allow_html=True)

def render_trust_features():
    curr_year = datetime.now().year
    st.markdown(f"""
    <div class="boards-strip">
        <span class="board-chip">BISE Punjab</span>
        <span class="board-chip">FBISE Islamabad</span>
        <span class="board-chip">PPSC &amp; FPSC</span>
        <span class="board-chip">MDCAT &amp; ECAT</span>
        <span class="board-chip">NTS / OTS</span>
        <span class="board-chip">English &amp; Urdu RTL</span>
    </div>
    <div class="features-grid">
        <div class="feature-card">
            <div class="feature-icon">🏛️</div>
            <div class="feature-title">2000&ndash;{curr_year} Archive</div>
            <div class="feature-desc">Extracts real board &amp; commission past papers up to {curr_year}.</div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">🛡️</div>
            <div class="feature-title">AI Source Verification</div>
            <div class="feature-desc">Cross-checks every MCQ &amp; answer directly against your uploaded source.</div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">📄</div>
            <div class="feature-title">DOCX, PDF &amp; Print</div>
            <div class="feature-desc">Export verified papers with separate answer keys &amp; explanations.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_detected_info(info, total_count):
    curr_year = datetime.now().year
    st.markdown(f"""
    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-label">📘 Exam / Subject</div>
            <div class="stat-value">{info.get('subject_and_class', 'Auto Detected')}</div>
        </div>
        <div class="stat-card">
            <div class="stat-label">📑 Chapter / Topic</div>
            <div class="stat-value">{info.get('topic', 'Study Material')}</div>
        </div>
        <div class="stat-card">
            <div class="stat-label">🎯 Total MCQs</div>
            <div class="stat-value">{total_count} Questions</div>
        </div>
    </div>
    <div style="background:#ecfdf5; border:1px solid #a7f3d0; color:#065f46; padding:10px 14px; border-radius:12px; font-size:13px; text-align:center; margin-bottom:14px;">
        🏛️ <strong>Matched Pattern:</strong> {info.get('exam_pattern_summary', f'All Boards & Commissions (2000–{curr_year})')}
    </div>
    """, unsafe_allow_html=True)

def render_verification_badge_html(status, is_dup=False):
    colors = {
        "Verified": ("#dcfce7", "#166534", "#86efac", "✅ Verified"),
        "Needs Review": ("#fef3c7", "#92400e", "#fcd34d", "⚠️ Needs Review"),
        "Incorrect": ("#fee2e2", "#991b1b", "#fca5a5", "❌ Incorrect"),
        "Unsupported": ("#f1f5f9", "#475569", "#cbd5e1", "🚫 Unsupported"),
        "Unverified": ("#eff6ff", "#1e40af", "#bfdbfe", "⏳ Unverified"),
    }
    bg, fg, brd, label = colors.get(status, colors["Unverified"])
    dup_html = ' <span style="background:#fae8ff; color:#86198f; border:1px solid #f0abfc; padding:2px 8px; border-radius:999px; font-size:10.5px; font-weight:700;">🔁 Duplicate</span>' if is_dup else ""
    return f'<div style="margin-top:10px;"><span style="background:{bg}; color:{fg}; border:1px solid {brd}; padding:3px 10px; border-radius:999px; font-size:11px; font-weight:700;">{label}</span>{dup_html}</div>'

def render_mcq_card(idx, item):
    c_name = item.get("category", "Past Papers")
    q_text = item.get("question", "")
    rtl_cls = "rtl-text" if is_urdu_text(q_text) else ""
    
    opts_html = ""
    for opt in item.get("options", ()):
        opt_rtl = "rtl-text" if is_urdu_text(opt) else ""
        opts_html += f'<div class="opt-pill {opt_rtl}">{opt}</div>'
        
    st.markdown(f"""
    <div class="mcq-card">
        <div class="mcq-header">
            <span class="q-num">QUESTION #{idx}</span>
            <span class="badge">{c_name}</span>
        </div>
        <div class="q-title {rtl_cls}">{q_text}</div>
        {opts_html}
    </div>
    """, unsafe_allow_html=True)

def render_footer():
    st.markdown("""
    <div style="background:rgba(255,255,255,0.92); border-radius:12px; text-align:center; color:#475569; font-size:12px; margin-top:35px; padding:14px; border:1px solid #cbd5e1;">
        <strong>ExamCraft AI</strong> &bull; AI-Powered Exam Preparation &amp; Verification Platform<br>
        <span style="font-size:11px; color:#64748b;">Developed by Hussain</span>
    </div>
    """, unsafe_allow_html=True)
