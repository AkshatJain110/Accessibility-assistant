"""
Context Detector v2 — 5 Document Types
Classifies: resume | form | letter | study | general
Extracts named sections for intelligent voice navigation.
"""

import re
from typing import Tuple, Dict

# ---------------------------------------------------------------------------
# Keyword Sets
# ---------------------------------------------------------------------------
RESUME_KEYWORDS = {
    "skills", "technical skills", "work experience", "professional experience",
    "education", "objective", "career objective", "professional summary",
    "certifications", "projects", "internship", "achievements",
    "university", "college", "bachelor", "master", "degree", "gpa",
    "resume", "curriculum vitae",
}
LETTER_KEYWORDS = {
    "dear", "sincerely", "regards", "yours truly", "yours faithfully",
    "to whom it may concern", "i am writing", "i would like to",
    "please find", "thanking you", "looking forward",
}
STUDY_KEYWORDS = {
    "chapter", "introduction", "conclusion", "abstract",
    "theorem", "definition", "proof", "exercise",
    "algorithm", "hypothesis", "methodology",
    "learning objective", "bibliography",
    # Data science / technical topics
    "machine learning", "deep learning", "neural network", "data science",
    "statistics", "regression", "classification", "clustering", "dataset",
    "python", "pandas", "numpy", "supervised", "unsupervised",
    "artificial intelligence", "natural language processing", "nlp",
    "big data", "data analysis", "visualization", "correlation",
    "feature", "model", "training", "accuracy", "precision", "recall",
    "figure", "table", "section", "chapter", "fundamentals", "lecture",
    "university", "textbook", "notes",
}
FORM_KEYWORDS = {
    "application form", "registration form", "enrollment form",
    "signature", "declaration", "submit", "form no", "applicant name",
    "dob", "date of birth", "father's name", "mother's name", "aadhar",
}

