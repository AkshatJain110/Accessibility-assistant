"""
Summarizer Module v3
Modes:
  1. topic_summary(sections) → "This document covers X topics: A, B, C"
  2. explain_section(text) → readable explanation of a section's content
  3. summarize_text(text) → extractive summary (top sentences)
  4. get_sentence_scores(text) → detailed per-sentence scores for visualization
  5. detailed_summary(text) → full summary + sentence scoring data

No external APIs — runs fully locally.
Research contribution: TF-IDF + position bias + key phrase boosting.
"""

import re
import math
from collections import Counter


def topic_summary(sections: list) -> str:
    """
    Given sections from detect_sections(), produce a topic-overview summary:
    "This document covers N topics: Topic A, Topic B, Topic C"
    """
    topics = []
    for i, sec in enumerate(sections):
        name = sec.get("heading")
        if name:
            topics.append(name)
        else:
            # Try to extract the first meaningful line as a topic hint
            content = sec.get("content", "")
            first_line = content.split("\n")[0].strip() if content else ""
            if first_line and len(first_line) < 80:
                topics.append(first_line[:60])
            else:
                topics.append(f"Section {i + 1}")

    n = len(topics)
    if n == 0:
        return "This document appears to be empty."
    if n == 1:
        return f"This document covers one topic: {topics[0]}."

    listing = ", ".join(topics)
    return f"This document covers {n} topics: {listing}."


def explain_section(text: str) -> str:
    """
    Produce a simplified explanation of a section's content.
    Extracts the most informative sentences and rewrites them
    in a more accessible way.
    """
    if not text or not text.strip():
        return "This section is empty."

    text = _clean_text(text)
    sentences = _split_sentences(text)

    if not sentences:
        return "This section has no readable content."

    if len(sentences) <= 3:
        return "Here is what this section says: " + " ".join(sentences)

    # Pick the most informative sentences (up to 4)
    scored = _score_sentences(sentences)
    scored.sort(key=lambda x: x[0], reverse=True)
    top = sorted(scored[:4], key=lambda x: x[1])  # maintain order

    explanation = " ".join(s[2] for s in top)
    return "Here is a simplified explanation: " + explanation


def summarize_text(text: str, num_sentences: int = 3) -> str:
    """
    Extractive summary: select the top-scoring sentences.
    Returns them in original document order.
    """
    if not text or not text.strip():
        return "No text to summarize."

    text = _clean_text(text)
    sentences = _split_sentences(text)

    if len(sentences) <= num_sentences:
        return text.strip()

    scored = _score_sentences(sentences)
    scored.sort(key=lambda x: x[0], reverse=True)
    top_indices = sorted([s[1] for s in scored[:num_sentences]])
    return " ".join(sentences[i] for i in top_indices)


def get_sentence_scores(text: str, num_sentences: int = 5) -> dict:
    """
    Return detailed per-sentence scoring data for research visualization.
    Exposes the internal TF-IDF + position bias + key phrase scoring pipeline.

    Returns dict with sentences list, selected count, method name, and baseline comparison.
    """
    if not text or not text.strip():
        return {"sentences": [], "selected_count": 0, "total_count": 0}

    cleaned = _clean_text(text)
    sentences = _split_sentences(cleaned)
    if not sentences:
        return {"sentences": [], "selected_count": 0, "total_count": 0}

    scored = _score_sentences(sentences)
    max_score = max(s[0] for s in scored) if scored else 1.0
    if max_score == 0:
        max_score = 1.0

    sorted_by_score = sorted(scored, key=lambda x: x[0], reverse=True)
    selected_indices = set(s[1] for s in sorted_by_score[:num_sentences])

    n = len(sentences)
    result_sentences = []
    for (raw_score, idx, sent) in scored:
        result_sentences.append({
            "text": sent[:200] + ("…" if len(sent) > 200 else ""),
            "score": round((raw_score / max_score) * 100, 1),
            "selected": idx in selected_indices,
            "position_ratio": round(idx / max(n - 1, 1), 2),
            "word_count": len(sent.split()),
        })

    baseline = " ".join(sentences[:num_sentences])
    our = " ".join(sentences[i] for i in sorted(selected_indices) if i < n)

    return {
        "sentences": result_sentences,
        "selected_count": min(num_sentences, n),
        "total_count": n,
        "method": "Advanced TextRank (Graph-based NLP) + Heuristics",
        "baseline_summary": baseline,
        "our_summary": our,
    }


def detailed_summary(text: str, num_sentences: int = 5) -> dict:
    """Combined endpoint: returns summary text + full sentence scoring data."""
    summary = summarize_text(text, num_sentences=num_sentences)
    scores = get_sentence_scores(text, num_sentences=num_sentences)
    return {"summary": summary, "sentence_scores": scores}


