import time
import json
import streamlit as st
import pandas as pd
from ai_engine import generate_practice_topic_mcqs, export_docx, export_pdf
from database import (
    save_test_result,
    get_user_history,
    save_to_library,
    search_library,
    register_user,
    login_user
)

def render_practice_mode(api_key):
    st.markdown("### 🎯 Interactive MCQs Practice Mode")
    st.caption("Select subject, topic, and difficulty — practice one question at a time with instant feedback.")

    c1, c2, c3, c4 = st.columns((2, 2, 1, 1))
    with c1:
        subject = st.selectbox("Subject", ("English (Matric/FSc)", "Biology", "Physics", "Chemistry", "Pakistan Studies", "Islamiat", "PPSC / FPSC General Knowledge", "Computer Science"))
    with c2:
        topic = st.text_input("Topic / Chapter", value="Important Past Paper Concepts")
    with c3:
        diff = st.selectbox("Difficulty", ("Easy", "Medium", "Hard"))
    with c4:
        lang = st.selectbox("Language", ("English", "Urdu"))

    if st.button("🚀 Start Practice Session (15 MCQs)"):
        with st.spinner("Preparing interactive practice questions..."):
            try:
                qs = generate_practice_topic_mcqs(api_key, subject, topic, diff, count=15, lang=lang)
                st.session_state["prac_qs"] = qs
                st.session_state["prac_idx"] = 0
                st.session_state["prac_answers"] = {}
                st.session_state["prac_subject"] = subject
            except Exception as e:
                st.error(f"Error: {e}")

    if "prac_qs" in st.session_state and st.session_state["prac_qs"]:
        qs = st.session_state["prac_qs"]
        idx = st.session_state.get("prac_idx", 0)
        q = qs[idx]

        st.progress((idx + 1) / len(qs))
        st.markdown(f"**Question {idx + 1} of {len(qs)}** | Category: `{q.get('category', topic)}`")
        st.markdown(f"#### {q['question']}")

        choice = st.radio("Choose your answer:", q["options"], key=f"prac_radio_{idx}", index=None)
        if choice:
            st.session_state["prac_answers"][idx] = choice
            if choice == q["answer"]:
                st.success(f"✅ Correct! {q.get('explanation', '')}")
            else:
                st.error(f"❌ Incorrect! Correct Answer: **{q['answer']}**")
                st.info(f"💡 Explanation: {q.get('explanation', '')}")

        col_prev, col_next = st.columns(2)
        with col_prev:
            if st.button("⬅️ Previous Question") and idx > 0:
                st.session_state["prac_idx"] -= 1
                st.rerun()
        with col_next:
            if st.button("Next Question ➡️") and idx < len(qs) - 1:
                st.session_state["prac_idx"] += 1
                st.rerun()

