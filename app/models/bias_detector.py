
import re


class BiasDetector:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = BiasDetector()
        return cls._instance

    def __init__(self):
        self.pipeline = None

        self.model_name = (
            "MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33"
        )

        self.political_threshold = 0.75
        self.nonpolitical_threshold = 0.80
        self.bias_threshold = 0.75
        self.minimum_margin = 0.20

        self._load_model()

    def _load_model(self):

        print("[Bias] Loading DeBERTa model...")

        try:
            from transformers import AutoTokenizer, pipeline

            tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                use_fast=False,
                model_max_length=512
            )

            self.pipeline = pipeline(
                "zero-shot-classification",
                model=self.model_name,
                tokenizer=tokenizer,
                device=-1
            )

            print("[Bias] DeBERTa loaded successfully.")

        except Exception as e:
            print(f"[Bias] Model loading failed: {e}")

    def get_bias_explanation(self, text, label):

        flag_words = [
            "extremist", "radical", "socialist",
            "communist", "fascist", "libtard",
            "snowflake", "woke", "destroy",
            "agenda", "propaganda"
        ]

        return sorted({
            word for word in flag_words
            if re.search(
                r"\b" + re.escape(word) + r"\b",
                text.lower()
            )
        })

    def _unverified(self, message):

        return {
            "bias_label": "UNVERIFIED",
            "confidence": None,
            "explanation": message,
            "bias_indicators": []
        }

    def analyze(self, text: str) -> dict:

        if self.pipeline is None:
            return self._unverified(
                "Political analysis model unavailable."
            )

        if not isinstance(text, str) or not text.strip():
            return self._unverified(
                "No valid text provided."
            )

        try:

            text = text.strip()

            # Stage 1: Topic classification

            topic_result = self.pipeline(
                text,
                candidate_labels=[
                    "politics",
                    "science and technology",
                    "sports",
                    "entertainment",
                    "health and medicine",
                    "business and economy"
                ],
                multi_label=True
            )

            topic_scores = dict(zip(
                topic_result["labels"],
                topic_result["scores"]
            ))

            political_score = topic_scores.get(
                "politics", 0.0
            )

            nonpolitical_score = max(
                score
                for label, score in topic_scores.items()
                if label != "politics"
            )

            if political_score < 0.20:

                if nonpolitical_score >= self.nonpolitical_threshold:

                    return {
                        "bias_label": "NON-POLITICAL",
                        "confidence": None,
                        "topic_confidence": round(
                            nonpolitical_score, 4
                        ),
                        "explanation": (
                            "The text appears to discuss "
                            "a nonpolitical topic."
                        ),
                        "bias_indicators": []
                    }

            if political_score < self.political_threshold:

                return self._unverified(
                    "Political relevance is uncertain."
                )

            # Stage 2: Political perspective

            bias_result = self.pipeline(
                text,
                candidate_labels=[
                    "left-wing political perspective",
                    "right-wing political perspective",
                    "neutral factual reporting"
                ],
                multi_label=False
            )

            best_label = bias_result["labels"][0]
            confidence = float(bias_result["scores"][0])
            second_score = float(bias_result["scores"][1])

            margin = confidence - second_score

            if (
                confidence < self.bias_threshold
                or margin < self.minimum_margin
            ):

                return self._unverified(
                    "Insufficient confidence to determine "
                    "political perspective."
                )

            label_mapping = {
                "left-wing political perspective": "LEFT",
                "right-wing political perspective": "RIGHT",
                "neutral factual reporting": "CENTER"
            }

            mapped_label = label_mapping[best_label]

            return {
                "bias_label": mapped_label,
                "confidence": round(confidence, 4),
                "explanation": (
                    f"Estimated political perspective: "
                    f"{mapped_label}. "
                    "This is a model assessment, "
                    "not proof of reporting bias."
                ),
                "bias_indicators": self.get_bias_explanation(
                    text, mapped_label
                )
            }

        except Exception as e:

            print(f"[Bias] Inference error: {e}")

            return self._unverified(
                "Error analyzing political perspective."
            )
