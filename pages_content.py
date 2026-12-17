import streamlit as st
from datetime import datetime

def render_legal_page(page_name):
    curr_year = datetime.now().year
    st.markdown('<div style="background:rgba(255,255,255,0.97); padding:26px; border-radius:18px; border:1px solid #cbd5e1; margin-top:10px;">', unsafe_allow_html=True)

    if page_name == "About Us":
        st.markdown(f"""
        ## ℹ️ About ExamCraft AI
        **ExamCraft AI** is Pakistan's premier AI-powered exam preparation, source-verified MCQ generation, and assessment platform built specifically for students, teachers, and academies preparing for **BISE Matric & Intermediate, FBISE, PPSC, FPSC, MDCAT, ECAT, and NTS** examinations ({curr_year} Edition).

        ### 🎯 Our Mission
        Our mission is to eliminate manual typing and guesswork for educators while giving Pakistani students instant access to **source-verified MCQs**, interactive practice sessions, timed online mock tests, and printable A4 exam papers in both **English and Urdu (RTL)**.

        ### 🛡️ What Makes ExamCraft AI Unique?
        * **Strict Source Verification:** Every generated MCQ can be cross-checked directly against your uploaded textbook page or PDF with verbatim evidence and page references.
        * **Keep-Together A4 PDF & Word Export:** Download ready-to-print exam papers with separate answer keys where questions never split awkwardly across pages.
        * **Bilingual Support:** Full support for English, Urdu (`اردو`), and bilingual papers.
        """)

    elif page_name == "Privacy Policy":
        st.markdown(f"""
        ## 🔒 Privacy Policy
        **Last Updated:** {curr_year}

        At **ExamCraft AI**, we respect your privacy and protect your study materials:
        * **Uploaded Documents & Images:** Textbook pages, notes, and PDFs uploaded for MCQ generation or verification are processed securely in memory to generate your questions and are not sold or shared with third parties.
        * **Local Progress Data:** Practice scores, custom papers, and dashboard metrics are stored for your personal exam tracking experience.
        * **Cookies & Analytics:** We may use standard analytics and advertising services (such as Google Analytics and Google AdSense) to improve user experience and keep this educational platform free for students.
        """)
    elif page_name == "Disclaimer":
        st.markdown(f"""
        ## ⚠️ Academic Disclaimer
        * **Educational Aid:** ExamCraft AI is an AI-assisted study and paper-setting tool designed to help teachers and students prepare efficiently.
        * **Verification Responsibility:** While our **AI Source Verification Engine** cross-checks questions against uploaded material, teachers and students should review final exam papers before official board or institutional use.
        * **No Official Board Affiliation:** ExamCraft AI is an independent educational platform and is not officially affiliated with BISE, FBISE, PPSC, FPSC, PMDC, or UET.
        """)

    elif page_name == "Contact Us":
        st.markdown("""
        ## 📞 Contact Us
        Have a question, feature suggestion, or feedback regarding **ExamCraft AI**? We would love to hear from you!

        * **Platform:** ExamCraft AI — Pak MCQs Maker & Verification Portal
        * **Developer:** Hussain
        * **Location:** Pakistan
        * **Support Hours:** Monday – Saturday (9:00 AM – 6:00 PM PKT)
        """)

    st.markdown('</div>', unsafe_allow_html=True)

