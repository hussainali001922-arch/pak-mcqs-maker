from google import genai
from docx import Document
from docx.shared import Pt
from fpdf import FPDF
from pypdf import PdfReader
from PIL import Image
from datetime import datetime
import concurrent.futures
import difflib
import html
import time
import json
import os
import re
import io

try:
    import fitz
except ImportError:
    fitz = None

ALLOWED_STATUSES = {"Verified", "Needs Review", "Incorrect", "Unsupported", "Unverified"}

def normalize_status(raw_status):
    s = str(raw_status or "").strip()
    legacy_map = {
        "Incorrect Answer": "Incorrect",
        "Unsupported by Source": "Unsupported"
    }
    s = legacy_map.get(s, s)
    return s if s in ALLOWED_STATUSES else "Needs Review"

def call_gemini_safe(client, contents, config):
    models_to_try = ("gemini-3.5-flash-lite", "gemini-3.5-flash")
    last_err = None
    fast_cfg = dict(config)
    fast_cfg["http_options"] = {"timeout": 30000}
    for model_name in models_to_try:
        try:
            return client.models.generate_content(
                model=model_name,
                contents=contents,
                config=fast_cfg
            )
        except Exception as e:
            last_err = e
            time.sleep(0.6)
    raise last_err

def optimize_image(image):
    img = image.copy()
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    max_size = 1600
    if max(img.size) > max_size:
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    return img

def extract_pdf_with_ocr(uploaded_pdf, api_key=None):
    pdf_bytes = uploaded_pdf.getvalue()
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    extracted_chunks = list()
    scanned_page_nums = list()
    empty_pages = list()

    for idx, page in enumerate(reader.pages, 1):
        txt = (page.extract_text() or "").strip()
        if len(txt) >= 40:
            extracted_chunks.append(f"--- [Page {idx}] ---\n{txt}")
        else:
            scanned_page_nums.append(idx)

    ocr_done = 0
    if scanned_page_nums and fitz is not None and api_key:
        client = genai.Client(api_key=api_key)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        for p_num in scanned_page_nums[:25]:
            try:
                pix = doc[p_num - 1].get_pixmap(dpi=150)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                opt_img = optimize_image(img)
                ocr_res = call_gemini_safe(
                    client,
                    [opt_img, "Transcribe all readable text from this scanned page accurately in its original language (Urdu or English). Return plain text only."],
                    {"temperature": 0.1}
                )
                ocr_txt = (ocr_res.text or "").strip()
                if ocr_txt:
                    extracted_chunks.append(f"--- [Page {p_num} (OCR)] ---\n{ocr_txt}")
                    ocr_done += 1
                else:
                    empty_pages.append(p_num)
            except Exception:
                empty_pages.append(p_num)
        doc.close()
    elif scanned_page_nums:
        empty_pages.extend(scanned_page_nums)

    full_text = "\n\n".join(extracted_chunks)
    report = {
        "total_pages": total_pages,
        "text_pages": total_pages - len(scanned_page_nums),
        "scanned_pages": len(scanned_page_nums),
        "ocr_recovered": ocr_done,
        "unreadable_pages": empty_pages,
        "truncated_for_ai": len(full_text) > 90000
    }
    return full_text, report
def validate_mcq_schema(item):
    if not isinstance(item, dict):
        return None
    q = str(item.get("question", "")).strip()
    opts = item.get("options", list())
    ans = str(item.get("answer", "")).strip()
    if not q or not isinstance(opts, list):
        return None
    clean_opts = [str(o).strip() for o in opts if str(o).strip()]
    if len(clean_opts) != 4:
        return None
    if ans not in clean_opts:
        matched = next((o for o in clean_opts if ans and o[:2].lower() == ans[:2].lower()), None)
        ans = matched if matched else clean_opts[0]
    return {
        "category": str(item.get("category", "General")).strip() or "General",
        "question": q,
        "options": clean_opts,
        "answer": ans,
        "explanation": str(item.get("explanation", "")).strip(),
        "verification_status": "Unverified",
        "source_evidence": "",
        "page_reference": "",
        "verification_explanation": "",
        "modified_warning": False
    }

