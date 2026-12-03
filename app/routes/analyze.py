
from flask import Blueprint, request, jsonify
import concurrent.futures
import time

from app.models.fake_news_detector import FakeNewsDetector
from app.models.bias_detector import BiasDetector
from app.models.summarizer import Summarizer
from app.models.fact_checker import FactChecker

from app.utils.tts_generator import generate_speech
from app.utils.translator import (
    translate_text,
    detect_source_language,
    TranslationError
)

analyze_bp = Blueprint('analyze', __name__)


@analyze_bp.route('/analyze', methods=['POST'])
def analyze_article():

    start_time = time.time()
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or 'text' not in data:
        return jsonify({
            "error": "Bad Request",
            "message": "Missing 'text' field"
        }), 400

    original_text = data['text']
    target_lang = data.get('target_lang', 'en')
    source_lang = data.get('source_lang', 'auto')

    if not isinstance(original_text, str):
        return jsonify({
            "error": "Bad Request",
            "message": "Text must be a string."
        }), 400

    if not isinstance(target_lang, str) or not isinstance(source_lang, str):
        return jsonify({
            "error": "Bad Request",
            "message": "Invalid language selection."
        }), 400

    original_text = original_text.strip()

    if len(original_text) < 20:
        return jsonify({
            "error": "Bad Request",
            "message": "Text is too short to analyze."
        }), 400

        # Automatically detect input language
    if source_lang == 'auto':
        try:
            source_lang = detect_source_language(original_text)

        except TranslationError as e:
            return jsonify({
                "error": "Language Detection Error",
                "message": str(e)
            }), 400

    # Translate non-English input into English
    analysis_text = original_text

    if source_lang != 'en':
        try:
            analysis_text = translate_text(
                original_text,
                source=source_lang,
                target='en'
            )

        except TranslationError:
            return jsonify({
                "error": "Translation Error",
                "message": "Unable to translate input into English."
            }), 503

    try:

        fake = FakeNewsDetector.get_instance()
        bias = BiasDetector.get_instance()
        summarizer = Summarizer.get_instance()
        fact_checker = FactChecker.get_instance()

        results = {}

        def run_fake():
            return fake.analyze(analysis_text)

        def run_bias():
            return bias.analyze(analysis_text)

        def run_summary():
            return summarizer.summarize(analysis_text)

        def run_fact_check():
            try:
                return fact_checker.verify(analysis_text)

            except Exception as e:
                print(f"[Fact-Check] Error: {e}")

                return {
                    "verification_status": "UNVERIFIED",
                    "evidence_found": 0,
                    "confidence": None,
                    "sources": [],
                    "message": "Fact-checking temporarily unavailable."
                }

        # Run all four analysis tasks
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=4
        ) as executor:

            future_fake = executor.submit(run_fake)
            future_bias = executor.submit(run_bias)
            future_summ = executor.submit(run_summary)
            future_fact = executor.submit(run_fact_check)

            results['fake_news'] = future_fake.result()
            results['bias'] = future_bias.result()
            results['summarization'] = future_summ.result()
            results['fact_check'] = future_fact.result()

        # Get original English summary
        summary_bullets = results['summarization'].get(
            'bullets',
            [results['summarization'].get('summary', '')]
        )

        translated_summary_bullets = summary_bullets.copy()

        actual_lang = 'en'
        translation_status = 'NOT_REQUIRED'
        translation_message = 'English summary generated.'

        # Translate summary into selected language
        if target_lang != 'en':

            try:

                translated_summary_bullets = [
                    translate_text(
                        bullet,
                        source='en',
                        target=target_lang
                    )
                    for bullet in summary_bullets
                ]

                actual_lang = target_lang
                translation_status = 'SUCCESS'
                translation_message = 'Summary translated successfully.'

            except TranslationError as e:

                print(f"[Translation] Summary translation failed: {e}")

                translated_summary_bullets = summary_bullets.copy()

                actual_lang = 'en'
                translation_status = 'FAILED'
                translation_message = (
                    'Translation unavailable. '
                    'Displaying the original English summary.'
                )

        # Preserve original English summary
        results['summarization']['original_summary'] = (
            results['summarization'].get('summary', '')
        )

        results['summarization']['original_bullets'] = summary_bullets

        # Update displayed summary
        results['summarization']['bullets'] = (
            translated_summary_bullets
        )

        results['summarization']['summary'] = " ".join(
            translated_summary_bullets
        )

        # Translation status
        results['translation'] = {
            "status": translation_status,
            "requested_language": target_lang,
            "actual_language": actual_lang,
            "message": translation_message
        }

        # Generate audio using the actual summary language
        summary_txt = " ".join(translated_summary_bullets)

        results['audio_url'] = None

        if summary_txt.strip():
            try:
                results['audio_url'] = generate_speech(
                    summary_txt,
                    lang=actual_lang
                )

            except Exception as e:
                print(f"[Audio] Generation failed: {e}")

        results['total_processing_time'] = round(
            time.time() - start_time,
            4
        )

        return jsonify(results), 200

    except Exception as e:

        return jsonify({
            "error": "Analysis Pipeline Error",
            "message": str(e)
        }), 500