STUDY_GUIDES_DATA = [
    {
        "title": "📘 Complete Guide to BISE Matric & FSc Board Exam Preparation (2026–2027)",
        "category": "BISE Punjab & FBISE",
        "read_time": "5 Min Read",
        "summary": "Smart strategies to master objective MCQs, past paper patterns, and board marking schemes for 9th, 10th, 1st Year, and 2nd Year students.",
        "body": """
**1. Understand the Objective Paper Weightage:**
In all Pakistani Boards (BISE Lahore, Multan, Bahawalpur, Rawalpindi, Gujranwala, Faisalabad, and FBISE Islamabad), the objective MCQ section carries 15% to 20% of total marks and is checked electronically. Scoring full marks in MCQs sets the foundation for an A+ grade.

**2. Line-by-Line Textbook Reading:**
Board examiners pick exact definitions, formulas, dates, and side-box facts directly from Punjab Textbook Board (PTB) and National Book Foundation (NBF) chapters. Always highlight key terms and verify every MCQ against your textbook paragraph.

**3. Solve Past 10 Years' Objective Papers:**
Repeated concepts across morning and evening groups account for nearly 60% of board MCQs. Use **ExamCraft AI's Home Scanner** to snap any textbook page and instantly generate verified board-style MCQs with source references.
        """
    },
    {
        "title": "🩺 MDCAT & ECAT Entry Test Strategy: High-Yield MCQs & Time Management",
        "category": "Entry Tests (PMDC / UET / NUST)",
        "read_time": "6 Min Read",
        "summary": "How to tackle conceptual Biology, Chemistry, Physics, and English MCQs under strict entry-test time limits.",
        "body": """
**1. Master Concept Application Over Rote Memorization:**
MDCAT and ECAT questions test whether you can apply textbook principles to unfamiliar scenarios. Focus on logical reasoning, exception rules in Chemistry, and numerical shortcuts in Physics.

**2. Follow the 45-Second Rule:**
During the actual exam, you get less than one minute per question. Practice timed sessions using **ExamCraft AI's Online Mock Tests** to build speed and accuracy without panic.

**3. Eliminate Distractors Systematically:**
Always read all four options (A, B, C, D) carefully before marking your bubble. Eliminate two clearly incorrect choices first, then verify the remaining two against exact textbook terminology.
        """
    },
    {
        "title": "🏛️ PPSC, FPSC & NTS One-Paper MCQ Preparation Roadmap",
        "category": "Competitive Exams (Jobs)",
        "read_time": "5 Min Read",
        "summary": "Subject-wise breakdown for General Knowledge, Pakistan Studies, Islamiat, Everyday Science, Computer, and English.",
        "body": """
**1. Divide Your Preparation into 6 Core Pillars:**
Most PPSC, FPSC, NTS, and OTS one-paper tests follow a balanced distribution across Pakistan Affairs, Current Affairs, General Science, Basic Mathematics, English Grammar, and Computer Fundamentals.

**2. Avoid Negative Marking Traps:**
In PPSC exams, each wrong answer deducts 0.25 marks. Never guess blindly—attempt questions where you can confidently eliminate at least two options.

**3. Daily 50-MCQ Revision Cycle:**
Convert your PDF notes into self-assessment quizzes using **ExamCraft AI**, export only verified questions into clean A4 PDFs, and revise your weak areas every weekend.
        """
    },
    {
        "title": "👩‍🏫 Teacher's Guide: Creating Printable A4 Class Tests & Answer Keys in Minutes",
        "category": "For Teachers & Academies",
        "read_time": "4 Min Read",
        "summary": "How school, college, and academy teachers can generate source-verified tests with separate answer keys.",
        "body": """
**1. Upload Any Chapter Page or PDF:**
Instead of typing dozens of MCQs manually, take a clear photo of your textbook chapter or upload a PDF directly into **ExamCraft AI**.

**2. Verify Every Question Before Printing:**
Click **Verify All Questions Against Source** to ensure every question, option, and answer is strictly backed by your textbook text with exact page citations.

**3. Export Clean A4 PDF or Editable Word (.docx):**
Use the **Export Only Verified Questions** filter and download a formatted A4 paper where no question splits across page breaks, complete with a separate answer key for fast grading.
        """
    }
]

def render_study_guides_page():
    st.markdown("## 📖 Exam Preparation Study Guides & Exam Tips")
    st.caption("Expert strategies, syllabus breakdowns, and exam tips for Pakistani Board & Competitive Exam students and teachers.")
    for guide in STUDY_GUIDES_DATA:
        with st.expander(f"{guide['title']}  •  ({guide['category']} | {guide['read_time']})", expanded=True):
            st.info(guide["summary"])
            st.markdown(guide["body"])
