import logging

from flask import Blueprint, jsonify, request

from services.gemini_service import (
    grade_interview_answer,
    generate_final_interview_feedback,
    evaluate_hr_interview_session
)
logger = logging.getLogger(__name__)

interview_bp = Blueprint("interview", __name__)


@interview_bp.post("/interview/hr-evaluate")
def hr_evaluate():
    """
    Evaluates a completed 5-question HR interview session using Gemini AI.
    Expected JSON body:
    {
        "difficulty": "basic|intermediate|advanced",
        "mode": "typed|spoken",
        "questions": [
            {"index": 1, "category": "...", "question": "...", "answer": "..."},
            ...
        ]
    }
    """
    payload = request.get_json(silent=True) or {}
    difficulty = (payload.get("difficulty") or "intermediate").strip().lower()
    mode = (payload.get("mode") or "typed").strip().lower()
    questions = payload.get("questions") or []

    if not questions:
        return jsonify({"success": False, "message": "No interview questions/answers provided"}), 400

    try:
        report = evaluate_hr_interview_session(difficulty, mode, questions)
        return jsonify({"success": True, "data": report}), 200
    except Exception as e:
        logger.exception("HR interview evaluation failed: %s", e)
        return jsonify({"success": False, "message": str(e)}), 500


@interview_bp.post("/interview/grade")
def grade_interview():
    """Grade one spoken (voice-transcribed) interview answer."""
    payload = request.get_json(silent=True) or {}

    question = (payload.get("question") or "").strip()
    category = (payload.get("category") or "Technical").strip()
    sample_answer = (payload.get("sampleAnswer") or "").strip()
    transcript = (payload.get("transcript") or "").strip()
    time_taken_seconds = payload.get("timeTakenSeconds", 0)

    if not question:
        return jsonify({"success": False, "message": "question is required"}), 400

    try:
        result = grade_interview_answer(
            question=question,
            category=category,
            sample_answer=sample_answer,
            transcript=transcript,
            time_taken_seconds=time_taken_seconds,
        )
        return jsonify({"success": True, "data": result}), 200
    except Exception:
        logger.exception("Interview grading failed")
        return jsonify({
            "success": False,
            "message": "Grading failed right now. Please try again.",
        }), 500


@interview_bp.post("/interview/final-feedback")
def final_feedback():
    """
    Generate overall feedback for a completed interview.
    Expected JSON body:
    {
        "history": [
            {"question": "...", "transcript": "...", "score": ...},
            ...
        ]
    }
    """
    payload = request.get_json(silent=True) or {}
    history = payload.get("history", [])

    if not history:
        return jsonify({"success": False, "message": "No interview history provided"}), 400

    try:
        feedback_text = generate_final_interview_feedback(history)
        return jsonify({"success": True, "feedback": feedback_text}), 200

    except Exception as e:
        logger.error(f"Error generating final feedback: {e}")
        return jsonify({"success": False, "message": str(e)}), 500