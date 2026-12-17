"""Runtime configuration from environment variables and an optional local .env file.

Secrets (ANTHROPIC_API_KEY) are read from the environment only. They are never
logged, returned by the API, or committed (.env is git-ignored).
"""

import os
from pathlib import Path

# torch and faiss each bundle an OpenMP runtime; on macOS loading both segfaults without this.
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

ROOT = Path(__file__).resolve().parents[1]


def load_env(path=ROOT / ".env"):
    """Load KEY=VALUE lines from .env without overriding real environment variables."""
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


load_env()

# auto: use Claude when ANTHROPIC_API_KEY is set, else quote the retrieved passage.
# claude: always call the API (falls back to the quoted passage on error).
# local: never call a cloud model (answers are the quoted passage).
WRITER = os.getenv("WRITER", "auto").lower()
CLAUDE_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = os.getenv("ANTHROPIC_EFFORT", "low")


# Local sentence-embedding model for retrieval (downloaded once from Hugging Face).
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
# Minimum cosine similarity of the best passage before the assistant answers at all.
MIN_SIMILARITY = float(os.getenv("MIN_SIMILARITY", "0.65"))
TOP_K = int(os.getenv("TOP_K", "4"))
