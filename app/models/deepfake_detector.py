
from pathlib import Path
import cv2
from PIL import Image, ImageOps


class DeepfakeDetector:

    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):

        self.model_name = "dima806/deepfake_vs_real_image_detection"
        self.pipeline = None

        self.threshold = 0.85
        self.face_threshold = 0.60

        self.face_model_path = (
            Path(__file__).resolve().parent
            / "face_detection_yunet_2023mar.onnx"
        )

    def _load_model(self):

        if self.pipeline is not None:
            return

        try:
            from transformers import pipeline

            print("[Deepfake] Loading ViT model...")

            self.pipeline = pipeline(
                "image-classification",
                model=self.model_name,
                device=-1
            )

            print("[Deepfake] ViT model loaded successfully.")

        except Exception as e:
            print(f"[Deepfake] Model loading failed: {e}")

    def _unverified(self, message, faces=0):

        return {
            "is_fake": None,
            "confidence": None,
            "label": "UNVERIFIED",
            "faces_detected": faces,
            "artifacts_detected": None,
            "message": message
        }

    def analyze_image(self, image_path):

        try:

            if not self.face_model_path.is_file():
                return self._unverified(
                    "YuNet face detection model unavailable."
                )

            with Image.open(image_path) as original:
                image = ImageOps.exif_transpose(original)
                image = image.convert("RGB")
                image.thumbnail((1280, 1280))

            import numpy as np

            cv_image = cv2.cvtColor(
                np.array(image),
                cv2.COLOR_RGB2BGR
            )

            height, width = cv_image.shape[:2]

            detector = cv2.FaceDetectorYN.create(
                str(self.face_model_path),
                "",
                (width, height),
                self.face_threshold,
                0.3,
                5000
            )

            _, faces = detector.detect(cv_image)

            face_count = 0 if faces is None else len(faces)

            if face_count == 0:
                return self._unverified(
                    "No suitable face detected in the image."
                )

            self._load_model()

            if self.pipeline is None:
                return self._unverified(
                    "Deepfake classification model unavailable.",
                    face_count
                )

            # Classify the complete image instead of cropped faces.
            predictions = self.pipeline(image)

            scores = {
                item["label"].upper(): float(item["score"])
                for item in predictions
            }

            if "FAKE" not in scores or "REAL" not in scores:
                return self._unverified(
                    "Unexpected model classification labels.",
                    face_count
                )

            fake_score = scores["FAKE"]
            real_score = scores["REAL"]

            if fake_score >= self.threshold:
                label = "POTENTIAL DEEPFAKE"
                is_fake = True
                confidence = fake_score

            elif real_score >= self.threshold:
                label = "LIKELY REAL"
                is_fake = False
                confidence = real_score

            else:
                return self._unverified(
                    "Insufficient confidence to classify the image.",
                    face_count
                )

            return {
                "is_fake": is_fake,
                "confidence": round(confidence * 100, 2),
                "label": label,
                "faces_detected": face_count,
                "fake_probability": round(fake_score, 4),
                "real_probability": round(real_score, 4),
                "artifacts_detected": None,
                "message": (
                    "AI-based image authenticity assessment. "
                    "This prediction is not proof of authenticity."
                )
            }

        except Exception as e:

            print(f"[Deepfake] Analysis failed: {e}")

            return self._unverified(
                "Deepfake analysis could not be completed."
            )