def render_live_mock_exam(api_key):
    st.markdown("### ⏱️ Live Exam Test System (Countdown CBT Mode)")
    st.caption("Simulate real BISE, PPSC, FPSC, or MDCAT computer-based tests with timer, review flags, and analytics.")

    available_mcqs = st.session_state.get("result_data", {}).get("mcqs", ())

    if "exam_active" not in st.session_state:
        st.session_state["exam_active"] = False

    if not st.session_state["exam_active"]:
        col1, col2 = st.columns(2)
        with col1:
            exam_source = st.radio("Select Question Source:", ("Use My Generated Paper MCQs", "Generate New Mock Test"))
        with col2:
            duration_mins = st.selectbox("Exam Duration (Minutes):", (5, 10, 15, 30, 60), index=1)

        if exam_source == "Generate New Mock Test":
            m_sub = st.text_input("Exam Subject (e.g., PPSC One Paper GK, MDCAT Biology, FSc Physics)", value="PPSC One Paper General Knowledge")
            m_diff = st.selectbox("Difficulty Level", ("Easy", "Medium", "Hard"), key="mock_diff")

        if st.button("🎬 Start Live Timed Exam"):
            if exam_source == "Use My Generated Paper MCQs":
                if not available_mcqs:
                    st.warning("No generated MCQs found! Generate a paper on Home first or select 'Generate New Mock Test'.")
                    return
                exam_qs = available_mcqs[:50]
                sub_name = st.session_state["result_data"].get("subject_and_class", "Custom Paper")
                top_name = st.session_state["result_data"].get("topic", "Uploaded Material")
            else:
                with st.spinner("Creating official mock exam paper..."):
                    exam_qs = generate_practice_topic_mcqs(api_key, m_sub, "Full Syllabus Mock", m_diff, count=20)
                    sub_name = m_sub
                    top_name = "Mock Test"

            st.session_state["exam_qs"] = exam_qs
            st.session_state["exam_sub"] = sub_name
            st.session_state["exam_top"] = top_name
            st.session_state["exam_end_time"] = time.time() + (duration_mins * 60)
            st.session_state["exam_idx"] = 0
            st.session_state["exam_answers"] = {}
            st.session_state["exam_review"] = set()
            st.session_state["exam_active"] = True
            st.session_state["exam_submitted"] = False
            st.rerun()

    else:
        qs = st.session_state["exam_qs"]
        remaining = int(st.session_state["exam_end_time"] - time.time())

        if remaining <= 0 or st.session_state.get("exam_submitted", False):
            st.session_state["exam_active"] = False
            ans_map = st.session_state["exam_answers"]
            total = len(qs)
            attempted = len(ans_map)
            correct = sum(1 for i, q in enumerate(qs) if ans_map.get(i) == q["answer"])
            wrong = attempted - correct
            pct = (correct / total) * 100 if total else 0

            weak_topics = list({q.get("category", "General") for i, q in enumerate(qs) if ans_map.get(i) != q["answer"]})

            user_obj = st.session_state.get("user")
            save_test_result(
                user_obj["username"] if user_obj else "Guest",
                st.session_state["exam_sub"],
                st.session_state["exam_top"],
                total, attempted, correct, wrong, pct, weak_topics
            )

            st.success("🏁 Exam Submitted! Here is your official Performance Report:")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Questions", total)
            m2.metric("Attempted", attempted)
            m3.metric("Correct", correct)
            m4.metric("Score %", f"{pct:.1f}%")

            chart_df = pd.DataFrame({
                "Status": ("Correct", "Wrong", "Unattempted"),
                "Count": (correct, wrong, total - attempted)
            }).set_index("Status")
            st.bar_chart(chart_df)

            if weak_topics:
                st.warning(f"⚠️ **Weak Topics Identified:** {', '.join(weak_topics)}")

            with st.expander("📋 Review Incorrect & All Answers"):
                for i, q in enumerate(qs):
                    u_ans = ans_map.get(i, "Not Attempted")
                    is_ok = u_ans == q["answer"]
                    st.markdown(f"**Q{i+1}. {q['question']}**")
                    st.write(f"Your Answer: `{u_ans}` | Correct: `{q['answer']}` {'✅' if is_ok else '❌'}")
                    st.caption(f"Explanation: {q.get('explanation', '')}")
                    st.divider()
            return

        mins, secs = divmod(remaining, 60)
        st.error(f"⏳ **Time Remaining:** {mins:02d}:{secs:02d} (Click any button to sync timer; auto-submits at 00:00)")

        idx = st.session_state["exam_idx"]
        q = qs[idx]

        with st.expander("🧭 Question Navigation Panel", expanded=False):
            nav_cols = st.columns(10)
            for i in range(len(qs)):
                label = f"{i+1}"
                if i in st.session_state["exam_review"]:
                    label = f"🚩{i+1}"
                elif i in st.session_state["exam_answers"]:
                    label = f"✅{i+1}"
                if nav_cols[i % 10].button(label, key=f"nav_q_{i}"):
                    st.session_state["exam_idx"] = i
                    st.rerun()

        st.markdown(f"### Q{idx + 1}. {q['question']}")
        saved_choice = st.session_state["exam_answers"].get(idx)
        default_idx = q["options"].index(saved_choice) if saved_choice in q["options"] else None
        selected = st.radio("Select Option:", q["options"], index=default_idx, key=f"exam_opt_{idx}")
        if selected:
            st.session_state["exam_answers"][idx] = selected

        b1, b2, b3, b4 = st.columns(4)
        with b1:
            if st.button("⬅️ Previous") and idx > 0:
                st.session_state["exam_idx"] -= 1
                st.rerun()
        with b2:
            if st.button("🚩 Mark Review"):
                st.session_state["exam_review"].add(idx)
                st.toast(f"Question {idx + 1} marked for review!")
        with b3:
            if st.button("Next ➡️") and idx < len(qs) - 1:
                st.session_state["exam_idx"] += 1
                st.rerun()
        with b4:
            if st.button("✅ Submit Exam"):
                st.session_state["exam_submitted"] = True
                st.rerun()
