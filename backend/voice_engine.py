"""
Voice Engine Module
Defines voice prompt templates and response messages.
Actual TTS/STT runs in the browser via Web Speech API.
"""

# System prompts spoken by the assistant
PROMPTS = {
    "welcome": "Welcome. I am your accessibility assistant. You can ask me to read a document, fill a form, or explain text.",
    "upload_prompt": "Please upload a document. You can upload a PDF or an image file.",
    "document_reading": "I have read your document. Here is a summary.",
    "document_read_full": "Now reading the full document.",
    "form_start": "Let's fill out the form together. I will ask you for each field one by one.",
    "form_confirm": 'You said: "{value}". Is this correct? Say yes to confirm, or say correct {field} to change it.',
    "form_complete": "The form is now complete. Thank you.",
    "explain_prompt": "Please upload a document first, then I can explain its content.",
    "explain_result": "Here is the explanation.",
    "repeat": "Let me repeat that.",
    "error_no_understand": "I did not understand. Please repeat.",
    "error_no_document": "No document has been uploaded yet. Please upload a document first.",
    "mic_off": "Microphone is now off. Press Start Assistant to begin again.",
    "section_reading": "Reading section: {heading}.",
    "goodbye": "Goodbye. Stay safe.",
}


def get_prompt(key: str, **kwargs) -> str:
    """
    Get a voice prompt by key, with optional formatting.
    Returns the formatted prompt string.
    """
    template = PROMPTS.get(key, "")
    if kwargs:
        try:
            return template.format(**kwargs)
        except KeyError:
            return template
    return template


def get_all_prompts() -> dict:
    """Return all prompt templates (sent to frontend for TTS)."""
    return PROMPTS.copy()