def generate_mcqs_advanced(api_key, content_input, is_pdf=False, count=50, difficulty="Medium", target_language="Auto (Same as Source)", progress_callback=None):
    client = genai.Client(api_key=api_key)
    curr_year = datetime.now().year
    processed_input = optimize_image(content_input) if not is_pdf else f"EXTRACTED STUDY TEXT:\n{str(content_input)[:90000]}"

    lang_rule = (
        "Strictly match the EXACT language of the source material (Urdu for Urdu text, English for English text)."
        if "Auto" in target_language
        else f"Strictly write ALL questions, options, and explanations in {target_language}."
    )

    if progress_callback:
        progress_callback(10, "Detecting Subject, Chapter & Exam Pattern...")

    detect_prompt = f"""
    Analyze this study material.
    Identify:
    1. Exact Exam Category, Class/Grade, and Subject.
    2. Exact Chapter or Topic name.
    3. Relevant Pakistani Boards or Commissions up to {curr_year}.
    Language Rule: {lang_rule}
    Return ONLY valid JSON:
    {{
      "subject_and_class": "Detected Subject & Class",
      "topic": "Detected Topic / Chapter",
      "exam_pattern_summary": "Relevant Boards & Pattern (2000-{curr_year})"
    }}
    """
    detect_res = call_gemini_safe(client, [processed_input, detect_prompt], {"response_mime_type": "application/json"})
    meta_info = json.loads(detect_res.text)

    batch_focuses = [
        "Direct text facts, definitions, and concepts explicitly stated in the uploaded source.",
        "Vocabulary, synonyms, antonyms, terminology, and word-meaning questions grounded in the source.",
        "Grammar, prepositions, verb forms, conceptual, and analytical reasoning questions from the source.",
        f"Tricky, negative ('Which is NOT true'), and application-based {difficulty}-level questions.",
        "Deep line-by-line coverage of secondary details ensuring zero repetition."
    ]

    all_mcqs = list()
    seen_questions = set()

    for round_num in range(4):
        remaining = count - len(all_mcqs)
        if remaining <= 0:
            break
        batch_size = 25 if remaining <= 50 else 35
        num_batches = max(1, (remaining + batch_size - 1) // batch_size)
        if progress_callback:
            progress_callback(min(90, 25 + (round_num * 20)), f"Generating MCQs ({len(all_mcqs)}/{count} ready)...")

        def run_batch(idx):
            focus = batch_focuses[(idx + round_num) % len(batch_focuses)]
            q_needed = min(batch_size, remaining - (idx * batch_size))
            if q_needed <= 0:
                return list()
            avoid_sample = list(seen_questions)[-15:]
            prompt = f"""
            You are a senior Pakistani Board & Competitive Exam Paper Setter.
            Context: {meta_info.get('subject_and_class')} | Topic: {meta_info.get('topic')}
            Difficulty Level: {difficulty} | Focus: {focus}
            STRICT RULES:
            - Generate EXACTLY {q_needed} unique MCQs based strictly on the provided material.
            - NEVER invent or fabricate fake past-paper board/year citations unless explicitly printed in the source.
            - Every MCQ MUST have 4 distinct options labeled A), B), C), D) and 1 accurate answer matching one option verbatim.
            - Avoid duplicating: {json.dumps(avoid_sample, ensure_ascii=False)}
            - CRITICAL LANGUAGE RULE: {lang_rule}
            Return ONLY a valid JSON list:
            [
              {{
                "category": "Short Category Label",
                "question": "Clear question text?",
                "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
                "answer": "A) Option 1",
                "explanation": "Concise explanation."
              }}
            ]
            """
            try:
                res = call_gemini_safe(
                    client,
                    [processed_input, prompt],
                    {"response_mime_type": "application/json", "max_output_tokens": 65536, "temperature": 0.4}
                )
                parsed = json.loads(res.text)
                return parsed if isinstance(parsed, list) else list()
            except Exception:
                return list()

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, num_batches)) as executor:
            for batch in executor.map(run_batch, range(num_batches)):
                for raw_item in batch:
                    valid_item = validate_mcq_schema(raw_item)
                    if not valid_item:
                        continue
                    q_norm = valid_item["question"].lower()
                    if not any(difflib.SequenceMatcher(None, q_norm, prev).ratio() >= 0.85 for prev in seen_questions) and len(all_mcqs) < count:
                        seen_questions.add(q_norm)
                        all_mcqs.append(valid_item)

    if progress_callback:
        progress_callback(100, f"Completed {len(all_mcqs)}/{count} validated MCQs!")

    meta_info["mcqs"] = all_mcqs
    return meta_info
