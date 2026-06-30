from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_ollama_settings() -> dict[str, str]:
    root = _project_root()
    load_dotenv(root / ".env", override=True)
    return {
        "model": os.getenv("OLLAMA_MODEL", "ollama/qwen3:8b"),
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    }


def load_yaml_config(filename: str) -> dict:
    root = _project_root()
    config_path = root / "config" / filename
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
