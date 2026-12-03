import os
import uuid
import subprocess
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

BASE_DIR = Path(__file__).resolve().parents[2]

WAV2LIP_DIR = BASE_DIR / "external" / "Wav2Lip"

PYTHON_PATH = (
    BASE_DIR / "venv_wav2lip" / "Scripts" / "python.exe"
)

CHECKPOINT_PATH = (
    WAV2LIP_DIR / "checkpoints" / "Wav2Lip-SD-GAN.pt"
)

INFERENCE_PATH = WAV2LIP_DIR / "inference.py"

AVATAR_PATH = BASE_DIR / "static" / "default-avatar.png"

VIDEO_DIR = BASE_DIR / "static" / "video"

VIDEO_DIR.mkdir(parents=True, exist_ok=True)

_jobs = {}
_job_lock = threading.Lock()

_executor = ThreadPoolExecutor(max_workers=1)


def update_job(job_id, **data):
    with _job_lock:
        _jobs[job_id].update(data)


def process_video(job_id, audio_path, output_path):

    try:
        update_job(
            job_id,
            status="processing",
            message="Generating AI lip-sync video..."
        )

        required_files = [
            PYTHON_PATH,
            CHECKPOINT_PATH,
            INFERENCE_PATH,
            AVATAR_PATH,
            audio_path
        ]

        for file_path in required_files:
            if not file_path.is_file():
                raise FileNotFoundError(
                    f"Required file missing: {file_path.name}"
                )

        env = os.environ.copy()

        scripts_dir = str(PYTHON_PATH.parent)

        env["PATH"] = (
            scripts_dir + os.pathsep + env.get("PATH", "")
        )

        env["PYTHONUNBUFFERED"] = "1"

        command = [
            str(PYTHON_PATH),
            str(INFERENCE_PATH),
            "--checkpoint_path",
            str(CHECKPOINT_PATH),
            "--face",
            str(AVATAR_PATH),
            "--audio",
            str(audio_path),
            "--outfile",
            str(output_path),
            "--wav2lip_batch_size",
            "4",
            "--face_det_batch_size",
            "1"
        ]

        result = subprocess.run(
            command,
            cwd=str(WAV2LIP_DIR),
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=900
        )

        if result.returncode != 0:
            print("[Wav2Lip Error]", result.stderr)
            raise RuntimeError(
                "Wav2Lip inference failed. Check server logs."
            )

        if not output_path.is_file():
            raise RuntimeError(
                "Video output file was not created."
            )

        if output_path.stat().st_size == 0:
            raise RuntimeError(
                "Generated video file is empty."
            )

        update_job(
            job_id,
            status="done",
            video_url=f"/static/video/{output_path.name}",
            message="AI avatar video generated successfully."
        )

        print(f"[Wav2Lip] Video generated: {output_path}")

    except subprocess.TimeoutExpired:

        output_path.unlink(missing_ok=True)

        update_job(
            job_id,
            status="error",
            message="Video generation exceeded the time limit."
        )

    except Exception as e:

        output_path.unlink(missing_ok=True)

        print(f"[Wav2Lip] Error: {e}")

        update_job(
            job_id,
            status="error",
            message=str(e)
        )


def generate_avatar_video(
    audio_url: str,
    source_url: str = None,
    local_audio_path: str = None
) -> str:

    target_path = local_audio_path or audio_url

    if not target_path:
        raise ValueError("Audio path is missing.")

    audio_path = (
        BASE_DIR / target_path.lstrip("/")
    ).resolve()

    audio_dir = (
        BASE_DIR / "static" / "audio"
    ).resolve()

    if not audio_path.is_relative_to(audio_dir):
        raise ValueError("Invalid audio file location.")

    if not audio_path.is_file():
        raise FileNotFoundError("Audio file not found.")

    job_id = uuid.uuid4().hex

    output_path = VIDEO_DIR / f"avatar_{job_id}.mp4"

    with _job_lock:
        _jobs[job_id] = {
            "status": "processing",
            "video_url": None,
            "message": "Video generation queued."
        }

    _executor.submit(
        process_video,
        job_id,
        audio_path,
        output_path
    )

    return job_id


def check_video_status(job_id: str) -> dict:

    with _job_lock:

        if job_id not in _jobs:
            return {
                "status": "error",
                "video_url": None,
                "message": "Video job not found."
            }

        return _jobs[job_id].copy()