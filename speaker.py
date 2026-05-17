"""
speaker.py
Converts text to speech using gTTS (Google Text-to-Speech).
Plays audio directly or saves to file.
"""

from gtts import gTTS
from pathlib import Path
import os
import sys


def speak(text: str, lang: str = "en") -> None:
    """
    Convert text to speech and play immediately.
    Requires either mpg123 (Linux) or afplay (macOS) or playsound.
    """
    tts = gTTS(text=text, lang=lang, slow=False)
    temp_path = "/tmp/echotube_speak.mp3"
    tts.save(temp_path)
    _play_audio(temp_path)


def speak_to_file(text: str, output_path: str, lang: str = "en") -> str:
    """
    Convert text to speech and save to file.
    Returns the output path.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Split long text into chunks (gTTS has a character limit)
    chunks = _split_text(text, max_chars=4000)

    if len(chunks) == 1:
        tts = gTTS(text=chunks[0], lang=lang, slow=False)
        tts.save(output_path)
    else:
        # Save chunks then combine
        chunk_files = []
        for i, chunk in enumerate(chunks):
            chunk_path = output_path.replace(".mp3", f"_chunk{i}.mp3")
            tts = gTTS(text=chunk, lang=lang, slow=False)
            tts.save(chunk_path)
            chunk_files.append(chunk_path)
        _combine_mp3s(chunk_files, output_path)

    return output_path


def speak_with_pyttsx3(text: str, rate: int = 150) -> None:
    """
    Offline TTS using pyttsx3 (no internet required).
    Slower but works without network.
    """
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", rate)
    engine.setProperty("volume", 1.0)

    # Use a clearer voice if available
    voices = engine.getProperty("voices")
    for voice in voices:
        if "english" in voice.name.lower():
            engine.setProperty("voice", voice.id)
            break

    engine.say(text)
    engine.runAndWait()


def _play_audio(path: str) -> None:
    """Play an audio file — cross-platform."""
    if sys.platform == "darwin":
        os.system(f"afplay '{path}'")
    elif sys.platform == "linux":
        # Try multiple players
        for player in ["mpg123", "mpg321", "ffplay"]:
            if os.system(f"which {player} > /dev/null 2>&1") == 0:
                os.system(f"{player} -q '{path}'")
                return
        print(f"  [WARN] No audio player found. Audio saved to: {path}")
    elif sys.platform == "win32":
        os.system(f"start {path}")


def _split_text(text: str, max_chars: int = 4000) -> list:
    """Split long text into chunks at sentence boundaries."""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    sentences = text.replace(". ", ".|").split("|")
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) < max_chars:
            current += sentence + " "
        else:
            if current:
                chunks.append(current.strip())
            current = sentence + " "

    if current:
        chunks.append(current.strip())

    return chunks


def _combine_mp3s(input_files: list, output_file: str) -> None:
    """Combine multiple MP3 files into one using ffmpeg."""
    file_list = "/tmp/echotube_concat.txt"
    with open(file_list, "w") as f:
        for fp in input_files:
            f.write(f"file '{fp}'\n")

    os.system(f"ffmpeg -f concat -safe 0 -i {file_list} -c copy '{output_file}' -y -loglevel quiet")

    # Cleanup chunks
    for fp in input_files:
        try:
            os.remove(fp)
        except:
            pass
