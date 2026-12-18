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
        * **Cookies & Advertising (Google AdSense):** We use standard analytics and third-party advertising networks (including Google AdSense) that may use cookies to serve relevant educational ads and keep this platform free for Pakistani students and teachers.
        """)

    elif page_name == "Disclaimer":
        st.markdown(f"""
        ## ⚠️ Academic Disclaimer & Terms of Use
        * **Educational Aid:** ExamCraft AI is an AI-assisted study and paper-setting tool designed to help teachers and students prepare efficiently.
        * **Verification Responsibility:** While our **AI Source Verification Engine** cross-checks questions against uploaded material, teachers and students should review final exam papers before official board or institutional use.
        * **Fair Use & Originality:** Users are responsible for ensuring they have permission to scan or upload textbook chapters for personal study or classroom assessment.
        * **No Official Board Affiliation:** ExamCraft AI is an independent educational platform and is not officially affiliated with BISE, FBISE, PPSC, FPSC, PMDC, or UET.
        """)

    elif page_name == "Contact Us":
        st.markdown("""
        ## 📞 Contact Us
        Have a question, feature suggestion, or feedback regarding **ExamCraft AI**? We would love to hear from you!

        * **Platform:** ExamCraft AI — Pak MCQs Maker & Verification Portal
        * **Developer:** Hussain Ali
        * **Location:** Kahror Pakka, District Lodhran, Punjab, Pakistan
        * **Support Hours:** Monday – Saturday (9:00 AM – 6:00 PM PKT)
        """)

    st.markdown('</div>', unsafe_allow_html=True)
STUDY_GUIDES_DATA = [
    {
        "title": "📘 Complete Guide to BISE Matric & FSc Board Exam Preparation (2026–2027)",
        "category": "BISE Punjab & FBISE",
        "read_time": "6 Min Read",
        "summary": "Smart strategies to master objective MCQs, past paper patterns, and board marking schemes for 9th, 10th, 1st Year, and 2nd Year students.",
        "body": """
**1. Understand the Objective Paper Weightage:**
In all Pakistani Boards (BISE Lahore, Multan, Bahawalpur, Rawalpindi, Gujranwala, Faisalabad, DG Khan, Sahiwal, and FBISE Islamabad), the objective MCQ section carries 15% to 20% of total marks and is checked electronically via bubble sheets. Scoring full marks in MCQs sets the foundation for an A+ grade.

**2. Line-by-Line Textbook Reading:**
Board examiners pick exact definitions, SI units, chemical formulas, historical dates, and side-box facts directly from Punjab Textbook Board (PTB) and National Book Foundation (NBF) chapters. Always highlight key terms and verify every MCQ against your textbook paragraph.

**3. Solve Past 10 Years' Objective Papers:**
Repeated concepts across morning and evening groups account for nearly 60% of board MCQs. Use **ExamCraft AI's Home Scanner** to snap any textbook page and instantly generate verified board-style MCQs with source references.
        """
    },
    {
        "title": "🩺 MDCAT & ECAT Entry Test Strategy: High-Yield MCQs & Time Management",
        "category": "Entry Tests (PMDC / UET / NUST)",
        "read_time": "7 Min Read",
        "summary": "How to tackle conceptual Biology, Chemistry, Physics, and English MCQs under strict entry-test time limits.",
        "body": """
**1. Master Concept Application Over Rote Memorization:**
MDCAT and ECAT questions test whether you can apply textbook principles to unfamiliar clinical or numerical scenarios. Focus on logical reasoning, exception rules in Organic Chemistry, and dimensional analysis shortcuts in Physics.

**2. Follow the 45-Second Rule:**
During the actual entry test, you get less than one minute per question. Practice timed sessions using **ExamCraft AI's Online Mock Tests** to build speed and accuracy without exam panic.

**3. Eliminate Distractors Systematically:**
Always read all four options (A, B, C, D) carefully before filling your bubble. Eliminate two clearly incorrect choices first, then verify the remaining two against exact textbook terminology.
        """
    },
    {
        "title": "🏛️ PPSC, FPSC & NTS One-Paper MCQ Preparation Roadmap",
        "category": "Competitive Exams (Jobs)",
        "read_time": "6 Min Read",
        "summary": "Subject-wise breakdown for General Knowledge, Pakistan Studies, Islamiat, Everyday Science, Computer, and English.",
        "body": """
**1. Divide Your Preparation into 6 Core Pillars:**
Most PPSC, FPSC, NTS, and OTS one-paper tests follow a balanced distribution across Pakistan Affairs (20%), Current Affairs & GK (20%), Everyday Science (15%), Basic Mathematics (15%), English Grammar (15%), and Computer Fundamentals (15%).

**2. Avoid Negative Marking Traps:**
In PPSC exams, each wrong answer deducts 0.25 marks. Never guess blindly—attempt questions where you can confidently eliminate at least two options.

**3. Daily 50-MCQ Revision Cycle:**
Convert your PDF notes into self-assessment quizzes using **ExamCraft AI**, export only verified questions into clean A4 PDFs, and revise your weak areas every weekend.
        """
    },
    {
        "title": "👩‍🏫 Teacher's Guide: Creating Printable A4 Class Tests & Answer Keys in Minutes",
        "category": "For Teachers & Academies",
        "read_time": "5 Min Read",
        "summary": "How school, college, and academy teachers can generate source-verified tests with separate answer keys.",
        "body": """
