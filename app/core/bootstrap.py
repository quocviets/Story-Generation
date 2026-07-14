from __future__ import annotations

import logging
import os
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
APP_DIR = ROOT_DIR / "app"
DATA_DIR = ROOT_DIR / "data"
PROMPTS_DIR = ROOT_DIR / "prompts"
CONFIGS_DIR = ROOT_DIR / "configs"
OUTPUT_DIR = ROOT_DIR / "output"

# Load .env file into environment variables at import time
dotenv_path = ROOT_DIR / ".env"
if dotenv_path.exists():
    with open(dotenv_path, "r", encoding="utf-8") as f:
        for line in f:
            line_str = line.strip()
            if not line_str or line_str.startswith("#"):
                continue
            if "=" in line_str:
                k, v = line_str.split("=", 1)
                os.environ[k.strip()] = v.strip().strip("'").strip('"')


def configure_environment() -> None:
    """Configure runtime paths, logging, and console encoding."""
    if str(APP_DIR) not in sys.path:
        sys.path.insert(0, str(APP_DIR))

    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    for logger_name in ("httpx", "huggingface_hub", "sentence_transformers", "transformers"):
        logging.getLogger(logger_name).setLevel(logging.ERROR)
