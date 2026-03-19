from time import perf_counter

from app.config import settings
from app.services.vector_store import get_llm, get_vector_store


SYSTEM_PROMPT = """You answer questions using only the provided document context.
If the answer is not supported by the context, say you could not find it in the indexed PDFs.
Be concise and cite the relevant sources by file name and page when possible."""


def _normalize(value: str) -> str:
    return " ".join(value.lower().replace("_", " ").split())


def _select_docs(query: str, results: list) -> list:
    normalized_query = _normalize(query)
    filename_matched = []
    other_docs = []

    for doc in results:
        file_name = doc.metadata.get("file_name", "")
        normalized_name = _normalize(file_name)
        if normalized_name and normalized_name in normalized_query:
            filename_matched.append(doc)
        else:
            other_docs.append(doc)

    prioritized = filename_matched + other_docs
    return prioritized[: settings.top_k]


def answer_query(query: str) -> dict:
    started_at = perf_counter()
    vector_store = get_vector_store()
    retrieval_started_at = perf_counter()
    results = vector_store.similarity_search(query, k=settings.retrieval_k)
    retrieval_duration_ms = round((perf_counter() - retrieval_started_at) * 1000, 2)

    if not results:
        return {
            "answer": "I could not find any relevant indexed PDF content.",
            "sources": [],
            "timings_ms": {
                "retrieval": retrieval_duration_ms,
                "generation": 0,
                "total": round((perf_counter() - started_at) * 1000, 2),
            },
        }

    selected_docs = _select_docs(query, results)
    context_blocks = []
    sources = []
    total_context_chars = 0

    for doc in selected_docs:
        page = int(doc.metadata.get("page", 0)) + 1
        file_name = doc.metadata.get("file_name", "unknown")
        source_path = doc.metadata.get("source", "")
        context_excerpt = doc.page_content[: settings.max_context_chars_per_chunk].strip()
        excerpt = context_excerpt[:350].strip()

        if not context_excerpt:
            continue

        remaining_budget = settings.max_total_context_chars - total_context_chars
        if remaining_budget <= 0:
            break

        if len(context_excerpt) > remaining_budget:
            context_excerpt = context_excerpt[:remaining_budget].strip()

        context_blocks.append(
            f"Source: {file_name}\nPage: {page}\nContent:\n{context_excerpt}"
        )
        sources.append(
            {
                "file_name": file_name,
                "page": page,
                "source": source_path,
                "excerpt": excerpt,
            }
        )
        total_context_chars += len(context_excerpt)

    if not context_blocks:
        return {
            "answer": "I could not find any usable indexed PDF content for that question.",
            "sources": [],
            "timings_ms": {
                "retrieval": retrieval_duration_ms,
                "generation": 0,
                "total": round((perf_counter() - started_at) * 1000, 2),
            },
        }

    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"Question: {query}\n\n"
        f"Context:\n\n" + "\n\n---\n\n".join(context_blocks)
    )

    llm = get_llm()
    generation_started_at = perf_counter()
    response = llm.invoke(prompt)
    generation_duration_ms = round((perf_counter() - generation_started_at) * 1000, 2)

    return {
        "answer": response.content if hasattr(response, "content") else str(response),
        "sources": sources,
        "timings_ms": {
            "retrieval": retrieval_duration_ms,
            "generation": generation_duration_ms,
            "total": round((perf_counter() - started_at) * 1000, 2),
        },
    }
