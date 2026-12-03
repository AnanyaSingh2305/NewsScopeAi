from flask import Blueprint, request, jsonify
import time

from app.models.fake_news_detector import FakeNewsDetector
from app.models.fact_checker import FactChecker
from app.utils.translator import (
    translate_text,
    detect_source_language,
    TranslationError
)

fake_news_bp = Blueprint('fake_news', __name__)


@fake_news_bp.route('/detect-fake', methods=['POST'])
def detect_fake_news():
    start_time = time.time()
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Bad Request",
            "message": "A valid JSON object is required."
        }), 400

    text = data.get('text', '')
    source_lang = data.get('source_lang', 'auto')

    if not isinstance(text, str):
        return jsonify({
            "error": "Bad Request",
            "message": "Text must be a string."
        }), 400

    if not isinstance(source_lang, str):
        return jsonify({
            "error": "Bad Request",
            "message": "Source language must be a string."
        }), 400

    text = text.strip()
    source_lang = source_lang.strip()

    if not text and data.get('url'):
        return jsonify({
            "error": "Unsupported Input",
            "message": "URL extraction is not supported. Please provide article text."
        }), 400

    if len(text) < 20:
        return jsonify({
            "error": "Bad Request",
            "message": "Please provide at least 20 characters."
        }), 400

    try:
        if source_lang == 'auto':
            source_lang = detect_source_language(text)

        english_text = text

        if source_lang != 'en':
            english_text = translate_text(
                text,
                source_lang,
                'en'
            )

    except TranslationError as e:
        return jsonify({
            "error": "Language Processing Error",
            "message": str(e)
        }), 400

    try:
        detector = FakeNewsDetector.get_instance()
        result = detector.analyze(english_text)

        fact_checker = FactChecker.get_instance()
        fact_result = fact_checker.verify(english_text)

        response = {
            "result": result['label'],
            "confidence": result['confidence'],
            "fake_probability": result['fake_probability'],
            "real_probability": result['real_probability'],
            "fact_check": fact_result,
            "source_language": source_lang,
            "explanation": (
                "The AI classification is a model prediction, "
                "not proof that the article is true or false. "
                "Refer to the fact-checking evidence for verification."
            ),
            "processing_time": round(
                time.time() - start_time, 4
            )
        }

        return jsonify(response), 200

    except Exception as e:
        print(f"[Fake News Detection Error] {e}")

        return jsonify({
            "error": "Inference Error",
            "message": "Unable to complete news analysis."
        }), 500