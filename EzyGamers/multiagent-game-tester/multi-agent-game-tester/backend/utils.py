import os
import uuid
from datetime import datetime

def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path

def new_run_id(prefix: str = "run") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"

def now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"

def safe_filename(name: str) -> str:
    return "".join(c for c in name if c.isalnum() or c in "-_").rstrip()
