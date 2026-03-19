# AI Agent for Local Document Search

## Current Scope

This first build focuses on:

1. Reading only `.pdf` files from `~/Downloads`
2. Indexing them into Qdrant
3. Using LangChain to orchestrate retrieval
4. Using Ollama as the local model server
5. Using Qwen for answering questions
6. Providing a simple Streamlit UI

## Goal

Build a fully local, open-source AI agent that:

1. Indexes documents from the `Downloads` folder
2. Converts them into embeddings and stores them in a vector database
3. Uses Ollama as the local model server
4. Uses a Qwen model for question answering
5. Provides a simple UI to search and chat over all indexed documents
6. Runs with zero API spend

## Do I Agree With This Approach?

Yes. This is a strong approach if the goals are:

- keep everything local
- avoid recurring cost
- search across many personal documents
- add an AI chat layer on top of document retrieval

The overall pattern is a standard local RAG setup:

`Documents -> Parsing -> Chunking -> Embeddings -> Vector DB -> Retrieval -> Qwen via Ollama -> UI`

That said, I would improve a few parts of the design.

## Improved Suggestions

### 1. Use Qwen for answering, but use a dedicated embedding model

Recommendation:

- LLM: `qwen2.5:7b-instruct` or `qwen2.5:14b-instruct` in Ollama
- Embedding model: `nomic-embed-text` or `bge-m3` if available in your local stack

Why:

- Qwen is a strong generation model
- document search quality usually improves when embeddings come from a model built specifically for retrieval
- separating generation and embedding is normal in production RAG systems

### 2. Do not index the entire `Downloads` folder blindly

Recommendation:

- only ingest supported document types first: `.pdf`, `.docx`, `.txt`, `.md`, `.csv`, `.pptx`
- skip junk files, duplicates, installers, images, archives, temporary files, and very large binaries
- add an allowlist and ignore rules

Why:

- `Downloads` usually contains noisy files
- blindly indexing everything will hurt retrieval quality and waste storage/CPU

### 3. Use incremental indexing

Recommendation:

- track file path, hash, modified time, and indexing status
- only re-index changed or new files

Why:

- much faster after the first ingest
- easier to operate locally

### 4. Prefer hybrid retrieval over pure vector search

Recommendation:

- combine vector similarity with keyword/BM25-style search when possible

Why:

- hybrid search usually performs better on filenames, exact phrases, IDs, invoice numbers, and short queries

If you want to keep v1 simple, start with vector search only and add hybrid retrieval in v2.

### 5. Return citations in the UI

Recommendation:

- show source file name
- show chunk excerpt
- show page number when available
- allow clicking into the original file path

Why:

- trust is much higher when answers are grounded in visible sources

### 6. Start with a simple architecture

For a first version, avoid overbuilding:

- one backend API
- one ingestion pipeline
- one vector store
- one lightweight frontend

## Recommended Open-Source Stack

### Core stack

- **Backend:** Python 3.11 + FastAPI
- **LLM server:** Ollama
- **Generation model:** Qwen via Ollama
- **Embedding model:** `nomic-embed-text` via Ollama, or local Sentence Transformers
- **Vector database:** Qdrant
- **Document parsing:** PyMuPDF
- **Chunking/orchestration:** LangChain
- **Frontend UI:** Streamlit for fastest MVP, or Next.js later if you want a more polished app
- **Storage for metadata/jobs:** SQLite
- **Containerization:** Docker Compose

### Why this stack

- fully open-source
- runs locally
- no API spend
- easy to iterate
- strong ecosystem for local RAG

## Best MVP Choice

If the priority is to get working fast with minimal complexity, I recommend:

- **FastAPI**
- **Qdrant**
- **Ollama**
- **Qwen 2.5 Instruct**
- **nomic-embed-text**
- **Streamlit UI**

This gives the best speed-to-value ratio.

## Suggested Architecture

### High-level flow

1. Read files from `~/Downloads`
2. Filter supported file types
3. Parse text and metadata
4. Split documents into chunks
5. Generate embeddings
6. Store chunks + metadata in Qdrant
7. User searches in the UI
8. Backend retrieves top matching chunks
9. Qwen generates an answer using retrieved context
10. UI shows answer with citations

### Components

#### 1. Ingestion Service

Responsibilities:

- scan `~/Downloads`
- detect supported files
- extract text
- clean and normalize content
- chunk text
- create embeddings
- upsert vectors and metadata into Qdrant

Metadata to store:

- file path
- file name
- file type
- last modified time
- content hash
- page number if available
- chunk id
- chunk text preview

#### 2. Retrieval API

Responsibilities:

- receive user query
- embed query
- retrieve top-k chunks
- optionally rerank
- build prompt with source context
- call Qwen through Ollama
- return answer plus citations

#### 3. UI Layer

Responsibilities:

