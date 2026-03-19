from fastapi import APIRouter
from pydantic import BaseModel
from qdrant_client.http.exceptions import UnexpectedResponse

from app.config import settings
from app.ingest.pdf_ingest import discover_pdf_files, ingest_download_pdfs
from app.ingest.status import ingestion_status
from app.retrieval.qa import answer_query
from app.services.vector_store import get_qdrant_client

router = APIRouter()


class AskRequest(BaseModel):
    query: str


@router.get("/health")
def healthcheck() -> dict:
    return {
        "status": "ok",
        "downloads_dir": str(settings.downloads_dir),
        "collection": settings.qdrant_collection,
    }


@router.get("/files")
def list_pdf_files() -> dict:
    pdf_files = discover_pdf_files()
    return {
        "count": len(pdf_files),
        "files": [str(path) for path in pdf_files],
    }


@router.post("/ingest")
def ingest_pdfs() -> dict:
    return ingest_download_pdfs()


@router.get("/ingest/status")
def ingest_status() -> dict:
    return ingestion_status.snapshot()


@router.get("/index/stats")
def index_stats() -> dict:
    client = get_qdrant_client()
    try:
        collection = client.get_collection(settings.qdrant_collection)
    except UnexpectedResponse:
        return {
            "collection": settings.qdrant_collection,
            "points_count": 0,
            "indexed_vectors_count": 0,
            "unique_files": 0,
        }

    unique_files = set()
    offset = None

    while True:
        points, offset = client.scroll(
            collection_name=settings.qdrant_collection,
            with_payload=True,
            with_vectors=False,
            limit=256,
            offset=offset,
        )
        if not points:
            break

        for point in points:
            payload = point.payload or {}
            metadata = payload.get("metadata") or {}
            source = metadata.get("source")
            if source:
                unique_files.add(source)

        if offset is None:
            break

    return {
        "collection": settings.qdrant_collection,
        "points_count": collection.points_count or 0,
        "indexed_vectors_count": collection.indexed_vectors_count or 0,
        "unique_files": len(unique_files),
    }


@router.post("/ask")
def ask_question(payload: AskRequest) -> dict:
    return answer_query(payload.query)
