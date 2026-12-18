import io
import os
import re
import json
import time
import difflib
from datetime import datetime
from google import genai
from google.genai import types
from PIL import Image
import pypdf
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from fpdf import FPDF

_WORKING_MODEL_CACHE = None

def _get_fast_client(api_key):
    return genai.Client(api_key=api_key, http_options={"timeout": 90000})

def _fast_config(system_instruction=None, max_tokens=8192):
    cfg = {
        "temperature": 0.25,
        "max_output_tokens": max_tokens,
        "response_mime_type": "application/json",
    }
    if system_instruction:
        cfg["system_instruction"] = system_instruction
    try:
        cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
    except Exception:
        pass
    return types.GenerateContentConfig(**cfg)

def _clean_json_load(raw_text):
    text = (raw_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                pass
    return {}

def _call_gemini_with_retry(client, contents, config, retries=3):
    global _WORKING_MODEL_CACHE
    candidates = []
    if _WORKING_MODEL_CACHE:
        candidates.append(_WORKING_MODEL_CACHE)
    candidates.extend([
        "gemini-2.5-flash-lite",
        "gemini-3-flash",
        "gemini-2.5-pro",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
    ])
    try:
        for m in client.models.list():
            m_name = getattr(m, "name", "").replace("models/", "")
            methods = getattr(m, "supported_generation_methods", []) or []
            if m_name and "flash" in m_name.lower() and ("generateContent" in methods or not methods):
                if m_name not in candidates:
                    candidates.append(m_name)
    except Exception:
        pass

    last_err = None
    for model_name in candidates:
        for attempt in range(retries):
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
                _WORKING_MODEL_CACHE = model_name
                return resp.text or ""
            except Exception as e:
                last_err = e
                err_s = str(e)
                if "404" in err_s or "NOT_FOUND" in err_s or "not supported" in err_s:
                    break
                if attempt < retries - 1 and any(k in err_s for k in ("504", "503", "429", "DEADLINE", "UNAVAILABLE", "overloaded")):
                    time.sleep(2 * (attempt + 1))
                    continue
                break
    raise last_err

def extract_pdf_with_ocr(uploaded_pdf, api_key=None):
    pdf_bytes = uploaded_pdf.read()
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    extracted_chunks = []
    text_pages = 0
    ocr_recovered = 0
    unreadable_pages = []

    client = _get_fast_client(api_key) if api_key else None

    for idx, page in enumerate(reader.pages, 1):
        txt = (page.extract_text() or "").strip()
        if len(txt) >= 40:
            text_pages += 1
            extracted_chunks.append(f"--- Page {idx} ---\n{txt}")
        else:
            recovered_txt = ""
            if client:
                try:
                    for img_obj in page.images:
                        pil_img = Image.open(io.BytesIO(img_obj.data)).convert("RGB")
                        pil_img.thumbnail((1280, 1280))
                        ocr_resp = _call_gemini_with_retry(
                            client,
                            ["Extract all readable text accurately from this scanned textbook page.", pil_img],
                            types.GenerateContentConfig(temperature=0.0, max_output_tokens=2048),
                            retries=2
                        )
                        if ocr_resp and len(ocr_resp.strip()) > 20:
                            recovered_txt += "\n" + ocr_resp.strip()
                except Exception:
                    pass
            if len(recovered_txt.strip()) >= 20:
                ocr_recovered += 1
                extracted_chunks.append(f"--- Page {idx} (OCR) ---\n{recovered_txt.strip()}")
            else:
                unreadable_pages.append(idx)

    full_text = "\n\n".join(extracted_chunks)
    truncated = False
    if len(full_text) > 90000:
        full_text = full_text[:90000]
        truncated = True

    report = {
        "total_pages": total_pages,
        "text_pages": text_pages,
        "ocr_recovered": ocr_recovered,
        "unreadable_pages": unreadable_pages,
        "truncated_for_ai": truncated,
    }
    return full_text, report
 def generate_mcqs_advanced(
    api_key,
    source_content,
    is_pdf=False,
    count=20,
    difficulty="Medium",
    target_language="Auto (Same as Source)",
    progress_callback=None,
):
    client = _get_fast_client(api_key)
    batch_size = 10
    total_batches = max(1, (count + batch_size - 1) // batch_size)

    all_mcqs = []
    meta_info = {
        "subject_and_class": "General Science / Board Exam",
        "topic": "Textbook Chapter Assessment",
        "board_pattern": "BISE / FBISE / Entry Test Pattern",
    }

    lang_rule = (
        "Use the exact same language as the source material."
        if "Auto" in target_language
        else f"Write all questions, options, and explanations strictly in {target_language}."
    )

    sys_inst = (
        "You are an expert Pakistani Board & Entry-Test Paper Setter (BISE, FBISE, MDCAT, PPSC). "
        "Generate strictly source-grounded MCQs ONLY from facts present in the provided image/text. "
        "Keep explanations concise (1 short sentence) and include an exact verbatim quote from the source as source_evidence. "
        "Return valid JSON only."
    )

    for b_idx in range(total_batches):
        needed = min(batch_size, count - len(all_mcqs))
        if needed <= 0:
            break

        if progress_callback:
            pct = int(((b_idx) / total_batches) * 90) + 5
            progress_callback(min(pct, 95), f"⚡ Generating fast batch {b_idx + 1}/{total_batches} ({needed} MCQs)...")

        existing_stems = [m.get("question", "")[:80] for m in all_mcqs[-25:]]
        avoid_note = (
            f"Do NOT repeat any of these already generated questions: {existing_stems}"
            if existing_stems
            else ""
        )

        prompt = f"""
Generate EXACTLY {needed} high-quality multiple-choice questions at '{difficulty}' difficulty strictly from the provided source content.
{lang_rule}
{avoid_note}

Return JSON with this exact schema:
{{
  "subject_and_class": "Detected Subject & Grade",
  "topic": "Detected Chapter or Topic",
  "board_pattern": "BISE / Entry Test",
  "mcqs": [
    {{
      "question": "Clear exam-style question stem?",
      "options": ["A) First option", "B) Second option", "C) Third option", "D) Fourth option"],
      "answer": "A) First option",
      "explanation": "One short sentence explaining why the answer is correct.",
      "source_evidence": "Exact short verbatim quote from the source text/image",
      "page_reference": "Page 1",
      "category": "Board Pattern"
    }}
  ]
}}
Ensure 'answer' matches one of the 4 strings in 'options' character-for-character.
"""
        contents = [prompt, source_content] if not is_pdf else [prompt + "\n\nSOURCE TEXT:\n" + str(source_content)[:45000]]
        raw = _call_gemini_with_retry(client, contents, _fast_config(sys_inst, max_tokens=6000), retries=3)
        parsed = _clean_json_load(raw)

        if b_idx == 0 and isinstance(parsed, dict):
            meta_info["subject_and_class"] = parsed.get("subject_and_class") or meta_info["subject_and_class"]
            meta_info["topic"] = parsed.get("topic") or meta_info["topic"]
            meta_info["board_pattern"] = parsed.get("board_pattern") or meta_info["board_pattern"]

        batch_list = parsed.get("mcqs", []) if isinstance(parsed, dict) else []
        for item in batch_list:
            q_txt = str(item.get("question", "")).strip()
            opts = [str(o).strip() for o in item.get("options", []) if str(o).strip()]
            ans = str(item.get("answer", "")).strip()
            if not q_txt or len(opts) < 4:
                continue
            opts = opts[:4]
            if ans not in opts:
                matched = [o for o in opts if ans.lower() in o.lower() or o.lower() in ans.lower()]
                ans = matched[0] if matched else opts[0]
            all_mcqs.append({
                "question": q_txt,
                "options": opts,
                "answer": ans,
                "explanation": str(item.get("explanation", "")).strip(),
                "source_evidence": str(item.get("source_evidence", "")).strip(),
                "page_reference": str(item.get("page_reference", "Page 1")).strip(),
                "category": str(item.get("category", "Board Pattern")).strip(),
                "verification_status": "Unverified",
                "is_duplicate": False,
            })
            if len(all_mcqs) >= count:
                break

    if progress_callback:
        progress_callback(100, "✅ MCQs generated successfully!")

    meta_info["mcqs"] = all_mcqs[:count]
    return meta_info

def generate_practice_topic_mcqs(api_key, subject, topic, count=10, difficulty="Medium", lang="English"):
    client = _get_fast_client(api_key)
    lang_rule = "Write strictly in English." if "Eng" in lang else f"Write strictly in {lang}."
    prompt = f"""
Generate EXACTLY {count} multiple-choice questions on Subject: '{subject}', Topic: '{topic}' at '{difficulty}' difficulty for Pakistani exams (BISE, FBISE, MDCAT, ECAT, PPSC).
{lang_rule}

Return valid JSON only:
{{
  "mcqs": [
    {{
      "question": "Clear exam question?",
      "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
      "answer": "A) Option 1",
      "explanation": "One short sentence explaining the correct answer."
    }}
  ]
}}
"""
    raw = _call_gemini_with_retry(client, [prompt], _fast_config(max_tokens=5000), retries=3)
    parsed = _clean_json_load(raw)
    out = []
    for item in parsed.get("mcqs", []) if isinstance(parsed, dict) else []:
        q_txt = str(item.get("question", "")).strip()
        opts = [str(o).strip() for o in item.get("options", []) if str(o).strip()][:4]
        if not q_txt or len(opts) < 4:
            continue
        ans = str(item.get("answer", opts[0])).strip()
        if ans not in opts:
            ans = opts[0]
        out.append({
            "question": q_txt,
            "options": opts,
            "answer": ans,
            "explanation": str(item.get("explanation", "")).strip(),
        })
    return out[:count]
def regenerate_single_mcq(
    api_key,
    subject,
    category,
    old_question,
    difficulty="Medium",
    lang="Auto (Same as Source)",
    source_content=None,
    is_pdf=False,
):
    client = _get_fast_client(api_key)
    lang_rule = "Match source language." if "Auto" in lang else f"Write strictly in {lang}."
    prompt = f"""
Create 1 new replacement MCQ for {subject} ({category}, {difficulty} difficulty) different from: "{old_question}".
{lang_rule}
Return JSON:
{{
  "question": "New question?",
  "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
  "answer": "A) ...",
  "explanation": "Short reason.",
  "source_evidence": "Exact supporting quote if source provided",
  "page_reference": "Page 1"
}}
"""
    contents = [prompt]
    if source_content is not None:
        if is_pdf:
            contents = [prompt + "\n\nSOURCE:\n" + str(source_content)[:30000]]
        else:
            contents = [prompt, source_content]

    raw = _call_gemini_with_retry(client, contents, _fast_config(max_tokens=1500), retries=2)
    item = _clean_json_load(raw)
    opts = [str(o).strip() for o in item.get("options", []) if str(o).strip()][:4]
    while len(opts) < 4:
        opts.append(f"Option {len(opts) + 1}")
    ans = str(item.get("answer", opts[0])).strip()
    if ans not in opts:
        ans = opts[0]
    return {
        "question": str(item.get("question", old_question)).strip(),
        "options": opts,
        "answer": ans,
        "explanation": str(item.get("explanation", "")).strip(),
        "source_evidence": str(item.get("source_evidence", "")).strip(),
        "page_reference": str(item.get("page_reference", "")).strip(),
        "category": category,
        "verification_status": "Unverified",
        "is_duplicate": False,
    }

def verify_single_mcq_against_source(api_key, source_content, is_pdf, item):
    res = verify_all_mcqs_against_source(api_key, source_content, is_pdf, [item])
    return res[0] if res else item

def verify_all_mcqs_against_source(api_key, source_content, is_pdf, mcqs, progress_callback=None):
    if not mcqs:
        return mcqs
    client = _get_fast_client(api_key)
    batch_size = 10
    total = len(mcqs)
    updated_all = []

    sys_inst = (
        "You are a strict academic fact-checker. Verify each MCQ against the provided textbook source ONLY. "
        "Allowed statuses: 'Verified' (100% supported by source), 'Needs Review' (ambiguous), "
        "'Incorrect' (wrong answer according to source), 'Unsupported' (fact not found in source). "
        "Return valid JSON only."
    )

    for start in range(0, total, batch_size):
        chunk = mcqs[start : start + batch_size]
        if progress_callback:
            pct = int((start / total) * 95) + 5
            progress_callback(min(pct, 98), f"🛡️ Verifying questions {start + 1}–{start + len(chunk)} of {total}...")

        compact_q = [
            {
                "idx": i,
                "question": m.get("question", ""),
                "options": m.get("options", []),
                "answer": m.get("answer", ""),
            }
            for i, m in enumerate(chunk)
        ]

        prompt = f"""
Audit each MCQ below strictly against the provided source material.
Questions JSON:
{json.dumps(compact_q, ensure_ascii=False)}

Return JSON:
{{
  "results": [
    {{
      "idx": 0,
      "verification_status": "Verified",
      "source_evidence": "Exact verbatim quote from source",
      "page_reference": "Page 1",
      "verification_explanation": "Brief audit note",
      "suggested_answer": "Exact correct option string from options"
    }}
  ]
}}
"""
        contents = [prompt, source_content] if not is_pdf else [prompt + "\n\nSOURCE TEXT:\n" + str(source_content)[:45000]]
        try:
            raw = _call_gemini_with_retry(client, contents, _fast_config(sys_inst, max_tokens=4096), retries=2)
            parsed = _clean_json_load(raw)
            res_map = {r.get("idx"): r for r in parsed.get("results", []) if isinstance(r, dict)}
        except Exception:
            res_map = {}

        for i, orig in enumerate(chunk):
            copy_m = dict(orig)
            audit = res_map.get(i)
            if audit:
                st_val = audit.get("verification_status", "Needs Review")
                if st_val not in ("Verified", "Needs Review", "Incorrect", "Unsupported"):
                    st_val = "Needs Review"
                ev = str(audit.get("source_evidence", "")).strip()
                if st_val == "Verified" and not ev:
                    st_val = "Needs Review"
                copy_m["verification_status"] = st_val
                copy_m["source_evidence"] = ev
                copy_m["page_reference"] = str(audit.get("page_reference", copy_m.get("page_reference", ""))).strip()
                copy_m["verification_explanation"] = str(audit.get("verification_explanation", "")).strip()
                sug = str(audit.get("suggested_answer", "")).strip()
                if sug:
                    copy_m["suggested_answer"] = sug
                copy_m.pop("modified_warning", None)
            updated_all.append(copy_m)

    if progress_callback:
        progress_callback(100, "✅ Verification complete!")
    return updated_all

def detect_duplicate_mcqs(mcqs, threshold=0.82):
    seen_norm = []
    dup_count = 0
    out = []
    for m in mcqs:
        item = dict(m)
        q_norm = re.sub(r"\W+", " ", item.get("question", "").lower()).strip()
        is_dup = False
        for prev in seen_norm:
            if not q_norm or not prev:
                continue
            ratio = difflib.SequenceMatcher(None, q_norm, prev).ratio()
            if ratio >= threshold:
                is_dup = True
                break
        item["is_duplicate"] = is_dup
        if is_dup:
            dup_count += 1
        else:
            seen_norm.append(q_norm)
        out.append(item)
    return out, dup_count

def compute_verification_stats(mcqs):
    stats = {
        "Total": len(mcqs),
        "Verified": 0,
        "Needs Review": 0,
        "Incorrect": 0,
        "Unsupported": 0,
        "Unverified": 0,
        "Duplicates": 0,
    }
    for m in mcqs:
        st_val = m.get("verification_status", "Unverified")
        if st_val in stats:
            stats[st_val] += 1
        else:
            stats["Unverified"] += 1
        if m.get("is_duplicate", False):
            stats["Duplicates"] += 1
    return stats

def filter_verified_for_export(mcqs):
    eligible = []
    excluded_reasons = {}
    for m in mcqs:
        st_val = m.get("verification_status", "Unverified")
        ev = str(m.get("source_evidence", "")).strip()
        if st_val == "Verified" and ev and not m.get("modified_warning", False):
            eligible.append(m)
        else:
            reason = "Modified" if m.get("modified_warning") else st_val
            excluded_reasons[reason] = excluded_reasons.get(reason, 0) + 1
    return eligible, len(mcqs) - len(eligible), excluded_reasons
def export_docx(payload, include_answers=True):
    doc = Document()
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = title_p.add_run(f"{payload.get('subject_and_class', 'ExamCraft AI Assessment')}\n")
    r_title.bold = True
    r_title.font.size = Pt(15)
    r_title.font.color.rgb = RGBColor(4, 120, 87)

    r_sub = title_p.add_run(f"Topic: {payload.get('topic', 'MCQs Test')}  |  Generated by ExamCraft AI")
    r_sub.font.size = Pt(10)
    r_sub.font.color.rgb = RGBColor(100, 116, 139)

    mcqs = payload.get("mcqs", [])
    for idx, item in enumerate(mcqs, 1):
        p_q = doc.add_paragraph()
        p_q.paragraph_format.keep_with_next = True
        p_q.paragraph_format.space_before = Pt(8)
        p_q.paragraph_format.space_after = Pt(3)
        rq = p_q.add_run(f"Q{idx}. {item.get('question', '')}")
        rq.bold = True
        rq.font.size = Pt(11)

        opts = item.get("options", [])
        for o_i, opt in enumerate(opts):
            p_o = doc.add_paragraph()
            p_o.paragraph_format.left_indent = Pt(16)
            p_o.paragraph_format.space_before = Pt(1)
            p_o.paragraph_format.space_after = Pt(1)
            if o_i < len(opts) - 1 or include_answers:
                p_o.paragraph_format.keep_with_next = True
            ro = p_o.add_run(opt)
            ro.font.size = Pt(10.5)

        if include_answers:
            p_a = doc.add_paragraph()
            p_a.paragraph_format.left_indent = Pt(16)
            p_a.paragraph_format.space_before = Pt(2)
            p_a.paragraph_format.space_after = Pt(6)
            ra = p_a.add_run(f"Correct Answer: {item.get('answer', '')}")
            ra.bold = True
            ra.font.size = Pt(10)
            ra.font.color.rgb = RGBColor(4, 120, 87)
            if item.get("explanation"):
                re_run = p_a.add_run(f"\nExplanation: {item.get('explanation')}")
                re_run.font.size = Pt(9.5)
                re_run.font.color.rgb = RGBColor(71, 85, 105)

    if not include_answers and mcqs:
        doc.add_page_break()
        kh = doc.add_paragraph()
        kh.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rk = kh.add_run("ANSWER KEY")
        rk.bold = True
        rk.font.size = Pt(13)
        for idx, item in enumerate(mcqs, 1):
            kp = doc.add_paragraph(f"Q{idx}: {item.get('answer', '')}")
            kp.paragraph_format.space_after = Pt(2)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()

def export_printable_html(payload):
    mcqs = payload.get("mcqs", [])
    rows = []
    for idx, item in enumerate(mcqs, 1):
        opts_html = "".join([f"<div class='opt'>{o}</div>" for o in item.get("options", [])])
        rows.append(
            f"<div class='q-block'><div class='q-title'>Q{idx}. {item.get('question', '')}</div>"
            f"<div class='opts'>{opts_html}</div>"
            f"<div class='ans'>Answer: {item.get('answer', '')}</div></div>"
        )
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{payload.get('subject_and_class', 'ExamCraft AI')}</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;max-width:800px;margin:20px auto;color:#0f172a;}}
h1{{text-align:center;color:#047857;margin-bottom:4px;}}
.sub{{text-align:center;color:#64748b;margin-bottom:20px;font-size:14px;}}
.q-block{{border:1px solid #e2e8f0;border-radius:8px;padding:12px 16px;margin-bottom:12px;break-inside:avoid;page-break-inside:avoid;}}
.q-title{{font-weight:700;margin-bottom:6px;}}
.opts{{display:grid;grid-template-columns:1fr 1fr;gap:4px 16px;margin-bottom:6px;font-size:14px;}}
.ans{{font-size:13px;color:#047857;font-weight:600;}}
</style></head><body>
<h1>{payload.get('subject_and_class', 'ExamCraft AI Assessment')}</h1>
<div class="sub">Topic: {payload.get('topic', 'Test')} • Total Questions: {len(mcqs)}</div>
{''.join(rows)}
</body></html>"""
    return html.encode("utf-8")
def _safe_pdf_text(text):
    s = str(text or "")
    s = s.replace("–", "-").replace("—", "-").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return s.encode("latin-1", "replace").decode("latin-1")

def export_pdf(payload, include_answers=True, only_verified=False):
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    urdu_font_loaded = False
    for fp in ("NotoNastaliqUrdu-Regular.ttf", "JameelNooriNastaleeq.ttf", "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"):
        if os.path.exists(fp):
            try:
                pdf.add_font("CustomUnicode", "", fp)
                urdu_font_loaded = True
                break
            except Exception:
                pass

    def use_font(style="", size=10):
        if urdu_font_loaded:
            pdf.set_font("CustomUnicode", "", size)
        else:
            pdf.set_font("Helvetica", style, size)

    def clean_txt(t):
        return str(t or "") if urdu_font_loaded else _safe_pdf_text(t)

    use_font("B", 14)
    pdf.set_text_color(4, 120, 87)
    pdf.cell(0, 8, clean_txt(payload.get("subject_and_class", "ExamCraft AI Assessment")), ln=True, align="C")

    use_font("", 10)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 6, clean_txt(f"Topic: {payload.get('topic', 'Assessment')}  |  Generated by ExamCraft AI"), ln=True, align="C")
    pdf.ln(4)

    mcqs = payload.get("mcqs", [])
    usable_w = pdf.w - pdf.l_margin - pdf.r_margin

    for idx, item in enumerate(mcqs, 1):
        q_str = clean_txt(f"Q{idx}. {item.get('question', '')}")
        opts = [clean_txt(o) for o in item.get("options", [])]
        ans_str = clean_txt(f"Answer: {item.get('answer', '')}")
        exp_str = clean_txt(f"Explanation: {item.get('explanation', '')}") if item.get("explanation") else ""

        q_lines = max(1, (len(q_str) // 85) + 1)
        est_height = (q_lines * 6) + (len(opts) * 5.5) + (14 if include_answers else 4) + 6

        if pdf.get_y() + est_height > (pdf.h - 15):
            pdf.add_page()

        start_y = pdf.get_y()
        pdf.set_draw_color(220, 226, 234)
        pdf.set_text_color(15, 23, 42)
        use_font("B", 10.5)
        pdf.set_x(pdf.l_margin + 2)
        pdf.multi_cell(usable_w - 4, 5.5, q_str)

        use_font("", 10)
        pdf.set_text_color(30, 41, 59)
        for opt in opts:
            pdf.set_x(pdf.l_margin + 6)
            pdf.multi_cell(usable_w - 8, 5, opt)

        if include_answers:
            use_font("B", 9.5)
            pdf.set_text_color(4, 120, 87)
            pdf.set_x(pdf.l_margin + 6)
            pdf.multi_cell(usable_w - 8, 5, ans_str)
            if exp_str:
                use_font("", 9)
                pdf.set_text_color(71, 85, 105)
                pdf.set_x(pdf.l_margin + 6)
                pdf.multi_cell(usable_w - 8, 4.5, exp_str)

        end_y = pdf.get_y() + 2
        pdf.rect(pdf.l_margin, start_y - 1, usable_w, end_y - start_y + 1)
        pdf.set_y(end_y + 3)

    if not include_answers and mcqs:
        pdf.add_page()
        use_font("B", 13)
        pdf.set_text_color(4, 120, 87)
        pdf.cell(0, 8, "ANSWER KEY", ln=True, align="C")
        pdf.ln(3)
        use_font("", 10)
        pdf.set_text_color(15, 23, 42)
        for idx, item in enumerate(mcqs, 1):
            pdf.cell(0, 6, clean_txt(f"Q{idx}: {item.get('answer', '')}"), ln=True)

    return bytes(pdf.output())
def generate_subjective_questions(
    api_key,
    source_content,
    is_pdf=False,
    short_count=8,
    long_count=3,
    difficulty="Medium",
    target_language="Auto (Same as Source)",
):
    client = _get_fast_client(api_key)
    lang_rule = (
        "Use the exact same language as the source material."
        if "Auto" in target_language
        else f"Write all questions and answers strictly in {target_language}."
    )
    prompt = f"""
You are an expert Pakistani Board Paper Setter (BISE / FBISE).
From the provided source material ONLY, generate:
1. EXACTLY {short_count} Short Questions (2 marks each, board pattern) with concise 2–3 line model answers.
2. EXACTLY {long_count} Long / Detailed Questions (5 marks each, board pattern) with structured model answers/outlines.
Difficulty: '{difficulty}'.
{lang_rule}

Return valid JSON only:
{{
  "short_questions": [
    {{"question": "Define or explain ...?", "answer": "Concise 2-3 line board-standard answer."}}
  ],
  "long_questions": [
    {{"question": "Explain in detail ...?", "answer": "Structured key points and explanation from the source."}}
  ]
}}
"""
    contents = [prompt, source_content] if not is_pdf else [prompt + "\n\nSOURCE TEXT:\n" + str(source_content)[:45000]]
    raw = _call_gemini_with_retry(client, contents, _fast_config(max_tokens=6000), retries=3)
    parsed = _clean_json_load(raw)
    shorts = []
    for s in parsed.get("short_questions", []) if isinstance(parsed, dict) else []:
        q = str(s.get("question", "")).strip()
        a = str(s.get("answer", "")).strip()
        if q:
            shorts.append({"question": q, "answer": a})
    longs = []
    for l in parsed.get("long_questions", []) if isinstance(parsed, dict) else []:
        q = str(l.get("question", "")).strip()
        a = str(l.get("answer", "")).strip()
        if q:
            longs.append({"question": q, "answer": a})
    return {"short_questions": shorts[:short_count], "long_questions": longs[:long_count]}

def export_complete_paper_docx(payload, subj_data, include_answers=True):
    doc = Document()
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = tp.add_run(f"{payload.get('subject_and_class', 'ExamCraft AI Complete Board Paper')}\n")
    rt.bold = True
    rt.font.size = Pt(15)
    rt.font.color.rgb = RGBColor(4, 120, 87)
    rs = tp.add_run(f"Topic: {payload.get('topic', 'Assessment')}  |  Objective + Subjective Paper")
    rs.font.size = Pt(10)

    mcqs = payload.get("mcqs", [])
    if mcqs:
        h1 = doc.add_paragraph()
        h1.paragraph_format.keep_with_next = True
        r1 = h1.add_run("PART I — OBJECTIVE (MCQs)")
        r1.bold = True
        r1.font.size = Pt(12)
        for idx, item in enumerate(mcqs, 1):
            pq = doc.add_paragraph()
            pq.paragraph_format.keep_with_next = True
            pq.add_run(f"Q{idx}. {item.get('question', '')}").bold = True
            for opt in item.get("options", []):
                po = doc.add_paragraph(opt)
                po.paragraph_format.left_indent = Pt(16)
            if include_answers:
                pa = doc.add_paragraph()
                pa.paragraph_format.left_indent = Pt(16)
                ra = pa.add_run(f"Answer: {item.get('answer', '')}")
                ra.bold = True
                ra.font.color.rgb = RGBColor(4, 120, 87)

    shorts = (subj_data or {}).get("short_questions", [])
    if shorts:
        doc.add_page_break()
        h2 = doc.add_paragraph()
        h2.paragraph_format.keep_with_next = True
        r2 = h2.add_run("PART II — SHORT QUESTIONS (2 Marks Each)")
        r2.bold = True
        r2.font.size = Pt(12)
        for idx, s in enumerate(shorts, 1):
            ps = doc.add_paragraph()
            ps.paragraph_format.keep_with_next = True
            ps.add_run(f"Q{idx}. {s.get('question', '')}").bold = True
            if include_answers and s.get("answer"):
                pa = doc.add_paragraph(f"Model Answer: {s.get('answer')}")
                pa.paragraph_format.left_indent = Pt(14)

    longs = (subj_data or {}).get("long_questions", [])
    if longs:
        h3 = doc.add_paragraph()
        h3.paragraph_format.space_before = Pt(10)
        h3.paragraph_format.keep_with_next = True
        r3 = h3.add_run("PART III — LONG / EXTENSIVE QUESTIONS (5 Marks Each)")
        r3.bold = True
        r3.font.size = Pt(12)
        for idx, l in enumerate(longs, 1):
            pl = doc.add_paragraph()
            pl.paragraph_format.keep_with_next = True
            pl.add_run(f"Q{idx}. {l.get('question', '')}").bold = True
            if include_answers and l.get("answer"):
                pa = doc.add_paragraph(f"Model Answer: {l.get('answer')}")
                pa.paragraph_format.left_indent = Pt(14)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()
