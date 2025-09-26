from __future__ import annotations
import os
import json
from typing import Optional, Dict, Any
from backend.utils import ensure_dir

def save_text(path: str, text: str) -> str:
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path

def save_json(path: str, obj: Dict[str, Any]) -> str:
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return path

def save_binary(path: str, data: bytes) -> str:
    ensure_dir(os.path.dirname(path))
    with open(path, "wb") as f:
        f.write(data)
    return path