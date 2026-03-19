import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_llm_model: str = os.getenv("OLLAMA_LLM_MODEL", "qwen2.5:7b-instruct")
    ollama_embed_model: str = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
    qdrant_url: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    qdrant_collection: str = os.getenv("QDRANT_COLLECTION", "downloads_pdfs")
    downloads_dir: Path = Path(os.path.expanduser(os.getenv("DOWNLOADS_DIR", "~/Downloads")))
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "900"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "120"))
    top_k: int = int(os.getenv("TOP_K", "3"))
    retrieval_k: int = int(os.getenv("RETRIEVAL_K", "8"))
    max_context_chars_per_chunk: int = int(os.getenv("MAX_CONTEXT_CHARS_PER_CHUNK", "900"))
    max_total_context_chars: int = int(os.getenv("MAX_TOTAL_CONTEXT_CHARS", "2400"))
    ollama_num_ctx: int = int(os.getenv("OLLAMA_NUM_CTX", "2048"))
    ollama_num_predict: int = int(os.getenv("OLLAMA_NUM_PREDICT", "256"))


settings = Settings()
