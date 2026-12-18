import io
import os
import time
from datetime import datetime
import streamlit as st
from PIL import Image
from styles import (
    apply_custom_styles,
    render_header,
    render_quick_guide,
    render_trust_features,
    render_detected_info,
    render_mcq_card,
    render_verification_badge_html,
    render_footer
)
from ai_engine import (
    extract_pdf_with_ocr,
    generate_mcqs_advanced,
    generate_subjective_questions,
    regenerate_single_mcq,
    verify_single_mcq_against_source,
    verify_all_mcqs_against_source,
    detect_duplicate_mcqs,
    compute_verification_stats,
    filter_verified_for_export,
    export_docx,
    export_pdf,
    export_printable_html,
    export_complete_paper_docx
)
from database import init_db
from saas_modules import (
    render_practice_mode,
    render_live_mock_exam,
    render_custom_paper_builder,
    render_past_papers_library,
    render_user_dashboard
)
from pages_content import render_legal_page, render_study_guides_page

st.set_page_config(
    page_title="ExamCraft AI - Pak MCQs Maker & Exam Verification Platform",
    page_icon="🎓",
    layout="centered",
    initial_sidebar_state="collapsed"
)

def optimize_source_image(pil_img):
    img = pil_img.convert("RGB")
    img.thumbnail((1280, 1280))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82, optimize=True)
    buf.seek(0)
    return Image.open(buf)

init_db()
apply_custom_styles()
render_header()

PAGES = (
    "🏠 Home",
    "🎯 MCQs Practice",
    "⏱️ Online Mock Tests",
    "🛠️ Paper Builder",
    "📚 Past Papers",
    "📖 Guides",
    "👤 Dashboard",
    "ℹ️ About Us",
    "🔒 Privacy Policy",
    "⚠️ Disclaimer",
    "📞 Contact Us"
)

with st.sidebar:
    st.markdown("### ☰ ExamCraft Menu")
    mobile_choice = st.radio("Go to Page:", PAGES, key="mobile_nav")

nav_page = st.radio(
    "Navigation",
    PAGES,
    index=PAGES.index(mobile_choice),
    horizontal=True,
    label_visibility="collapsed"
)

api_key = ""
try:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    api_key = ""
if not api_key:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

if nav_page in ("ℹ️ About Us", "🔒 Privacy Policy", "⚠️ Disclaimer", "📞 Contact Us"):
    clean_name = nav_page.split(" ", 1)[1]
    render_legal_page(clean_name)
    render_footer()
    st.stop()
elif nav_page == "📖 Guides":
    render_study_guides_page()
    render_footer()
    st.stop()
elif nav_page == "🛠️ Paper Builder":
    render_custom_paper_builder()
    render_footer()
    st.stop()
elif nav_page == "📚 Past Papers":
    render_past_papers_library()
    render_footer()
    st.stop()
elif nav_page == "👤 Dashboard":
    render_user_dashboard()
    render_footer()
    st.stop()

if not api_key:
    st.error("🔐 **API Key Not Configured:** Please add `GEMINI_API_KEY` to Streamlit Secrets.")
    render_footer()
    st.stop()

if nav_page == "🎯 MCQs Practice":
    render_practice_mode(api_key)
    render_footer()
    st.stop()
elif nav_page == "⏱️ Online Mock Tests":
    render_live_mock_exam(api_key)
    render_footer()
    st.stop()
render_quick_guide()

c1, c2, c3 = st.columns((1, 1, 1))
with c1:
    q_count = st.selectbox("🔢 Number of MCQs", (20, 50, 100, 200), index=0)
with c2:
    difficulty = st.selectbox("📊 Difficulty Level", ("Easy", "Medium", "Hard"), index=1)
with c3:
    target_language = st.selectbox(
        "🌐 Output Language",
        ("Auto (Same as Source)", "English", "Urdu (اردو)", "Bilingual (Eng + Urdu)")
    )

input_mode = st.radio("📥 Select Input Method:", ("📁 Upload File (JPG, PNG, PDF)", "📷 Capture via Camera"), horizontal=True)

source_content = None
is_pdf = False