- search input
- answer display
- source list
- file/path visibility
- reindex button
- status panel for indexed document count and last sync time

#### 4. Local Storage

- **Qdrant:** vectors + chunk metadata
- **SQLite:** ingestion state, file tracking, settings, lightweight logs

## Proposed Folder Structure

```text
aiagent/
├── README.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── services/
│   │   ├── ingest/
│   │   ├── retrieval/
│   │   ├── models/
│   │   └── db/
│   └── requirements.txt
├── frontend/
│   └── app.py
├── data/
│   ├── sqlite/
│   └── cache/
└── scripts/
    ├── ingest_all.py
    └── reindex_changed.py
```

## Retrieval Design

### Recommended v1

- chunk size: `600-1000` tokens
- chunk overlap: `80-150` tokens
- top-k retrieval: `5-8`
- answer only from retrieved context when possible
- always show citations

### Recommended v2

- hybrid search
- reranking
- deduplication of similar chunks
- conversation memory
- folder selection beyond `Downloads`
- OCR for scanned PDFs and images

## Model Suggestions

### Good default

- **LLM:** `qwen2.5:7b-instruct`
- **Embeddings:** `nomic-embed-text`

### If your machine is stronger

- **LLM:** `qwen2.5:14b-instruct`

### If your machine is weaker

- **LLM:** `qwen2.5:3b-instruct`

Notes:

- use Qwen for generation/chat
- use a dedicated embedding model for retrieval quality
- you can run both locally through Ollama if supported in your setup

## UI Recommendation

For the first version, I recommend **Streamlit** instead of building a full custom frontend.

Why:

- fastest path to a usable app
- easy file/source display
- simple search/chat workflow
- fully open-source

If you later want a cleaner product-style UI, move to:

- **Next.js frontend**
- **FastAPI backend**

## Risks and Practical Considerations

### 1. Downloads folder noise

Mitigation:

- index only selected file types
- add ignore patterns
- let the user choose folders later

### 2. Large file processing time

Mitigation:

- incremental indexing
- background ingestion jobs
- cache hashes and timestamps

### 3. Low-quality answers from bad chunks

Mitigation:

- tune chunking carefully
- include citations
- add reranking later

### 4. Scanned PDFs

Mitigation:

- v1: skip OCR
- v2: add Tesseract OCR or PaddleOCR

## Final Recommendation

I agree with the overall approach.

My improved version would be:

- use **Ollama** as the local model server
- use **Qwen 2.5 Instruct** for answering
- use **nomic-embed-text** for embeddings
- use **Qdrant** as the vector database
- use **FastAPI** for backend APIs
- use **Streamlit** for the first UI
- index only supported document types from `~/Downloads`
- implement incremental indexing and source citations from the start

This gives you a practical, zero-cost, open-source local document agent that is simple enough to build in v1 and strong enough to expand later.

## Tech Stack Summary

- **Language:** Python 3.11
- **Backend:** FastAPI
- **Frontend:** Streamlit
- **Model Server:** Ollama
- **LLM:** Qwen 2.5 Instruct
- **Embedding Model:** nomic-embed-text
- **Vector DB:** Qdrant
- **Metadata DB:** SQLite
- **Parsing:** PyMuPDF
- **Orchestration:** LangChain
- **Deployment:** Docker Compose

## Architecture Summary

```text
[Downloads Folder]
       |
       v
[Ingestion Pipeline]
Parse -> Clean -> Chunk -> Embed
       |
       v
[Qdrant Vector Store] <-> [SQLite Metadata/Index State]
       |
       v
[FastAPI Retrieval Service]
       |
Query -> Retrieve Context -> Prompt Qwen via Ollama -> Answer + Citations
       |
       v
[Streamlit UI]
```

## Next Build Steps

1. Create the backend skeleton with FastAPI
2. Stand up Qdrant and Ollama with Docker Compose
3. Add ingestion for PDF/TXT/MD first
4. Add embeddings and vector indexing
5. Build search/chat UI in Streamlit
6. Add citations and file links
7. Add incremental reindexing

## Build Status

The repository now includes:

- FastAPI backend
- PDF ingestion from `~/Downloads`
- LangChain chunking and retrieval
- Qdrant vector store integration
- Ollama embedding and chat model integration
- Streamlit UI
- Docker Compose for Qdrant and Ollama

## Run Locally

### 1. Start infrastructure

```bash
cd aiagent
docker compose up -d
```

### 2. Pull Ollama models

```bash
ollama pull qwen2.5:7b-instruct
ollama pull nomic-embed-text
```

### 3. Install backend dependencies

```bash
cd aiagent/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Run the API

```bash
cd aiagent/backend
PYTHONPATH=. uvicorn app.main:app --reload
```

### 5. Install frontend dependencies

```bash
cd aiagent/frontend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 6. Run the UI

```bash
cd aiagent/frontend
streamlit run app.py
```