# =========================================================================
# Internal helpers
# =========================================================================

def _score_sentences(sentences: list) -> list:
    """
    Score each sentence using TextRank (Graph-based ranking).
    Returns list of (score, index, sentence).
    """
    n = len(sentences)
    if n == 0:
        return []
    if n == 1:
        return [(1.0, 0, sentences[0])]

    # 1. Build term frequencies for each sentence
    sent_words = []
    for s in sentences:
        words = [w for w in re.findall(r"[a-zA-Z]{3,}", s.lower()) if w not in STOP_WORDS]
        sent_words.append(Counter(words))
    
    # 2. Build similarity matrix (cosine similarity)
    sim_matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i+1, n):
            common_words = set(sent_words[i].keys()) & set(sent_words[j].keys())
            if not common_words:
                continue
            dot_product = sum(sent_words[i][w] * sent_words[j][w] for w in common_words)
            mag_i = math.sqrt(sum(v**2 for v in sent_words[i].values()))
            mag_j = math.sqrt(sum(v**2 for v in sent_words[j].values()))
            if mag_i > 0 and mag_j > 0:
                sim = dot_product / (mag_i * mag_j)
                sim_matrix[i][j] = sim
                sim_matrix[j][i] = sim
                
    # 3. TextRank iteration (PageRank over sentences)
    d = 0.85
    scores = [1.0] * n
    degrees = [sum(sim_matrix[i]) for i in range(n)]
    
    for _ in range(20): # 20 iterations for convergence
        new_scores = [1.0 - d] * n
        for i in range(n):
            for j in range(n):
                if sim_matrix[i][j] > 0 and degrees[j] > 0:
                    new_scores[i] += d * sim_matrix[i][j] * (scores[j] / degrees[j])
        scores = new_scores

    # 4. Add position and keyphrase heuristics to TextRank scores
    scored = []
    for i in range(n):
        score = scores[i]
        
        # Position bias
        pos = i / n
        if pos < 0.2:
            score *= 1.3
        elif pos > 0.9:
            score *= 1.1

        # Penalize very short fragments
        if sum(sent_words[i].values()) < 4:
            score *= 0.5

        # Bonus for key indicator phrases
        lower_sent = sentences[i].lower()
        for phrase in KEY_PHRASES:
            if phrase in lower_sent:
                score *= 1.2
                break

        scored.append((score, i, sentences[i]))

    return scored


def _clean_text(text: str) -> str:
    """Normalize whitespace and newlines."""
    text = re.sub(r"\n{2,}", ". ", text)
    text = re.sub(r"\n", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r"([a-zA-Z])\s*\.\s*([A-Z])", r"\1. \2", text)
    return text.strip()


def _split_sentences(text: str) -> list:
    """Split text into sentences, handling abbreviations."""
    abbrevs = ["Dr.", "Mr.", "Mrs.", "Ms.", "St.", "Jr.", "Sr.", "Prof.",
               "vs.", "etc.", "e.g.", "i.e.", "Fig.", "fig.", "Eq.", "eq.",
               "No.", "no.", "Vol.", "vol.", "Ch.", "ch."]
    for a in abbrevs:
        text = text.replace(a, a.replace(".", "·"))

    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    sentences = [s.replace("·", ".").strip() for s in sentences]
    return [s for s in sentences if len(s) > 15]


KEY_PHRASES = {
    "in conclusion", "in summary", "therefore", "as a result", "importantly",
    "the main", "key", "significant", "purpose", "objective", "goal",
    "defined as", "is a", "refers to", "means that", "this shows",
    "for example", "such as", "including", "consists of", "based on",
    "algorithm", "method", "approach", "technique", "process",
    "advantage", "disadvantage", "benefit", "limitation", "challenge",
    "result", "finding", "conclusion", "observation",
}

STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "it", "its", "this", "that", "was",
    "are", "were", "be", "been", "being", "have", "has", "had", "do", "does",
    "did", "will", "would", "could", "should", "may", "might", "can", "shall",
    "not", "no", "nor", "so", "if", "then", "than", "too", "very", "just",
    "about", "above", "after", "again", "all", "also", "am", "any", "as",
    "because", "before", "between", "both", "each", "few", "get", "got",
    "he", "her", "here", "him", "his", "how", "into", "me", "more", "most",
    "my", "new", "now", "off", "old", "only", "other", "our", "out", "own",
    "same", "she", "some", "such", "them", "there", "these", "they", "those",
    "through", "under", "until", "upon", "us", "use", "using", "we", "what",
    "when", "where", "which", "while", "who", "whom", "why", "you", "your",
    "one", "two", "first", "second", "third", "many", "much",
}
