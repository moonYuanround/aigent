import os

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
ASK_TIMEOUT_SECONDS = int(os.getenv("ASK_TIMEOUT_SECONDS", "300"))
INGEST_TIMEOUT_SECONDS = int(os.getenv("INGEST_TIMEOUT_SECONDS", "1800"))

st.set_page_config(page_title="PDF Search Agent", layout="wide")
st.title("Local PDF Search Agent")
st.caption("Search PDFs from your Downloads folder using LangChain, Qdrant, Ollama, and Qwen.")


def safe_get_json(path: str) -> dict | None:
    try:
        response = requests.get(f"{API_BASE_URL}{path}", timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None

with st.sidebar:
    st.subheader("Index")
    status = safe_get_json("/ingest/status")
    stats = safe_get_json("/index/stats")

    if status is None:
        st.error("Backend status unavailable")
    else:
        st.write(f"Running: {'Yes' if status['running'] else 'No'}")
        st.write(f"Processed files: {status['processed_files']} / {status['total_files']}")
        st.write(f"Indexed this run: {status['indexed_files']} files")
        st.write(f"Chunks this run: {status['indexed_chunks']}")
        current_file = status.get("current_file")
        if current_file:
            st.caption(f"Current file: {current_file}")
        if status.get("last_error"):
            st.warning(status["last_error"])

    if stats is None:
        st.error("Index stats unavailable")
    else:
        st.write(f"Indexed files in DB: {stats['unique_files']}")
        st.write(f"Chunks in DB: {stats['points_count']}")

    if st.button("Scan PDFs in Downloads"):
        response = requests.get(f"{API_BASE_URL}/files", timeout=30)
        response.raise_for_status()
        data = response.json()
        st.write(f"Found {data['count']} PDF files")

    if st.button("Ingest PDFs"):
        try:
            with st.spinner("Ingesting PDFs. This can take a while on the first run."):
                response = requests.post(f"{API_BASE_URL}/ingest", timeout=INGEST_TIMEOUT_SECONDS)
                response.raise_for_status()
                data = response.json()
            st.success(f"Indexed {data['indexed_files']} files and {data['indexed_chunks']} chunks")
        except requests.ReadTimeout:
            st.warning("Ingestion is taking longer than the UI timeout. Check the status panel and refresh.")
        except requests.RequestException as exc:
            st.error(f"Ingestion request failed: {exc}")

    st.caption("Refresh the page to update status.")

query = st.text_input("Ask a question about your PDFs")

if st.button("Search") and query.strip():
    try:
        with st.spinner("Searching indexed PDFs and waiting for Qwen to respond..."):
            response = requests.post(
                f"{API_BASE_URL}/ask",
                json={"query": query},
                timeout=ASK_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()

        st.subheader("Answer")
        st.write(data["answer"])

        st.subheader("Sources")
        if not data["sources"]:
            st.info("No sources found.")
        else:
            for source in data["sources"]:
                st.markdown(f"**{source['file_name']}** (page {source['page']})")
                st.code(source["source"])
                st.write(source["excerpt"])
    except requests.ReadTimeout:
        st.error(
            f"The backend did not answer within {ASK_TIMEOUT_SECONDS} seconds. "
            "This usually means the local model is still generating, the machine is busy, "
            "or the query is pulling too much context."
        )
    except requests.RequestException as exc:
        st.error(f"Search request failed: {exc}")
