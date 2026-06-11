"""
Document Reader Module
Extracts text from PDF and image files.
Detects topics/headings/sections with robust heuristics.
"""

import re
import PyPDF2
from PIL import Image

try:
    import pytesseract
except ImportError:
    pytesseract = None


def extract_text_from_pdf(file_path: str) -> str:
    """Extract all text from a PDF file using PyPDF2."""
    text_parts = []
    try:
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
    except Exception as e:
        return f"[Error reading PDF: {e}]"
    return "\n\n".join(text_parts) if text_parts else "[No text found in PDF]"


def extract_text_from_image(file_path: str) -> str:
    """Extract text from an image file using Tesseract OCR."""
    if pytesseract is None:
        return "[pytesseract is not installed. Please install it to use OCR.]"
    try:
        image = Image.open(file_path)
        text = pytesseract.image_to_string(image)
        return text.strip() if text.strip() else "[No text detected in image]"
    except Exception as e:
        return f"[Error reading image: {e}]"


# =========================================================================
# Heading / topic detection patterns
# =========================================================================

# Patterns that strongly indicate a heading line
_HEADING_PATTERNS = [
    # "Chapter 1", "Unit 2", "Module 3"
    re.compile(r"^(chapter|unit|module|lesson|part|topic)\s+\d", re.I),
    # "1.", "2.", "1.1", "2.3.1" (numbered heading)
    re.compile(r"^\d+(\.\d+)*[.):]\s+\S"),
    # "I.", "II.", "III." (roman numeral heading)
    re.compile(r"^[IVXLC]+[.)]\s+\S"),
    # "Section 1:", "Topic:"
    re.compile(r"^(section|topic|heading|title)\s*[\d:.]", re.I),
    # Lines ending with colon and short — "Introduction:"
    re.compile(r"^[A-Z][A-Za-z0-9\s,&-]{2,60}:\s*$"),
]


def _is_heading(line: str, next_line: str = "") -> bool:
    """
    Decide whether a line is likely a heading/topic.
    Uses multiple heuristics: patterns, length, case, and context.
    """
    line = line.strip()
    if not line or len(line) < 2:
        return False

    # Too long to be a heading
    if len(line) > 120:
        return False

    # Check explicit patterns
    for pat in _HEADING_PATTERNS:
        if pat.match(line):
            return True

    # ALL-CAPS lines under 80 chars
    alpha = re.sub(r"[^a-zA-Z]", "", line)
    if alpha and alpha.isupper() and len(line) < 80:
        return True

    # Title-case short line followed by longer content
    words = line.split()
    if (2 <= len(words) <= 10
            and not line.endswith(".")
            and next_line
            and len(next_line) > len(line) * 1.5):
        caps_count = sum(1 for w in words if w[0].isupper())
        if caps_count / len(words) >= 0.6:
            return True

    return False


def _clean_heading(text: str) -> str:
    """Strip numbering artifacts from a heading for cleaner display."""
    text = text.strip().rstrip(":")
    # Remove leading "1." or "1.2" or "1)" numbering
    text = re.sub(r"^\d+(\.\d+)*[.)]\s*", "", text)
    # Remove leading roman numerals "I." "II."
    text = re.sub(r"^[IVXLC]+[.)]\s*", "", text)
    return text.strip()


def detect_sections(text: str) -> list:
    """
    Split text into sections by detecting headings / topics.
    Returns list of {"heading": str|None, "content": str}
    """
    if not text or text.startswith("["):
        return [{"heading": None, "content": text}]

    lines = text.split("\n")
    sections = []
    current_heading = None
    current_content = []

    for i, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line:
            # Blank line — keep as paragraph separator in content
            if current_content:
                current_content.append("")
            continue

        next_line = lines[i + 1].strip() if i + 1 < len(lines) else ""

        if _is_heading(line, next_line):
            # Save previous section
            if current_heading is not None or current_content:
                body = "\n".join(current_content).strip()
                if body or current_heading:
                    sections.append({
                        "heading": current_heading,
                        "content": body,
                    })
            current_heading = _clean_heading(line)
            current_content = []
        else:
            current_content.append(line)

    # Don't forget the last section
    body = "\n".join(current_content).strip()
    if body or current_heading:
        sections.append({"heading": current_heading, "content": body})

    # If no headings were detected, split by double-newline paragraphs
    if not sections:
        sections = [{"heading": None, "content": text}]
    elif len(sections) == 1 and sections[0]["heading"] is None:
        # Try splitting the single block by double newlines
        blocks = re.split(r"\n{2,}", text.strip())
        if len(blocks) > 1:
            sections = []
            for idx, block in enumerate(blocks):
                b = block.strip()
                if b:
                    sections.append({
                        "heading": f"Paragraph {idx + 1}",
                        "content": b,
                    })

    return sections


def extract_topics(sections: list) -> list:
    """
    Return just the topic/heading names from detected sections.
    """
    topics = []
    for i, sec in enumerate(sections):
        name = sec.get("heading") or f"Section {i + 1}"
        topics.append(name)
    return topics
