import re
import requests

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    pipeline
)

import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class FactChecker:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = FactChecker()
        return cls._instance

    def __init__(self):

        self.api_url = "https://en.wikipedia.org/w/api.php"

        self.headers = {
            "User-Agent": "NewsScopeAI/1.0 (Student research project)"
        }

        self.model_name = "cross-encoder/nli-deberta-v3-base"

        self.pipeline = None

        self.threshold = 0.90
        self.relevance_threshold = 0.50
        self.max_sentences = 5
        self.relevance_model_name = (
            "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )

        self.relevance_tokenizer = None
        self.relevance_model = None

        self.semantic_threshold = 0.50
        self.max_relevance_candidates = 20

    def _load_model(self):

        if self.pipeline is not None:
            return

        try:

            print("[Fact-Check] Loading DeBERTa model...")

            tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                use_fast=False
            )

            self.pipeline = pipeline(
                "text-classification",
                model=self.model_name,
                tokenizer=tokenizer,
                device=-1
            )

            print("[Fact-Check] DeBERTa loaded successfully.")

        except Exception as e:

            print(f"[Fact-Check] Model loading failed: {e}")

    def generate_search_queries(self, claim):

        claim = re.sub(r"\s+", " ", claim).strip()

        cleaned = re.sub(
            r"\b(confirmed that|reported that|announced that|"
            r"claimed that|stated that|according to)\b",
            " ",
            claim,
            flags=re.IGNORECASE
        )

        cleaned = re.sub(r"\s+", " ", cleaned).strip()

        queries = [
            claim[:300],
            cleaned[:300]
        ]

        return list(dict.fromkeys(
            query for query in queries if query
        ))

    def search_evidence(self, query):

        if not isinstance(query, str) or not query.strip():
            return []

        try:

            params = {
                "action": "query",
                "generator": "search",
                "gsrsearch": query.strip()[:300],
                "gsrlimit": 3,
                "prop": "extracts|info",
                "exintro": 1,
                "explaintext": 1,
                "exchars": 2000,
                "inprop": "url",
                "format": "json"
            }

            response = requests.get(
                self.api_url,
                params=params,
                headers=self.headers,
                timeout=15
            )

            response.raise_for_status()

            data = response.json()

            pages = data.get("query", {}).get("pages", {})

            evidence = []

            for page in sorted(
                pages.values(),
                key=lambda p: p.get("index", 999)
            ):

                extract = page.get("extract", "").strip()

                if extract:

                    evidence.append({
                        "title": page.get("title", ""),
                        "url": page.get("fullurl", ""),
                        "content": extract,
                        "source": "Wikipedia"
                    })

            return evidence

        except Exception as e:

            print(f"[Fact-Check] Evidence retrieval failed: {e}")

            return []

    def split_evidence(self, evidence):

        evidence = re.sub(r"\s+", " ", evidence).strip()

        sentences = re.split(
            r"(?<=[.!?])\s+",
            evidence
        )

        return [
            sentence.strip()
            for sentence in sentences
            if len(sentence.strip()) >= 30
            and sentence.strip().endswith((".", "!", "?"))
            and not sentence.strip().endswith(("...", "…"))
        ]

    def normalize_for_relevance(self, text):

        if not isinstance(text, str):
            return ""

        text = text.lower()

        text = re.sub(r"\s+", " ", text).strip()

        return text
    def _load_relevance_model(self):

        if self.relevance_model is not None:
            return True

        try:

            print("[Fact-Check] Loading semantic relevance model...")

            tokenizer = AutoTokenizer.from_pretrained(
                self.relevance_model_name
            )

            model = AutoModelForSequenceClassification.from_pretrained(
                self.relevance_model_name
            )

            model.to("cpu")
            model.eval()

            self.relevance_tokenizer = tokenizer
            self.relevance_model = model

            print("[Fact-Check] Semantic relevance model loaded.")

            return True

        except Exception as e:

            self.relevance_tokenizer = None
            self.relevance_model = None

            print(f"[Fact-Check] Semantic model loading failed: {e}")

            return False
    def score_semantic_relevance(self, claim, candidates):

        if not candidates:
            return []

        if not self._load_relevance_model():
            return []

        try:

            ranked = []
            batch_size = 4

            for start in range(0, len(candidates), batch_size):

                batch = candidates[start:start + batch_size]

                inputs = self.relevance_tokenizer(
                    [claim] * len(batch),
                    [item["text"] for item in batch],
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors="pt"
                )

                with torch.inference_mode():

                    outputs = self.relevance_model(**inputs)

                    scores = torch.sigmoid(
                        outputs.logits.squeeze(-1)
                    ).tolist()

                for candidate, score in zip(batch, scores):

                    ranked.append({
                        **candidate,
                        "semantic_score": round(float(score), 4)
                    })

            ranked.sort(
                key=lambda item: item["semantic_score"],
                reverse=True
            )

            return ranked

        except Exception as e:

            print(f"[Fact-Check] Semantic scoring failed: {e}")

            return []
    def rank_evidence(self, claim, candidates):

        if not candidates:
            return []

        try:

            documents = [
                self.normalize_for_relevance(claim)
            ]

            documents.extend(
                self.normalize_for_relevance(item["text"])
                for item in candidates
            )

            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                token_pattern=r"(?u)\b[\w]+(?:-[\w]+)*\b"
            )

            matrix = vectorizer.fit_transform(documents)

            scores = cosine_similarity(
                matrix[0:1],
                matrix[1:]
            ).flatten()

            ranked = []

            for candidate, score in zip(candidates, scores):

                ranked.append({
                    **candidate,
                    "lexical_score": round(float(score), 4)
                })

            ranked.sort(
                key=lambda item: item["lexical_score"],
                reverse=True
            )

            shortlisted = ranked[
                :self.max_relevance_candidates
            ]

            semantic_ranked = self.score_semantic_relevance(
                claim,
                shortlisted
            )

            if not semantic_ranked:

                print("[Fact-Check] Semantic ranking unavailable.")

                return []

            for item in semantic_ranked:

                item["relevance_score"] = item["semantic_score"]

            return semantic_ranked

        except Exception as e:

            print(f"[Fact-Check] Relevance ranking failed: {e}")

            return []
    
    def is_relevant_evidence(self, claim, evidence, score):

        if not isinstance(claim, str):
            return False

        if not isinstance(evidence, str):
            return False

        if not claim.strip() or not evidence.strip():
            return False

        return score >= self.relevance_threshold
    def compare_evidence(self, evidence, claim):

        if self.pipeline is None:

            return {
                "label": "unverified",
                "confidence": None
            }

        try:

            result = self.pipeline(
                {
                    "text": evidence,
                    "text_pair": claim
                },
                truncation="only_first",
                max_length=512
            )

            if isinstance(result, list):
                result = result[0]

            return {
                "label": result["label"].lower(),
                "confidence": round(float(result["score"]), 4)
            }

        except Exception as e:

            print(f"[Fact-Check] Comparison failed: {e}")

            return {
                "label": "unverified",
                "confidence": None
           }
    def extract_claims(self, text):

        if not isinstance(text, str) or not text.strip():
            return []

        text = re.sub(r"\s+", " ", text).strip()

        sentences = re.split(r"(?<=[.!?])\s+", text)

        claims = []
        seen = set()

        for sentence in sentences:

            sentence = sentence.strip()

            if not sentence:
                continue

            normalized = sentence.lower()

            if normalized not in seen:
                claims.append(sentence)
                seen.add(normalized)

        return claims
    def verify(self, text):

        claims = self.extract_claims(text)

        if not claims:
            return self.verify_single_claim(text)

        max_claims = 5
        selected_claims = claims[:max_claims]

        claim_results = []
        all_sources = {}

        for claim in selected_claims:

            result = self.verify_single_claim(claim)

            claim_results.append({
                "claim": claim,
                **result
            })

            for source in result.get("sources", []):

                url = source.get("url")

                if url and url not in all_sources:
                    all_sources[url] = source

        statuses = [
            item["verification_status"]
            for item in claim_results
        ]

        supported = statuses.count("SUPPORTED")
        contradicted = statuses.count("CONTRADICTED")
        conflicting = statuses.count("CONFLICTING")
        unverified = statuses.count("UNVERIFIED")

        confidence = None

        if supported > 0 and contradicted > 0:

            status = "MIXED"
            message = "The article contains both supported and contradicted claims."

        elif conflicting > 0:

            status = "CONFLICTING"
            message = "Some claims have conflicting evidence."

        elif contradicted > 0:

            status = "CONTRADICTED"
            message = "At least one claim is contradicted by evidence."

        elif supported == len(claims):

            status = "SUPPORTED"
            message = "All extracted claims are supported by evidence."

        else:

            status = "UNVERIFIED"
            message = "Insufficient evidence to verify all claims."

        if len(claims) == 1:
            confidence = claim_results[0].get("confidence")

        if len(claims) > max_claims:
            message += " Only the first five claims were checked."

        return {
            "verification_status": status,
            "confidence": confidence,
            "evidence_found": len(all_sources),
            "relevant_evidence_found": sum(
                1 for source in all_sources.values()
                if source.get("comparisons")
            ),
            "sources": list(all_sources.values()),
            "message": message,
            "total_claims": len(claims),
            "checked_claims": len(selected_claims),
            "unchecked_claims": len(claims) - len(selected_claims),
            "supported_claims": supported,
            "contradicted_claims": contradicted,
            "conflicting_claims": conflicting,
            "unverified_claims": unverified,
            "claims": claim_results
        }
    def verify_single_claim(self, text):

        if not isinstance(text, str) or not text.strip():

            return {
                "verification_status": "UNVERIFIED",
                "evidence_found": 0,
                "confidence": None,
                "sources": [],
                "message": "No valid claim provided."
            }

        text = text.strip()

        queries = self.generate_search_queries(text)

        evidence = []
        seen_urls = set()

        for query in queries:

            print(f"[Fact-Check] Searching: {query}")

            results = self.search_evidence(query)

            for source in results:

                url = source.get("url", "")

                if url and url not in seen_urls:

                    evidence.append(source)
                    seen_urls.add(url)

        if not evidence:

            return {
                "verification_status": "UNVERIFIED",
                "evidence_found": 0,
                "confidence": None,
                "sources": [],
                "message": "No relevant evidence retrieved."
            }

        self._load_model()

        if self.pipeline is None:

            return {
                "verification_status": "UNVERIFIED",
                "evidence_found": len(evidence),
                "confidence": None,
                "sources": evidence,
                "message": "Evidence comparison model unavailable."
            }

        supporting_scores = []
        contradicting_scores = []

        relevant_evidence_count = 0

        # Build a common collection for relevance scoring

        candidates = []

        for source_index, source in enumerate(evidence):

            candidates.append({
                "source_index": source_index,
                "text": source["content"],
                "comparison_type": "full_passage"
            })

            sentences = self.split_evidence(
                source["content"]
            )

            for sentence in sentences:

                candidates.append({
                    "source_index": source_index,
                    "text": sentence,
                    "comparison_type": "sentence"
                })

        # Rank all evidence using the same TF-IDF vocabulary

        ranked_candidates = self.rank_evidence(
            text,
            candidates
        )
        print("\n[Fact-Check] Top relevance matches:")

        for item in ranked_candidates[:10]:
            print(
                f"Score: {item['relevance_score']:.4f} | "
                f"Type: {item['comparison_type']} | "
                f"Evidence: {item['text'][:200]}"
            )

        for source_index, source in enumerate(evidence):

            source_candidates = [
                item for item in ranked_candidates
                if item["source_index"] == source_index
            ]

            relevant_passages = [
                item for item in source_candidates
                if item["comparison_type"] == "full_passage"
                and self.is_relevant_evidence(
                    text,
                    item["text"],
                    item["relevance_score"]
                )
            ]

            relevant_sentences = [
                item for item in source_candidates
                if item["comparison_type"] == "sentence"
                and self.is_relevant_evidence(
                    text,
                    item["text"],
                    item["relevance_score"]
                )
            ][:self.max_sentences]
            selected = relevant_passages + relevant_sentences

            source["relevance_score"] = max(
                (
                    item["relevance_score"]
                    for item in source_candidates
                ),
                default=0.0
            )

            source["relevant_sentences"] = len(
                relevant_sentences
            )

            source["comparisons"] = []

            source["matched_evidence"] = None

            if not selected:

                source["comparison"] = "unverified"
                source["confidence"] = None

                continue

            relevant_evidence_count += 1

            comparisons = []

            for candidate in selected:

                result = self.compare_evidence(
                    candidate["text"],
                    text
                )

                comparisons.append({
                    **result,
                    "evidence_text": candidate["text"],
                    "comparison_type": candidate["comparison_type"],
                    "relevance_score": candidate["relevance_score"]
                })

            source["comparisons"] = comparisons

            supporting = [
                item for item in comparisons
                if item["label"] == "entailment"
                and item["confidence"] is not None
                and item["confidence"] >= self.threshold
            ]

            contradicting = [
                item for item in comparisons
                if item["label"] == "contradiction"
                and item["confidence"] is not None
                and item["confidence"] >= self.threshold
            ]

            if supporting:

                supporting_scores.extend(
                    item["confidence"]
                    for item in supporting
                )

            if contradicting:

                contradicting_scores.extend(
                    item["confidence"]
                    for item in contradicting
                )

            if supporting and contradicting:

                source["comparison"] = "conflicting"
                source["confidence"] = None

            elif supporting:

                best = max(
                    supporting,
                    key=lambda item: (
                        item["relevance_score"],
                        item["confidence"]
                    )
                )

                source["comparison"] = "entailment"

                source["confidence"] = best["confidence"]

                source["matched_evidence"] = best["evidence_text"]

            elif contradicting:

                best = max(
                    contradicting,
                    key=lambda item: (
                        item["relevance_score"],
                        item["confidence"]
                    )
                )

                source["comparison"] = "contradiction"

                source["confidence"] = best["confidence"]

                source["matched_evidence"] = best["evidence_text"]

            else:

                source["comparison"] = "unverified"
                source["confidence"] = None

              
        # Determine overall verification status
        strong_support = []
        strong_contradiction = []

        for source in evidence:

            for item in source.get("comparisons", []):

                relevance = item.get("relevance_score", 0)
                confidence_score = item.get("confidence")

                if confidence_score is None:
                    continue

                if relevance < self.relevance_threshold:
                    continue

                if confidence_score < self.threshold:
                    continue

                weighted_score = relevance * confidence_score

                assessment = {
                    **item,
                    "weighted_score": weighted_score
                }

                if item["label"] == "entailment":
                    strong_support.append(assessment)

                elif item["label"] == "contradiction":
                    strong_contradiction.append(assessment)

        best_support = max(
            strong_support,
            key=lambda x: x["weighted_score"],
            default=None
        )

        best_contradiction = max(
            strong_contradiction,
            key=lambda x: x["weighted_score"],
            default=None
        )

        if best_support and best_contradiction:

            support_score = best_support["weighted_score"]
            contradiction_score = best_contradiction["weighted_score"]

            if support_score >= contradiction_score * 1.5:

                status = "SUPPORTED"
                confidence = best_support["confidence"]
                message = "Relevant evidence supports the claim."

            elif contradiction_score >= support_score * 1.5:

                status = "CONTRADICTED"
                confidence = best_contradiction["confidence"]
                message = "Relevant evidence contradicts the claim."

            else:

                status = "CONFLICTING"
                confidence = None
                message = "Relevant evidence contains conflicting assessments."

        elif best_support:

            status = "SUPPORTED"
            confidence = best_support["confidence"]
            message = "Relevant evidence supports the claim."

        elif best_contradiction:

            status = "CONTRADICTED"
            confidence = best_contradiction["confidence"]
            message = "Relevant evidence contradicts the claim."

        else:

            status = "UNVERIFIED"
            confidence = None
            message = "Insufficient relevant evidence to establish the claim."

        return {
            "verification_status": status,
            "evidence_found": len(evidence),
            "relevant_evidence_found": relevant_evidence_count,
            "confidence": confidence,
            "sources": evidence,
            "message": message
        }