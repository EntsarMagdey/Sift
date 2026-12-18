import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

# The search modules (indexing, ranking, retrieval) are plain packages in the project root.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

DOCUMENTS_FILE = Path(
    os.getenv("IR_DOCUMENTS_FILE") or PROJECT_ROOT / "data" / "processed" / "parsed_documents.jsonl"
)
INDEX_FILE = Path(os.getenv("IR_INDEX_FILE") or PROJECT_ROOT / "data" / "index" / "inverted_index.json")
# The same collection saved by scripts/build_serving_data.py; read instead of the two files above when present.
SERVING_DIR = Path(os.getenv("IR_SERVING_DIR") or PROJECT_ROOT / "data" / "serving")
MAP_FILE = Path(__file__).resolve().parents[1] / "data" / "map.json"
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

API_VERSION = "1.0.0"
