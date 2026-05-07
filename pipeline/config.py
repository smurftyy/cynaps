"""
wa-brain pipeline configuration.

Loads all values from .env using python-dotenv with sensible defaults.
"""

import os
from dotenv import load_dotenv

load_dotenv()

VAULT_PATH: str = os.getenv("VAULT_PATH", "~/obsidian-vault")
OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "gemma3:4b")
SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.45"))

# Comma-separated list of course codes, e.g. "INS204,CSC203,MTH201"
COURSE_CODES: list[str] = [
    code.strip().upper()
    for code in os.getenv("COURSE_CODES", "").split(",")
    if code.strip()
]
