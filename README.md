# 🤖 AI Customer Support Assistant — RAG Chatbot

An intelligent, **Retrieval-Augmented Generation (RAG)** customer support chatbot that answers
questions directly from your company's PDF documents — built entirely with **free and open-source
tools**. No paid APIs, no vendor lock-in, runs fully on your own machine.

![status](https://img.shields.io/badge/status-active-22D3B4) ![python](https://img.shields.io/badge/python-3.10%2B-3B82F6) ![license](https://img.shields.io/badge/license-MIT-A855F7)

---

## 📖 Table of Contents

- [Project Overview](#-project-overview)
- [Features](#-features)
- [Architecture](#-architecture)
- [How RAG Works](#-how-rag-works)
- [Tech Stack](#-tech-stack)
- [Folder Structure](#-folder-structure)
- [Installation (VS Code + Git + GitHub only)](#-installation-vs-code--git--github-only)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Screenshots](#-screenshots)
- [Future Improvements](#-future-improvements)
- [License](#-license)

---

## 🚀 Project Overview

Support teams drown in repetitive questions that are already answered somewhere in a policy
document, FAQ, or manual — the problem is finding the right paragraph fast. This project solves
that with **RAG (Retrieval-Augmented Generation)**: it turns uploaded PDFs into a searchable
vector knowledge base, then uses a language model to write a natural-language answer **grounded
in the retrieved text**, instead of hallucinating from memory.

The result is a polished, ChatGPT-style chat interface backed by a lightweight Flask API, that:

- Ingests any number of PDF documents
- Splits and embeds them locally (no external embedding API)
- Stores vectors in a local FAISS index
- Retrieves the most relevant chunks per question
- Generates a grounded, cited answer using a free LLM (Ollama or Gemini free tier)

---

## ✨ Features

| Category | Feature |
|---|---|
| 📄 Documents | Upload & index multiple PDFs, drag-and-drop supported |
| 🔍 Search | Fast semantic search inside your knowledge base (no LLM roundtrip) |
| 💬 Chat | ChatGPT-style interface with Markdown rendering, avatars, timestamps |
| 🧠 AI | Context-grounded answers with source citations |
| 🕘 History | Per-session chat history, downloadable as a transcript |
| 🌗 Theming | Dark mode by default, light mode toggle |
| 📱 Responsive | Fully responsive layout for mobile, tablet, and desktop |
| 🔔 UX polish | Toast notifications, upload progress bar, typing animation |
| 🆓 Cost | Runs entirely on free, open-source, local tooling |

---

## 🏗 Architecture

```
┌─────────────┐      ┌──────────────┐      ┌───────────────┐
│   Browser   │◄────►│  Flask API   │◄────►│  FAISS Index   │
│ (HTML/CSS/  │ HTTP │  (app.py)    │      │ (vectorstore/) │
│    JS)      │      └──────┬───────┘      └───────────────┘
└─────────────┘             │
                             ▼
                   ┌───────────────────┐
                   │  RAG Chain        │
                   │  (utils/rag_chain)│
                   └─────────┬─────────┘
                             │
              ┌──────────────┴──────────────┐
              ▼                              ▼
      ┌───────────────┐             ┌──────────────────┐
      │ Sentence-      │             │  Ollama (local)   │
      │ Transformers   │             │  or Gemini (free   │
      │ (embeddings)   │             │  tier API)         │
      └───────────────┘             └──────────────────┘
```

---

## 🧠 How RAG Works

1. **Upload PDF** — the user uploads a document through the sidebar.
2. **Text Extraction** — `PyPDF2` extracts raw text from every page.
3. **Chunking** — the text is split into overlapping ~800-character chunks (LangChain's
   `RecursiveCharacterTextSplitter`) so context isn't lost at chunk boundaries.
4. **Embedding Generation** — each chunk is converted into a 384-dimension vector using the
   free local model `all-MiniLM-L6-v2` (Sentence-Transformers).
5. **FAISS Vector Database** — vectors are stored in a local FAISS `IndexFlatIP` index, persisted
   to disk under `vectorstore/`.
6. **Similarity Search** — when a user asks a question, it's embedded the same way and compared
   against all stored vectors to find the most relevant chunks.
7. **LLM Response** — the retrieved chunks are inserted into a prompt template and sent to a free
   LLM (a local Ollama model, or Google's Gemini free tier).
8. **Answer to User** — the generated, grounded answer is streamed back to the chat UI along with
   the source document names.

---

## 🛠 Tech Stack

**Frontend:** HTML5 · CSS3 (custom design system, glassmorphism, gradients) · Vanilla JavaScript
**Backend:** Python · Flask
**AI / RAG:** LangChain · Sentence-Transformers · FAISS · PyPDF2 · Ollama or Gemini (free tier)
**Tooling:** VS Code · Git · GitHub

---

## 📁 Folder Structure

```
customer-support-rag/
│
├── app.py                  # Flask application & API routes
├── requirements.txt        # Python dependencies
├── README.md
├── .env.example             # Copy to .env and configure
├── .gitignore
│
├── static/
│   ├── css/
│   │   ├── style.css        # Landing page design system
│   │   └── chatbot.css      # Chat UI styling
│   ├── js/
│   │   ├── main.js          # Landing page animations
│   │   └── chatbot.js       # Chat logic, upload, search, history
│   └── images/
│
├── templates/
│   ├── index.html           # Landing page
│   └── chatbot.html         # Chat application
│
├── uploads/                 # Uploaded PDFs (gitignored)
├── vectorstore/             # Persisted FAISS index + metadata (gitignored)
│
└── utils/
    ├── pdf_processor.py      # PDF text extraction + chunking
    ├── embeddings.py         # Sentence-Transformers wrapper
    ├── vectorstore.py        # FAISS index management
    └── rag_chain.py          # Retrieval + LLM orchestration
```

---

## 💻 Installation (VS Code + Git + GitHub only)

These steps use **only free tools**: VS Code, Git, GitHub, and Python — no paid services required.

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/customer-support-rag.git
cd customer-support-rag
```

### 2. Open the project in VS Code

```bash
code .
```

### 3. Create and activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Set up your LLM backend

**Option A — Ollama (recommended, fully free & offline)**

1. Download Ollama from [ollama.com](https://ollama.com) and install it.
2. Pull a free local model:
   ```bash
   ollama pull llama3
   ```
3. Leave it running in the background (`ollama serve` starts automatically on most installs).

**Option B — Google Gemini (free tier API)**

1. Get a free API key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
   (no credit card required).
2. Copy `.env.example` to `.env` and set:
   ```
   LLM_PROVIDER=gemini
   GOOGLE_API_KEY=your_key_here
   ```

### 6. Configure environment variables

```bash
cp .env.example .env      # macOS/Linux
copy .env.example .env    # Windows
```

Edit `.env` as needed (defaults work out of the box with Ollama).

### 7. Run the application

```bash
python app.py
```

Visit **http://localhost:5000** in your browser. The landing page loads first —
click **"Try Demo"** to open the chatbot.

### 8. Push your own changes to GitHub

```bash
git add .
git commit -m "Initial commit: AI customer support RAG chatbot"
git branch -M main
git remote add origin https://github.com/<your-username>/customer-support-rag.git
git push -u origin main
```

---

## ⚙️ Configuration

All configuration lives in `.env` (see `.env.example`):

| Variable | Description | Default |
|---|---|---|
| `FLASK_SECRET_KEY` | Session signing key | `dev-secret-key-change-in-production` |
| `LLM_PROVIDER` | `ollama` or `gemini` | `ollama` |
| `OLLAMA_URL` | Local Ollama server endpoint | `http://localhost:11434/api/generate` |
| `OLLAMA_MODEL` | Ollama model name | `llama3` |
| `GOOGLE_API_KEY` | Free Gemini API key | *(empty)* |
| `GEMINI_MODEL` | Gemini model name | `gemini-1.5-flash` |

---

## ▶️ Usage

1. Open the chatbot page and upload one or more PDF documents from the sidebar.
2. Wait for the upload progress bar to complete — the document is now searchable.
3. Ask a question in plain English; the assistant retrieves relevant passages and answers
   using only that content, citing the source document.
4. Use the sidebar search box for instant, LLM-free lookups inside your documents.
5. Export or clear your conversation anytime from the sidebar footer.

---

## 🖼 Screenshots

> Add your own screenshots here after running the app locally.

| Landing Page | Chat Interface |
|---|---|
| `docs/screenshots/landing.png` | `docs/screenshots/chatbot.png` |

---

## 🔮 Future Improvements

- [ ] Streaming token-by-token responses (SSE / WebSockets)
- [ ] Multi-user authentication and per-user knowledge bases
- [ ] Support for `.docx`, `.txt`, and website URLs as additional sources
- [ ] Persistent database-backed chat history (SQLite/Postgres) instead of in-memory
- [ ] Admin dashboard for managing the knowledge base
- [ ] Re-ranking retrieved chunks with a cross-encoder for higher precision
- [ ] Deployable Docker image for one-command setup

---

## 📄 License

This project is licensed under the **MIT License** — free to use, modify, and distribute.

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

Built with ❤️ using Python, Flask, LangChain, and FAISS — 100% free to run.
