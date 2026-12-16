import json
from unittest.mock import patch, MagicMock
from ai_engine import (
    verify_single_mcq_against_source,
    verify_all_mcqs_against_source,
    compute_verification_stats,
    filter_verified_for_export
)

SAMPLE_TEXTBOOK = """
--- [Page 1] ---
Chapter 4: Cellular Respiration
Cellular respiration is the metabolic process by which cells break down glucose in the presence of oxygen to produce ATP energy, carbon dioxide, and water. Mitochondria are known as the powerhouse of the cell because most ATP synthesis occurs inside them.
"""

def mock_gemini_response(payload_dict):
    m = MagicMock()
    m.text = json.dumps(payload_dict)
    return m

def run_all_8_tests():
    q1 = {"question": "Where does most ATP synthesis occur?", "options": ["A) Mitochondria", "B) Ribosome", "C) Nucleus", "D) Golgi body"], "answer": "A) Mitochondria"}
    with patch("ai_engine.call_gemini_safe", return_value=mock_gemini_response({
        "status": "Verified",
        "is_heading_only": False,
        "source_evidence": "Mitochondria are known as the powerhouse of the cell because most ATP synthesis occurs inside them.",
        "page_reference": "Page 1",
        "verification_explanation": "Directly confirmed in Page 1.",
        "suggested_answer": "A) Mitochondria"
    })):
        r1 = verify_single_mcq_against_source("fake_key", SAMPLE_TEXTBOOK, True, dict(q1))
    assert r1["verification_status"] == "Verified"
    print("PASS Case 1: Directly supported question -> Verified")

    q2 = {"question": "How many stages exist in Cellular Respiration?", "options": ["A) 2", "B) 3", "C) 4", "D) 5"], "answer": "B) 3"}
    with patch("ai_engine.call_gemini_safe", return_value=mock_gemini_response({
        "status": "Verified",
        "is_heading_only": True,
        "source_evidence": "Chapter 4: Cellular Respiration",
        "page_reference": "Page 1",
        "verification_explanation": "Matched chapter heading.",
        "suggested_answer": "B) 3"
    })):
        r2 = verify_single_mcq_against_source("fake_key", SAMPLE_TEXTBOOK, True, dict(q2))
    assert r2["verification_status"] == "Needs Review"
    print("PASS Case 2: Heading-only support -> Needs Review")

    q3 = {"question": "Who discovered the Krebs cycle in 1937?", "options": ["A) Hans Krebs", "B) Pasteur", "C) Darwin", "D) Mendel"], "answer": "A) Hans Krebs"}
    with patch("ai_engine.call_gemini_safe", return_value=mock_gemini_response({
        "status": "Verified",
        "is_heading_only": False,
        "source_evidence": "Hans Krebs discovered the citric acid cycle in 1937.",
        "page_reference": "Page 1",
        "verification_explanation": "Hallucinated quote.",
        "suggested_answer": "A) Hans Krebs"
    })):
        r3 = verify_single_mcq_against_source("fake_key", SAMPLE_TEXTBOOK, True, dict(q3))
    assert r3["verification_status"] == "Needs Review"
    print("PASS Case 3: Hallucinated quote rejected -> Needs Review")

    q4 = {"question": "What gas is required for aerobic cellular respiration?", "options": ["A) Nitrogen", "B) Oxygen", "C) Helium", "D) Argon"], "answer": "A) Nitrogen"}
    with patch("ai_engine.call_gemini_safe", return_value=mock_gemini_response({
        "status": "Incorrect",
        "is_heading_only": False,
        "source_evidence": "break down glucose in the presence of oxygen",
        "page_reference": "Page 1",
        "verification_explanation": "Source states oxygen is required.",
        "suggested_answer": "B) Oxygen"
    })):
        r4 = verify_single_mcq_against_source("fake_key", SAMPLE_TEXTBOOK, True, dict(q4))
    assert r4["verification_status"] == "Incorrect"
    print("PASS Case 4: Conflicting answer -> Incorrect")

    edited = dict(r1)
    edited["question"] = "Edited question text?"
    edited["verification_status"] = "Unverified"
    edited["source_evidence"] = ""
    edited["modified_warning"] = True
    exp_list, excl_cnt, _ = filter_verified_for_export([edited])
    assert len(exp_list) == 0 and excl_cnt == 1
    print("PASS Case 5: Edited question reset & excluded from export")

    with patch("ai_engine.call_gemini_safe", side_effect=RuntimeError("503 Service Unavailable")):
        r6 = verify_single_mcq_against_source("fake_key", SAMPLE_TEXTBOOK, True, dict(q1))
    assert r6["verification_status"] == "Needs Review"
    print("PASS Case 6: API failure -> Safely Needs Review")

    batch_20 = [dict(q1, question=f"Question {i} about ATP?") for i in range(20)]
    call_counter = {"n": 0}
    def side_effect_batch(client, contents, config):
        call_counter["n"] += 1
        if call_counter["n"] == 5:
            raise ValueError("Malformed JSON on item 5")
        return mock_gemini_response({
            "status": "Verified",
            "is_heading_only": False,
            "source_evidence": "most ATP synthesis occurs inside them",
            "page_reference": "Page 1",
            "verification_explanation": "Confirmed.",
            "suggested_answer": "A) Mitochondria"
        })
    with patch("ai_engine.call_gemini_safe", side_effect=side_effect_batch):
        res_20 = verify_all_mcqs_against_source("fake_key", SAMPLE_TEXTBOOK, True, batch_20)
    stats_20 = compute_verification_stats(res_20)
    assert stats_20["Total"] == 20 and stats_20["Verified"] == 19 and stats_20["Needs Review"] == 1
    print("PASS Case 7: Batch 20 verification isolated 1 error")

    res_20[0]["verification_status"] = "Unverified"
    res_20.pop()
    stats_after = compute_verification_stats(res_20)
    assert stats_after["Total"] == 19
    print("PASS Case 8: Counter sync after edit & delete")

if __name__ == "__main__":
    run_all_8_tests()
