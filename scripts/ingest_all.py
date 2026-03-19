from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingest.pdf_ingest import ingest_download_pdfs


if __name__ == "__main__":
    result = ingest_download_pdfs()
    print(result)
