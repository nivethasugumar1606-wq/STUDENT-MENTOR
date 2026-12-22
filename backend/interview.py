import logging

from flask import Blueprint, jsonify, request
from flask_cors import cross_origin

from services.gemini_service import grade_interview_answer, generate_final_interview_feedback

logger = logging.getLogger(__name__)

interview_bp = Blueprint("interview", __name__)


@cross_origin()
@interview_bp.post("/interview/grade")
def grade_interview():

    """Grade one spoken (voice-transcribed) interview answer.

    Expected JSON body:
    {
      "question": "...",
      "category": "Technical" | "Behavioral" | "HR",
      "sampleAnswer": "...",
      "transcript": "... what the student actually said, as transcribed ...",
      "timeTakenSeconds": 42
    }
    """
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
@cross_origin()
def final_feedback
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

    # Build a prompt for Gemini
    conversation_log = ""
    for i, item in enumerate(history):
        conversation_log += f"Question {i+1}: {item.get('question')}\n"
        conversation_log += f"Student's Answer: {item.get('transcript')}\n\n"

    prompt = f"""
    You are an expert technical interviewer and mentor. Review the following interview transcript.
    Do NOT just give a score. Provide a detailed, constructive feedback report for the student.
    
    1. Tell them exactly which technical concepts they missed or misunderstood.
    2. Give them specific advice on how to improve their communication (e.g., filler words, confidence).
    3. Suggest 2-3 specific topics they should study next based on their weak areas.
    
    Keep the tone encouraging but honest.
    
    Transcript:
    {conversation_log}
    """

    try:
        feedback_text = generate_final_interview_feedback(history)
        return jsonify({"success": True, "feedback": feedback_text}), 200

    except Exception as e:
        logger.error(f"Error generating final feedback: {e}")
        return jsonify({"success": False, "message": str(e)}), 500