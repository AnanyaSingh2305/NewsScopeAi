
import os
import uuid
import tempfile
import concurrent.futures
import time

from flask import Blueprint, request, jsonify

import fitz
import pytesseract
from PIL import Image
import speech_recognition as sr
from moviepy import VideoFileClip

from app.models.fake_news_detector import FakeNewsDetector
from app.models.bias_detector import BiasDetector
from app.models.summarizer import Summarizer
from app.models.fact_checker import FactChecker
from app.models.deepfake_detector import DeepfakeDetector

from app.utils.tts_generator import generate_speech
from app.utils.translator import (
    translate_text,
    detect_source_language,
    TranslationError
)


# Configure Tesseract OCR on Windows
tesseract_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.isfile(tesseract_path):
    pytesseract.pytesseract.tesseract_cmd = tesseract_path
media_bp = Blueprint('media', __name__)

def deepfake_unavailable():

    return {
        "is_fake": None,
        "confidence": None,
        "label": "UNVERIFIED",
        "artifacts_detected": None,
        "message": "A genuine deepfake detection model is not yet integrated."
    }


@media_bp.route('/upload-media', methods=['POST'])
def upload_media():

    start_time = time.time()

    if 'file' not in request.files:
        return jsonify({
            "error": "No file part in the request"
        }), 400

    file = request.files['file']

    target_lang = request.form.get('target_lang', 'en')
    source_lang = request.form.get('source_lang', 'auto')

    if not file.filename:
        return jsonify({
            "error": "No selected file"
        }), 400

    filename = file.filename.lower()
    ext = os.path.splitext(filename)[1]

    supported_formats = (
        '.pdf', '.txt',
        '.png', '.jpg', '.jpeg', '.webp',
        '.mp4', '.avi', '.mov', '.mkv'
    )

    if ext not in supported_formats:
        return jsonify({
            "error": "Unsupported file format."
        }), 400

    temp_dir = tempfile.gettempdir()
    file_id = str(uuid.uuid4())

    tmp_path = os.path.join(
        temp_dir,
        f"{file_id}{ext}"
    )

    audio_path = os.path.join(
        temp_dir,
        f"{file_id}.wav"
    )

    extracted_text = ""
    deepfake_data = None

    try:

        file.save(tmp_path)

        # PDF text extraction
        if ext == '.pdf':

            try:
                with fitz.open(tmp_path) as pdf_doc:

                    extracted_text = "\n".join(
                        page.get_text()
                        for page in pdf_doc
                    )

            except Exception as e:
                return jsonify({
                    "error": f"PDF parsing failed: {e}"
                }), 500

        # TXT file processing
        elif ext == '.txt':

            try:
                with open(
                    tmp_path,
                    'r',
                    encoding='utf-8-sig'
                ) as text_file:

                    extracted_text = text_file.read()

            except Exception as e:
                return jsonify({
                    "error": f"Text file reading failed: {e}"
                }), 400

        # Image OCR
        elif ext in ('.png', '.jpg', '.jpeg', '.webp'):

            deepfake_data = DeepfakeDetector.get_instance().analyze_image(tmp_path)

            try:

                with Image.open(tmp_path) as img:

                    extracted_text = pytesseract.image_to_string(
                        img
                    )

            except Exception as e:

                return jsonify({
                    "error": "OCR extraction failed.",
                    "message": str(e)
                }), 500

        # Video and speech recognition
        elif ext in ('.mp4', '.avi', '.mov', '.mkv'):

            deepfake_data = deepfake_unavailable()

            try:

                with VideoFileClip(tmp_path) as video:

                    if video.audio is None:
                        return jsonify({
                            "error": "No audio detected in video."
                        }), 400

                    video.audio.write_audiofile(
                        audio_path,
                        logger=None
                    )

                recognizer = sr.Recognizer()

                speech_languages = {
                    'en': 'en-IN',
                    'hi': 'hi-IN',
                    'kn': 'kn-IN',
                    'ta': 'ta-IN',
                    'te': 'te-IN',
                    'ml': 'ml-IN',
                    'mr': 'mr-IN',
                    'bn': 'bn-IN',
                    'gu': 'gu-IN',
                    'pa': 'pa-IN'
                }

                transcription_lang = (
                    'en' if source_lang == 'auto'
                    else source_lang
                )

                speech_language = speech_languages.get(
                    transcription_lang,
                    transcription_lang
                )

                with sr.AudioFile(audio_path) as source:

                    audio_data = recognizer.record(source)

                    extracted_text = recognizer.recognize_google(
                        audio_data,
                        language=speech_language
                    )

            except sr.UnknownValueError:

                return jsonify({
                    "error": "Audio was not clear enough for transcription."
                }), 400

            except sr.RequestError as e:

                return jsonify({
                    "error": "Speech recognition service unavailable.",
                    "message": str(e)
                }), 503

            except Exception as e:

                return jsonify({
                    "error": f"Video processing failed: {e}"
                }), 500

        extracted_text = extracted_text.strip()

        if len(extracted_text) < 10:

            if ext in ('.png', '.jpg', '.jpeg', '.webp'):

                return jsonify({
                    "status": "success",
                    "analysis_type": "deepfake_only",
                    "media_profile": {
                        "filename": filename,
                        "file_type": ext,
                        "deepfake_analysis": deepfake_data,
                        "extracted_text": extracted_text
                    },
                    "analysis": None,
                    "audio_url": None,
                    "total_processing_time": round(
                        time.time() - start_time, 4
                    )
                }), 200

            return jsonify({
                "error": "Not enough text could be extracted for analysis."
            }), 400

               # Automatically detect extracted text language
        if source_lang == 'auto':
            try:
                if ext in ('.mp4', '.avi', '.mov', '.mkv'):
                    source_lang = transcription_lang
                else:
                    source_lang = detect_source_language(extracted_text)

            except TranslationError as e:
                return jsonify({
                    "error": "Language Detection Error",
                    "message": str(e)
                }), 400

        # Translate input into English
        english_text = extracted_text
        if source_lang != 'en':

            try:

                english_text = translate_text(
                    extracted_text,
                    source=source_lang,
                    target='en'
                )

            except TranslationError:

                return jsonify({
                    "error": "Unable to translate extracted text into English."
                }), 503

        # Initialize analysis models
        fake = FakeNewsDetector.get_instance()
        bias = BiasDetector.get_instance()
        summarizer = Summarizer.get_instance()
        fact_checker = FactChecker.get_instance()

        def run_fake():
            return fake.analyze(english_text)

        def run_bias():
            return bias.analyze(english_text)

        def run_summ():
            return summarizer.summarize(english_text)

        def run_fact():

            try:
                return fact_checker.verify(english_text)

            except Exception as e:

                print(f"[Fact-Check] Error: {e}")

                return {
                    "verification_status": "UNVERIFIED",
                    "evidence_found": 0,
                    "confidence": None,
                    "sources": [],
                    "message": "Fact-checking temporarily unavailable."
                }

        # Concurrent analysis
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=4
        ) as executor:

            future_fake = executor.submit(run_fake)
            future_bias = executor.submit(run_bias)
            future_summ = executor.submit(run_summ)
            future_fact = executor.submit(run_fact)

            fake_res = future_fake.result()
            bias_res = future_bias.result()
            summ_res = future_summ.result()
            fact_res = future_fact.result()

        # Preserve original English summary
        summary_bullets = summ_res.get(
            'bullets',
            [summ_res.get('summary', '')]
        )

        summ_res['original_summary'] = summ_res.get(
            'summary',
            ''
        )

        summ_res['original_bullets'] = summary_bullets

        translated_summary_bullets = summary_bullets.copy()

        actual_lang = 'en'
        translation_status = 'NOT_REQUIRED'
        translation_message = 'English summary generated.'

        # Translate summary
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

                print(f"[Translation] Failed: {e}")

                translated_summary_bullets = summary_bullets.copy()

                actual_lang = 'en'
                translation_status = 'FAILED'
                translation_message = (
                    'Translation unavailable. '
                    'Displaying the original English summary.'
                )

        summ_res['bullets'] = translated_summary_bullets

        summ_res['summary'] = " ".join(
            translated_summary_bullets
        )

        # Generate audio in actual summary language
        summary_txt = summ_res['summary']
        audio_url = None

        if summary_txt.strip():

            try:

                audio_url = generate_speech(
                    summary_txt,
                    lang=actual_lang
                )

            except Exception as e:

                print(f"[Audio] Generation failed: {e}")

        # Return media analysis results
        return jsonify({

            "status": "success",

            "media_profile": {

                "filename": filename,
                "file_type": ext,
                "deepfake_analysis": deepfake_data,

                "extracted_text": (
                    extracted_text[:1500] + "..."
                    if len(extracted_text) > 1500
                    else extracted_text
                ),

                "target_language": target_lang,
                "actual_language": actual_lang,
                "source_language": source_lang
            },

            "analysis": {

                "fake_news": fake_res,
                "bias": bias_res,
                "summarization": summ_res,
                "fact_check": fact_res
            },

            "translation": {

                "status": translation_status,
                "requested_language": target_lang,
                "actual_language": actual_lang,
                "message": translation_message
            },

            "audio_url": audio_url,

            "total_processing_time": round(
                time.time() - start_time,
                4
            )

        }), 200

    except Exception as e:

        return jsonify({
            "error": "Media Analysis Pipeline Error",
            "message": str(e)
        }), 500

    finally:

        # Clean up temporary files
        for path in (tmp_path, audio_path):

            try:

                if os.path.exists(path):
                    os.remove(path)

            except OSError as e:

                print(f"[Cleanup] Failed: {e}")