def generate_practice_topic_mcqs(api_key, subject, topic, difficulty, count=20, lang="English"):
    client = genai.Client(api_key=api_key)
    prompt = f"""
    Generate {count} high-quality {difficulty}-level MCQs for Subject: {subject}, Topic: {topic}.
    Language: {lang}. Do not fabricate fake board year tags.
    Return ONLY a valid JSON list:
    [
      {{
        "category": "{topic}",
        "question": "Question text?",
        "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
        "answer": "A) Option 1",
        "explanation": "Short explanation."
      }}
    ]
    """
    res = call_gemini_safe(client, prompt, {"response_mime_type": "application/json", "temperature": 0.4})
    out = list()
    for item in json.loads(res.text):
        v = validate_mcq_schema(item)
        if v:
            out.append(v)
    return out

def regenerate_single_mcq(api_key, subject, topic, old_question, difficulty="Medium", lang="Auto", source_content=None, is_pdf=False):
    client = genai.Client(api_key=api_key)
    prompt = f"""
    Create 1 brand-new, unique {difficulty}-level MCQ for Subject: {subject}, Topic: {topic}.
    It MUST be completely different from: "{old_question}".
    Base it on the attached source material if provided. Never fabricate board year citations.
    Language: {lang}.
    Return ONLY a valid JSON object:
    {{
      "category": "{topic}",
      "question": "New question text?",
      "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
      "answer": "A) Option 1",
      "explanation": "Concise explanation."
    }}
    """
    contents = [optimize_image(source_content) if not is_pdf else f"SOURCE:\n{str(source_content)[:30000]}", prompt] if source_content is not None else prompt
    res = call_gemini_safe(client, contents, {"response_mime_type": "application/json", "temperature": 0.6})
    raw_obj = json.loads(res.text)
    valid = validate_mcq_schema(raw_obj)
    return valid if valid else raw_obj

def detect_duplicate_mcqs(mcqs, threshold=0.80):
    seen = list()
    dup_count = 0
    for item in mcqs:
        item["verification_status"] = normalize_status(item.get("verification_status", "Unverified"))
        q_clean = item.get("question", "").strip().lower()
        is_dup = any(difflib.SequenceMatcher(None, q_clean, prev).ratio() >= threshold for prev in seen)
        item["is_duplicate"] = is_dup
        if is_dup:
            dup_count += 1
        else:
            seen.append(q_clean)
    return mcqs, dup_count

def compute_verification_stats(mcqs):
    counts = {
        "Total": len(mcqs),
        "Verified": 0,
        "Needs Review": 0,
        "Incorrect": 0,
        "Unsupported": 0,
        "Unverified": 0,
        "Duplicates": 0
    }
    for m in mcqs:
        st = normalize_status(m.get("verification_status", "Unverified"))
        m["verification_status"] = st
        counts[st] += 1
        if m.get("is_duplicate", False):
            counts["Duplicates"] += 1
    return counts

def filter_verified_for_export(mcqs):
    verified_list = list()
    reasons = {
        "Unverified / Edited (Awaiting Re-verification)": 0,
        "Needs Review": 0,
        "Incorrect": 0,
        "Unsupported": 0
    }
    for m in mcqs:
        st = normalize_status(m.get("verification_status", "Unverified"))
        has_evidence = bool(str(m.get("source_evidence", "")).strip())
        if st == "Verified" and not m.get("modified_warning", False) and has_evidence:
            verified_list.append(m)
        elif st == "Unverified" or m.get("modified_warning", False):
            reasons["Unverified / Edited (Awaiting Re-verification)"] += 1
        elif st == "Needs Review":
            reasons["Needs Review"] += 1
        elif st == "Incorrect":
            reasons["Incorrect"] += 1
        else:
            reasons["Unsupported"] += 1
    excluded_total = len(mcqs) - len(verified_list)
    active_reasons = {k: v for k, v in reasons.items() if v > 0}
    return verified_list, excluded_total, active_reasons
def _verify_quote_against_pdf_text(evidence_quote, pdf_text):
    if not evidence_quote or not pdf_text:
        return False
    clean_ev = re.sub(r'\s+', ' ', evidence_quote.lower()).strip()
    clean_src = re.sub(r'\s+', ' ', pdf_text.lower())
    if len(clean_ev) < 12:
        return False
    if clean_ev in clean_src:
        return True
    words = clean_ev.split()
    if len(words) >= 5:
        chunk = " ".join(words[:5])
        if chunk in clean_src:
            return True
    return False

