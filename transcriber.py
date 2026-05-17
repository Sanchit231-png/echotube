"""
transcriber.py
Transcribes audio using OpenAI Whisper (runs locally, no API key needed).
Returns full transcript text + timestamped segments.
"""

import whisper
import torch
from pathlib import Path


def transcribe_audio(audio_path: str, model_size: str = "base") -> tuple:
    """
    Transcribe audio file using Whisper.

    model_size options:
      "tiny"   — fastest, least accurate (~39MB)
      "base"   — good balance (~74MB) ← default
      "small"  — better accuracy (~244MB)
      "medium" — high accuracy (~769MB)
      "large"  — best accuracy (~1.5GB)

    Returns:
      (full_transcript_str, list_of_segments)

    Each segment: {start, end, text}
    """
    print(f"  Loading Whisper '{model_size}' model...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"  Device: {device}")

    model = whisper.load_model(model_size, device=device)

    print(f"  Transcribing: {audio_path}")
    result = model.transcribe(
        audio_path,
        fp16=False,          # fp16 only for GPU
        language=None,       # auto-detect language
        task="transcribe",
        verbose=False,
        word_timestamps=True
    )

    full_text = result["text"].strip()
    segments  = [
        {
            "start": seg["start"],
            "end":   seg["end"],
            "text":  seg["text"].strip()
        }
        for seg in result["segments"]
    ]

    return full_text, segments


def transcribe_with_timestamps(segments: list) -> str:
    """Format segments with readable timestamps for display."""
    lines = []
    for seg in segments:
        start = format_time(seg["start"])
        lines.append(f"[{start}] {seg['text']}")
    return "\n".join(lines)


def format_time(seconds: float) -> str:
    """Convert seconds to MM:SS format."""
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{mins:02d}:{secs:02d}"
