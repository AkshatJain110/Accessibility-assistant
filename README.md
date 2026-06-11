# Accessibility Assistant

A voice-first web app that helps visually impaired or motor-disabled users interact with documents hands-free. Upload a PDF or image, and the assistant reads it aloud, answers your questions, and guides you through forms — all using just your voice.

Built as a minor project focused on making everyday document tasks accessible without needing a mouse or keyboard.

---

## What it does

When you upload a document, the app figures out what kind it is — a resume, a letter, a form, study material, or just a general document. Based on that, it adjusts how it talks to you.

For a resume it'll say something like *"This is a resume. I found skills, experience, and education. Say 'read skills' to hear that section."* For a form, it walks you through each field one by one and confirms your answers before moving on.

You can also just ask it plain questions like *"what is this about?"* or *"who wrote this?"* and it'll pull the answer from the document.

The summarization is done without any external API — it runs a TextRank algorithm locally (graph-based sentence similarity + position bias + key phrase boosting), which is also visualized in the UI as a bar chart so you can see why it picked each sentence.

---

## Running it locally

You'll need Python 3.9+ and tesseract installed for OCR on images.

```bash
# install tesseract (mac)
brew install tesseract

# clone and set up
git clone https://github.com/AkshatJain110/Accessibility-assistant.git
cd Accessibility-assistant

python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

cd backend
python app.py
```

Then open `http://127.0.0.1:5001` in your browser. The Flask server serves the frontend too, so no separate step needed.

---

## Voice commands

Once you hit Space (or tap the mic button), you can say things like:

- `"upload"` — opens the file picker
- `"explain"` or `"summarize"` — gives a summary of the uploaded doc
- `"read full"` — reads the entire document aloud
- `"read skills"` / `"read experience"` — reads a specific resume section
- `"study mode"` — switches to section-by-section reading for study material
- `"next section"` — moves to the next section in study mode
- `"fill form"` — starts the guided voice form filling
- `"correct name"` — goes back to fix a specific field
- `"skip"` — skips an optional field
- `"repeat"` — repeats the last thing it said
- `"stop"` — stops the assistant
- `"help"` — gives context-sensitive help based on what you're doing

Keyboard shortcuts also work if you prefer — press `?` in the app to see them.

---

## Stack

- **Backend:** Python, Flask
- **Document reading:** PyPDF2 for PDFs, pytesseract + Pillow for images
- **Summarization:** Custom TextRank implementation (no external API)
- **Frontend:** Vanilla HTML/CSS/JS — no framework, no build step
- **Voice:** Web Speech API (browser-native, works in Chrome/Edge)

Everything runs locally. No data is sent to any external server.

---

## Project structure

```
accessibility-assistant/
├── backend/
│   ├── app.py              # Flask app, all API routes
│   ├── context_detector.py # Classifies document type (resume/form/letter/study/general)
│   ├── document_reader.py  # PDF and image text extraction
│   ├── document_qa.py      # Answers natural language questions about a doc
│   ├── summarizer.py       # TextRank-based extractive summarization
│   ├── form_assistant.py   # Form fields, sections, and validation logic
│   ├── voice_engine.py     # Voice prompt templates
│   └── security_manager.py # File sanitization, size limits, cleanup
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
└── requirements.txt
```

---

## Notes

- Works best in Chrome or Edge (Web Speech API support)
- For image-based PDFs or scanned documents, make sure tesseract is installed
- Max file size is 10MB
- The form assistant currently has a sample hospital patient registration form as a demo