def _enforce_strict_evidence_rules(verdict, mcq_item, is_pdf=False, source_text=""):
    status = normalize_status(verdict.get("status", "Needs Review"))
    evidence = str(verdict.get("source_evidence", "")).strip()
    page_ref = str(verdict.get("page_reference", "")).strip()
    is_heading_only = bool(verdict.get("is_heading_only", False))
    ai_exp = str(verdict.get("verification_explanation", verdict.get("ai_explanation", ""))).strip()
    suggested = str(verdict.get("suggested_answer", mcq_item.get("answer", ""))).strip()

    q_lower = mcq_item.get("question", "").lower()
    is_title_question = any(k in q_lower for k in ("title of", "name of the chapter", "chapter heading", "lesson name", "unit title"))

    if status == "Verified":
        if is_heading_only and not is_title_question:
            status = "Needs Review"
            ai_exp = f"Downgraded to Needs Review: Only a chapter/section heading was found, not a factual supporting sentence. {ai_exp}"
        elif not evidence or "not found" in evidence.lower() or len(evidence) < 12:
            status = "Unsupported"
            evidence = ""
            page_ref = ""
        elif is_pdf and source_text and not _verify_quote_against_pdf_text(evidence, source_text):
            status = "Needs Review"
            ai_exp = f"Downgraded to Needs Review: Quoted snippet could not be exact-matched in extracted source text. {ai_exp}"

    if status == "Unsupported":
        evidence = ""
        page_ref = ""

    return {
        "status": status,
        "source_evidence": evidence,
        "page_reference": page_ref,
        "verification_explanation": ai_exp,
        "suggested_answer": suggested
    }

def verify_single_mcq_against_source(api_key, source_content, is_pdf, mcq_item, client_override=None):
    if source_content is None or (is_pdf and not str(source_content).strip()):
        mcq_item["verification_status"] = "Unsupported"
        mcq_item["source_evidence"] = ""
        mcq_item["page_reference"] = ""
        mcq_item["verification_explanation"] = "No readable source material provided."
        mcq_item["modified_warning"] = False
        return mcq_item

    client = client_override if client_override is not None else genai.Client(api_key=api_key)
    source_str = str(source_content) if is_pdf else ""
    processed_input = optimize_image(source_content) if not is_pdf else f"SOURCE MATERIAL:\n{source_str[:60000]}"

    prompt = f"""
    You are a strict academic fact-checker. Verify ONLY this single MCQ against the provided textbook/PDF source.
    
    Question: {mcq_item.get('question')}
    Options: {mcq_item.get('options')}
    Selected Correct Answer: {mcq_item.get('answer')}
    
    STRICT VERIFICATION RULES:
    1. Rely ONLY on the uploaded source text. Never use outside general knowledge or assumptions.
    2. Chapter headings can ONLY verify chapter-title questions. Set "is_heading_only": true if the only match is a chapter/unit heading.
    3. Factual questions REQUIRE an explicit supporting sentence or passage in the source.
    4. Never invent quotations or page numbers. Extract the exact verbatim quote in "source_evidence" and page marker (e.g., "Page 2") in "page_reference" ONLY if present in the source.
    5. Use ONLY one of these exact statuses:
       - "Verified": Answer is correct and directly supported by a relevant sentence/passage in the source.
       - "Needs Review": Evidence is weak, partial, heading-only, or ambiguous.
       - "Incorrect": The selected answer directly conflicts with the source text.
       - "Unsupported": No supporting evidence exists in the uploaded source.
    
    Return ONLY a valid JSON object:
    {{
      "status": "Verified",
      "is_heading_only": false,
      "source_evidence": "Exact verbatim supporting sentence from source (or empty string if unsupported)",
      "page_reference": "Page X (or empty string if not shown)",
      "verification_explanation": "Clear reasoning comparing the answer with the source",
      "suggested_answer": "Correct option text from the list"
    }}
    """
    try:
        res = call_gemini_safe(client, [processed_input, prompt], {"response_mime_type": "application/json", "temperature": 0.1})
        raw_verdict = json.loads(res.text)
        clean_v = _enforce_strict_evidence_rules(raw_verdict, mcq_item, is_pdf=is_pdf, source_text=source_str)
        mcq_item["verification_status"] = clean_v["status"]
        mcq_item["source_evidence"] = clean_v["source_evidence"]
        mcq_item["page_reference"] = clean_v["page_reference"]
        mcq_item["verification_explanation"] = clean_v["verification_explanation"]
        mcq_item["suggested_answer"] = clean_v["suggested_answer"]
        mcq_item["modified_warning"] = False
    except Exception as e:
        mcq_item["verification_status"] = "Needs Review"
        mcq_item["source_evidence"] = ""
        mcq_item["page_reference"] = ""
        mcq_item["verification_explanation"] = f"Verification check could not complete due to API/response error ({type(e).__name__}). Manual review required."
    return mcq_item

