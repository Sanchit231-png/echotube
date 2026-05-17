"""
EchoTube — YouTube Accessibility Intelligence Tool
===================================================
Makes any YouTube video accessible for visually impaired users.

Three modes:
  1. SUMMARISE  — spoken summary of the full video
  2. DESCRIBE   — audio description of what's happening
  3. ASK        — ask any question about the video, get spoken answer

Run:  streamlit run app.py
Or:   python main.py --url "https://youtube.com/watch?v=..."
"""

import os
import sys
import argparse
from pathlib import Path

from downloader import download_audio
from transcriber import transcribe_audio
from summariser import summarise_transcript, describe_segments
from rag_engine import build_index, ask_question
from speaker import speak, speak_to_file
from utils import print_banner, format_timestamp


def process_video(url: str, mode: str = "summarise", question: str = None) -> dict:
    """
    Full EchoTube pipeline.
    Returns dict with transcript, summary, audio_files.
    """
    print_banner()
    results = {}

    # ── Step 1: Download audio ─────────────────────────────────────────
    print("\n[1/5] Downloading audio from YouTube...")
    audio_path, video_title, duration = download_audio(url)
    print(f"  Title    : {video_title}")
    print(f"  Duration : {format_timestamp(duration)}")
    results["title"]    = video_title
    results["duration"] = duration

    # ── Step 2: Transcribe ─────────────────────────────────────────────
    print("\n[2/5] Transcribing speech with Whisper...")
    transcript, segments = transcribe_audio(audio_path)
    word_count = len(transcript.split())
    print(f"  Transcribed {word_count:,} words across {len(segments)} segments.")
    results["transcript"] = transcript
    results["segments"]   = segments

    # Save transcript
    transcript_path = Path("output") / "transcript.txt"
    transcript_path.parent.mkdir(exist_ok=True)
    transcript_path.write_text(f"Title: {video_title}\n\n{transcript}")
    print(f"  Saved: {transcript_path}")

    # ── Step 3: Mode-specific processing ──────────────────────────────
    if mode == "summarise" or mode == "all":
        print("\n[3/5] Generating accessible summary...")
        summary = summarise_transcript(transcript, video_title)
        print(f"\n  Summary:\n  {summary[:200]}...")
        results["summary"] = summary

        print("\n[4/5] Converting summary to speech...")
        summary_audio = speak_to_file(
            f"EchoTube summary for: {video_title}. {summary}",
            "output/summary_audio.mp3"
        )
        results["summary_audio"] = summary_audio
        print(f"  Saved: {summary_audio}")

    if mode == "describe" or mode == "all":
        print("\n[3/5] Generating timestamped audio descriptions...")
        descriptions = describe_segments(segments)
        results["descriptions"] = descriptions

        desc_text = "\n".join([
            f"At {format_timestamp(d['start'])}: {d['description']}"
            for d in descriptions[:10]
        ])
        print(f"  Generated {len(descriptions)} timestamped descriptions.")

        desc_audio = speak_to_file(
            f"Audio description for {video_title}. " + " ".join([
                f"At {format_timestamp(d['start'])}. {d['description']}"
                for d in descriptions
            ]),
            "output/description_audio.mp3"
        )
        results["description_audio"] = desc_audio
        print(f"  Saved: {desc_audio}")

    if mode == "ask" or mode == "all":
        print("\n[3/5] Building knowledge index for Q&A...")
        index, chunks = build_index(transcript, segments)
        results["index"]  = index
        results["chunks"] = chunks
        print(f"  Indexed {len(chunks)} chunks.")

        if question:
            print(f"\n[4/5] Answering: '{question}'")
            answer = ask_question(index, chunks, question, video_title)
            print(f"  Answer: {answer}")
            results["answer"] = answer

            answer_audio = speak_to_file(
                f"Your question was: {question}. The answer is: {answer}",
                "output/answer_audio.mp3"
            )
            results["answer_audio"] = answer_audio
            print(f"  Saved: {answer_audio}")

    # ── Step 5: Done ───────────────────────────────────────────────────
    print("\n[5/5] EchoTube complete.")
    print("  Output files saved to: ./output/")
    return results


def main():
    parser = argparse.ArgumentParser(
        description="EchoTube — YouTube accessibility for visually impaired users"
    )
    parser.add_argument("--url",      required=True, help="YouTube video URL")
    parser.add_argument("--mode",     default="all",
                        choices=["summarise", "describe", "ask", "all"],
                        help="Mode: summarise | describe | ask | all")
    parser.add_argument("--question", default=None,
                        help="Question to ask about the video (for ask mode)")
    args = parser.parse_args()

    results = process_video(args.url, args.mode, args.question)
    print("\n✓ Done. Check the ./output folder for all audio files.")


if __name__ == "__main__":
    main()