**1. Upload Any Chapter Page or PDF:**
Instead of typing dozens of MCQs manually, take a clear photo of your textbook chapter or upload a PDF directly into **ExamCraft AI**.

**2. Verify Every Question Before Printing:**
Click **Verify All Questions Against Source** to ensure every question, option, and answer is strictly backed by your textbook text with exact page citations.

**3. Export Clean A4 PDF or Editable Word (.docx):**
Use the **Export Only Verified Questions** filter and download a formatted A4 paper where no question splits across page breaks, complete with a separate answer key for fast grading.
        """
    },
    {
        "title": "🇵🇰 How to Prepare Urdu & Islamiat Objective Papers for Matric & Inter",
        "category": "Urdu & Islamiat (RTL)",
        "read_time": "5 Min Read",
        "summary": "Key tips for scoring 100% in Urdu grammar (Asnaf-e-Sukhan, Tashbeeh, Istiara) and Islamiat Quranic/Hadith references.",
        "body": """
**1. Focus on Author Names, Genres & Poetic Terms:**
In 9th, 10th, 11th, and 12th Urdu papers, almost half of the MCQs come from lesson titles, author names, *Asnaf-e-Adab*, and *Ilm-e-Bayan* (Tashbeeh, Istiara, Talmeeh).

**2. Use Bilingual Output Mode:**
With **ExamCraft AI's Urdu (`اردو`) & Bilingual Output**, you can scan any Urdu textbook page and generate clean right-to-left Urdu MCQs for instant revision.

**3. Memorize Key Dates & Ghazwat Facts in Islamiat:**
Create short 20-MCQ chapter tests for Islamiat Compulsory and practice them twice before board exams.
        """
    },
    {
        "title": "⚗️ FSc Physics & Chemistry: Most Repeated Board & Entry Test MCQ Patterns",
        "category": "Science Subjects (9th–12th)",
        "read_time": "6 Min Read",
        "summary": "How to master SI units, derived formulas, periodic trends, and named reactions for top board scores.",
        "body": """
**1. Maintain a Formula & Unit Sheet:**
Over 35% of Physics MCQs in BISE and ECAT exams ask for SI units, dimensions, or direct proportionality relationships (e.g., kinetic energy vs. momentum).

**2. Master Periodic Table Trends & Named Reactions:**
In Chemistry, focus on ionization energy, electronegativity, hybridization states, and catalyst conditions in Organic Chemistry.

**3. Test Yourself with Hard Difficulty:**
Switch **Difficulty Level** to **Hard** in ExamCraft AI to practice conceptual and numerical-style MCQs from your textbook chapters.
        """
    },
    {
        "title": "💻 Computer Science & IT MCQs Guide for ICS, Matric & PPSC Lecturer Exams",
        "category": "Computer Science",
        "read_time": "5 Min Read",
        "summary": "High-scoring topics in C Language, Databases, Networking, Operating Systems, and MS Office shortcuts.",
        "body": """
**1. Prioritize Programming Logic & Output Prediction:**
For 10th and 12th Computer Science (ICS), practice predicting the output of loops, conditional statements, and format specifiers (`%d`, `%f`, `%c`).

**2. Master Networking Layers & Database Keys:**
For PPSC and FPSC IT posts, memorize OSI model layers, TCP/IP ports, SQL commands, and Primary/Foreign key rules.

**3. Scan Chapter Exercises Instantly:**
Upload any Computer Science chapter PDF into ExamCraft AI to generate 50+ practice MCQs in seconds.
        """
    },
    {
        "title": "📝 English Grammar & Vocabulary Mastery for MDCAT, ECAT & FPSC Exams",
        "category": "English & Verbal",
        "read_time": "5 Min Read",
        "summary": "Rules for Subject-Verb Agreement, Prepositions, Conditional Sentences, and Active/Passive Voice.",
        "body": """
**1. Master High-Frequency Grammar Rules:**
Subject-verb agreement with collective nouns, conditional sentences (Zero, First, Second, Third), and correct preposition usage appear in almost every Pakistani competitive exam.

**2. Build Contextual Vocabulary:**
Learn synonyms and antonyms in context rather than isolated word lists so you can eliminate wrong choices quickly.

**3. Practice Daily Mini-Tests:**
Use **ExamCraft AI's MCQs Practice** mode to take 10-question English grammar drills daily and track your accuracy on the Dashboard.
        """
    }
]

def render_study_guides_page():
    st.markdown("## 📖 Exam Preparation Study Guides & Exam Tips")
    st.caption("Expert strategies, syllabus breakdowns, and exam tips for Pakistani Board & Competitive Exam students and teachers.")

    search_q = st.text_input("🔍 Search Study Guides (e.g., MDCAT, BISE, PPSC, Physics, Urdu):", "")
    filtered = [
        g for g in STUDY_GUIDES_DATA
        if not search_q.strip()
        or search_q.lower() in g["title"].lower()
        or search_q.lower() in g["category"].lower()
        or search_q.lower() in g["body"].lower()
    ]

    if not filtered:
        st.info("No matching study guide found. Try searching for BISE, MDCAT, PPSC, Physics, or Urdu.")
    else:
        for guide in filtered:
            with st.expander(f"{guide['title']}  •  ({guide['category']} | {guide['read_time']})", expanded=True):
                st.info(guide["summary"])
                st.markdown(guide["body"])
