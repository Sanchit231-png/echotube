"""
app.py — EchoTube Streamlit Interface
Accessible UI for visually impaired users.
Run: streamlit run app.py
"""

import streamlit as st
from pathlib import Path
import os

from downloader import download_audio, get_video_info
from transcriber import transcribe_audio
from summariser import summarise_transcript, describe_segments
from rag_engine import build_index, ask_question
from speaker import speak_to_file
from utils import format_timestamp


# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="EchoTube — YouTube Accessibility Tool",
    page_icon="🔊",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ── Accessibility-first styling ──────────────────────────────────────────────
st.markdown("""
<style>
    body { font-size: 18px; }
    .main { max-width: 800px; margin: auto; }
    h1 { font-size: 2.5rem; }
    .stButton button {
        font-size: 1.2rem;
        padding: 0.75rem 2rem;
        border-radius: 8px;
        width: 100%;
    }
    .stTextInput input {
        font-size: 1.1rem;
        padding: 0.75rem;
    }
    .result-box {
        background: #f0f7ff;
        border-left: 4px solid #1F4E79;
        padding: 1.5rem;
        border-radius: 8px;
        font-size: 1.1rem;
        line-height: 1.8;
        margin: 1rem 0;
    }
    .timestamp {
        color: #666;
        font-size: 0.9rem;
        font-family: monospace;
    }
</style>
""", unsafe_allow_html=True)


# ── Header ───────────────────────────────────────────────────────────────────
st.title("🔊 EchoTube")
st.subheader("YouTube accessibility for visually impaired users")
st.markdown("*Paste any YouTube link. EchoTube will listen, understand, and speak it back to you.*")
st.divider()


# ── Session state ─────────────────────────────────────────────────────────────
if "transcript"  not in st.session_state: st.session_state.transcript  = None
if "segments"    not in st.session_state: st.session_state.segments    = None
if "title"       not in st.session_state: st.session_state.title       = None
if "index"       not in st.session_state: st.session_state.index       = None
if "chunks"      not in st.session_state: st.session_state.chunks      = None
if "summary"     not in st.session_state: st.session_state.summary     = None
if "processed"   not in st.session_state: st.session_state.processed   = False


# ── Step 1: URL Input ─────────────────────────────────────────────────────────
st.markdown("### Step 1 — Enter YouTube URL")
url = st.text_input(
    "YouTube link",
    placeholder="https://www.youtube.com/watch?v=...",
    label_visibility="collapsed"
)

model_size = st.selectbox(
    "Whisper model (accuracy vs speed)",
    ["tiny", "base", "small"],
    index=1,
    help="base = good balance. small = more accurate but slower."
)

if st.button("🎧 Process Video", type="primary", disabled=not url):
    with st.spinner("Downloading audio..."):
        try:
            audio_path, title, duration = download_audio(url)
            st.session_state.title = title
            st.success(f"✓ Downloaded: **{title}** ({format_timestamp(duration)})")
        except Exception as e:
            st.error(f"Could not download video: {e}")
            st.stop()

    with st.spinner("Transcribing with Whisper (this may take a minute)..."):
        try:
            transcript, segments = transcribe_audio(audio_path, model_size)
            st.session_state.transcript = transcript
            st.session_state.segments   = segments
            st.success(f"✓ Transcribed {len(transcript.split()):,} words")
        except Exception as e:
            st.error(f"Transcription failed: {e}")
            st.stop()

    with st.spinner("Building knowledge index..."):
        index, chunks = build_index(transcript, segments)
        st.session_state.index   = index
        st.session_state.chunks  = chunks

    st.session_state.processed = True
    st.rerun()


# ── Step 2: Actions (only shown after processing) ────────────────────────────
if st.session_state.processed:
    st.divider()
    st.markdown(f"### 🎬 {st.session_state.title}")

    tab1, tab2, tab3, tab4 = st.tabs([
        "📝 Transcript", "📢 Summary", "🕐 Descriptions", "❓ Ask a Question"
    ])

    # ── Tab 1: Transcript ───────────────────────────────────────────────
    with tab1:
        st.markdown("**Full transcript with timestamps:**")
        transcript_display = ""
        for seg in st.session_state.segments[:50]:
            mins = int(seg["start"] // 60)
            secs = int(seg["start"] % 60)
            transcript_display += f"**[{mins:02d}:{secs:02d}]** {seg['text']}\n\n"
        st.markdown(transcript_display)

        # Download transcript
        st.download_button(
            "⬇️ Download Transcript",
            st.session_state.transcript,
            file_name="transcript.txt",
            mime="text/plain"
        )

    # ── Tab 2: Summary ──────────────────────────────────────────────────
    with tab2:
        if st.button("📢 Generate Spoken Summary"):
            with st.spinner("Generating summary..."):
                summary = summarise_transcript(
                    st.session_state.transcript,
                    st.session_state.title
                )
                st.session_state.summary = summary

            with st.spinner("Converting to speech..."):
                audio_path = speak_to_file(summary, "output/summary.mp3")

            st.markdown(f'<div class="result-box">{summary}</div>', unsafe_allow_html=True)

            with open(audio_path, "rb") as f:
                st.audio(f.read(), format="audio/mp3")

            st.download_button("⬇️ Download Summary Audio", open(audio_path, "rb"),
                               file_name="echotube_summary.mp3", mime="audio/mp3")

    # ── Tab 3: Timestamped Descriptions ────────────────────────────────
    with tab3:
        if st.button("🕐 Generate Audio Descriptions"):
            with st.spinner("Generating descriptions for each section..."):
                descriptions = describe_segments(st.session_state.segments)

            st.markdown("**What happens at each point in the video:**")
            for desc in descriptions:
                start_fmt = format_timestamp(desc["start"])
                st.markdown(
                    f'<div class="result-box">'
                    f'<span class="timestamp">⏱ {start_fmt}</span><br>{desc["description"]}'
                    f'</div>',
                    unsafe_allow_html=True
                )

            # Generate combined audio
            full_desc_text = " ".join([
                f"At {format_timestamp(d['start'])}. {d['description']}"
                for d in descriptions
            ])
            audio_path = speak_to_file(full_desc_text, "output/descriptions.mp3")
            with open(audio_path, "rb") as f:
                st.audio(f.read(), format="audio/mp3")

    # ── Tab 4: Q&A ──────────────────────────────────────────────────────
    with tab4:
        st.markdown("**Ask any question about this video:**")
        question = st.text_input(
            "Your question",
            placeholder="Who is speaking in this video? What topic does it cover?",
            label_visibility="collapsed"
        )

        if st.button("🔍 Get Answer", disabled=not question):
            with st.spinner("Finding answer..."):
                answer = ask_question(
                    st.session_state.index,
                    st.session_state.chunks,
                    question,
                    st.session_state.title
                )

            st.markdown(f'<div class="result-box"><strong>Answer:</strong><br>{answer}</div>',
                        unsafe_allow_html=True)

            with st.spinner("Converting answer to speech..."):
                audio_path = speak_to_file(
                    f"Your question was: {question}. The answer is: {answer}",
                    "output/answer.mp3"
                )

            with open(audio_path, "rb") as f:
                st.audio(f.read(), format="audio/mp3")

# ── Footer ───────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    "<p style='text-align:center; color:#666; font-size:0.9rem;'>"
    "EchoTube — Making YouTube accessible for everyone 🔊"
    "</p>",
    unsafe_allow_html=True
)
