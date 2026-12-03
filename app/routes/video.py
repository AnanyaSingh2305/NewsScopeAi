from flask import Blueprint, request, jsonify
from app.utils.tts_generator import generate_speech
from app.utils.video_generator import (
    generate_avatar_video,
    check_video_status
)

video_bp = Blueprint("video", __name__)


@video_bp.route("/generate-video", methods=["POST"])
def generate_video():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Bad Request",
            "message": "Invalid JSON request."
        }), 400

    text = data.get("text", "")
    target_lang = data.get("target_lang", "en")

    if not isinstance(text, str) or not text.strip():
        return jsonify({
            "error": "Bad Request",
            "message": "Text is required."
        }), 400

    if not isinstance(target_lang, str) or not target_lang.strip():
        return jsonify({
            "error": "Bad Request",
            "message": "Invalid target language."
        }), 400

    text = text.strip()
    target_lang = target_lang.strip()

    if len(text) > 5000:
        return jsonify({
            "error": "Bad Request",
            "message": "Text exceeds the 5000-character limit."
        }), 400

    try:

        audio_path = generate_speech(
            text,
            lang=target_lang
        )

        job_id = generate_avatar_video(
            audio_url=audio_path,
            local_audio_path=audio_path
        )

        return jsonify({
            "status": "success",
            "job_id": job_id,
            "message": "AI avatar video generation started."
        }), 202

    except Exception as e:

        print(f"[Video Pipeline Error] {e}")

        return jsonify({
            "error": "Pipeline Error",
            "message": "Unable to start video generation."
        }), 500


@video_bp.route("/video-status/<job_id>", methods=["GET"])
def video_status(job_id):

    try:

        status_data = check_video_status(job_id)

        return jsonify({
            "job_id": job_id,
            "status": status_data.get("status", "error"),
            "video_url": status_data.get("video_url"),
            "message": status_data.get("message")
        }), 200

    except Exception as e:

        print(f"[Video Status Error] {e}")

        return jsonify({
            "error": "Status Check Error",
            "message": "Unable to retrieve video status."
        }), 500


@video_bp.route("/text-to-speech", methods=["POST"])
def text_to_speech():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Bad Request",
            "message": "Invalid JSON request."
        }), 400

    text = data.get("text", "")
    target_lang = data.get("target_lang", "en")

    if not isinstance(text, str) or not text.strip():
        return jsonify({
            "error": "Bad Request",
            "message": "Text is required."
        }), 400

    if not isinstance(target_lang, str) or not target_lang.strip():
        return jsonify({
            "error": "Bad Request",
            "message": "Invalid target language."
        }), 400

    if len(text.strip()) > 5000:
        return jsonify({
            "error": "Bad Request",
            "message": "Text exceeds the 5000-character limit."
        }), 400

    try:

        audio_path = generate_speech(
            text.strip(),
            lang=target_lang.strip()
        )

        return jsonify({
            "status": "success",
            "audio_url": audio_path,
            "message": "Audio generation complete."
        }), 200

    except Exception as e:

        print(f"[TTS Error] {e}")

        return jsonify({
            "error": "TTS Error",
            "message": "Unable to generate audio."
        }), 500