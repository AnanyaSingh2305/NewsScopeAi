
import os


class FakeNewsDetector:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = FakeNewsDetector()
        return cls._instance

    def __init__(self):
        self.model_path = "./models/fake_news_model"
        self.pipeline = None
        self._load_model()

    def _load_model(self):
        print("[System] Loading Fake News Pipeline...")

        try:
            from transformers import pipeline

            if os.path.exists(self.model_path):
                self.pipeline = pipeline(
                    "text-classification",
                    model=self.model_path,
                    tokenizer=self.model_path,
                    device=-1
                )
                print("[System] Custom trained model loaded.")

            else:
                self.pipeline = pipeline(
                    "text-classification",
                    model="hamzab/roberta-fake-news-classification",
                    device=-1
                )
                print("[System] Pretrained Fake News model loaded.")

        except Exception as e:
            print(f"Failed to load Fake News model: {e}")

    def _unverified(self):
        return {
            "label": "UNVERIFIED",
            "confidence": 0.0,
            "fake_probability": None,
            "real_probability": None
        }

    def analyze(self, text: str) -> dict:

        if self.pipeline is None:
            return self._unverified()

        if not isinstance(text, str) or not text.strip():
            return self._unverified()

        try:
            result = self.pipeline(
                text.strip(),
                truncation=True,
                max_length=512
            )[0]

            label_text = result["label"].strip().upper()
            confidence = float(result["score"])

            if label_text in ("FAKE", "FALSE"):
                final_label = "FAKE"
                fake_prob = confidence
                real_prob = 1.0 - confidence

            elif label_text in ("TRUE", "REAL"):
                final_label = "REAL"
                real_prob = confidence
                fake_prob = 1.0 - confidence

            else:
                return self._unverified()

            return {
                "label": final_label,
                "confidence": round(confidence, 3),
                "fake_probability": round(fake_prob, 3),
                "real_probability": round(real_prob, 3)
            }

        except Exception as e:
            print(f"FakeNews Inference Error: {e}")
            return self._unverified()
