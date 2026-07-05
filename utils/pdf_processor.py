"""
pdf_processor.py
----------------
Handles extraction of raw text from PDF files and splits that text into
overlapping chunks that are small enough to embed and retrieve accurately.

Uses:
    - PyPDF2            -> raw text extraction
    - LangChain splitter -> smart recursive chunking (falls back to a manual
                            splitter if LangChain's splitter is unavailable)
"""

import os
import re
from typing import List, Dict
from PyPDF2 import PdfReader

try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    _HAS_LANGCHAIN_SPLITTER = True
except ImportError:  # graceful fallback, keeps the app free of hard deps
    _HAS_LANGCHAIN_SPLITTER = False


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract raw text from every page of a PDF file.

    Args:
        file_path: absolute or relative path to the .pdf file

    Returns:
        A single string containing the concatenated text of all pages.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF not found at: {file_path}")

    reader = PdfReader(file_path)
    full_text = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        # Normalize whitespace produced by PDF line breaks
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            full_text.append(text)

    return "\n\n".join(full_text)


def chunk_text(
    text: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> List[str]:
    """
    Split a large body of text into overlapping chunks suitable for embedding.

    Overlap preserves context across chunk boundaries so the retriever does
    not lose meaning at the edges of a split.

    Args:
        text: the full document text
        chunk_size: target number of characters per chunk
        chunk_overlap: number of overlapping characters between consecutive chunks

    Returns:
        List of text chunks.
    """
    if not text.strip():
        return []

    if _HAS_LANGCHAIN_SPLITTER:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        return splitter.split_text(text)

    # Manual fallback splitter (simple sliding window)
    chunks = []
    start = 0
    text_length = len(text)
    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunks.append(text[start:end])
        start += chunk_size - chunk_overlap
    return chunks


def process_pdf(file_path: str, source_name: str) -> List[Dict]:
    """
    Full pipeline: extract text -> chunk -> attach metadata.

    Args:
        file_path: path to the uploaded PDF on disk
        source_name: original filename, stored as metadata for citations

    Returns:
        List of dicts: {"text": chunk, "source": source_name, "chunk_id": i}
    """
    raw_text = extract_text_from_pdf(file_path)
    chunks = chunk_text(raw_text)

    return [
        {"text": chunk, "source": source_name, "chunk_id": idx}
        for idx, chunk in enumerate(chunks)
    ]