def verify_all_mcqs_against_source(api_key, source_content, is_pdf, mcqs, progress_callback=None):
    if not mcqs:
        return list()
    client = genai.Client(api_key=api_key)
    total = len(mcqs)
    verified_results = [None] * total
    completed = 0

    def worker(idx_item):
        idx, item = idx_item
        item_copy = dict(item)
        return idx, verify_single_mcq_against_source(api_key, source_content, is_pdf, item_copy, client_override=client)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(worker, (i, m)) for i, m in enumerate(mcqs)]
        for fut in concurrent.futures.as_completed(futures):
            idx, res_item = fut.result()
            verified_results[idx] = res_item
            completed += 1
            if progress_callback:
                pct = min(95, int((completed / total) * 90) + 5)
                progress_callback(pct, f"Verified {completed}/{total} questions independently against source...")

    verified_results, _ = detect_duplicate_mcqs(verified_results)
    if progress_callback:
        progress_callback(100, "Source Verification Report Ready!")
    return verified_results
def export_docx(data, include_answers=True):
    doc = Document()
    doc.add_heading(f"ExamCraft AI - {data.get('subject_and_class', 'Examination Paper')}", 0)
    doc.add_paragraph(f"Topic: {data.get('topic', '')} | Total Questions: {len(data.get('mcqs', ()))}\n")
    
    mcqs = data.get("mcqs", ())
    for idx, item in enumerate(mcqs, 1):
        p = doc.add_paragraph()
        run = p.add_run(f"Q{idx}. {item['question']}")
        run.bold = True
        run.font.size = Pt(11)
        for opt in item["options"]:
            doc.add_paragraph(f"    {opt}")
        if include_answers:
            exp_text = item.get("verification_explanation") or item.get("explanation", "")
            ans_p = doc.add_paragraph(f"Answer: {item['answer']} — {exp_text}\n")
            ans_p.runs[0].italic = True

    if not include_answers:
        doc.add_page_break()
        doc.add_heading("Separate Answer Key", level=1)
        for idx, item in enumerate(mcqs, 1):
            doc.add_paragraph(f"Q{idx}: {item['answer']}")

    bio = io.BytesIO()
    doc.save(bio)
    return bio.getvalue()