def render_custom_paper_builder():
    st.markdown("### 🛠️ Custom Examination Paper Builder")
    st.caption("Edit questions, customize board headers, and export print-ready DOCX/PDF papers with separate Answer Keys.")

    c1, c2, c3, c4 = st.columns(4)
    board = c1.selectbox("Board / Commission", ("BISE Punjab", "FBISE Islamabad", "PPSC", "FPSC", "MDCAT / ECAT", "NTS"))
    cls = c2.text_input("Class / Post", value="FSc Part-I / Lecturer")
    subj = c3.text_input("Subject", value="English / General Science")
    top = c4.text_input("Topic", value="Full Book Assessment")

    mcqs = st.session_state.get("result_data", {}).get("mcqs", ())
    if not mcqs:
        st.info("💡 Generate MCQs on the **Home** page first, then come here to edit and build your custom printable exam paper!")
        return

    num_select = st.slider("Number of MCQs to include in Paper:", min_value=5, max_value=len(mcqs), value=min(20, len(mcqs)))
    editable_mcqs = mcqs[:num_select]

    with st.expander("✏️ Edit Questions & Options Before Printing"):
        for i in range(len(editable_mcqs)):
            editable_mcqs[i]["question"] = st.text_input(f"Q{i+1} Text", value=editable_mcqs[i]["question"], key=f"ed_q_{i}")
            editable_mcqs[i]["answer"] = st.text_input(f"Q{i+1} Correct Answer", value=editable_mcqs[i]["answer"], key=f"ed_a_{i}")

    paper_payload = {
        "subject_and_class": f"{board} - {cls} ({subj})",
        "topic": top,
        "mcqs": editable_mcqs
    }

    d1, d2, d3 = st.columns(3)
    with d1:
        st.download_button("📄 Download Paper (DOCX)", export_docx(paper_payload, include_answers=True), file_name="Custom_Paper_With_Answers.docx")
    with d2:
        st.download_button("📑 Paper Only + Key (DOCX)", export_docx(paper_payload, include_answers=False), file_name="Printable_Paper_Separate_Key.docx")
    with d3:
        st.download_button("📕 Download Printable PDF", export_pdf(paper_payload, include_answers=False), file_name="ExamCraft_Printable_Paper.pdf", mime="application/pdf")

def render_past_papers_library():
    st.markdown("### 📚 Searchable Past Papers Library (2000–Present)")
    f1, f2, f3 = st.columns((1, 1, 2))
    b_filter = f1.selectbox("Filter Board", ("All", "BISE Punjab", "FBISE", "PPSC", "FPSC", "NTS", "MDCAT", "ECAT"))
    y_filter = f2.selectbox("Filter Year", ("All", "2026", "2025", "2024", "2023", "2022", "2020-2021", "2000-2019"))
    q_search = f3.text_input("Search Subject or Paper Title", placeholder="e.g., English, Biology, PPSC GK...")

    papers = search_library(b_filter, y_filter, q_search)
    if not papers:
        st.info("No saved papers match your filter yet. Generate a paper on Home and save it to the public library below!")
    else:
        for pid, title, board, year, cls, subj, m_json, up_by in papers:
            m_list = json.loads(m_json)
            with st.expander(f"📄 {title} | {board} ({year}) — {subj} [{len(m_list)} MCQs]"):
                p_data = {"subject_and_class": f"{board} - {cls} ({subj})", "topic": title, "mcqs": m_list}
                col_a, col_b = st.columns(2)
                col_a.download_button("📥 Download Word (.docx)", export_docx(p_data), file_name=f"{title}.docx", key=f"lib_doc_{pid}")
                col_b.download_button("📕 Download PDF", export_pdf(p_data), file_name=f"{title}.pdf", key=f"lib_pdf_{pid}")

    if "result_data" in st.session_state and st.session_state["result_data"]:
        st.divider()
        st.markdown("#### 📤 Contribute Your Generated Paper to Library")
        with st.form("lib_upload_form"):
            l_title = st.text_input("Paper Title", value=st.session_state["result_data"].get("topic", "Past Paper Collection"))
            lc1, lc2, lc3 = st.columns(3)
            l_board = lc1.selectbox("Board", ("BISE Punjab", "FBISE", "PPSC", "FPSC", "NTS", "MDCAT", "ECAT"))
            l_year = lc2.text_input("Year", value="2026")
            l_cls = lc3.text_input("Class / Level", value="FSc / Competitive")
            if st.form_submit_button("💾 Save to Public Library"):
                u = st.session_state.get("user")
                save_to_library(
                    l_title, l_board, l_year, l_cls,
                    st.session_state["result_data"].get("subject_and_class", "General"),
                    st.session_state["result_data"].get("mcqs", ()),
                    u["username"] if u else "Community Contributor"
                )
                st.success("Paper published to the Past Papers Library!")

