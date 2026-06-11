"""
Document Q&A Module
Answers natural language questions about uploaded documents.
No external API — fully local, keyword + sentence extraction.
"""

import re
from summarizer import summarize_text, _score_sentences, _clean_text, _split_sentences


def answer_question(question: str, text: str, doc_type: str, named_sections: dict) -> str:
    """Answer a natural language question. Returns a voice-ready string."""
    if not text:
        return "No document is loaded. Please upload a document first."

    q = question.lower().strip()

    if _has(q, ["what is this", "what is this about", "what kind", "what type",
                 "document about", "what does this", "what is it about", "about"]):
        return _about(doc_type, named_sections, text)

    if _has(q, ["key point", "main point", "important point", "highlight",
                 "key takeaway", "key info", "summary"]):
        return _key_points(text)

    if _has(q, ["who wrote", "who sent", "author", "who is this from",
                 "sender", "who made", "written by"]):
        return _author(doc_type, named_sections, text)

    if _has(q, ["who is this for", "recipient", "addressed to",
                 "for whom", "who should read", "who is it for"]):
        return _recipient(doc_type, named_sections, text)

    if _has(q, ["most important", "main section", "important section"]):
        return _most_important(named_sections)

    return _keyword_search(q, text)


# ---------------------------------------------------------------------------
# Answer generators
# ---------------------------------------------------------------------------

def _about(doc_type: str, named_sections: dict, text: str) -> str:
    labels = {
        "resume": "a resume or curriculum vitae",
        "form":   "a form or application",
        "letter": "a letter or official correspondence",
        "study":  "study material or an academic document",
        "general":"a general document",
    }
    label = labels.get(doc_type, "a document")

    if doc_type == "resume":
        parts = [f"This is {label}."]
        if "objective" in named_sections:
            parts.append(named_sections["objective"][:150])
        elif "skills" in named_sections:
            parts.append("It highlights skills including: " + named_sections["skills"][:100])
        return " ".join(parts)

    if doc_type == "letter":
        parts = [f"This is {label}."]
        if "sender" in named_sections:
            parts.append(f"Written by {named_sections['sender']}.")
        if "recipient" in named_sections:
            parts.append(f"Addressed to {named_sections['recipient']}.")
        if "subject" in named_sections:
            parts.append(f"Subject: {named_sections['subject']}.")
        if len(parts) == 1:
            parts.append(summarize_text(text, 2))
        return " ".join(parts)

    if doc_type == "form":
        fields = list(named_sections.values())[:4]
        if fields:
            return f"This is a form containing fields: {', '.join(str(f) for f in fields)}."
        return "This is a form or application document."

    return f"This is {label}. " + summarize_text(text, 2)


def _key_points(text: str) -> str:
    clean = _clean_text(text)
    sentences = _split_sentences(clean)
    if not sentences:
        return "I could not find key points in this document."
    if len(sentences) <= 3:
        return "The key points are: " + " ".join(sentences)
    scored = _score_sentences(sentences)
    scored.sort(key=lambda x: x[0], reverse=True)
    top = sorted(scored[:3], key=lambda x: x[1])
    return "Here are the key points. " + " ".join(s[2] for s in top)


def _author(doc_type: str, named_sections: dict, text: str) -> str:
    if doc_type == "letter" and "sender" in named_sections:
        return f"This letter was written by {named_sections['sender']}."
    if doc_type == "resume":
        for line in text.split('\n')[:6]:
            line = line.strip()
            if line and len(line) < 60 and re.match(r'^[A-Z][a-zA-Z]+(?: [A-Z][a-zA-Z]+)+$', line):
                return f"This resume belongs to {line}."
        return "I could not clearly identify the name from this resume."
    m = re.search(r'(?:written by|author|by|from)\s*:?\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)', text)
    if m:
        return f"This document was written by {m.group(1)}."
    return "I could not identify the author of this document."


def _recipient(doc_type: str, named_sections: dict, text: str) -> str:
    if doc_type == "letter" and "recipient" in named_sections:
        return f"This letter is addressed to {named_sections['recipient']}."
    m = re.search(r'Dear\s+([^,\n]+)', text, re.IGNORECASE)
    if m:
        return f"This document is addressed to {m.group(1).strip()}."
    m = re.search(r'To\s*:\s*([^\n]+)', text, re.IGNORECASE)
    if m:
        return f"This document is addressed to {m.group(1).strip()}."
    return "I could not identify the recipient from this document."


def _most_important(named_sections: dict) -> str:
    if not named_sections:
        return "I could not identify specific sections in this document."
    best = max(named_sections, key=lambda k: len(named_sections[k]))
    preview = named_sections[best][:150]
    return f"The most substantial section is '{best}'. It contains: {preview}."


def _keyword_search(question: str, text: str) -> str:
    stop = {"what","is","are","the","a","an","this","that","about","in","of",
            "for","tell","me","can","you","how","does","do","its","it"}
    words = [w for w in re.findall(r'[a-zA-Z]{3,}', question) if w not in stop]
    if not words:
        return ("I'm not sure how to answer that. "
                "Try: 'what is this about', 'what are the key points', or 'who wrote this'.")
    sentences = _split_sentences(_clean_text(text))
    hits = [(sum(1 for w in words if w in s.lower()), s) for s in sentences]
    hits = [(sc, s) for sc, s in hits if sc > 0]
    hits.sort(key=lambda x: x[0], reverse=True)
    if hits:
        return "Here is what I found: " + " ".join(h[1] for h in hits[:2])
    return "I could not find relevant information for that question in this document."


def _has(text: str, keywords: list) -> bool:
    return any(kw in text for kw in keywords)