def _find_unicode_font():
    candidates = [
        "NotoNaskhArabic-Regular.ttf",
        "NotoSansArabic-Regular.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None

class ExamPDF(FPDF):
    def __init__(self, header_title, font_family_name):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.header_title = header_title
        self.font_family_name = font_family_name

    def header(self):
        self.set_font(self.font_family_name, "", 9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 6, f"ExamCraft AI | {self.header_title}", align="R", new_x="LMARGIN", new_y="NEXT")
        self.line(15, 16, 195, 16)
        self.ln(3)

    def footer(self):
        self.set_y(-14)
        self.set_font(self.font_family_name, "", 9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 8, f"Page {self.page_no()} of {{nb}} — Generated by ExamCraft AI", align="C")

def export_pdf(data, include_answers=True):
    try:
        font_path = _find_unicode_font()
        fname = "UniFont" if font_path else "Helvetica"
        title_clean = str(data.get("subject_and_class", "Examination Paper"))
        if not font_path:
            title_clean = title_clean.encode("latin-1", "replace").decode("latin-1")

        pdf = ExamPDF(title_clean, fname)
        pdf.alias_nb_pages()
        if font_path:
            pdf.add_font("UniFont", "", font_path)
            pdf.add_font("UniFont", "B", font_path)
            pdf.add_font("UniFont", "I", font_path)
        pdf.set_margins(15, 18, 15)
        pdf.set_auto_page_break(auto=True, margin=18)
        pdf.add_page()
        w = 180

        def prep(txt):
            s = str(txt or "")
            return s if font_path else s.encode("latin-1", "replace").decode("latin-1")

        pdf.set_text_color(15, 23, 42)
        pdf.set_font(fname, "B", 14)
        pdf.multi_cell(w, 8, prep(f"ExamCraft AI - {data.get('subject_and_class', 'Exam Paper')}"), align="C", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font(fname, "", 10)
        pdf.multi_cell(w, 6, prep(f"Topic: {data.get('topic', '')} | Total MCQs: {len(data.get('mcqs', ()))}"), align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

        for idx, item in enumerate(data.get("mcqs", ()), 1):
            pdf.set_text_color(15, 23, 42)
            pdf.set_font(fname, "B", 10.5)
            pdf.multi_cell(w, 6, prep(f"Q{idx}. {item['question']}"), new_x="LMARGIN", new_y="NEXT")

            pdf.set_text_color(30, 41, 59)
            pdf.set_font(fname, "", 10)
            for opt in item["options"]:
                pdf.multi_cell(w, 5.5, prep(f"    {opt}"), new_x="LMARGIN", new_y="NEXT")

            if include_answers:
                pdf.set_text_color(4, 120, 87)
                pdf.set_font(fname, "I", 9.5)
                exp_text = item.get("verification_explanation") or item.get("explanation", "")
                exp = f" — {exp_text}" if exp_text else ""
                pdf.multi_cell(w, 5.5, prep(f"    Answer: {item['answer']}{exp}"), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)

        if not include_answers:
            pdf.add_page()
            pdf.set_text_color(15, 23, 42)
            pdf.set_font(fname, "B", 13)
            pdf.multi_cell(w, 8, prep("Separate Answer Key"), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
            pdf.set_font(fname, "", 10)
            for idx, item in enumerate(data.get("mcqs", ()), 1):
                pdf.multi_cell(w, 6, prep(f"Q{idx}: {item['answer']}"), new_x="LMARGIN", new_y="NEXT")

        return bytes(pdf.output())
    except Exception:
        return b""

def export_printable_html(data):
    mcqs = data.get("mcqs", ())
    lt = "<"
    gt = ">"
    rows = list()
    keys = list()
    for idx, item in enumerate(mcqs, 1):
        safe_q = html.escape(str(item.get("question", "")))
        safe_ans = html.escape(str(item.get("answer", "")))
        opts = "".join([f"{lt}li{gt}{html.escape(str(o))}{lt}/li{gt}" for o in item.get("options", ())])
        rows.append(f"{lt}div class='q'{gt}{lt}b{gt}Q{idx}. {safe_q}{lt}/b{gt}{lt}ul{gt}{opts}{lt}/ul{gt}{lt}/div{gt}")
        keys.append(f"{lt}span{gt}{lt}b{gt}Q{idx}:{lt}/b{gt} {safe_ans}{lt}/span{gt}")

    body_rows = "\n".join(rows)
    key_line = " | ".join(keys)
    title_str = html.escape(str(data.get("subject_and_class", "Examination Paper")))
    topic_str = html.escape(str(data.get("topic", "")))

    parts = [
        f"{lt}!DOCTYPE html{gt}{lt}html{gt}{lt}head{gt}{lt}meta charset='utf-8'{gt}{lt}title{gt}ExamCraft AI Paper{lt}/title{gt}{lt}style{gt}",
        "body{font-family:Arial,'Noto Nastaliq Urdu',sans-serif;padding:30px;color:#111;}",
        "h1,p{text-align:center;margin:4px 0;}.q{margin-bottom:14px;page-break-inside:avoid;}",
        "ul{list-style:none;padding-left:15px;margin:5px 0;}li{margin:3px 0;}",
        ".key{margin-top:30px;border-top:2px solid #000;padding-top:12px;font-size:13px;}",
        f"@media print{{.no-print{{display:none;}}}}{lt}/style{gt}{lt}/head{gt}{lt}body{gt}",
        f"{lt}div class='no-print' style='text-align:right;margin-bottom:15px;'{gt}",
        f"{lt}button onclick='window.print()' style='padding:10px 20px;background:#047857;color:#fff;border:none;border-radius:8px;cursor:pointer;font-weight:bold;'{gt}Print This Paper Now{lt}/button{gt}{lt}/div{gt}",
        f"{lt}h1{gt}ExamCraft AI - {title_str}{lt}/h1{gt}",
        f"{lt}p{gt}{lt}b{gt}Topic:{lt}/b{gt} {topic_str} | {lt}b{gt}Total MCQs:{lt}/b{gt} {len(mcqs)}{lt}/p{gt}{lt}hr{gt}",
        body_rows,
        f"{lt}div class='key'{gt}{lt}h3{gt}Answer Key{lt}/h3{gt}{key_line}{lt}/div{gt}{lt}/body{gt}{lt}/html{gt}"
    ]
    return "\n".join(parts).encode("utf-8")