def render_user_dashboard():
    st.markdown("### 👤 User Account & Performance Analytics Dashboard")
    user = st.session_state.get("user")

    if not user:
        t_login, t_reg = st.tabs(("🔐 Login", "📝 Create Free Account"))
        with t_login:
            with st.form("login_form"):
                u_name = st.text_input("Username")
                u_pwd = st.text_input("Password", type="password")
                if st.form_submit_button("Login"):
                    ok, res = login_user(u_name, u_pwd)
                    if ok:
                        st.session_state["user"] = res
                        st.success(f"Welcome back, {res['username']}!")
                        st.rerun()
                    else:
                        st.error(res)
        with t_reg:
            with st.form("reg_form"):
                r_user = st.text_input("Choose Username")
                r_email = st.text_input("Email Address")
                r_pwd = st.text_input("Choose Password", type="password")
                if st.form_submit_button("Register Account"):
                    if r_user and r_email and r_pwd:
                        ok, msg = register_user(r_user, r_email, r_pwd)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.error("All fields are required.")
        st.divider()
        st.caption("Showing Guest Session History (Log in above to permanently save your progress across devices):")
        history = get_user_history("Guest")
    else:
        c1, c2 = st.columns((3, 1))
        c1.success(f"Logged in as **{user['username']}** ({user['email']})")
        if c2.button("🚪 Logout"):
            st.session_state["user"] = None
            st.rerun()
        history = get_user_history(user["username"])

    if not history:
        st.info("No exam attempts recorded yet. Take a timed test in **Online Mock Tests** to unlock performance charts and weak-topic analysis!")
    else:
        df = pd.DataFrame(history, columns=("Subject", "Topic", "Total Q", "Correct", "Wrong", "Percentage", "Weak Areas", "Date"))
        
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Tests Taken", len(df))
        k2.metric("Average Score", f"{df['Percentage'].mean():.1f}%")
        k3.metric("Best Score", f"{df['Percentage'].max():.1f}%")
        k4.metric("Total Correct", int(df["Correct"].sum()))

        ch1, ch2 = st.columns(2)
        with ch1:
            st.markdown("#### 📈 Score Trend Over Time")
            st.line_chart(df.set_index("Date")["Percentage"])
        with ch2:
            st.markdown("#### 📊 Subject-Wise Average (%)")
            subj_avg = df.groupby("Subject")["Percentage"].mean()
            st.bar_chart(subj_avg)

        all_weak = []
        for w_str in df["Weak Areas"].dropna():
            for item in str(w_str).split(","):
                clean_w = item.strip()
                if clean_w and clean_w != "None":
                    all_weak.append(clean_w)
        if all_weak:
            weak_counts = pd.Series(all_weak).value_counts().head(5)
            st.warning(f"🎯 **Top Weak Topics to Revise:** {', '.join([f'{k} ({v}x)' for k, v in weak_counts.items()])}")

        st.markdown("#### 📋 Complete Test History")
        st.dataframe(df, use_container_width=True)
