"""
utils package
Contains all core RAG (Retrieval-Augmented Generation) building blocks:
- pdf_processor : PDF text extraction + chunking
- embeddings    : Sentence-Transformers wrapper for free local embeddings
- vectorstore   : FAISS index management (build / save / load / search)
- rag_chain     : Orchestrates retrieval + LLM generation (Ollama or Gemini free tier)
"""