if input_mode == "📁 Upload File (JPG, PNG, PDF)":
    uploaded_file = st.file_uploader(
        "Drag & drop or browse textbook page, past paper, or PDF",
        type=("jpg", "jpeg", "png", "pdf"),
        label_visibility="collapsed"
    )
    if uploaded_file:
        is_pdf = uploaded_file.name.lower().endswith(".pdf")
        if is_pdf:
            file_sig = f"{uploaded_file.name}_{uploaded_file.size}"
            if st.session_state.get("last_pdf_sig") != file_sig:
                with st.spinner("Extracting text & running OCR on scanned PDF pages..."):
                    pdf_text, pdf_rep = extract_pdf_with_ocr(uploaded_file, api_key=api_key)
                    st.session_state["last_pdf_sig"] = file_sig
                    st.session_state["cached_pdf_text"] = pdf_text
                    st.session_state["cached_pdf_rep"] = pdf_rep

            source_content = st.session_state.get("cached_pdf_text", "")
            rep = st.session_state.get("cached_pdf_rep", {})
            st.success(
                f"📄 **PDF Processed ({rep.get('total_pages', 0)} Pages):** "
                f"{rep.get('text_pages', 0)} text pages + {rep.get('ocr_recovered', 0)} scanned OCR pages extracted."
            )
            if rep.get("unreadable_pages"):
                st.warning(f"⚠️ Unreadable / empty pages skipped: {rep['unreadable_pages']}")
            if rep.get("truncated_for_ai"):
                st.info("ℹ️ Very long PDF trimmed to first 90,000 characters for optimal AI processing.")
        else:
            raw_image = Image.open(uploaded_file)
            image = optimize_source_image(raw_image)
            with st.expander("🖼️ View Uploaded Page Preview", expanded=True):
                st.image(image, use_container_width=True)
            source_content = image
else:
    cam_photo = st.camera_input("Take a clear photo of your textbook page or past paper")
    if cam_photo:
        raw_image = Image.open(cam_photo)
        image = optimize_source_image(raw_image)
        source_content = image

if source_content is not None:
    st.session_state["active_source"] = source_content
    st.session_state["active_is_pdf"] = is_pdf

if source_content is None and "result_data" not in st.session_state:
    render_trust_features()

curr_year = datetime.now().year

if source_content is not None:
    if is_pdf and len(str(source_content).strip()) < 30:
        st.error("Could not extract readable text from this PDF. Please upload a clearer scan or page image.")
    else:
        g_col1, g_col2 = st.columns(2)
        with g_col1:
            gen_mcq_btn = st.button(f"⚡ Generate {q_count} ({difficulty}) MCQs")
        with g_col2:
            gen_subj_btn = st.button("📝 Generate Short & Long Questions")

        if gen_mcq_btn:
            progress_bar = st.progress(0)
            status_text = st.empty()

            def update_progress(pct, text):
                progress_bar.progress(pct)
                status_text.info(text)

            result_data = None
            last_err = None
            for attempt in range(2):
                try:
                    result_data = generate_mcqs_advanced(
                        api_key, source_content, is_pdf=is_pdf,
                        count=q_count, difficulty=difficulty,
                        target_language=target_language,
                        progress_callback=update_progress
                    )
                    break
                except Exception as e:
                    last_err = e
                    if attempt == 0 and any(k in str(e) for k in ("504", "DEADLINE", "503")):
                        status_text.warning("⏳ Server busy, retrying in 2 seconds...")
                        time.sleep(2)
                    else:
                        break

            progress_bar.empty()
            status_text.empty()

            if result_data is None:
                st.error(f"Generation failed: {last_err}")
            else:
                checked_mcqs, _ = detect_duplicate_mcqs(result_data.get("mcqs", list()))
                if not checked_mcqs:
                    st.warning("⚠️ AI could not generate MCQs from this page. Please wait 10 seconds and try again.")
                else:
                    result_data["mcqs"] = checked_mcqs
                    st.session_state["result_data"] = result_data

        if gen_subj_btn:
            with st.spinner("Generating BISE/FBISE Short & Long Questions with Model Answers..."):
                try:
                    subj_res = generate_subjective_questions(
                        api_key, source_content, is_pdf=is_pdf,
                        short_count=8, long_count=3,
                        difficulty=difficulty, target_language=target_language
                    )
                    st.session_state["subj_data"] = subj_res
                except Exception as e:
                    st.error(f"Subjective generation failed: {e}")
