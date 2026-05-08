import logging
import os
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"
from typing import Optional

from fastapi import FastAPI
from pydantic import BaseModel

try:
    from . import config
    from .classifier import classify
    from .gemma import analyze_media, summarize_with_gemma
    from .vault_writer import write_note
except ImportError:
    import config
    from classifier import classify
    from gemma import analyze_media, summarize_with_gemma
    from vault_writer import write_note

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="WA Brain Pipeline")

ALLOWED_TYPES = {"chat", "image", "document", "ptt", "video"}


class IncomingMessage(BaseModel):
    body: str
    timestamp: int
    hasMedia: bool
    type: str
    media: Optional[dict] = None


@app.post("/ingest")
def ingest(msg: IncomingMessage) -> dict:
    if msg.type not in ALLOWED_TYPES:
        return {"status": "skipped", "reason": "unsupported type"}

    if not msg.body.strip() and not msg.media:
        return {"status": "skipped", "reason": "no content"}

    if msg.media:
        media_description = analyze_media(msg.media, msg.body or "", "UNKNOWN")
        classify_text = msg.body.strip() or media_description[:200]
        course, confidence = classify(classify_text)
        summary = summarize_with_gemma(msg.body or "", course, media_description)
    else:
        classify_text = msg.body.strip()
        course, confidence = classify(classify_text)
        summary = summarize_with_gemma(msg.body, course)

    note_path = write_note(course, msg.body or "", summary, msg.timestamp)

    logger.info(f"[{course}] confidence={confidence:.2f} → {note_path}")

    return {
        "status": "ok",
        "course": course,
        "confidence": round(confidence, 3),
        "note": note_path,
    }


@app.get("/health")
def health() -> dict:
    return {
        "status": "alive",
        "vault": config.VAULT_PATH,
        "courses": config.COURSE_CODES,
    }
