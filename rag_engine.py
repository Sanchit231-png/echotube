"""
rag_engine.py
RAG (Retrieval Augmented Generation) pipeline using:
  - LangChain for orchestration
  - HuggingFace sentence-transformers for embeddings
  - FAISS for vector storage and retrieval
  - HuggingFace text generation for answering

Runs entirely locally — no OpenAI API needed.
"""

import torch
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.chains import RetrievalQA
from langchain_community.llms import HuggingFacePipeline
from transformers import pipeline as hf_pipeline, AutoTokenizer, AutoModelForSeq2SeqLM


# ── Embedding model ────────────────────────────────────────────────────────
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# ── QA model (runs locally) ────────────────────────────────────────────────
QA_MODEL = "google/flan-t5-base"   # lightweight, runs on CPU


def build_index(transcript: str, segments: list) -> tuple:
    """
    Build a FAISS vector index from the transcript.
    Returns (faiss_index, chunks_list)
    """
    print("  Splitting transcript into chunks...")

    # Add timestamp context to each segment
    enriched_text = ""
    for seg in segments:
        mins = int(seg["start"] // 60)
        secs = int(seg["start"] % 60)
        enriched_text += f"[{mins:02d}:{secs:02d}] {seg['text']} "

    # Split into overlapping chunks for better retrieval
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", ". ", " "]
    )
    chunks = splitter.split_text(enriched_text)
    print(f"  Created {len(chunks)} chunks.")

    # Build embeddings
    print(f"  Building embeddings with {EMBEDDING_MODEL}...")
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cuda" if torch.cuda.is_available() else "cpu"}
    )

    # Build FAISS index
    index = FAISS.from_texts(chunks, embeddings)
    print("  FAISS index built.")

    return index, chunks


def ask_question(index, chunks: list, question: str, video_title: str = "") -> str:
    """
    Answer a question about the video using RAG.
    Retrieves relevant chunks then generates a grounded answer.
    """
    # Retrieve top-k relevant chunks
    retriever = index.as_retriever(search_kwargs={"k": 4})
    relevant_docs = retriever.get_relevant_documents(question)

    context = "\n".join([doc.page_content for doc in relevant_docs])

    # Build prompt
    prompt = f"""You are EchoTube, an accessibility assistant helping visually impaired users understand YouTube videos.

Video title: {video_title}

Relevant transcript content:
{context}

Question: {question}

Answer in clear, simple language suitable for text-to-speech. Be concise but complete. If the answer is not in the transcript, say so clearly."""

    # Generate answer using local model
    print(f"  Loading QA model ({QA_MODEL})...")
    tokenizer = AutoTokenizer.from_pretrained(QA_MODEL)
    model     = AutoModelForSeq2SeqLM.from_pretrained(QA_MODEL)

    inputs  = tokenizer(prompt, return_tensors="pt", max_length=1024, truncation=True)
    outputs = model.generate(
        inputs.input_ids,
        max_new_tokens=200,
        num_beams=4,
        early_stopping=True
    )
    answer = tokenizer.decode(outputs[0], skip_special_tokens=True)

    return answer if answer.strip() else "I could not find an answer to that question in this video."


def simple_keyword_answer(index, question: str) -> str:
    """
    Fallback: simple retrieval without generation.
    Returns the most relevant transcript chunk as the answer.
    """
    docs = index.similarity_search(question, k=2)
    if not docs:
        return "No relevant content found for that question."
    return docs[0].page_content
