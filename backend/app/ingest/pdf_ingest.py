import hashlib
import uuid
from pathlib import Path

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client.http.exceptions import UnexpectedResponse

from app.config import settings
from app.ingest.status import ingestion_status
from app.services.vector_store import get_qdrant_client, get_vector_store


def discover_pdf_files(downloads_dir: Path | None = None) -> list[Path]:
    target_dir = downloads_dir or settings.downloads_dir
    if not target_dir.exists():
        return []
    return sorted(
        path for path in target_dir.rglob("*") if path.is_file() and path.suffix.lower() == ".pdf"
    )


def _stable_chunk_id(source: str, page: int, chunk_index: int, content: str) -> str:
    payload = f"{source}:{page}:{chunk_index}:{content}".encode("utf-8")
    digest = hashlib.sha1(payload, usedforsecurity=False).hexdigest()
    return str(uuid.uuid5(uuid.NAMESPACE_URL, digest))


def _ensure_collection_exists() -> None:
    client = get_qdrant_client()
    try:
        client.get_collection(settings.qdrant_collection)
    except UnexpectedResponse:
        # The collection will be created on first upsert by LangChain.
        return


def ingest_download_pdfs() -> dict:
    pdf_files = discover_pdf_files()
    if not pdf_files:
        return {"indexed_files": 0, "indexed_chunks": 0, "files": [], "skipped_files": []}

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )

    indexed_files = []
    skipped_files = []
    indexed_chunks = 0

    ingestion_status.start(total_files=len(pdf_files))

    try:
        vector_store = get_vector_store()

        for pdf_path in pdf_files:
            ingestion_status.mark_current_file(str(pdf_path))
            try:
                loader = PyMuPDFLoader(str(pdf_path))
                pages = loader.load()
            except Exception as exc:
                skipped_files.append({"file": str(pdf_path), "reason": str(exc)})
                ingestion_status.record_skipped(str(pdf_path), str(exc))
                continue

            if not pages:
                reason = "No pages extracted"
                skipped_files.append({"file": str(pdf_path), "reason": reason})
                ingestion_status.record_skipped(str(pdf_path), reason)
                continue

            for page in pages:
                page.metadata = page.metadata or {}

            split_docs = splitter.split_documents(pages)
            if not split_docs:
                reason = "No chunks generated"
                skipped_files.append({"file": str(pdf_path), "reason": reason})
                ingestion_status.record_skipped(str(pdf_path), reason)
                continue

            file_ids = []
            for chunk_index, doc in enumerate(split_docs):
                doc.metadata = doc.metadata or {}
                doc.metadata["source"] = str(pdf_path)
                doc.metadata["file_name"] = pdf_path.name
                doc.metadata["chunk_index"] = chunk_index
                page = int(doc.metadata.get("page", 0))
                file_ids.append(_stable_chunk_id(str(pdf_path), page, chunk_index, doc.page_content))

            try:
                vector_store.add_documents(documents=split_docs, ids=file_ids)
            except Exception as exc:
                reason = f"Upsert failed: {exc}"
                skipped_files.append({"file": str(pdf_path), "reason": reason})
                ingestion_status.record_skipped(str(pdf_path), reason)
                continue

            indexed_files.append(str(pdf_path))
            indexed_chunks += len(split_docs)
            ingestion_status.record_indexed(str(pdf_path), len(split_docs))
    except Exception as exc:
        ingestion_status.fail(str(exc))
        raise

    ingestion_status.finish()

    return {
        "indexed_files": len(indexed_files),
        "indexed_chunks": indexed_chunks,
        "files": indexed_files,
        "skipped_files": skipped_files,
    }
