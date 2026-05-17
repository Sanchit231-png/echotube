"""utils.py — Shared helpers."""


def print_banner():
    print("""
╔═══════════════════════════════════════╗
║   🔊 EchoTube                         ║
║   YouTube Accessibility Tool          ║
║   Making video accessible for all     ║
╚═══════════════════════════════════════╝""")


def format_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS or MM:SS."""
    seconds = int(seconds)
    if seconds >= 3600:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h}:{m:02d}:{s:02d}"
    m = seconds // 60
    s = seconds % 60
    return f"{m:02d}:{s:02d}"