if "result_data" in st.session_state and st.session_state["result_data"] and st.session_state["result_data"].get("mcqs"):
    data = st.session_state["result_data"]
    mcqs = data.get("mcqs", list())
    mcqs, _ = detect_duplicate_mcqs(mcqs)
    stats = compute_verification_stats(mcqs)

    render_detected_info(data, stats["Total"])

    st.markdown("### 🛡️ AI Source Verification Report")
    r1, r2, r3, r4, r5, r6, r7 = st.columns(7)
    r1.metric("Total", stats["Total"])
    r2.metric("✅ Verified", stats["Verified"])
    r3.metric("⚠️ Review", stats["Needs Review"])
    r4.metric("❌ Incorrect", stats["Incorrect"])
    r5.metric("🚫 Unsupported", stats["Unsupported"])
    r6.metric("⏳ Unverified", stats["Unverified"])
    r7.metric("🔁 Duplicates", stats["Duplicates"])

    v_col1, v_col2 = st.columns(2)
    with v_col1:
        if st.button("🛡️ Verify All Questions Against Source"):
            active_src = st.session_state.get("active_source")
            if active_src is None:
                st.warning("Please upload or capture the source page/PDF above first.")
            else:
                v_prog = st.progress(0)
                v_stat = st.empty()
                def v_cb(p, t):
                    v_prog.progress(p)
                    v_stat.info(t)
                verified_list = verify_all_mcqs_against_source(
                    api_key, active_src, st.session_state.get("active_is_pdf", False), mcqs, v_cb
                )
                st.session_state["result_data"]["mcqs"] = verified_list
                v_prog.empty()
                v_stat.empty()
                st.rerun()

    with v_col2:
        if st.button(f"🧹 Remove Duplicates ({stats['Duplicates']} Found)"):
            cleaned = [m for m in mcqs if not m.get("is_duplicate", False)]
            st.session_state["result_data"]["mcqs"] = cleaned
            st.success(f"Removed {len(mcqs) - len(cleaned)} duplicate MCQs!")
            st.rerun()

    st.markdown("#### 📤 Export Options")
    ex_c1, ex_c2 = st.columns(2)
    only_verified = ex_c1.checkbox("✅ Export Only Verified Questions", value=False)
    include_exp = ex_c2.checkbox("💡 Include Explanations & Source References", value=True)

    if only_verified:
        export_mcqs, excluded_cnt, excluded_reasons = filter_verified_for_export(mcqs)
        reason_text = ", ".join([f"{v} {k}" for k, v in excluded_reasons.items()]) if excluded_reasons else "None"
        st.info(
            f"📊 **Verified-Only Export Summary:** Eligible for Export = **{len(export_mcqs)}** / {len(mcqs)} MCQs | "
            f"Excluded = **{excluded_cnt}** ({reason_text})."
        )
    else:
        export_mcqs = mcqs
        st.caption(f"📊 **Export Summary:** Ready to export all **{len(export_mcqs)}** questions.")

    export_payload = {
        "subject_and_class": data.get("subject_and_class", "ExamCraft AI"),
        "topic": data.get("topic", "Assessment"),
        "mcqs": export_mcqs
    }

    if only_verified and not export_mcqs:
        st.warning("No genuinely Verified questions available for export. Verify questions against the source first.")
    else:
        dl1, dl2, dl3, dl4 = st.columns(4)
        with dl1:
            st.download_button(
                f"📥 Word ({len(export_mcqs)})",
                export_docx(export_payload, include_answers=include_exp),
                file_name=f"ExamCraft_{curr_year}_{len(export_mcqs)}MCQs.docx"
            )
        with dl2:
            st.download_button(
                "📑 Word + Key",
                export_docx(export_payload, include_answers=False),
                file_name=f"ExamCraft_{curr_year}_SeparateKey.docx"
            )
        with dl3:
            st.download_button(
                f"📕 PDF ({len(export_mcqs)})",
                export_pdf(export_payload, include_answers=include_exp),
                file_name=f"ExamCraft_{curr_year}_{len(export_mcqs)}MCQs.pdf",
                mime="application/pdf"
            )
        with dl4:
            st.download_button(
                "🖨️ Print View",
                export_printable_html(export_payload),
                file_name=f"ExamCraft_{curr_year}_Print.html",
                mime="text/html"
            )

    st.markdown("<br>", unsafe_allow_html=True)
    filter_mode = st.selectbox(
        "🔍 Filter Questions by Status:",
        ("All Questions", "✅ Verified", "⚠️ Needs Review", "❌ Incorrect", "🚫 Unsupported", "⏳ Unverified", "🔁 Duplicates Only")
    )

    indexed_items = list()
    for orig_i, m in enumerate(mcqs):
        st_val = m.get("verification_status", "Unverified")
        if filter_mode == "✅ Verified" and st_val != "Verified":
            continue
        if filter_mode == "⚠️ Needs Review" and st_val != "Needs Review":
            continue
        if filter_mode == "❌ Incorrect" and st_val != "Incorrect":
            continue
        if filter_mode == "🚫 Unsupported" and st_val != "Unsupported":
            continue
        if filter_mode == "⏳ Unverified" and st_val != "Unverified":
            continue
        if filter_mode == "🔁 Duplicates Only" and not m.get("is_duplicate", False):
            continue
        indexed_items.append((orig_i, m))

    for disp_idx, (orig_idx, item) in enumerate(indexed_items, 1):
        status_badge = render_verification_badge_html(item.get("verification_status", "Unverified"), item.get("is_duplicate", False))
        st.markdown(status_badge, unsafe_allow_html=True)
        render_mcq_card(disp_idx, item)

        with st.expander("🛡️ Source Evidence, Explanation & Question Editor"):
            if item.get("modified_warning"):
                st.warning("⚠️ **Modified by user — re-verification required.**")

            ev_text = item.get("source_evidence", "").strip()
            p_ref = item.get("page_reference", "").strip()
            if ev_text:
                ref_tag = f" ({p_ref})" if p_ref else ""
                st.info(f"📖 **Supporting Source Evidence{ref_tag}:** \"{ev_text}\"")
            else:
                st.caption("📖 **Supporting Source Evidence:** None recorded yet.")

            ver_exp = item.get("verification_explanation", "").strip()
            if ver_exp:
                st.success(f"🛡️ **Verification Analysis:** {ver_exp}")
            elif item.get("explanation"):
                st.success(f"🤖 **AI Explanation:** {item.get('explanation')}")

            if item.get("suggested_answer") and item.get("suggested_answer") != item.get("answer"):
                st.warning(f"💡 **Suggested Answer from Source:** {item.get('suggested_answer')}")

            c_ver, c_reg, c_del = st.columns(3)
            with c_ver:
                if st.button("🛡️ Verify Question", key=f"ver_one_{orig_idx}"):
                    active_src = st.session_state.get("active_source")
                    if active_src is None:
                        st.error("Upload source page/PDF first.")
                    else:
                        with st.spinner("Verifying against source..."):
                            updated_item = verify_single_mcq_against_source(
                                api_key, active_src, st.session_state.get("active_is_pdf", False), item
                            )
                            st.session_state["result_data"]["mcqs"][orig_idx] = updated_item
                            st.rerun()
            with c_reg:
                if st.button("🔄 Regenerate", key=f"reg_one_{orig_idx}"):
                    with st.spinner("Generating replacement..."):
                        new_q = regenerate_single_mcq(
                            api_key,
                            data.get("subject_and_class", "General"),
                            item.get("category", "Past Papers"),
                            item["question"],
                            difficulty=difficulty,
                            lang=target_language,
                            source_content=st.session_state.get("active_source"),
                            is_pdf=st.session_state.get("active_is_pdf", False)
                        )
                        st.session_state["result_data"]["mcqs"][orig_idx] = new_q
                        st.rerun()
            with c_del:
                if st.button("🗑️ Delete", key=f"del_one_{orig_idx}"):
                    st.session_state["result_data"]["mcqs"].pop(orig_idx)
                    st.rerun()

            st.markdown("##### ✏️ Edit Question, Options & Correct Answer")
            ed_q = st.text_input("Question Text", value=item["question"], key=f"ed_q_{orig_idx}")
            opts = list(item.get("options", ("A) ", "B) ", "C) ", "D) ")))
            while len(opts) < 4:
                opts.append("")
            oc1, oc2 = st.columns(2)
            ed_o1 = oc1.text_input("Option A", value=opts[0], key=f"ed_o1_{orig_idx}")
            ed_o2 = oc2.text_input("Option B", value=opts[1], key=f"ed_o2_{orig_idx}")
            ed_o3 = oc1.text_input("Option C", value=opts[2], key=f"ed_o3_{orig_idx}")
            ed_o4 = oc2.text_input("Option D", value=opts[3], key=f"ed_o4_{orig_idx}")

            updated_opts = [ed_o1, ed_o2, ed_o3, ed_o4]
            default_ans_idx = updated_opts.index(item["answer"]) if item["answer"] in updated_opts else 0
            ed_ans = st.selectbox("Change Correct Answer", updated_opts, index=default_ans_idx, key=f"ed_ans_{orig_idx}")

            if st.button("💾 Save Question Changes", key=f"save_all_{orig_idx}"):
                clean_opts = [o.strip() for o in updated_opts if o.strip()]
                if not ed_q.strip() or len(clean_opts) != 4 or len(set(clean_opts)) != 4:
                    st.error("Validation Error: Question text must be non-empty and all 4 options must be unique and non-empty.")
                else:
                    st.session_state["result_data"]["mcqs"][orig_idx]["question"] = ed_q.strip()
                    st.session_state["result_data"]["mcqs"][orig_idx]["options"] = clean_opts
                    st.session_state["result_data"]["mcqs"][orig_idx]["answer"] = ed_ans.strip()
                    st.session_state["result_data"]["mcqs"][orig_idx]["verification_status"] = "Unverified"
                    st.session_state["result_data"]["mcqs"][orig_idx]["source_evidence"] = ""
                    st.session_state["result_data"]["mcqs"][orig_idx]["page_reference"] = ""
                    st.session_state["result_data"]["mcqs"][orig_idx]["verification_explanation"] = ""
                    st.session_state["result_data"]["mcqs"][orig_idx]["modified_warning"] = True
                    st.session_state["result_data"]["mcqs"][orig_idx].pop("suggested_answer", None)
                    st.rerun()
