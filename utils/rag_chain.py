"""
rag_chain.py
------------
Orchestrates the full RAG pipeline at query time:

    1. Embed the user's question
    2. Retrieve the most relevant chunks from FAISS
    3. Build a grounded prompt (context + question)
    4. Send the prompt to a free LLM backend and return the answer

Two free LLM backends are supported, selected via the LLM_PROVIDER
environment variable:

    - "ollama" (default): a local model such as llama3 or mistral served by
      Ollama at http://localhost:11434 - fully free, fully offline.
    - "gemini": Google's Gemini API free tier (requires a free GOOGLE_API_KEY
      from https://aistudio.google.com/apikey - no credit card needed).

If neither backend is reachable, a clear, friendly error message is
returned instead of a raw stack trace so the frontend can display it nicely.
"""

import os
import requests
from typing import List, Dict, Tuple

from utils.vectorstore import get_vectorstore

LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "ollama").lower()
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3")
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

SYSTEM_INSTRUCTIONS = (
    "You are a helpful, professional customer support assistant. "
    "Answer the user's question using ONLY the context provided below, which "
    "was retrieved from the company's uploaded documents. "
    "If the answer is not contained in the context, politely say you don't "
    "have that information yet and suggest the user rephrase or upload the "
    "relevant document. Keep answers concise, friendly, and well formatted "
    "using Markdown (bullet points, bold text) where helpful."
)


def _build_prompt(question: str, context_chunks: List[str]) -> str:
    context_block = "\n\n---\n\n".join(context_chunks) if context_chunks else "No relevant context found."
    return (
        f"{SYSTEM_INSTRUCTIONS}\n\n"
        f"### Context from company documents:\n{context_block}\n\n"
        f"### Customer question:\n{question}\n\n"
        f"### Answer:"
    )


def _call_ollama(prompt: str) -> str:
    """Call a locally running Ollama server (free, offline LLM)."""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("response", "").strip()
    except requests.exceptions.ConnectionError:
        return (
            "⚠️ I couldn't reach the local Ollama server. Make sure Ollama is "
            f"installed and running (`ollama run {OLLAMA_MODEL}`), or switch "
            "LLM_PROVIDER to 'gemini' in your .env file."
        )
    except Exception as exc:  # noqa: BLE001
        return f"⚠️ Something went wrong while generating a response: {exc}"


def _call_gemini(prompt: str) -> str:
    """Call Google's Gemini free-tier API."""
    if not GOOGLE_API_KEY:
        return (
            "⚠️ No GOOGLE_API_KEY found. Get a free key at "
            "https://aistudio.google.com/apikey and add it to your .env file, "
            "or switch LLM_PROVIDER to 'ollama' to run fully offline."
        )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GOOGLE_API_KEY}"
    )
    try:
        response = requests.post(
            url,
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as exc:  # noqa: BLE001
        return f"⚠️ Something went wrong while calling Gemini: {exc}"


def generate_answer(question: str, top_k: int = 4) -> Dict:
    """
    Full RAG pipeline entry point.

    Args:
        question: the user's natural-language question
        top_k: number of chunks to retrieve from FAISS

    Returns:
        {
            "answer": str,
            "sources": List[str],           # distinct document names used
            "retrieved_chunks": List[dict], # raw chunks + similarity scores
        }
    """
    store = get_vectorstore()
    results: List[Tuple[Dict, float]] = store.similarity_search(question, top_k=top_k)

    if not results:
        return {
            "answer": (
                "I don't have any documents to search yet. Please upload a "
                "PDF using the sidebar so I can answer questions about it."
            ),
            "sources": [],
            "retrieved_chunks": [],
        }

    context_chunks = [chunk["text"] for chunk, _score in results]
    prompt = _build_prompt(question, context_chunks)

    if LLM_PROVIDER == "gemini":
        answer = _call_gemini(prompt)
    else:
        answer = _call_ollama(prompt)

    sources = sorted({chunk["source"] for chunk, _score in results})
    retrieved_chunks = [
        {"text": chunk["text"], "source": chunk["source"], "score": round(score, 3)}
        for chunk, score in results
    ]

    return {"answer": answer, "sources": sources, "retrieved_chunks": retrieved_chunks}
