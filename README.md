# 🔊 EchoTube — YouTube Accessibility Tool

Makes any YouTube video fully accessible for visually impaired users by transcribing, summarising, describing, and answering questions about video content — all converted to speech.

---

## What It Does

| Feature | What it means |
|---------|--------------|
| **Transcribe** | Converts all spoken audio to text with timestamps using OpenAI Whisper |
| **Summarise** | Generates a plain-language summary and reads it aloud |
| **Describe** | Generates timestamped descriptions of what's happening throughout the video |
| **Ask** | Ask any question about the video — get a spoken answer via RAG |

---

## Tech Stack

| Tool | Purpose |
|------|---------|
| `yt-dlp` | Download audio from any YouTube URL |
| `openai-whisper` | Local speech-to-text transcription (no API key) |
| `HuggingFace Transformers` | Summarisation (BART) + zero-shot classification |
| `LangChain` | RAG pipeline orchestration |
| `FAISS` | Vector storage for semantic search |
| `sentence-transformers` | Text embeddings (all-MiniLM-L6-v2) |
| `gTTS / pyttsx3` | Text-to-speech audio output |
| `Streamlit` | Accessible web interface |
| `PyTorch` | Model inference backend |

---

## Setup & Run

```bash
git clone https://github.com/Sanchit231-png/echotube
cd echotube

# Install dependencies (ffmpeg required for audio processing)
# macOS:  brew install ffmpeg
# Linux:  sudo apt install ffmpeg
pip install -r requirements.txt

# Run the web app
streamlit run app.py

# Or command line
python main.py --url "https://youtube.com/watch?v=..." --mode all
python main.py --url "https://youtube.com/watch?v=..." --mode ask --question "Who is speaking?"
```

---

## Modes

```bash
# Summarise the video
python main.py --url URL --mode summarise

# Get timestamped descriptions
python main.py --url URL --mode describe

# Ask a question
python main.py --url URL --mode ask --question "What is the main topic?"

# All three
python main.py --url URL --mode all
```

---

## Output Files

All outputs saved to `./output/`:
- `transcript.txt` — Full transcript with timestamps
- `summary_audio.mp3` — Spoken summary
- `description_audio.mp3` — Timestamped audio descriptions
- `answer_audio.mp3` — Spoken answer to your question

---

## How It Works

```
YouTube URL
    ↓ yt-dlp
Audio file (.mp3)
    ↓ OpenAI Whisper
Transcript + timestamps
    ↓
   ┌──────────────────────────────┐
   │  Summarise  │  Describe  │ Ask │
   │    BART     │    BART    │ RAG │
   └──────────────────────────────┘
    ↓ gTTS
Spoken audio output 🔊
```

---

## Why EchoTube?

Over 2 billion people use YouTube. For visually impaired users, video content is largely inaccessible — auto-captions exist but are not spoken back, descriptions are rare, and asking questions about content is impossible. EchoTube bridges that gap entirely locally, with no API costs and no data sent to external servers.