# Resume section header map
_RESUME_MAP = {
    "skills":         ["skills", "technical skills", "core skills", "key skills",
                       "competencies", "technologies", "tech stack", "expertise",
                       "programming languages", "tools"],
    "experience":     ["experience", "work experience", "professional experience",
                       "employment", "employment history", "work history",
                       "internship", "internships", "career history"],
    "education":      ["education", "academic background", "academic qualification",
                       "qualifications", "academics", "educational background"],
    "objective":      ["objective", "career objective", "professional summary",
                       "summary", "profile", "about me", "about", "overview",
                       "professional profile", "career summary"],
    "projects":       ["projects", "project work", "academic projects",
                       "personal projects", "key projects"],
    "contact":        ["contact", "contact information", "personal information",
                       "personal details", "contact details"],
    "certifications": ["certifications", "certificates", "awards", "achievements",
                       "honors", "accomplishments", "courses"],
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_document_type(text: str) -> Tuple[str, float]:
    """Returns (doc_type, confidence): resume | form | letter | study | general."""
    if not text or not text.strip():
        return "general", 0.0

    sample = text.lower()[:4000]

    scores = {
        "resume": _score(sample, RESUME_KEYWORDS) + _resume_bonus(sample),
        "letter": _score(sample, LETTER_KEYWORDS) + _letter_bonus(sample),
        "study":  _score(sample, STUDY_KEYWORDS),
        "form":   _score(sample, FORM_KEYWORDS)  + _form_bonus(sample),
    }

    best = max(scores, key=scores.get)
    # Require a stronger signal for 'form' — don't classify as form on weak evidence
    if best == "form" and scores["form"] < 4:
        # Try next best
        scores.pop("form")
        best = max(scores, key=scores.get)
    if scores[best] < 2:
        return "general", 0.0
    return best, round(min(1.0, scores[best] / 10), 2)


def extract_named_sections(text: str, doc_type: str, raw_sections: list) -> Dict[str, str]:
    """Extract named navigable sections based on document type."""
    if doc_type == "resume":
        return _resume_sections(text, raw_sections)
    if doc_type == "letter":
        return _letter_sections(text)
    if doc_type == "form":
        return _form_sections(text)
    if doc_type == "study":
        return {f"section_{i+1}": (s.get("heading") or f"Section {i+1}") + ": " + s.get("content", "")
                for i, s in enumerate(raw_sections)}
    return {f"section_{i+1}": (s.get("heading") or f"Section {i+1}") + ": " + s.get("content", "")
            for i, s in enumerate(raw_sections[:6])}


def get_document_announcement(doc_type: str, named_sections: dict) -> str:
    """Return voice-ready announcement for the detected document type."""
    if doc_type == "resume":
        available = [k for k in ["objective","skills","experience","education",
                                  "projects","certifications","contact"]
                     if k in named_sections]
        sec_list = ", ".join(available) if available else "several sections"
        return (f"This is a resume. I found these sections: {sec_list}. "
                f"Say 'read skills', 'read experience', 'read education', "
                f"or ask me 'what is this about'.")

    if doc_type == "form":
        fields = list(named_sections.values())[:4]
        f_list = ", ".join(str(f) for f in fields) if fields else "several fields"
        return (f"This is a form with fields including: {f_list}. "
                f"Say 'fill form' to begin guided filling.")

    if doc_type == "letter":
        parts = ["This is a letter."]
        if "sender" in named_sections:
            parts.append(f"It is from {named_sections['sender']}.")
        if "subject" in named_sections:
            parts.append(f"Subject: {named_sections['subject']}.")
        parts.append("Say 'who wrote this', 'who is this for', 'what is the subject', or 'read letter'.")
        return " ".join(parts)

    if doc_type == "study":
        n = len(named_sections)
        return (f"This is study material with {n} sections. "
                f"Say 'study mode' to navigate, 'explain' for a summary, "
                f"or ask 'what is this about'.")

    return ("This is a document. Ask me 'what is this about', "
            "'what are the key points', or say 'read full'.")


# ---------------------------------------------------------------------------
# Scoring Helpers
# ---------------------------------------------------------------------------

def _score(text: str, keywords: set) -> int:
    return sum(1 for kw in keywords if re.search(r'\b' + re.escape(kw) + r'\b', text))

def _resume_bonus(text: str) -> int:
    bonus = 0
    if re.search(r'\b(email|phone|mobile|linkedin)\s*:', text): bonus += 3
    if re.search(r'\b(20\d\d|19\d\d)\s*[-–]\s*(20\d\d|19\d\d|present)', text): bonus += 3
    for line in text.split('\n')[:5]:
        line = line.strip()
        if line and len(line) < 50 and re.match(r'^[A-Z][a-z]+(?: [A-Z][a-z]+)+$', line):
            bonus += 2; break
    return bonus

def _letter_bonus(text: str) -> int:
    bonus = 0
    if re.search(r'\bdear\s+\w', text): bonus += 4
    if re.search(r'\b(sincerely|regards|yours truly)\b', text): bonus += 3
    if re.search(r'\bsubject\s*:', text): bonus += 2
    return bonus

def _form_bonus(text: str) -> int:
    bonus = 0
    if re.search(r'__{3,}', text): bonus += 3
    bonus += min(len(re.findall(r'\b\w[\w ]{1,20}:\s*$', text, re.MULTILINE)), 5)
    return bonus


# ---------------------------------------------------------------------------
# Section Extractors
# ---------------------------------------------------------------------------

def _resume_sections(text: str, raw_sections: list) -> Dict[str, str]:
    result = {}
    # Pass 1: from already-detected headings
    for sec in raw_sections:
        heading = (sec.get("heading") or "").lower().strip().rstrip(":")
        content = (sec.get("content") or "").strip()
        key = _match_resume_key(heading)
        if key and key not in result and content:
            result[key] = content

    # Pass 2: line-by-line for anything missed
    current_key, current_lines = None, []
    for line in text.split('\n'):
        s = line.strip()
        if not s:
            if current_lines: current_lines.append('')
            continue
        key = _match_resume_key(s.lower().rstrip(':'))
        if key:
            if current_key and current_lines and current_key not in result:
                result[current_key] = ' '.join(c for c in current_lines if c).strip()
            current_key, current_lines = key, []
        elif current_key:
            current_lines.append(s)

    if current_key and current_lines and current_key not in result:
        result[current_key] = ' '.join(c for c in current_lines if c).strip()
    return result

def _match_resume_key(heading: str) -> str:
    for key, variants in _RESUME_MAP.items():
        if heading in variants or any(v in heading for v in variants):
            return key
    return None

def _letter_sections(text: str) -> Dict[str, str]:
    result = {}
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for i, line in enumerate(lines):
        ll = line.lower()
        if not result.get("recipient"):
            m = re.match(r'dear\s+(.+)', line, re.IGNORECASE)
            if m: result["recipient"] = m.group(1).rstrip(',').strip()
        if not result.get("subject"):
            m = re.match(r'(?:subject|sub|re)\s*:\s*(.+)', line, re.IGNORECASE)
            if m: result["subject"] = m.group(1).strip()
        if not result.get("date"):
            m = re.match(r'(?:date|dated)\s*:\s*(.+)', line, re.IGNORECASE)
            if m: result["date"] = m.group(1).strip()
        if re.match(r'(sincerely|regards|yours|thanking)', ll):
            for j in range(i+1, min(i+3, len(lines))):
                if lines[j]: result["sender"] = lines[j]; break
    return result

def _form_sections(text: str) -> Dict[str, str]:
    result = {}
    for m in re.findall(r'([A-Z][a-z\s]{1,30})\s*:', text)[:10]:
        label = m.strip()
        if len(label) > 2:
            result[label.lower().replace(' ', '_')] = label
    return result
