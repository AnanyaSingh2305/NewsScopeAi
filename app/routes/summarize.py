
from flask import Blueprint, request, jsonify, current_app
from app.models.summarizer import Summarizer

summarize_bp = Blueprint('summarize', __name__)


@summarize_bp.route('/summarize', methods=['POST'])
def summarize_text():
    data = request.get_json(silent=True) or {}
    text = data.get('text')

    if not isinstance(text, str) or not text.strip():
        return jsonify({
            "error": "Bad Request",
            "message": "Please provide article text to summarize."
        }), 400

    try:
        summarizer = Summarizer.get_instance()
        result = summarizer.summarize(text.strip())

        summary = result.get("bullets", [])

        if not summary or result.get("summary") in (
            "Summary computation failed.",
            "Insufficient data to summarize. Model load failed."
        ):
            raise ValueError("Unable to generate summary.")

        return jsonify({
            "status": "success",
            "summary": summary
        }), 200

    except Exception:
        current_app.logger.exception("News summarization failed")

        return jsonify({
            "error": "Summarization Error",
            "message": "Unable to generate summary. Check the Flask terminal for details."
        }), 500