if "subj_data" in st.session_state and st.session_state["subj_data"]:
    s_data = st.session_state["subj_data"]
    shorts = s_data.get("short_questions", [])
    longs = s_data.get("long_questions", [])

    if shorts or longs:
        st.markdown("---")
        st.markdown("### 📝 Subjective Questions (Short & Long Board Pattern)")

        base_payload = st.session_state.get("result_data") or {
            "subject_and_class": "ExamCraft AI Complete Paper",
            "topic": "Board Assessment",
            "mcqs": []
        }

        sc1, sc2 = st.columns(2)
        with sc1:
            st.download_button(
                "📄 Download Complete Paper (With Answers)",
                export_complete_paper_docx(base_payload, s_data, include_answers=True),
                file_name=f"ExamCraft_{curr_year}_CompletePaper_Solved.docx"
            )
        with sc2:
            st.download_button(
                "📋 Download Student Paper (Questions Only)",
                export_complete_paper_docx(base_payload, s_data, include_answers=False),
                file_name=f"ExamCraft_{curr_year}_StudentPaper.docx"
            )

        if shorts:
            st.markdown("#### ✍️ Part II — Short Questions (2 Marks Each)")
            for idx, sq in enumerate(shorts, 1):
                with st.expander(f"Q{idx}. {sq.get('question', '')}", expanded=True):
                    st.success(f"**Model Answer:** {sq.get('answer', '')}")

        if longs:
            st.markdown("#### 📖 Part III — Long / Detailed Questions (5 Marks Each)")
            for idx, lq in enumerate(longs, 1):
                with st.expander(f"Q{idx}. {lq.get('question', '')}", expanded=True):
                    st.info(f"**Model Answer / Outline:** {lq.get('answer', '')}")

render_footer()
