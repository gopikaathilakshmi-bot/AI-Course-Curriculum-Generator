"""NLP processing utilities powered by NLTK for curriculum generation and analysis.

Provides keyword/keyphrase extraction, semantic category similarity matching,
topic deduplication, objective-to-topic synthesis, and readability/diversity metrics.
Includes deterministic pure-Python fallbacks so the module remains operational even
if optional NLTK corpora are unavailable offline.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Sequence, Tuple

import nltk

# Custom academic/filler stopwords that add noise to curriculum topic extraction
ACADEMIC_STOPWORDS = {
    "able",
    "academic",
    "advanced",
    "also",
    "apply",
    "basics",
    "beginner",
    "build",
    "concepts",
    "course",
    "create",
    "demonstrate",
    "develop",
    "effective",
    "enable",
    "end",
    "essential",
    "fundamentals",
    "gain",
    "hands",
    "help",
    "implement",
    "industry",
    "intermediate",
    "intro",
    "introduction",
    "knowledge",
    "learn",
    "learner",
    "learners",
    "learning",
    "master",
    "module",
    "modules",
    "objective",
    "objectives",
    "overview",
    "practical",
    "principles",
    "problems",
    "real",
    "skills",
    "solve",
    "student",
    "students",
    "study",
    "techniques",
    "understand",
    "understanding",
    "use",
    "using",
    "work",
    "world",
}

FALLBACK_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "can", "could", "did", "do", "does", "doing",
    "down", "during", "each", "few", "for", "from", "further", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his", "how",
    "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me", "more",
    "most", "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once",
    "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same",
    "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs",
    "them", "themselves", "then", "there", "these", "they", "this", "those", "through",
    "to", "too", "under", "until", "up", "very", "was", "we", "were", "what", "when",
    "where", "which", "while", "who", "whom", "why", "will", "with", "would", "you",
    "your", "yours", "yourself", "yourselves",
}


class NLPProcessor:
    """NLTK-backed text processor for extracting concepts, ranking topics, and analyzing curricula."""

    def __init__(self) -> None:
        self._stopwords = self._load_stopwords()
        self._lemmatizer = self._load_lemmatizer()

    @staticmethod
    def _load_stopwords() -> set[str]:
        """Load English stopwords from NLTK with an offline fallback."""
        try:
            from nltk.corpus import stopwords

            sw = set(stopwords.words("english"))
        except LookupError:
            sw = set(FALLBACK_STOPWORDS)
        return sw | ACADEMIC_STOPWORDS

    @staticmethod
    def _load_lemmatizer():
        """Initialize WordNetLemmatizer if wordnet corpus is present."""
        try:
            nltk.data.find("corpora/wordnet")
            from nltk.stem import WordNetLemmatizer

            lem = WordNetLemmatizer()
            lem.lemmatize("testing")
            return lem
        except LookupError:
            return None

    def tokenize(self, text: str) -> List[str]:
        """Tokenize text into lowercase alphanumeric/technical tokens using NLTK."""
        if not text or not text.strip():
            return []
        try:
            tokens = nltk.word_tokenize(text.lower())
        except LookupError:
            tokens = re.findall(r"[a-zA-Z0-9\+\#\-/\.]+", text.lower())
        cleaned: List[str] = []
        for tok in tokens:
            tok = tok.strip(".,;:!?\"'()[]{}")
            if len(tok) >= 2 and any(ch.isalnum() for ch in tok):
                cleaned.append(tok)
        return cleaned

    def sent_tokenize(self, text: str) -> List[str]:
        """Split text into sentences with NLTK and regex fallback."""
        if not text or not text.strip():
            return []
        try:
            sents = nltk.sent_tokenize(text.strip())
        except LookupError:
            sents = [s.strip() for s in re.split(r"[.!?\n]+", text) if s.strip()]
        return [s.strip() for s in sents if s.strip()]

    def lemmatize(self, token: str) -> str:
        """Lemmatize a token while preserving short technical acronyms."""
        if len(token) <= 3 or token.isupper():
            return token.lower()
        if self._lemmatizer is not None:
            try:
                return self._lemmatizer.lemmatize(token.lower())
            except LookupError:
                pass
        # Lightweight suffix fallback
        lowered = token.lower()
        if lowered.endswith("ies") and len(lowered) > 4:
            return lowered[:-3] + "y"
        if lowered.endswith("s") and not lowered.endswith("ss") and len(lowered) > 4:
            return lowered[:-1]
        return lowered

    def pos_tag_tokens(self, tokens: Sequence[str]) -> List[Tuple[str, str]]:
        """Tag tokens with parts of speech using NLTK or a lightweight heuristic."""
        if not tokens:
            return []
        try:
            return nltk.pos_tag(list(tokens))
        except LookupError:
            return [(t, "NN") for t in tokens]

    def extract_keywords(self, text: str, top_n: int = 12) -> List[str]:
        """Extract ranked technical keywords and bigrams from user-provided text."""
        if not text or not text.strip():
            return []

        raw_tokens = self.tokenize(text)
        tagged = self.pos_tag_tokens(raw_tokens)

        unigrams: Counter[str] = Counter()
        bigrams: Counter[str] = Counter()

        filtered_seq: List[str] = []
        for token, tag in tagged:
            if token in self._stopwords or token.isdigit():
                filtered_seq.append("")
                continue
            lemma = self.lemmatize(token)
            if lemma in self._stopwords:
                filtered_seq.append("")
                continue
            weight = 2 if tag.startswith(("NN", "JJ")) else 1
            unigrams[token] += weight
            filtered_seq.append(token)

        for i in range(len(filtered_seq) - 1):
            w1, w2 = filtered_seq[i], filtered_seq[i + 1]
            if w1 and w2 and w1 != w2:
                bigrams[f"{w1} {w2}"] += 2

        # Prefer meaningful bigrams first, then top unigrams not already covered
        selected: List[str] = []
        seen_norms: set[str] = set()

        for phrase, score in bigrams.most_common(top_n):
            if score >= 2 and phrase not in seen_norms:
                selected.append(self._smart_title(phrase))
                seen_norms.add(phrase)
            if len(selected) >= max(3, top_n // 2):
                break

        for word, _ in unigrams.most_common(top_n * 2):
            norm = self.lemmatize(word)
            if norm in seen_norms:
                continue
            # Avoid adding single words if already featured prominently in a selected bigram
            if any(word in p.lower().split() for p in selected) and len(selected) >= 3:
                continue
            selected.append(self._smart_title(word))
            seen_norms.add(norm)
            if len(selected) >= top_n:
                break

        return selected[:top_n]

    def extract_objective_clauses(self, learning_objectives: str) -> List[str]:
        """Parse multi-line or comma/semicolon-separated learning objectives into clean phrases."""
        if not learning_objectives or not learning_objectives.strip():
            return []
        raw_parts = re.split(r"[\n;•]+", learning_objectives)
        clauses: List[str] = []
        for part in raw_parts:
            cleaned = re.sub(r"^[\-\*\d\.\)\s]+", "", part).strip()
            if len(cleaned) >= 4:
                clauses.append(cleaned)
        # If single long sentence with commas, split carefully
        if len(clauses) == 1 and "," in clauses[0] and len(clauses[0]) > 60:
            subparts = [p.strip() for p in clauses[0].split(",") if len(p.strip()) >= 6]
            if len(subparts) > 1:
                clauses = subparts
        return clauses

    def compute_cosine_similarity(self, text_a: str, text_b: str) -> float:
        """Compute TF-cosine similarity between two texts using lemmatized tokens."""
        tokens_a = [
            self.lemmatize(t)
            for t in self.tokenize(text_a)
            if t not in self._stopwords
        ]
        tokens_b = [
            self.lemmatize(t)
            for t in self.tokenize(text_b)
            if t not in self._stopwords
        ]
        if not tokens_a or not tokens_b:
            return 0.0

        counts_a = Counter(tokens_a)
        counts_b = Counter(tokens_b)
        vocab = set(counts_a) & set(counts_b)
        dot = sum(counts_a[w] * counts_b[w] for w in vocab)
        norm_a = math.sqrt(sum(v * v for v in counts_a.values()))
        norm_b = math.sqrt(sum(v * v for v in counts_b.values()))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    def rank_best_category(
        self, query_text: str, category_keywords: Dict[str, List[str]]
    ) -> Tuple[str, float]:
        """Find the closest non-custom category for a Custom Course using cosine similarity."""
        best_cat = "Custom Course"
        best_score = 0.0
        for category, keywords in category_keywords.items():
            if category == "Custom Course":
                continue
            ref_text = f"{category} " + " ".join(keywords)
            score = self.compute_cosine_similarity(query_text, ref_text)
            if score > best_score:
                best_score = score
                best_cat = category
        return best_cat, round(best_score, 4)

    def deduplicate_topics(
        self, topics: Iterable[str], similarity_threshold: float = 0.72
    ) -> List[str]:
        """Remove empty, exact-duplicate, or near-duplicate topic strings."""
        unique: List[str] = []
        seen_exact: set[str] = set()

        for topic in topics:
            cleaned = re.sub(r"\s+", " ", (topic or "").strip())
            if not cleaned:
                continue
            lowered = cleaned.lower()
            if lowered in seen_exact:
                continue
            if any(
                self.compute_cosine_similarity(cleaned, existing) >= similarity_threshold
                for existing in unique
            ):
                continue
            seen_exact.add(lowered)
            unique.append(cleaned)
        return unique

    def analyze_curriculum_text(self, texts: Sequence[str]) -> Dict[str, float | int]:
        """Compute lexical richness and concept density metrics across generated curriculum text."""
        joined = " ".join(t for t in texts if t)
        tokens = [
            self.lemmatize(t)
            for t in self.tokenize(joined)
            if t not in self._stopwords
        ]
        if not tokens:
            return {
                "total_content_tokens": 0,
                "unique_concepts": 0,
                "lexical_diversity": 0.0,
            }
        unique_count = len(set(tokens))
        return {
            "total_content_tokens": len(tokens),
            "unique_concepts": unique_count,
            "lexical_diversity": round(unique_count / len(tokens), 3),
        }

    @staticmethod
    def _smart_title(phrase: str) -> str:
        """Capitalize phrases nicely while keeping common acronyms uppercase."""
        acronyms = {
            "ai", "ml", "nlp", "api", "apis", "sql", "nosql", "rest", "http", "https",
            "html", "css", "js", "oop", "eda", "ci", "cd", "ci/cd", "etl", "aws",
            "gcp", "iam", "vpc", "jwt", "owasp", "siem", "soc", "iot", "llm", "rag",
            "ui", "ux", "pdf", "json", "csv", "git", "cli", "ide", "acid", "mvcc",
        }
        words = phrase.split()
        formatted = []
        for w in words:
            if w.lower() in acronyms:
                formatted.append(w.upper())
            else:
                formatted.append(w.capitalize())
        return " ".join(formatted)
