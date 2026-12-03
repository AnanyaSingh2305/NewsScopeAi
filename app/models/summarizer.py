
import re
from difflib import SequenceMatcher


class Summarizer:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = Summarizer()
        return cls._instance

    def __init__(self):
        self.pipeline = None
        self.model_name = "sshleifer/distilbart-cnn-12-6"
        self._load_local_model()

    def _load_local_model(self):
        print("[Summary] Loading DistilBART model...")

        try:
            from transformers import pipeline

            self.pipeline = pipeline(
                "summarization",
                model=self.model_name,
                device=-1
            )

            print("[Summary] DistilBART loaded successfully.")

        except Exception as e:
            print(f"[Summary] Model loading failed: {e}")

    def _clean_text(self, text):
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\s+([,.!?;:])', r'\1', text)
        return text.strip()

    def _split_sentences(self, text):
        return [
            sentence.strip()
            for sentence in re.split(
                r'(?<=[.!?])\s+(?=[A-Z])',
                text.strip()
            )
            if sentence.strip()
        ]

    def _normalize_sentence(self, sentence):
        return re.sub(
            r'[^\w\s]',
            '',
            sentence.lower()
        ).strip()

    def _remove_duplicates(self, sentences):
        unique_sentences = []
        normalized_sentences = []

        for sentence in sentences:
            sentence = self._clean_text(sentence)
            normalized = self._normalize_sentence(sentence)

            if not normalized:
                continue

            duplicate = False

            for existing in normalized_sentences:

                if normalized == existing:
                    duplicate = True
                    break

                # Preserve sentences with different numbers
                if re.findall(r'\d+', normalized) != re.findall(
                    r'\d+', existing
                ):
                    continue

                # Preserve potentially contrasting statements
                negations = r'\b(not|no|never|without|cannot)\b'

                if re.findall(negations, normalized) != re.findall(
                    negations, existing
                ):
                    continue

                similarity = SequenceMatcher(
                    None,
                    normalized,
                    existing
                ).ratio()

                if similarity >= 0.88:
                    duplicate = True
                    break

            if not duplicate:
                unique_sentences.append(sentence)
                normalized_sentences.append(normalized)

        return unique_sentences

    def _fallback_summary(self, text):
        sentences = self._split_sentences(text)
        sentences = self._remove_duplicates(sentences)
        return " ".join(sentences[:3])

    def _local_summarize(self, text):

        if not self.pipeline:
            return self._fallback_summary(text)

        try:
            tokenizer = self.pipeline.tokenizer

            tokens = tokenizer.encode(
                text,
                add_special_tokens=False,
                truncation=False,
                verbose=False
            )

            chunk_size = 900

            chunks = [
                tokens[i:i + chunk_size]
                for i in range(0, len(tokens), chunk_size)
            ]

            summaries = []

            for chunk in chunks:

                chunk_text = tokenizer.decode(
                    chunk,
                    skip_special_tokens=True
                ).strip()

                if len(chunk_text.split()) <= 50:
                    summaries.append(chunk_text)
                    continue

                max_len = min(
                    150,
                    max(25, int(len(chunk) * 0.45))
                )

                min_len = max(10, int(max_len * 0.3))

                result = self.pipeline(
                    chunk_text,
                    max_length=max_len,
                    min_length=min_len,
                    do_sample=False,
                    num_beams=4,
                    no_repeat_ngram_size=3,
                    repetition_penalty=1.2,
                    truncation=True
                )

                summary = self._clean_text(
                    result[0]["summary_text"]
                )

                if (
                    not summary
                    or summary[-1] not in ".!?"
                    or len(summary.split()) >= len(chunk_text.split())
                ):
                    summary = self._fallback_summary(chunk_text)

                summaries.append(summary)

            combined_summary = self._clean_text(
                " ".join(summaries)
            )

            sentences = self._split_sentences(combined_summary)
            sentences = self._remove_duplicates(sentences)

            return " ".join(sentences).strip()

        except Exception as e:
            print(f"[Summary] Inference failed: {e}")
            return self._fallback_summary(text)

    def summarize(self, text: str) -> dict:

        if not isinstance(text, str):
            text = ""

        text = text.strip()
        original_words = len(text.split())

        if not text:
            summary = ""
            bullets = []

        elif text.endswith("?") and original_words < 30:

            message = "Please provide a news article or paragraph to summarize."

            return {
                "summary": message,
                "bullets": [message],
                "word_count_original": original_words,
                "word_count_summary": 0,
                "compression_ratio": 0.0
            }

        elif original_words <= 50:
            summary = text
            bullets = [text]

        else:
            summary = self._local_summarize(text)

            if not summary or len(summary.split()) >= original_words:
                summary = text

            bullets = self._split_sentences(summary)

            if not bullets:
                bullets = [summary]

        summary_words = len(summary.split())

        ratio = (
            (1 - summary_words / original_words) * 100
            if original_words > 0
            else 0.0
        )

        return {
            "summary": summary,
            "bullets": bullets,
            "word_count_original": original_words,
            "word_count_summary": summary_words,
            "compression_ratio": round(max(0.0, ratio), 2)
        }
