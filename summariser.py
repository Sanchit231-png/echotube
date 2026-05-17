"""
summariser.py
Generates accessible summaries and timestamped descriptions
using HuggingFace transformers — runs locally, no API key needed.
"""

from transformers import pipeline
import torch


# Lazy-load models (only load when needed)
_summariser = None
_classifier = None


def get_summariser():
    global _summariser
    if _summariser is None:
        print("  Loading summarisation model (facebook/bart-large-cnn)...")
        _summariser = pipeline(
            "summarization",
            model="facebook/bart-large-cnn",
            device=0 if torch.cuda.is_available() else -1
        )
    return _summariser


def get_classifier():
    global _classifier
    if _classifier is None:
        print("  Loading zero-shot classifier...")
        _classifier = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli",
            device=0 if torch.cuda.is_available() else -1
        )
    return _classifier


def summarise_transcript(transcript: str, title: str = "") -> str:
    """
    Generate an accessible plain-language summary of the full transcript.
    Handles long transcripts by chunking.
    """
    summariser = get_summariser()

    # Chunk transcript if too long (BART max ~1024 tokens ≈ 800 words)
    words  = transcript.split()
    chunks = []
    chunk_size = 700

    for i in range(0, len(words), chunk_size):
        chunk = " ".join(words[i:i + chunk_size])
        if len(chunk.strip()) > 50:  # skip very short chunks
            chunks.append(chunk)

    if not chunks:
        return "This video does not contain enough speech to summarise."

    # Summarise each chunk
    summaries = []
    for i, chunk in enumerate(chunks):
        try:
            result = summariser(
                chunk,
                max_length=150,
                min_length=40,
                do_sample=False
            )
            summaries.append(result[0]["summary_text"])
        except Exception as e:
            print(f"  [WARN] Chunk {i} failed: {e}")
            continue

    if not summaries:
        return "Could not generate summary for this video."

    # If multiple chunks, summarise the summaries
    if len(summaries) == 1:
        final = summaries[0]
    else:
        combined = " ".join(summaries)
        try:
            result = summariser(
                combined,
                max_length=200,
                min_length=60,
                do_sample=False
            )
            final = result[0]["summary_text"]
        except:
            final = summaries[0]

    # Make it screen-reader friendly
    intro = f"This video is titled: {title}. " if title else ""
    return intro + final


def describe_segments(segments: list, chunk_size: int = 5) -> list:
    """
    Generate accessible descriptions for groups of transcript segments.
    Groups segments into chunks of ~chunk_size and describes each.
    Returns list of {start, end, description} dicts.
    """
    summariser = get_summariser()
    descriptions = []

    # Group segments into chunks
    for i in range(0, len(segments), chunk_size):
        group = segments[i:i + chunk_size]
        combined_text = " ".join([s["text"] for s in group])

        if len(combined_text.strip()) < 20:
            continue

        start = group[0]["start"]
        end   = group[-1]["end"]

        try:
            if len(combined_text.split()) > 50:
                result = summariser(
                    combined_text,
                    max_length=60,
                    min_length=15,
                    do_sample=False
                )
                description = result[0]["summary_text"]
            else:
                description = combined_text  # short enough, use directly

            descriptions.append({
                "start":       start,
                "end":         end,
                "description": description,
                "raw_text":    combined_text
            })
        except Exception as e:
            descriptions.append({
                "start":       start,
                "end":         end,
                "description": combined_text[:100],
                "raw_text":    combined_text
            })

    return descriptions


def classify_topic(text: str) -> str:
    """
    Classify what topic/category the video falls into.
    Useful for screen reader context.
    """
    classifier = get_classifier()
    labels = [
        "education", "news", "entertainment", "tutorial",
        "sports", "music", "technology", "politics",
        "science", "cooking", "travel", "health"
    ]
    result = classifier(text[:500], candidate_labels=labels)
    return result["labels"][0]
