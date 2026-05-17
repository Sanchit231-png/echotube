"""
downloader.py
Downloads audio from any YouTube URL using yt-dlp.
Returns: audio file path, video title, duration in seconds.
"""

import yt_dlp
import os
from pathlib import Path


def download_audio(url: str, output_dir: str = "output") -> tuple:
    """
    Download audio from YouTube URL.
    Returns (audio_path, title, duration_seconds)
    """
    Path(output_dir).mkdir(exist_ok=True)
    output_template = os.path.join(output_dir, "audio.%(ext)s")

    ydl_opts = {
        "format":           "bestaudio/best",
        "outtmpl":          output_template,
        "postprocessors": [{
            "key":            "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "quiet":      True,
        "no_warnings": True,
    }

    title    = "Unknown"
    duration = 0

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title    = info.get("title", "Unknown")
        duration = info.get("duration", 0)

    audio_path = os.path.join(output_dir, "audio.mp3")
    return audio_path, title, duration


def get_video_info(url: str) -> dict:
    """Get video metadata without downloading."""
    ydl_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return {
            "title":       info.get("title"),
            "duration":    info.get("duration"),
            "description": info.get("description"),
            "uploader":    info.get("uploader"),
            "view_count":  info.get("view_count"),
            "upload_date": info.get("upload_date"),
        }
